#!/usr/bin/env python3
"""Erklärgrafik für den Blogbeitrag „Standort bei Hannover“ (11.12.2026).

Deutschlandumriss aus assets/img/deutschland-karte.svg (Natural Earth, gemeinfrei), schlicht im
Blog-Stil (DM Sans, #262626 / #bdbdbd / #f4f4f4, eckig). Linien von der Region Hannover zu Häfen
und Wirtschaftsräumen, Entfernungen gerundet (Straßenkilometer, je nach Strecke).
Ausgabe: assets/img/blog-standort-hannover-karte.webp

Projektion der Vorlage: x = 245 + (Länge - 9,60) * 65,2 ; y = 287,4 - (Breite - 52,31) * 104,2
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kipper_grafiken import render, svg_datei, ROOT   # noqa: E402

INK, GRAU, HELL, HILFE = '#262626', '#bdbdbd', '#f4f4f4', '#707070'
S, OX, OY = 0.82, 150, 16          # Maßstab und Versatz der Karte
W, H = 850, 700


def xy(lon, lat):
    return 245 + (lon - 9.60) * 65.2, 287.4 - (lat - 52.31) * 104.2


def p(x, y):
    return x * S + OX, y * S + OY


# Ziel, Länge, Breite, Entfernung, Ausrichtung der Beschriftung (dx, dy, anchor)
ZIELE = [
    ('Bremerhaven', 8.58, 53.55, 'ca. 190 km', (-12, 5, 'end')),
    ('Hamburg', 9.99, 53.55, 'ca. 160 km', (12, 5, 'start')),
    ('Bremen', 8.80, 53.08, 'ca. 125 km', (-12, 5, 'end')),
    ('Berlin', 13.40, 52.52, 'ca. 290 km', (0, -14, 'middle')),
    ('Grenze Polen', 14.55, 52.34, 'ca. 380 km', (12, 5, 'start')),
    ('Ruhrgebiet', 7.47, 51.51, 'ca. 210 km', (-12, 5, 'end')),
    ('Frankfurt am Main', 8.68, 50.11, 'ca. 350 km', (-12, 5, 'end')),
    ('München', 11.58, 48.14, 'ca. 630 km', (12, 5, 'start')),
]


def beschriftung(x, y, name, km, anchor):
    halo = 'stroke="#fff" stroke-width="5" stroke-linejoin="round" paint-order="stroke"'
    return ('<text x="%.1f" y="%.1f" text-anchor="%s" font-size="16" %s>'
            '<tspan font-weight="600" fill="%s">%s</tspan>'
            '<tspan font-weight="500" fill="%s"> · %s</tspan></text>') % (x, y, anchor, halo, INK, name, HILFE, km)


def inhalt():
    src = open(os.path.join(ROOT, 'assets', 'img', 'deutschland-karte.svg'), encoding='utf-8').read()
    laender = re.findall(r'<path id="DE-[A-Z]+" d="([^"]+)"', src)
    t = ['<g transform="translate(%d %d) scale(%.2f)" fill="%s" stroke="%s" stroke-width="%.2f" stroke-linejoin="round">'
         % (OX, OY, S, HELL, GRAU, 1 / S)]
    t += ['<path d="%s"/>' % d for d in laender]
    t.append('</g>')
    hx, hy = p(*xy(9.73, 52.37))                   # Hannover (Stadtmitte) als Punkt für die Region
    linien, punkte, texte = [], [], []
    for name, lon, lat, km, (dx, dy, anchor) in ZIELE:
        x, y = p(*xy(lon, lat))
        linien.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (hx, hy, x, y))
        punkte.append('<rect x="%.1f" y="%.1f" width="8" height="8" fill="%s"/>' % (x - 4, y - 4, INK))
        texte.append(beschriftung(x + dx, y + dy, name, km, anchor))
    t.append('<g stroke="%s" stroke-width="1.5" stroke-opacity=".55">%s</g>' % (INK, ''.join(linien)))
    t += punkte
    t.append('<rect x="%.1f" y="%.1f" width="16" height="16" fill="%s" stroke="#fff" stroke-width="2"/>' % (hx - 8, hy - 8, INK))
    t += texte
    t.append(beschriftung(hx + 16, hy + 26, 'Region Hannover', 'unser Sitz', 'start'))
    t.append('<text x="%d" y="%d" font-size="13" fill="%s">Straßenentfernungen gerundet, je nach Strecke</text>' % (24, H - 18, HILFE))
    return ''.join(t)


if __name__ == '__main__':
    render('blog-standort-hannover-karte', W, H,
           svg_datei(W, H, inhalt(), 'Region Hannover: Entfernungen zu Häfen und Wirtschaftsräumen'),
           '--nur-svg' in sys.argv)
