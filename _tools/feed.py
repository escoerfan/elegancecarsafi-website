#!/usr/bin/env python3
"""Erzeugt feed.xml (RSS 2.0) aus allen veröffentlichten Blog-Beiträgen (blog-*.html).

Quelle sind die fertigen Seiten, nicht _blog/*.md – so landen keine Entwürfe im Feed.
Gelesen werden Titel (h1), Beschreibung, Datum, Kategorie und Titelbild aus dem Kopf
bzw. dem JSON-LD (BlogPosting), das _tools/schema.py schreibt.
Wozu: Suchmaschinen (Google, Bing), Feed-Leser und KI-Dienste finden neue Beiträge
schneller; der Feed kann in der Search Console auch als Sitemap eingereicht werden.
Verlinkt wird er unsichtbar per <link rel="alternate"> im Kopf jeder Seite (schema.py).

Läuft im pre-commit-Hook nach schema.py,  manuell:  python3 _tools/feed.py
"""
import datetime, email.utils, glob, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://elegancecarsafi.com/'
TITLE = 'Blog der ECS Exclusive Commerce Services GmbH'
DESC = ('Wissen und Neuigkeiten rund um Ankauf, Verkauf und Export gebrauchter LKW, Busse, '
        'Transporter sowie Bau- und Kommunalfahrzeuge – von der ECS Exclusive Commerce Services GmbH '
        'aus der Region Hannover.')


def esc(t):
    return html.escape(t or '', quote=False)


def meta(head, attr, key):
    m = re.search(r'<meta %s="%s" content="([^"]*)"' % (attr, re.escape(key)), head)
    return html.unescape(m.group(1)) if m else ''


def rfc822(day):
    d = datetime.datetime.strptime(day, '%Y-%m-%d').replace(hour=8, tzinfo=datetime.timezone(datetime.timedelta(hours=1)))
    return email.utils.format_datetime(d)


def posts():
    out = []
    for path in glob.glob(os.path.join(ROOT, 'blog-*.html')):
        src = open(path, encoding='utf-8').read()
        head = src[:src.index('</head>')]
        if 'noindex' in head or meta(head, 'property', 'og:type') != 'article':
            continue
        m = re.search(r'<script type="application/ld\+json">([\s\S]*?)</script>', src)
        graph = json.loads(m.group(1))['@graph'] if m else []
        art = next((n for n in graph if n.get('@type') == 'BlogPosting'), {})
        slug = os.path.basename(path)[:-5]
        img = meta(head, 'property', 'og:image')
        out.append({
            'url': BASE + slug,
            'title': art.get('headline') or meta(head, 'property', 'og:title'),
            'desc': art.get('description') or meta(head, 'name', 'description'),
            'date': art.get('datePublished') or meta(head, 'property', 'article:published_time'),
            'section': art.get('articleSection') or meta(head, 'property', 'article:section'),
            'img': img,
        })
    out.sort(key=lambda p: (p['date'], p['url']), reverse=True)
    return out


def main():
    items = posts()
    newest = items[0]['date'] if items else datetime.date.today().isoformat()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">',
             '<channel>',
             '  <title>%s</title>' % esc(TITLE),
             '  <link>%sblog</link>' % BASE,
             '  <atom:link href="%sfeed.xml" rel="self" type="application/rss+xml"/>' % BASE,
             '  <description>%s</description>' % esc(DESC),
             '  <language>de-DE</language>',
             '  <copyright>ECS Exclusive Commerce Services GmbH</copyright>',
             '  <lastBuildDate>%s</lastBuildDate>' % rfc822(newest),
             '  <image><url>%sassets/img/logo-ecs.png</url><title>%s</title><link>%sblog</link></image>' % (BASE, esc(TITLE), BASE)]
    for p in items:
        lines += ['  <item>',
                  '    <title>%s</title>' % esc(p['title']),
                  '    <link>%s</link>' % p['url'],
                  '    <guid isPermaLink="true">%s</guid>' % p['url'],
                  '    <pubDate>%s</pubDate>' % rfc822(p['date']),
                  '    <description>%s</description>' % esc(p['desc'])]
        if p['section']:
            lines.append('    <category>%s</category>' % esc(p['section']))
        if p['img']:
            lines.append('    <media:content url="%s" medium="image"/>' % esc(p['img']))
        lines.append('  </item>')
    lines += ['</channel>', '</rss>']
    text = '\n'.join(lines) + '\n'
    target = os.path.join(ROOT, 'feed.xml')
    old = open(target, encoding='utf-8').read() if os.path.exists(target) else ''
    if text != old:
        open(target, 'w', encoding='utf-8').write(text)
    print('feed.xml: %d Beiträge' % len(items))


if __name__ == '__main__':
    main()
