#!/usr/bin/env python3
"""Karte „Region Hannover und die Seehäfen“ für /ueber-uns (24.12.2026).

Roter Pin = unser Standort (Beschriftung „Region Hannover“, „Gehrden“ nur in Adressen),
dunkle Pins mit Anker = Seehäfen Hamburg und Bremerhaven.
Daten: OpenStreetMap (ODbL, Hinweis „© OpenStreetMap-Mitwirkende“ steht unter der Karte und ist Pflicht).
Eingabe: Ordner mit Overpass-Antworten (d1.json …, „out geom“), bbox 51.90,7.85,54.15,10.90:
  highway=motorway|trunk, natural=coastline, waterway=river|canal, natural=water,
  landuse=forest, natural=wood, landuse=residential|industrial (jeweils nur große Flächen).
Ausgabe: assets/img/standort-nord-karte.png und standort-nord-karte-handy.png (größere Schrift);
Ladeversionen danach mit _tools/bilder.py.

Aufruf:  python3 _tools/region_karte.py <osm-ordner> [ausgabe-ordner]
"""
import base64, glob, json, math, os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, 'assets', 'fonts', 'dm-sans-latin.woff2')
LAND, WALD, ORT, WASSER = '#f3f2ec', '#cfe7cc', '#e4e3dd', '#a9d3f5'

# Name, Länge, Breite, Größe, Karten (b = breit, h = Handy)
ORTE = [
    ('Bremen', 8.81, 53.08, 20, 'bh'), ('Oldenburg', 8.24, 53.14, 16, 'b'), ('Cuxhaven', 8.70, 53.845, 16, 'b'),
    ('Stade', 9.48, 53.60, 16, 'b'), ('Lüneburg', 10.40, 53.25, 16, 'b'), ('Celle', 10.08, 52.62, 16, 'b'),
    ('Braunschweig', 10.38, 52.265, 16, 'b'), ('Hildesheim', 9.95, 52.15, 16, 'b'),
    ('Minden', 8.92, 52.30, 16, 'b'), ('Soltau', 9.84, 52.985, 16, 'bh'),
]
# Autobahnschilder: Nummer, ungefähre Lage (wird auf die Autobahn gesetzt)
SCHILDER = [('7', 9.93, 53.22, 'bh'), ('7', 9.68, 52.75, 'bh'), ('1', 9.35, 53.20, 'bh'), ('27', 8.72, 53.33, 'bh'),
            ('27', 9.33, 52.93, 'bh'), ('2', 9.10, 52.24, 'b'), ('2', 10.25, 52.35, 'h'), ('2', 10.20, 52.35, 'b'), ('1', 8.50, 52.90, 'b')]
# Name, Länge, Breite, Art
PINS = [('Hamburg', 9.95, 53.53, 'hafen'), ('Bremerhaven', 8.55, 53.58, 'hafen'),
        ('Region Hannover', 9.60, 52.31, 'sitz')]
ROT, INK = '#c5221f', '#262626'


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

    def meer(self, ketten):
        """Küstenlinien (Land links, Wasser rechts) am Kartenrand zu Wasserflächen schließen."""
        m = 20
        x0, y0, x1, y1 = -m, -m, self.w + m, self.h + m
        b, h = x1 - x0, y1 - y0

        def rand(p):            # Lage auf dem Rand, im Uhrzeigersinn ab links oben
            x, y = p
            d = {0: abs(y - y0), 1: abs(x - x1), 2: abs(y - y1), 3: abs(x - x0)}
            k = min(d, key=d.get)
            return (x - x0, b + y - y0, b + h + x1 - x, 2 * b + h + y1 - y)[k]

        def innen(p):
            return x0 <= p[0] <= x1 and y0 <= p[1] <= y1

        def schnitt(p, q):      # Schnittpunkt innen/außen durch Halbieren
            a, c = (p, q) if innen(p) else (q, p)
            for _ in range(40):
                mi = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
                a, c = (mi, c) if innen(mi) else (a, mi)
            return a
        stuecke, inseln = [], []
        for k in ketten:
            p = [self.xy(*g) for g in k]
            if k[0] == k[-1] and all(map(innen, p)):
                inseln.append(p)
                continue
            akt = [p[0]] if innen(p[0]) else []
            for a, c in zip(p, p[1:]):
                if innen(a) and innen(c):
                    akt.append(c)
                elif innen(a):
                    stuecke.append(akt + [schnitt(a, c)])
                    akt = []
                elif innen(c):
                    akt = [schnitt(a, c), c]
            if len(akt) > 1:
                print('Hinweis: offene Küstenlinie im Bild', akt[-1])
        um = 2 * (b + h)
        ecken = [(b, (x1, y0)), (b + h, (x1, y1)), (2 * b + h, (x0, y1)), (um, (x0, y0))]
        flaechen, offen = [], stuecke[:]
        while offen:
            start = offen.pop(0)
            ring = start[:]
            while True:
                e = rand(ring[-1])
                ziel = min([start] + offen, key=lambda t: (rand(t[0]) - e) % um)
                weg = (rand(ziel[0]) - e) % um
                for _, pt in sorted(((o - e) % um, pt) for o, pt in ecken):
                    if (rand(pt) - e) % um < weg:
                        ring.append(pt)
                if ziel is start:
                    break
                offen.remove(ziel)
                ring += ziel
            flaechen.append(ring)

        def d(ps):
            return ''.join('M' + 'L'.join('%.1f %.1f' % a for a in q) + 'Z' for q in ps)
        return d(flaechen), d(inseln)

    def svg(self, el):
        fl = {'wald': [], 'ort': [], 'wasser': []}
        li = {'fluss': [], 'kanal': [], 'trunk': [], 'motorway': []}
        kueste, bahnen = [], {}
        for e in el:
            t = e.get('tags', {})
            if e['type'] == 'node' or (e['type'] == 'way' and 'geometry' not in e):
                continue
            if t.get('natural') == 'coastline':
                kueste.append([(g['lon'], g['lat']) for g in e['geometry']])
                continue
            if t.get('highway') == 'motorway':
                for n in t.get('ref', '').split(';'):
                    bahnen.setdefault(n.replace('A', '').strip(), []).extend(
                        self.xy(g['lon'], g['lat']) for g in e['geometry'])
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
        see, inseln = self.meer(ringe(kueste))
        o.append('<path d="%s" fill="%s"/><path d="%s" fill="%s"/>' % (see, WASSER, inseln, LAND))
        for a, f in (('ort', ORT), ('wald', WALD), ('wasser', WASSER)):
            o.append('<g fill="%s" fill-rule="evenodd">%s</g>' % (f, ''.join('<path d="%s"/>' % d for d in fl[a])))

        def linie(a, farbe, b):
            o.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round" '
                     'stroke-linejoin="round"/>' % (''.join(li[a]), farbe, b * s))
        linie('fluss', WASSER, 2)
        linie('kanal', WASSER, 1.6)
        for a, rand, farbe, b in (('trunk', '#efc870', '#fddc8a', 1.4), ('motorway', '#e8a33d', '#ffc766', 3)):
            linie(a, rand, b + 1.2)
            linie(a, farbe, b)
        for nr, lon, lat, wo in SCHILDER:
            if self.art in wo:
                x, y = self.xy(lon, lat)
                x, y = min(bahnen[nr], key=lambda p: math.hypot(p[0] - x, p[1] - y))
                b, h = (11 + 7 * len(nr)) * s, 17 * s
                o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="#3c6fc4" stroke="#fff" '
                         'stroke-width="%.1f"/><text x="%.1f" y="%.1f" font-size="%.1f" font-weight="600" fill="#fff" '
                         'text-anchor="middle">%s</text>' % (x - b / 2, y - h / 2, b, h, 3 * s, 1.3 * s,
                                                             x, y + 4 * s, 11 * s, nr))

        def text(x, y, name, g, gew, farbe, anker='middle'):
            o.append('<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="%d" text-anchor="%s" letter-spacing="-.2" '
                     'fill="%s" stroke="#fff" stroke-width="%.1f" stroke-linejoin="round" paint-order="stroke">%s</text>'
                     % (x, y + g * s * .35, g * s, gew, anker, farbe, 4 * s, name))
        for name, lon, lat, g, wo in ORTE:
            if self.art in wo:
                text(*self.xy(lon, lat), name, g, 450, '#505050')
        x, y = self.xy(8.30, 53.90)
        o.append('<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="450" text-anchor="middle" fill="#3f78a8">'
                 'Nordsee</text>' % (x, y, 17 * s))
        for name, lon, lat, art in PINS:
            x, y = self.xy(lon, lat)
            k = (1.5 if art == 'sitz' else 1.2) * s       # Pin: Spitze bei 0/0, Kopf bei 0/-22, Radius 12
            innen = '<circle cy="-22" r="4.6" fill="#fff"/>' if art == 'sitz' else (
                '<g transform="translate(0 -22)" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round">'
                '<circle cy="-5" r="1.9"/><path d="M0-3V6.4M-3.2-.6H3.2M-6 1.6C-5.4 5-3 6.6 0 6.6S5.4 5 6 1.6"/></g>')
            o.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#000" opacity=".18"/>'
                     '<g transform="translate(%.1f %.1f) scale(%.2f)"><path d="M0 0C-3-7-12-13-12-22a12 12 0 0 1 24 0'
                     'C12-13 3-7 0 0Z" fill="%s" stroke="#fff" stroke-width="1.6"/>%s</g>'
                     % (x, y, 6 * s, 2.4 * s, x, y, k, ROT if art == 'sitz' else INK, innen))
            if art == 'sitz':
                text(x, y + 17 * s, name, 24, 550, INK)
            else:
                g = 21 if self.art == 'b' or name != 'Hamburg' else 18      # Handy: passt sonst nicht ins Bild
                text(x + 19 * s, y - 25 * s, name, g, 550, INK, 'start')
        return ''.join(o) + '</svg>'


def main():
    ordner = sys.argv[1]
    ziel = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'assets', 'img')
    el = laden(ordner)
    font = base64.b64encode(open(FONT, 'rb').read()).decode()
    karten = {'standort-nord-karte': Karte(640, 800, 9.33, 53.03, 2.6, 'b', 1.0),
              'standort-nord-karte-handy': Karte(640, 800, 9.33, 53.03, 2.6, 'h', 1.6)}
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel='chrome')
        for name, k in karten.items():
            seite = br.new_page(viewport={'width': k.w, 'height': k.h}, device_scale_factor=2.25)
            seite.set_content('<style>@font-face{font-family:DM;src:url(data:font/woff2;base64,%s);font-weight:100 1000}'
                              'body{margin:0}svg{display:block;font-family:DM}</style>%s' % (font, k.svg(el)))
            seite.evaluate('document.fonts.ready')
            seite.wait_for_timeout(400)
            seite.screenshot(path=os.path.join(ziel, name + '.png'))
        br.close()


if __name__ == '__main__':
    main()
