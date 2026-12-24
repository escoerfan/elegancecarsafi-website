#!/usr/bin/env python3
"""Karte „Region Hannover“ für /ueber-uns (24.12.2026) – ohne Pins, ohne markierte Fläche.

Daten: OpenStreetMap (ODbL, Hinweis „© OpenStreetMap-Mitwirkende“ steht unter der Karte und ist Pflicht).
Eingabe: Ordner mit Overpass-Antworten (*.json, „out geom“), bbox 52.08,9.20,52.68,10.28.
Ausgabe: assets/img/region-hannover-karte.png (breit) und region-hannover-karte-hoch.png (Handy);
Ladeversionen danach mit _tools/bilder.py.

Aufruf:  python3 _tools/region_karte.py <osm-ordner> [ausgabe-ordner]
„Gehrden“ steht bewusst nicht auf der Karte (Ort nur in Adressen).
"""
import base64, glob, json, math, os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, 'assets', 'fonts', 'dm-sans-latin.woff2')
LAND, WALD, ORT, WASSER = '#f3f2ec', '#cfe7cc', '#e4e3dd', '#a9d3f5'

# Name, Länge, Breite, Stufe (1 = Hannover, 2 = Stadt, 3 = kleiner), Karten (b = breit, h = hoch)
ORTE = [
    ('Hannover', 9.735, 52.374, 1, 'bh'),
    ('Garbsen', 9.598, 52.428, 2, 'bh'), ('Langenhagen', 9.740, 52.447, 2, 'bh'),
    ('Isernhagen', 9.857, 52.468, 3, 'bh'), ('Seelze', 9.592, 52.394, 3, 'bh'),
    ('Lehrte', 9.977, 52.375, 2, 'b'), ('Sehnde', 9.966, 52.314, 3, 'b'),
    ('Laatzen', 9.812, 52.309, 2, 'bh'), ('Hemmingen', 9.722, 52.316, 3, 'b'), ('Hemmingen', 9.738, 52.306, 3, 'h'),
    ('Ronnenberg', 9.652, 52.321, 3, 'bh'), ('Barsinghausen', 9.461, 52.303, 2, 'b'),
    ('Wennigsen', 9.572, 52.274, 3, 'b'), ('Wennigsen', 9.581, 52.274, 3, 'h'), ('Pattensen', 9.764, 52.265, 3, 'bh'),
    ('Wunstorf', 9.433, 52.424, 2, 'b'), ('Burgdorf', 10.008, 52.447, 2, 'b'),
    ('Burgwedel', 9.857, 52.493, 3, 'b'), ('Sarstedt', 9.856, 52.236, 3, 'bh'),
    ('Burgwedel', 9.850, 52.493, 3, 'h'), ('Wedemark', 9.727, 52.535, 3, 'h'),
]
# Autobahnschilder
SCHILDER = [('2', 9.515, 52.412, 'b'), ('2', 9.774, 52.4275, 'h'), ('2', 9.995, 52.3885, 'b'),
            ('7', 9.879, 52.3515, 'bh'), ('7', 9.862, 52.456, 'h'), ('37', 9.812, 52.4045, 'bh'),
            ('352', 9.678, 52.443, 'b'), ('352', 9.7225, 52.474, 'h')]


def laden(ordner):
    el, da = [], set()
    for f in sorted(glob.glob(os.path.join(ordner, 'd[0-9]*.json'))):
        for e in json.load(open(f, encoding='utf-8'))['elements']:
            k = (e['type'], e['id'])
            if k not in da:
                da.add(k)
                el.append(e)
    return el


def ringe(teile):
    """Teilstücke einer Multipolygon-Relation zu Ringen verbinden."""
    offen = [list(t) for t in teile if len(t) > 1]
    fertig = []
    while offen:
        r = offen.pop()
        weiter = True
        while r[0] != r[-1] and weiter:
            weiter = False
            for i, t in enumerate(offen):
                if t[0] == r[-1]:
                    r += t[1:]
                elif t[-1] == r[-1]:
                    r += t[-2::-1]
                elif t[-1] == r[0]:
                    r = t[:-1] + r
                elif t[0] == r[0]:
                    r = t[:0:-1] + r
                else:
                    continue
                offen.pop(i)
                weiter = True
                break
        fertig.append(r)
    return fertig


class Karte:
    def __init__(self, w, h, lon, lat, grad, art, schrift):
        self.w, self.h, self.art, self.schrift = w, h, art, schrift
        self.k = w / grad
        self.x0 = lon
        self.y0 = self.merc(lat)

    @staticmethod
    def merc(lat):
        return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))

    def xy(self, lon, lat):
        return self.w / 2 + (lon - self.x0) * self.k, self.h / 2 - (self.merc(lat) - self.y0) * self.k

    def pfad(self, geo, zu=False, tol=0.7):
        p = [self.xy(*g) for g in geo]
        xs, ys = [a[0] for a in p], [a[1] for a in p]
        if max(xs) < -40 or min(xs) > self.w + 40 or max(ys) < -40 or min(ys) > self.h + 40:
            return ''
        if zu and (max(xs) - min(xs)) * (max(ys) - min(ys)) < 60:
            return ''
        q = [p[0]]
        for a in p[1:-1]:
            if math.hypot(a[0] - q[-1][0], a[1] - q[-1][1]) > tol * 2:
                q.append(a)
        q.append(p[-1])
        return 'M' + 'L'.join('%.1f %.1f' % a for a in q) + ('Z' if zu else '')

    def svg(self, el):
        fl = {'wald': [], 'ort': [], 'wasser': []}
        li = {'fluss': [], 'kanal': [], 'primary': [], 'trunk': [], 'motorway': []}
        for e in el:
            t = e.get('tags', {})
            if e['type'] == 'node' or (e['type'] == 'way' and 'geometry' not in e):
                continue
            if 'highway' in t and 'natural' not in t:
                if t.get('tunnel') != 'yes' or t['highway'] == 'motorway':
                    li[t['highway']].append(self.pfad([(g['lon'], g['lat']) for g in e['geometry']]))
                continue
            if 'waterway' in t and 'natural' not in t:
                li['kanal' if t['waterway'] == 'canal' else 'fluss'].append(
                    self.pfad([(g['lon'], g['lat']) for g in e['geometry']]))
                continue
            art = 'wasser' if t.get('natural') == 'water' else \
                'wald' if t.get('landuse') == 'forest' or t.get('natural') == 'wood' else 'ort'
            if e['type'] == 'way':
                rs = [[(g['lon'], g['lat']) for g in e['geometry']]]
            else:
                rs = ringe([[(g['lon'], g['lat']) for g in m['geometry']]
                            for m in e['members'] if m['type'] == 'way' and m.get('geometry')])
                rs = [r for r in rs if r[0] == r[-1]]
            d = ''.join(self.pfad(r, True) for r in rs)
            if d:
                fl[art].append(d)

        s = self.schrift
        o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
             '<rect width="100%%" height="100%%" fill="%s"/>' % (self.w, self.h, self.w, self.h, LAND)]
        for a, f in (('ort', ORT), ('wald', WALD), ('wasser', WASSER)):
            o.append('<g fill="%s" fill-rule="evenodd">%s</g>' % (f, ''.join('<path d="%s"/>' % d for d in fl[a])))

        def linie(a, farbe, b):
            o.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round" '
                     'stroke-linejoin="round"/>' % (''.join(li[a]), farbe, b * s))
        linie('fluss', WASSER, 2.6)
        linie('kanal', WASSER, 4)
        for a, rand, farbe, b in (('primary', '#efd080', '#fde6a2', 3.4), ('trunk', '#efc870', '#fddc8a', 4.4),
                                  ('motorway', '#e8a33d', '#ffc766', 6.6)):
            linie(a, rand, b + 1.6)
            linie(a, farbe, b)
        for nr, lon, lat, wo in SCHILDER:
            if self.art in wo:
                x, y = self.xy(lon, lat)
                b, h = (16 + 9 * len(nr)) * s, 22 * s
                o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="#3c6fc4" stroke="#fff" '
                         'stroke-width="%.1f"/><text x="%.1f" y="%.1f" font-size="%.1f" font-weight="600" fill="#fff" '
                         'text-anchor="middle">%s</text>' % (x - b / 2, y - h / 2, b, h, 4 * s, 1.6 * s,
                                                             x, y + 5 * s, 14 * s, nr))
        for name, lon, lat, st, wo in ORTE:
            if self.art in wo:
                x, y = self.xy(lon, lat)
                g, gew = {1: (38, 500), 2: (20, 450), 3: (17, 450)}[st]
                o.append('<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="%d" text-anchor="middle" '
                         'letter-spacing="-.2" fill="%s" stroke="#fff" stroke-width="%.1f" stroke-linejoin="round" '
                         'paint-order="stroke">%s</text>' % (x, y + g * s * .35, g * s, gew,
                                                             '#262626' if st < 3 else '#454545', 4.5 * s, name))
        return ''.join(o) + '</svg>'


def main():
    ordner = sys.argv[1]
    ziel = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'assets', 'img')
    el = laden(ordner)
    font = base64.b64encode(open(FONT, 'rb').read()).decode()
    karten = {'region-hannover-karte': Karte(1320, 660, 9.735, 52.367, 0.80, 'b', 1.0),
              'region-hannover-karte-hoch': Karte(720, 900, 9.735, 52.372, 0.40, 'h', 1.5)}
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel='chrome')
        for name, k in karten.items():
            seite = br.new_page(viewport={'width': k.w, 'height': k.h}, device_scale_factor=2)
            seite.set_content('<style>@font-face{font-family:DM;src:url(data:font/woff2;base64,%s);font-weight:100 1000}'
                              'body{margin:0}svg{display:block;font-family:DM}</style>%s' % (font, k.svg(el)))
            seite.evaluate('document.fonts.ready')
            seite.wait_for_timeout(400)
            seite.screenshot(path=os.path.join(ziel, name + '.png'))
        br.close()


if __name__ == '__main__':
    main()
