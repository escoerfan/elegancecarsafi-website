#!/usr/bin/env python3
"""Erzeugt optimierte Bildvarianten (AVIF, WebP, JPG/PNG) in assets/img/opt/.

Die Originale bleiben unverändert. Benötigt Pillow (pip install pillow).
Aufruf:  python3 _tools/bilder.py               (alle Bilder)
         python3 _tools/bilder.py datei.webp    (nur diese Originale)
"""
import os
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets', 'img')
OUT = os.path.join(SRC, 'opt')

# Fotos: Datei -> Breiten (720 seit 22.11.2026 für Handys mit kleiner Pixeldichte und schmale Spalten)
PHOTOS = {
    'hero-actros.png': [720, 960, 1440, 1920, 2880],          # Kontakt-Kopf (schwarzer Actros)
    'hero-actros-weiss.png': [720, 960, 1440, 1672],          # Startseite: weißer Actros am Fjord (Chat 12.11., nur 1672 px)
    'pitch-atego-koffer.webp': [720, 960, 1448],
    'pitch-lkw-reihe.webp': [720, 960, 1448],
    'fuhrpark-atego-reihe.webp': [720, 1086],
    'export-amg-halle.webp': [720, 960, 1672],
    'bewertung-sprinter.webp': [720, 960, 1672],
    'lkw-man-tgx.webp': [720, 960, 1672],
    'reisebus-magelys.webp': [720, 960, 1448],
    'bau-arocs-kipper.webp': [720, 960, 1448],
    'export-actros-weiss.webp': [720, 960, 1672],
    # Ablauf-Abschnitte (Foto neben der Überschrift)
    'ablauf-man-tgx.webp': [720, 960, 1672],
    'ablauf-actros-planen.webp': [720, 960, 1672],
    'ablauf-axor-kran.webp': [720, 960, 1672],
    'ablauf-man-absetzkipper.webp': [720, 960, 1672],
    'ablauf-man-tgl-koffer.webp': [720, 960, 1448],
    'ablauf-axor-gruen.webp': [720, 960, 1320],        # Abholung (Foto aus dem Chat, 1320 px)
    # Vorschaubild des Erklärfilms (Startseite, Unsere Arbeit)
    'erklaerfilm-poster.webp': [720, 960, 1920],
    'erklaerfilm-poster-hoch.webp': [720, 1080],   # Handy: Hochformat-Film
    # Export-Unterseiten EU / Drittland (Instagram-Fotos, 1320 px breit)
    'export-eu-actros-rot.webp': [720, 960, 1320],
    'export-eu-atego-plane.webp': [720, 960, 1320],
    'export-drittland-actros-schwarz.webp': [720, 960, 1320],
    # Export-Hauptseite: Ablauf-Foto + Bildpaar bei „Welche Fahrzeuge wir exportieren“
    'export-ablauf-scania-kran.webp': [720, 960, 1473],
    'export-actros-weiss-front.webp': [720, 1332],
    # Gebrauchte Nutzfahrzeuge: Sattelauflieger mit Kippmulde (Foto aus dem Chat, nur 1024 px)
    'angebot-auflieger-kippmulde.webp': [720, 1024],
    'angebot-kleinbus-sprinter.webp': [720, 960, 1448],
    'baumaschinen-radlader-gelb.webp': [720, 960, 1448],   # Baumaschinenhandel „Bagger und Radlader“ (Papas Laptop/New/11-fahrzeug)
    'angebot-linienbus-citaro.webp': [720, 889],    # nur 889 px aus dem Chat
    'angebot-spezial-econic.webp': [720, 960, 1448],
    # Nutzfahrzeug-Ankauf: Karten-Raster (Fotos aus dem Chat, 17.12.2026, unbearbeitet)
    'transporter-sprinter-koffer.webp': [720, 1086],
    'reisebus-mercedes-tuerkis.webp': [720, 960, 1448],
    # Foto-Box neben dem Kontaktformular (Hochformat, object-fit: cover)
    'kontakt-atego-reihe.webp': [720, 1086],
    # Instagram-Fotos vom 01.11.2026: Originaldateien aus Bilder/Echt/Insta, unbearbeitet
    'blog-arocs-gruen.jpeg': [720, 960, 1320],            # Blog: Arocs 6x4 (IMG_2081)
    'angebot-atego-koffer.jpeg': [720, 960, 1320],        # Angebot Verteiler-LKW: Atego 1224 (IMG_2076)
    'angebot-actros-sattelzug.jpeg': [720, 960, 1320],    # Angebot Sattelzugmaschinen: Actros (IMG_2080)
    'angebot-atego-kipper.jpeg': [720, 960, 1320],        # Angebot Kipper: Atego Kipper im Schnee (IMG_2085)
    # Busfotos aus dem Chat (01.11.2026), Originaldateien unbearbeitet
    'reisebus-volvo-weiss.webp': [720, 960, 1320],        # Reisebus: Ablauf-Kopf (Volvo)
    'reisebus-setra-silber.webp': [720, 960, 1320],       # Reisebus: Zeitleiste Bewertung (Setra S 416 GT-HD)
    'angebot-setra-weiss.webp': [720, 960, 1320],         # Angebot Reisebusse und Omnibusse (Setra)
    'fuhrpark-scania-rot.webp': [720, 960, 1320],         # Fuhrpark: neben „Ein Angebot für Ihre ganze Flotte“ (Scania)
    'blog-kuehlauflieger.jpeg': [720, 960, 1320],         # Blog „Nutzfahrzeuge im Alltag“: Kühlauflieger (IMG_2082)
    'antos-1836-blau.webp': [720, 960, 1536],             # Unsere Arbeit: „Wie wir Ihr Fahrzeug bewerten“ + Blog Antos (blauer Antos 1836, Chat 17.11.)
    'man-tgm-koffer-orange.jpeg': [720, 960, 1600],       # Gebrauchte Nutzfahrzeuge „Mittelschwere LKW“ + Blog MAN 12-Tonner (TGM 15.290, Chat 05.11.)
    # Chat-Fotos 29.11.2026, Originaldateien unbearbeitet (2000 px)
    'linienbus-integro-gelb.jpg': [720, 960, 1600],          # Linienbus verkaufen „Was wir ankaufen“ + Blog Linienbus/Überlandbus (Integro)
    'baumaschinen-kubota-radlader.jpg': [720, 960, 1600],    # Baumaschinenhandel: Bildkasten oben (Kubota R090)
    'blog-atego-1624-kuehlkoffer-front.jpg': [720, 960, 1600],  # Blog Atego: Fahrerhäuser
    'blog-atego-1624-kuehlkoffer.jpg': [720, 960, 1600],     # Blog Atego: Wert/Aufbau
    'blog-sprinter-kleinbus-cibro.jpg': [720, 960, 1600],    # Blog Linienbus/Überlandbus: „Und der Kleinbus?“
    'transporter-crafter-koffer.jpg': [720, 960, 1448],      # Transporter verkaufen „Was wir ankaufen“ (VW Crafter Koffer, Chat 29.11.)
    # Über uns: Karte Region Hannover + Seehäfen (_tools/region_karte.py, Daten © OpenStreetMap-Mitwirkende)
    'standort-nord-karte.png': [720, 1440],
    'standort-nord-karte-handy.png': [720, 1080],
}
# Hochformat-Ausschnitte für Handys: Datei -> (Seitenverhältnis B/H, Anker X, Breiten).
# Anker X = object-position im CSS; so bleibt bei object-fit: cover auf Bildschirmen
# bis zu diesem Seitenverhältnis exakt derselbe Bildbereich sichtbar.
CROPS = {
    'hero-actros.png': (3 / 4, 0.70, [810, 1215]),
    'hero-actros-weiss.png': (3 / 4, 0.80, [706]),     # 941 px hoch -> max. 706 px breit
}
# Logos (transparent): Datei -> Zielhöhe in Pixel (2x der Anzeigegröße).
# Marken-Logos werden vorher auf den sichtbaren Bereich zugeschnitten (kein Leerrand),
# damit der Abstand im Logo-Band überall gleich wirkt. Anzeigehöhe: --h in index.html.
LOGOS = {
    'marke-iveco.png': 48, 'marke-ford.png': 68, 'marke-mercedes.png': 104,
    'marke-man.png': 80, 'marke-setra.png': 56, 'marke-vw.png': 104,
}
# Freigestellte Fahrzeuge (transparent): Datei -> Breiten (AVIF/WebP/PNG mit Alpha)
CUTOUTS = {
    'kontakt-tourismo.png': [760, 1140, 1536],   # Kontakt-Band Startseite + Reisebus: Tourismo (Chat 07.11.)
    'kontakt-tourismo-reisebus.png': [760, 1140, 1535],  # Reisebus verkaufen: Tourismo „weißer Himmel“
    'kontakt-actros-szm.png': [760, 1140, 1536],      # LKW verkaufen: Actros MP3 Sattelzugmaschine
    'kontakt-cat-bagger.png': [760, 1140, 1536],      # Bau- und Kommunalfahrzeuge: CAT 320
    'kontakt-citaro.png': [760, 1140, 1536],          # Linienbus verkaufen: Citaro rot
    'kontakt-sprinter.png': [760, 1140, 1536],        # Transporter verkaufen: Sprinter orange
    'kontakt-atego-flotte.png': [760, 1140, 1536],    # Fuhrpark verkaufen: 4 Atego
    'kontakt-actros-mischer.png': [760, 1140, 1536],  # Nutzfahrzeug-Ankauf: Actros Betonmischer
    'kontakt-antos-koffer.png': [540, 810, 1086],     # Gebrauchte Nutzfahrzeuge: Antos Koffer (Hochformat)
}
# ECS-Logo: Kopf 150 px, Fuß 180 px breit -> 2x = 360 px
ECS_LOGO = {'logo-ecs.png': 360, 'logo-ecs-weiss.png': 360}


def stem(name):
    return os.path.splitext(name)[0]


def save_photo(im, widths, prefix):
    for w in widths:
        w = min(w, im.width)
        h = round(im.height * w / im.width)
        r = im.resize((w, h), Image.LANCZOS) if w != im.width else im
        base = os.path.join(OUT, '%s-%d' % (prefix, w))
        r.save(base + '.avif', quality=55, speed=4)
        r.save(base + '.webp', quality=78, method=6)
        r.save(base + '.jpg', quality=80, optimize=True, progressive=True)


def wanted(name):
    return not ONLY or name in ONLY


def photos():
    for name, widths in PHOTOS.items():
        if not wanted(name):
            continue
        im = Image.open(os.path.join(SRC, name)).convert('RGB')
        save_photo(im, widths, stem(name))


def crops():
    for name, (ratio, anchor, widths) in CROPS.items():
        if not wanted(name):
            continue
        im = Image.open(os.path.join(SRC, name)).convert('RGB')
        cw = round(im.height * ratio)
        x0 = round(anchor * (im.width - cw))
        save_photo(im.crop((x0, 0, x0 + cw, im.height)), widths, stem(name) + '-hoch')


def cutouts():
    for name, widths in CUTOUTS.items():
        if not wanted(name):
            continue
        im = Image.open(os.path.join(SRC, name)).convert('RGBA')
        for w in widths:
            w = min(w, im.width)
            h = round(im.height * w / im.width)
            r = im.resize((w, h), Image.LANCZOS) if w != im.width else im
            base = os.path.join(OUT, '%s-%d' % (stem(name), w))
            r.save(base + '.avif', quality=60, speed=4)
            r.save(base + '.webp', quality=82, method=6)
            r.save(base + '.png', optimize=True)


def logos(table):
    for name, size in table.items():
        if not wanted(name):
            continue
        im = Image.open(os.path.join(SRC, name)).convert('RGBA')
        if name.startswith('marke-'):
            im = im.crop(im.getchannel('A').getbbox())
        if name.startswith('logo-'):
            w, h = size, round(im.height * size / im.width)
        else:
            w, h = round(im.width * size / im.height), size
        r = im.resize((w, h), Image.LANCZOS)
        base = os.path.join(OUT, '%s-%d' % (stem(name), size))
        r.save(base + '.webp', quality=90, method=6)
        r.save(base + '.png', optimize=True)


ONLY = {os.path.basename(a) for a in sys.argv[1:]}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    photos()
    crops()
    cutouts()
    logos(LOGOS)
    logos(ECS_LOGO)
    for f in sorted(os.listdir(OUT)):
        if ONLY and not any(f.startswith(stem(n) + '-') for n in ONLY):
            continue
        p = os.path.join(OUT, f)
        print('%-40s %6d KB  %s' % (f, os.path.getsize(p) // 1024, Image.open(p).size))
