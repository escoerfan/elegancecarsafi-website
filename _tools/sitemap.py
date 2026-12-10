#!/usr/bin/env python3
"""Erzeugt sitemap.xml aus allen indexierbaren *.html-Seiten.

- Aufgenommen wird jede Seite mit <link rel="canonical"> und ohne "noindex".
- URL = Canonical-URL der Seite.
- lastmod = WebPage.dateModified aus dem JSON-LD der Seite (_tools/schema.py ändert
  es nur, wenn sich der Inhalt wirklich geändert hat); ohne JSON-LD das Datum des
  letzten Git-Commits bzw. heute bei geänderten Dateien.
- <image:image> = Fotos im <main> der Seite (ohne Logos und Markenlogos), je Foto nur
  einmal (nicht jede Größe), damit Google sie der richtigen Seite zuordnet.
- <video:video> = Erklärfilm (aus dem VideoObject im JSON-LD).

Läuft im pre-commit-Hook NACH schema.py.

Läuft automatisch vor jedem Commit (_tools/hooks/pre-commit),
manuell:  python3 _tools/sitemap.py
"""
import datetime, glob, html as htmlmod, json, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://elegancecarsafi.com/'


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def lastmod(name):
    changed = set(git('diff', '--name-only').splitlines()) | set(git('diff', '--cached', '--name-only').splitlines())
    untracked = set(git('ls-files', '--others', '--exclude-standard').splitlines())
    if name in changed or name in untracked:
        return datetime.date.today().isoformat()
    d = git('log', '-1', '--format=%cs', '--', name)
    return d or datetime.date.today().isoformat()


def jsonld(html):
    m = re.search(r'<script type="application/ld\+json">([\s\S]*?)</script>', html)
    try:
        return json.loads(m.group(1)).get('@graph', []) if m else []
    except ValueError:
        return []


def node(graph, typ):
    return next((n for n in graph if n.get('@type') == typ), None)


def photo_key(url):
    """Gleiches Foto in anderer Größe/Format -> gleicher Schlüssel (blog-axor-1600.jpg = blog-axor-720.webp)."""
    return re.sub(r'(-\d{2,4})?\.(jpe?g|png|webp|avif)$', '', os.path.basename(url))


def esc(t):
    return htmlmod.escape(t, quote=False)


def images(html):
    """Fotos im <main> als absolute URLs (Logos, Markenlogos und SVGs zählen nicht)."""
    start, end = html.find('<main'), html.find('</main>')
    if start < 0 or end < 0:
        return []
    found = []
    for src in re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', html[start:end]):
        name = os.path.basename(src)
        if name.startswith(('logo-', 'marke-')) or name.endswith('.svg') or src.startswith(('http', 'data:')):
            continue
        url = BASE + src.lstrip('/')
        same = [i for i, f in enumerate(found) if photo_key(f) == photo_key(url)]
        if not same:
            found.append(url)
        elif size(url) > size(found[same[0]]):          # größte Fassung behalten
            found[same[0]] = url
    return found


def size(url):
    m = re.search(r'-(\d{2,4})\.\w+$', url)
    return int(m.group(1)) if m else 0


def main():
    entries = []
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        html = open(path, encoding='utf-8').read()
        head = html[:html.find('</head>')]
        if re.search(r'<meta name="robots" content="[^"]*noindex', head):
            continue
        m = re.search(r'<link rel="canonical" href="([^"]+)"', head)
        if not m:
            continue
        graph = jsonld(html)
        page = next((n for n in graph if n.get('@type') in
                     ('WebPage', 'ContactPage', 'AboutPage', 'CollectionPage')), None) or {}
        mod = page.get('dateModified') or lastmod(os.path.basename(path))
        entries.append((m.group(1), mod, images(html), node(graph, 'VideoObject')))
    # Startseite zuerst, dann alphabetisch
    entries.sort(key=lambda e: (e[0].rstrip('/').count('/') > 2, e[0]))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
             ' xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"'
             ' xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">']
    for loc, mod, imgs, video in entries:
        if not imgs and not video:
            lines.append('  <url><loc>%s</loc><lastmod>%s</lastmod></url>' % (loc, mod))
            continue
        lines.append('  <url><loc>%s</loc><lastmod>%s</lastmod>' % (loc, mod))
        for img in imgs:
            lines.append('    <image:image><image:loc>%s</image:loc></image:image>' % img)
        if video:
            thumb = video['thumbnailUrl'][0] if isinstance(video['thumbnailUrl'], list) else video['thumbnailUrl']
            lines.append('    <video:video>')
            lines.append('      <video:thumbnail_loc>%s</video:thumbnail_loc>' % thumb)
            lines.append('      <video:title>%s</video:title>' % esc(video['name']))
            lines.append('      <video:description>%s</video:description>' % esc(video['description']))
            lines.append('      <video:content_loc>%s</video:content_loc>' % video['contentUrl'])
            secs = re.match(r'PT(\d+)S', video.get('duration', ''))
            if secs:
                lines.append('      <video:duration>%s</video:duration>' % secs.group(1))
            lines.append('      <video:publication_date>%s</video:publication_date>' % video['uploadDate'])
            lines.append('      <video:family_friendly>yes</video:family_friendly>')
            lines.append('    </video:video>')
        lines.append('  </url>')
    lines.append('</urlset>')
    out = '\n'.join(lines) + '\n'
    target = os.path.join(ROOT, 'sitemap.xml')
    old = open(target, encoding='utf-8').read() if os.path.exists(target) else ''
    if out != old:
        open(target, 'w', encoding='utf-8').write(out)
    print('sitemap.xml: %d URLs' % len(entries))


if __name__ == '__main__':
    main()
