#!/usr/bin/env python3
"""Deutschlandkarte für /nutzfahrzeug-ankauf: Linien nur zwischen den Bundesländern, kein Umriss außen (24.12.2026).

Liest die Länderflächen aus assets/img/deutschland-karte.svg, zeichnet nur Linien mit Land auf beiden Seiten,
Farben und Linien wie der Export-Globus (js/export-globe.js): Land flach #9c9d98 (globus-textur.webp),
Bögen #d9d6cf mit 55 % Deckkraft, runde Enden, keine Punkte; Ländergrenzen dezent im Meer-Ton des Globus.
Schreibt die SVG neu und rastert sie nach deutschland-karte-600.webp und -1260.webp (transparent).
Aufruf:  python3 _tools/deutschland_karte.py [ausgabe-ordner]
"""
import io, math, os, re, sys
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = os.path.join(ROOT, 'assets', 'img', 'deutschland-karte.svg')


LAND, MEER, ROUTE = '#9c9d98', '#2d2e2b', '#d9d6cf'


def grenzen(s, m=6, abstand=1.5):
    """Linienstücke, bei denen auf beiden Seiten Land liegt (= Grenze zwischen zwei Ländern)."""
    ringe = []
    for d in re.findall(r'<path id="DE-[A-Z]+" d="([^"]+)"', s):
        for sub in re.findall(r'M([^MZ]+)', d):
            p = [(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+)[ ,](-?[\d.]+)', sub)]
            ringe.append(p + p[:1])
    land = Image.new('1', (600 * m, 814 * m))
    z = ImageDraw.Draw(land)
    for r in ringe:
        z.polygon([(x * m, y * m) for x, y in r], fill=1)
    px = land.load()

    def an_land(x, y):
        x, y = round(x * m), round(y * m)
        return 0 <= x < land.width and 0 <= y < land.height and px[x, y]
    out, da = [], set()
    for r in ringe:
        offen = False
        for a, b in zip(r, r[1:]):
            l = math.hypot(b[0] - a[0], b[1] - a[1])
            if not l:
                continue
            nx, ny = (a[1] - b[1]) / l * abstand, (b[0] - a[0]) / l * abstand
            n = max(1, round(l / 2))
            innen = sum(1 for i in range(n) for f in [(i + .5) / n]
                        if an_land(a[0] + (b[0] - a[0]) * f + nx, a[1] + (b[1] - a[1]) * f + ny)
                        and an_land(a[0] + (b[0] - a[0]) * f - nx, a[1] + (b[1] - a[1]) * f - ny))
            k = frozenset((a, b))
            if innen * 2 <= n or k in da:
                offen = False
                continue
            da.add(k)
            out.append(('' if offen else 'M%g %g' % a) + 'L%g %g' % b)
            offen = True
    return ''.join(out)


def main():
    ziel = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(SVG)
    s = open(SVG, encoding='utf-8').read()
    kopf, rest = s.split('</defs>', 1)
    boegen = re.findall(r'<path d="(M[\d.]+ [\d.]+Q[^"]+)"', rest)
    assert len(boegen) == 8
    kopf = re.sub(r'<linearGradient[\s\S]*?</linearGradient>', '', kopf)
    neu = (kopf + '</defs><use href="#de" fill="%s" stroke="%s" stroke-width=".6" stroke-linejoin="round"/>' % (LAND, LAND)
           + '<path id="grenzen" d="%s" fill="none" stroke="%s" stroke-opacity=".5" stroke-width="1" '
             'stroke-linejoin="round" stroke-linecap="round"/>' % (grenzen(s), MEER)
           + '<g fill="none" stroke="%s" stroke-opacity=".55" stroke-width="4.4" stroke-linecap="round">' % ROUTE
           + ''.join('<path d="%s"/>' % d for d in boegen) + '</g></svg>')
    open(os.path.join(ziel, 'deutschland-karte.svg'), 'w', encoding='utf-8').write(neu)
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel='chrome')
        for b, h in ((600, 814), (1260, 1709)):
            seite = br.new_page(viewport={'width': b, 'height': h})
            seite.set_content('<style>body{margin:0;background:transparent}svg{display:block;width:%dpx;height:%dpx}</style>%s'
                              % (b, h, neu))
            png = seite.screenshot(omit_background=True)
            Image.open(io.BytesIO(png)).save(os.path.join(ziel, 'deutschland-karte-%d.webp' % b), quality=88, method=6)
        br.close()


if __name__ == '__main__':
    main()
