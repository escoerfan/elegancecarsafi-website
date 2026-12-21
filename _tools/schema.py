#!/usr/bin/env python3
"""Erzeugt die strukturierten Daten (JSON-LD) aller Seiten.

- Jede Seite: Organization + AutoDealer (Firmendaten) + WebPage
- Startseite zusätzlich WebSite
- Unterseiten: BreadcrumbList (Startseite > Seite)
- Seiten mit FAQ-Akkordeon: FAQPage – Fragen/Antworten werden direkt aus dem
  sichtbaren HTML gelesen, damit Schema und Text immer übereinstimmen
- Ankaufseiten und Export: Service (Ankaufseiten mit Service.brand)
- WebPage.keywords: Suchbegriffe, Marken und Modelle aus _tools/seo_begriffe.py
- WebPage.primaryImageOfPage: erstes Foto im <main> mit Alt-Text als caption,
  sonst das og:image der Seite
- Blog: blog.html und aktuelles.html als Blog (mit Liste der Beiträge), Beiträge (og:type article,
  erzeugt von _tools/blog.py) als BlogPosting unter Startseite > Blog bzw. > Aktuelles
- Seiten mit Erklärfilm (<video class="film__video">): VideoObject (Dauer aus der MP4-Datei)
- Startseite: AutoDealer.hasOfferCatalog mit allen Leistungsseiten
- Seitentyp: ContactPage (Kontakt), AboutPage (Über uns), CollectionPage (Blog, Aktuelles, Fahrzeuge)
- BlogPosting.about: Themen als Entitäten mit Wikipedia/Wikidata (_tools/seo_entitaeten.py)
- Im selben Block (unsichtbar): <meta name="robots"> mit großen Bild-/Video-Vorschauen und der
  Link auf den RSS-Feed des Blogs (feed.xml, erzeugt von _tools/feed.py)
Keine Bewertungen (Review/AggregateRating), weil es keine belegten gibt.
Der Fahrzeugbestand (Vehicle/Offer) kommt per JS: js/bestand-schema.js.

Der Block steht zwischen <!-- schema:start --> und <!-- schema:end --> im <head>.
Aufruf:  python3 _tools/schema.py   (läuft auch im pre-commit-Hook)
"""
import glob, html, json, os, re

from seo_begriffe import brands, keywords
from seo_entitaeten import themen
import datetime, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://elegancecarsafi.com/'
START, END = '<!-- schema:start -->', '<!-- schema:end -->'

ORG_ID = BASE + '#organization'
DEALER_ID = BASE + '#autodealer'
SITE_ID = BASE + '#website'

ADDRESS = {
    '@type': 'PostalAddress',
    'streetAddress': 'Bünteweg 13',
    'postalCode': '30989',
    'addressLocality': 'Gehrden',
    'addressRegion': 'Niedersachsen',
    'addressCountry': 'DE',
}
SAME_AS = [
    'https://www.instagram.com/elegancecarsafi/',
    'https://www.tiktok.com/@elegancecarsafi',
    'https://www.google.com/search?kgmid=/g/11xt2n0_th',   # Google-Unternehmensprofil
    'https://home.mobile.de/ELEGANCECARSAFI',               # Händlerseite bei mobile.de
    'https://www.mobile.de/bewertungen/ELEGANCECARSAFI',    # Bewertungen bei mobile.de
    # Registereinträge (04.12.2026): helfen Google und KI-Suchen, die Firma eindeutig zuzuordnen
    'https://www.northdata.de/ECS%20Exclusive%20Commerce%20Services%20GmbH,%20Gehrden/Amtsgericht%20Hannover%20HRB%20228497',
    'https://firmeneintrag.creditreform.de/30989/2190889920/ECS_EXCLUSIVE_COMMERCE_SERVICES_GMBH',
]
# beide Nummern wie auf der Website (die zweite steht auch im Google-Profil)
PHONES = ['+49 1514 0315387']
BUY_COUNTRIES = [{'@type': 'Country', 'name': n} for n in ('Deutschland', 'Österreich', 'Schweiz', 'Tschechien')]

ORGANIZATION = {
    '@type': 'Organization',
    '@id': ORG_ID,
    'name': 'ECS Exclusive Commerce Services GmbH',
    'legalName': 'ECS Exclusive Commerce Services GmbH',
    'alternateName': ['Elegance Car Safi', 'ECS GmbH'],
    'url': BASE,
    'logo': {'@type': 'ImageObject', 'url': BASE + 'assets/img/logo-ecs.png', 'width': 1000, 'height': 562},
    'email': 'kontakt@elegancecarsafi.com',
    'telephone': PHONES,
    'vatID': 'DE452884436',
    # Handelsregister wie im Impressum – verknüpft die Firma mit Registereinträgen
    'identifier': {'@type': 'PropertyValue', 'propertyID': 'Handelsregister',
                   'value': 'HRB 228497, Amtsgericht Hannover'},
    'address': ADDRESS,
    'sameAs': SAME_AS,
}

# Bildrechte für jedes ImageObject (Google „Bild-Metadaten“, Search Console 08.12.2026):
# alle Fotos der Website sind eigene Aufnahmen der Firma. Lizenz = Abschnitt Urheberrecht im
# Impressum, Nutzungsrechte anfragen über die Kontaktseite.
IMAGE_RIGHTS = {
    'creator': {'@type': 'Organization', '@id': ORG_ID, 'name': 'ECS Exclusive Commerce Services GmbH'},
    'creditText': 'ECS Exclusive Commerce Services GmbH',
    'copyrightHolder': {'@id': ORG_ID},
    'copyrightNotice': '© ECS Exclusive Commerce Services GmbH',
    'license': BASE + 'impressum#urheberrecht',
    'acquireLicensePage': BASE + 'kontakt',
}

DEALER = {
    '@type': 'AutoDealer',
    '@id': DEALER_ID,
    'name': 'ECS Exclusive Commerce Services GmbH – Elegance Car Safi',
    'parentOrganization': {'@id': ORG_ID},
    'url': BASE,
    # echte Hof-Fotos zuerst, dann das Vorschaubild
    'image': [BASE + 'assets/img/opt/pitch-lkw-reihe-1448.jpg',
              BASE + 'assets/img/opt/fuhrpark-atego-reihe-1086.jpg',
              BASE + 'assets/img/opt/pitch-atego-koffer-1448.jpg',
              BASE + 'assets/img/og-hero-weiss.jpg'],
    'logo': BASE + 'assets/img/logo-ecs.png',
    'telephone': PHONES,
    'email': 'kontakt@elegancecarsafi.com',
    'address': ADDRESS,
    'geo': {'@type': 'GeoCoordinates', 'latitude': 52.3225528, 'longitude': 9.5968503},
    'openingHoursSpecification': [
        # wie im Google-Unternehmensprofil; Sa–So geschlossen
        {'@type': 'OpeningHoursSpecification',
         'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday'],
         'opens': '08:00', 'closes': '18:00'},
        {'@type': 'OpeningHoursSpecification',
         'dayOfWeek': ['Friday'],
         'opens': '08:00', 'closes': '12:00'},
    ],
    # Region Hannover zuerst (lokales Einzugsgebiet, 27.11.2026: Gehrden nur noch in der Adresse),
    # danach die Ankaufländer
    'areaServed': [{'@type': 'AdministrativeArea', 'name': 'Region Hannover'},
                   {'@type': 'City', 'name': 'Hannover'},
                   {'@type': 'State', 'name': 'Niedersachsen'}] + BUY_COUNTRIES,
    'hasMap': 'https://www.google.com/maps/search/?api=1&query=ECS+Exclusive+Commerce+Services+GmbH%2C+B%C3%BCnteweg+13%2C+30989+Gehrden',
    # Kerngebiete wie auf der Website (Ankaufseiten, Bestand, Export)
    'knowsAbout': ['Nutzfahrzeughandel', 'LKW Handel', 'Omnibushandel', 'Bushandel', 'Baumaschinenhandel',
                   'LKW Ankauf', 'LKW Verkauf', 'Import und Export von Nutzfahrzeugen', 'Reisebusse',
                   'Linienbusse', 'Kleinbusse', 'LKW', 'Sattelzugmaschinen', 'Transporter',
                   'Bau- und Kommunalfahrzeuge', 'Verzollung und Exportabwicklung'],
    'knowsLanguage': ['de', 'en', 'pl', 'uk', 'es', 'ar'],
    'sameAs': SAME_AS,
}

# B2B: Für wen ECS arbeitet und wie man ECS erreicht (17.11.2026, für Google und KI-Suchen)
AUDIENCE = {'@type': 'BusinessAudience', 'audienceType': [
    'Speditionen und Fuhrparks', 'Busunternehmen', 'Baufirmen und Kommunen', 'Nutzfahrzeughändler im Ausland']}
ORG_DESCRIPTION = ('B2B-Nutzfahrzeughändler aus der Region Hannover: Ankauf, Verkauf, Import und Export '
                   'gebrauchter LKW, Busse, Transporter, Baumaschinen sowie Bau- und Kommunalfahrzeuge. '
                   'Export in ganz Europa, Asien und Afrika, darunter VAE, Saudi-Arabien und weitere Golfstaaten. '
                   'Angebot in der Regel innerhalb von 24 Stunden.')
CONTACT = {'@type': 'ContactPoint', 'contactType': 'sales', 'telephone': PHONES[0],
           'email': 'kontakt@elegancecarsafi.com', 'areaServed': ['DE', 'Europa', 'Asien', 'Afrika'],
           'availableLanguage': ['de', 'en', 'pl', 'uk', 'es', 'ar']}
ORGANIZATION.update({'description': ORG_DESCRIPTION, 'contactPoint': CONTACT,
                     'knowsAbout': DEALER['knowsAbout']})
DEALER.update({'description': ORG_DESCRIPTION, 'contactPoint': CONTACT})   # audience steht am Service

# Service-Angaben je Seite (Seite -> Name, serviceType)
SERVICES = {
    'reisebus-verkaufen': ('Ankauf von Reisebussen und Kleinbussen', 'Ankauf gebrauchter Reisebusse'),
    'linienbus-verkaufen': ('Ankauf von Linienbussen', 'Ankauf gebrauchter Linienbusse'),
    'lkw-verkaufen': ('LKW Ankauf bei Hannover: LKW und Sattelzugmaschinen verkaufen', 'Ankauf gebrauchter LKW'),
    'transporter-verkaufen': ('Ankauf von Transportern', 'Ankauf gebrauchter Transporter'),
    'bau-und-kommunalfahrzeuge-verkaufen': ('Ankauf von Bau- und Kommunalfahrzeugen', 'Ankauf gebrauchter Bau- und Kommunalfahrzeuge'),
    'fuhrpark-verkaufen': ('Ankauf von Fuhrparks', 'Ankauf von Firmenfahrzeugen und Flotten'),
    'export': ('Export und Verzollung von Nutzfahrzeugen', 'Export gebrauchter Nutzfahrzeuge'),
    'export-eu': ('Export von Nutzfahrzeugen in die EU', 'Innergemeinschaftliche Lieferung gebrauchter Nutzfahrzeuge'),
    'export-drittland': ('Export von Nutzfahrzeugen in Drittländer', 'Ausfuhr und Zollabfertigung gebrauchter Nutzfahrzeuge'),
    'gebrauchte-nutzfahrzeuge': ('Verkauf gebrauchter Nutzfahrzeuge', 'Verkauf gebrauchter LKW, Busse und Transporter'),
    'nutzfahrzeug-ankauf': ('Ankauf von Nutzfahrzeugen', 'Ankauf gebrauchter Nutzfahrzeuge, Betontechnik und Baumaschinen'),
    # Handel-Seiten (15.11.2026, _tools/handel_seiten.py)
    'nutzfahrzeughandel': ('Nutzfahrzeughandel', 'Ankauf, Verkauf und Export gebrauchter Nutzfahrzeuge'),
    'lkw-handel': ('LKW Handel', 'Ankauf, Verkauf und Export gebrauchter LKW'),
    'omnibushandel': ('Omnibushandel', 'Ankauf, Verkauf und Export gebrauchter Omnibusse'),
    'baumaschinenhandel': ('Baumaschinenhandel', 'Ankauf, Verkauf und Export gebrauchter Baumaschinen'),
}
# Kurznamen für die Brotkrumen (wie in Navigation und Footer)
CRUMB = {
    'ueber-uns': 'Über uns', 'fahrzeuge': 'Fahrzeuge', 'unsere-arbeit': 'Unsere Arbeit',
    'export': 'Export', 'kontakt': 'Kontakt', 'faq': 'FAQ',
    'reisebus-verkaufen': 'Reisebus verkaufen', 'linienbus-verkaufen': 'Linienbus verkaufen',
    'lkw-verkaufen': 'LKW verkaufen', 'transporter-verkaufen': 'Transporter verkaufen',
    'bau-und-kommunalfahrzeuge-verkaufen': 'Bau- und Kommunalfahrzeuge verkaufen',
    'fuhrpark-verkaufen': 'Fuhrpark verkaufen',
    'export-eu': 'Export in die EU', 'export-drittland': 'Export in Drittländer',
    'gebrauchte-nutzfahrzeuge': 'Was wir regelmäßig anbieten', 'nutzfahrzeug-ankauf': 'Was wir ankaufen',
    'blog': 'Blog', 'aktuelles': 'Aktuelles', 'wir-kaufen': 'Wir suchen / kaufen',
    'nutzfahrzeughandel': 'Nutzfahrzeughandel', 'lkw-handel': 'LKW Handel',
    'omnibushandel': 'Omnibushandel', 'baumaschinenhandel': 'Baumaschinenhandel',
}
# Übergeordnete Seite im Menü (Untermenü "Unsere Arbeit")
PARENT = {k: 'unsere-arbeit' for k in (
    'reisebus-verkaufen', 'linienbus-verkaufen', 'lkw-verkaufen', 'transporter-verkaufen',
    'bau-und-kommunalfahrzeuge-verkaufen', 'fuhrpark-verkaufen')}
PARENT.update({'export-eu': 'export', 'export-drittland': 'export'})   # Untermenü "Export"
PARENT.update({'gebrauchte-nutzfahrzeuge': 'fahrzeuge', 'nutzfahrzeug-ankauf': 'unsere-arbeit'})   # Fahrzeuge bzw. Unsere Arbeit (15.11.)
PARENT.update({k: 'fahrzeuge' for k in ('nutzfahrzeughandel', 'lkw-handel', 'omnibushandel', 'baumaschinenhandel')})
# Exportgebiete laut Erfan (17.11.2026): ganz Europa, Asien, Afrika, VAE, Saudi-Arabien und weitere
# GCC-Staaten – keine sanktionierten Staaten
GCC = [{'@type': 'Country', 'name': n} for n in (
    'Vereinigte Arabische Emirate', 'Saudi-Arabien', 'Katar', 'Kuwait', 'Bahrain', 'Oman')]
EXPORT_AREA = [{'@type': 'Continent', 'name': n} for n in ('Europa', 'Asien', 'Afrika')]
EXPORT_AREA += GCC + [{'@type': 'Place', 'name': n} for n in ('Osteuropa', 'Naher Osten')]
AREA = {
    'export': EXPORT_AREA,
    'export-eu': [{'@type': 'Place', 'name': 'Europäische Union'}],
    'export-drittland': [{'@type': 'Continent', 'name': n} for n in ('Asien', 'Afrika')] + GCC
                        + [{'@type': 'Place', 'name': n} for n in ('Europa außerhalb der EU', 'Naher Osten')],
    'gebrauchte-nutzfahrzeuge': [{'@type': 'Country', 'name': 'Deutschland'}] + EXPORT_AREA,
}
AREA.update({k: [{'@type': 'Country', 'name': 'Deutschland'}] + EXPORT_AREA
             for k in ('nutzfahrzeughandel', 'lkw-handel', 'omnibushandel', 'baumaschinenhandel')})
# LKW-Ankauf (11.12.2026, Suchbegriff „LKW verkaufen Hannover“): zuerst Hannover und Nachbarstädte, dann die Ankaufländer
AREA['lkw-verkaufen'] = ([{'@type': 'AdministrativeArea', 'name': 'Region Hannover'}]
                         + [{'@type': 'City', 'name': n} for n in ('Hannover', 'Langenhagen', 'Garbsen', 'Laatzen')]
                         + [{'@type': 'State', 'name': 'Niedersachsen'}] + BUY_COUNTRIES)

# Unsichtbare Kopfzeilen, die im Schema-Block mitgeschrieben werden (07.12.2026):
# große Bildvorschau in Google (Suche, Bilder, Discover), Snippet- und Videovorschau ohne Längengrenze,
# dazu der RSS-Feed des Blogs, damit Suchmaschinen und Feed-Leser neue Beiträge schneller finden.
HEAD_EXTRA = ('<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">\n'
              '<link rel="alternate" type="application/rss+xml" title="Blog der ECS Exclusive Commerce Services GmbH" href="'
              + BASE + 'feed.xml">')

# Erklärfilm (27.10.2026) – Startseite und Unsere Arbeit
VIDEO = {
    'file': 'assets/video/ecs-erklaerfilm.mp4',
    'name': 'Erklärfilm: So kauft die ECS Exclusive Commerce Services GmbH Ihr Fahrzeug an',
    'description': ('Kurzer Erklärfilm der ECS Exclusive Commerce Services GmbH aus der Region Hannover: '
                    'Wir kaufen gebrauchte Busse, LKW und Transporter direkt von Unternehmen. Sie schicken Fotos, '
                    'wir bewerten und machen ein festes Angebot, unser Fahrer holt das Fahrzeug ab. '
                    'Export und Verzollung übernehmen wir ebenfalls.'),
    'thumbnail': ['assets/img/opt/erklaerfilm-poster-1920.jpg', 'assets/img/opt/erklaerfilm-poster-960.jpg',
                  'assets/img/opt/erklaerfilm-poster-hoch-1080.jpg'],
    'uploadDate': '2026-10-27T13:57:26+01:00',      # Commit des Films
    'captions': ('de', 'en', 'pl', 'uk', 'es', 'ar'),
}


def mp4_seconds(path):
    """Dauer einer MP4-Datei in Sekunden (aus dem mvhd-Kopf, ohne ffprobe)."""
    import struct
    data = open(path, 'rb').read()
    i = data.find(b'mvhd')
    if i < 0:
        return 0
    if data[i + 4] == 0:
        scale, dur = struct.unpack('>II', data[i + 16:i + 24])
    else:
        scale, dur = struct.unpack('>IQ', data[i + 24:i + 36])
    return round(dur / scale) if scale else 0


def video_object(url):
    secs = mp4_seconds(os.path.join(ROOT, VIDEO['file']))
    obj = {'@type': 'VideoObject', '@id': url + '#video', 'name': VIDEO['name'],
           'description': VIDEO['description'],
           'thumbnailUrl': [BASE + t for t in VIDEO['thumbnail']],
           'uploadDate': VIDEO['uploadDate'],
           'contentUrl': BASE + VIDEO['file'], 'encodingFormat': 'video/mp4',
           'width': 1920, 'height': 1080, 'inLanguage': 'de-DE',
           'isFamilyFriendly': True,
           'caption': [{'@type': 'MediaObject', 'contentUrl': BASE + 'assets/video/ecs-erklaerfilm.%s.vtt' % c,
                        'encodingFormat': 'text/vtt', 'inLanguage': c} for c in VIDEO['captions']],
           'publisher': {'@id': ORG_ID}, 'creator': {'@id': ORG_ID},
           'copyrightHolder': {'@id': ORG_ID}, 'about': {'@id': DEALER_ID}}
    if secs:
        obj['duration'] = 'PT%dS' % secs
    return obj


def offer_catalog():
    """Leistungen als OfferCatalog (Startseite): Ankauf, Handel/Verkauf, Export – je mit Seite."""
    groups = [('Ankauf', [k for k in SERVICES if PARENT.get(k) == 'unsere-arbeit']),
              ('Handel und Verkauf', ['gebrauchte-nutzfahrzeuge', 'nutzfahrzeughandel', 'lkw-handel',
                                      'omnibushandel', 'baumaschinenhandel']),
              ('Export', ['export', 'export-eu', 'export-drittland'])]
    return {'@type': 'OfferCatalog', 'name': 'Leistungen der ECS Exclusive Commerce Services GmbH',
            'itemListElement': [
                {'@type': 'OfferCatalog', 'name': g, 'itemListElement': [
                    {'@type': 'Offer', 'itemOffered': {'@type': 'Service', '@id': BASE + k + '#service',
                                                       'name': SERVICES[k][0], 'url': BASE + k}}
                    for k in keys]}
                for g, keys in groups]}


# Genauere Seitentypen statt WebPage (Kontakt, Über uns, Übersichtsseiten)
PAGE_TYPE = {'kontakt': 'ContactPage', 'ueber-uns': 'AboutPage',
             'blog': 'CollectionPage', 'aktuelles': 'CollectionPage', 'wir-kaufen': 'CollectionPage', 'fahrzeuge': 'CollectionPage'}


# Kategorie eines Beitrags -> Übersicht, in der er steht (wie EIGENE in blog.py), sonst /blog
UEBERSICHT = {'Aktuelles': 'aktuelles', 'Wir suchen / kaufen': 'wir-kaufen'}
BLOG_NAME = {'blog': 'Blog der ECS Exclusive Commerce Services GmbH',
             'aktuelles': 'Aktuelles der ECS Exclusive Commerce Services GmbH',
             'wir-kaufen': 'Ankaufgesuche der ECS Exclusive Commerce Services GmbH'}


def post_summary(slug):
    """Kurzangaben eines Beitrags für die Beitragsliste auf /blog und /aktuelles."""
    path = os.path.join(ROOT, slug + '.html')
    if not os.path.exists(path):
        return {'@id': BASE + slug + '#article'}
    src = open(path, encoding='utf-8').read()
    head = src[:src.index('</head>')]
    body = src[src.index('<main'):src.index('</main>')]
    h1 = re.search(r'<h1[^>]*>([\s\S]*?)</h1>', body)
    item = {'@type': 'BlogPosting', '@id': BASE + slug + '#article', 'url': BASE + slug,
            'headline': text(h1.group(1)) if h1 else meta(head, 'property', 'og:title'),
            'datePublished': meta(head, 'property', 'article:published_time')}
    img = meta(head, 'property', 'og:image')
    if img:
        item['image'] = img
    return item


def modified(path, src):
    """dateModified: heute, wenn sich der Inhalt (ohne Schema-Block) gegenüber dem letzten Commit
    geändert hat, sonst das Datum des letzten Commits der Datei."""
    def git(*a):
        return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True).stdout
    name = os.path.basename(path)
    # Schema-Block und Cache-Parameter (?v=…) zählen nicht als Inhaltsänderung (11.12.2026:
    # ein VERSION-Sprung in i18n.js hätte sonst das Datum aller Seiten auf heute gesetzt)
    # Fußzeile ebenso (17.12.2026: neue Mailadresse kontakt@ steht dort auf jeder Seite)
    # und die Kopfzeile mit dem Menü (17.12.2026: Reihenfolge unter „Unsere Arbeit“ getauscht)
    def strip(t):
        t = re.sub(re.escape(START) + r'[\s\S]*?' + re.escape(END), '', t)
        t = re.sub(r'<footer class="site-footer[\s\S]*?</footer>', '', t)
        t = re.sub(r'<header class="site-header[\s\S]*?</header>', '', t)
        return re.sub(r'\?v=[0-9a-z]+', '', t)
    old = git('show', 'HEAD:' + name)
    if not old or strip(old) != strip(src):
        return datetime.date.today().isoformat()
    # Inhalt unverändert: bisheriges dateModified behalten. Sonst würde jeder Commit, der nur den
    # Schema-Block ändert, das Datum aller Seiten auf heute setzen (falsches Signal an Google).
    # blog.py schreibt Seiten ohne Schema-Block neu -> dann das Datum aus dem letzten Commit lesen.
    pat = r'"@type": "(?:WebPage|ContactPage|AboutPage|CollectionPage)",[\s\S]*?"dateModified": "(\d{4}-\d{2}-\d{2})"'
    kept = re.search(pat, src) or re.search(pat, old)
    if kept:
        return kept.group(1)
    return git('log', '-1', '--format=%cs', '--', name).strip() or datetime.date.today().isoformat()


def text(fragment):
    """HTML-Fragment -> reiner Text (ohne SVG, Leerraum zusammengefasst)."""
    fragment = re.sub(r'<svg[\s\S]*?</svg>', '', fragment)
    fragment = re.sub(r'<br\s*/?>', ' ', fragment)
    fragment = re.sub(r'<[^>]+>', ' ', fragment)
    return re.sub(r'\s+', ' ', html.unescape(fragment)).strip()


def meta(head, attr, key):
    m = re.search(r'<meta %s="%s" content="([^"]*)"' % (attr, re.escape(key)), head)
    return html.unescape(m.group(1)) if m else ''


def main_photo(body, head):
    """Erstes Foto im <main> (ohne Logos/Markenlogos) -> (URL, Alt-Text); sonst og:image."""
    for tag in re.findall(r'<img\b[^>]*>', body):
        src = re.search(r'\bsrc="([^"]+)"', tag)
        if not src:
            continue
        name = os.path.basename(src.group(1))
        if name.startswith(('logo-', 'marke-')) or name.endswith('.svg'):
            continue
        alt = re.search(r'\balt="([^"]*)"', tag)
        return BASE + src.group(1).lstrip('/'), html.unescape(alt.group(1)) if alt else ''
    return meta(head, 'property', 'og:image'), meta(head, 'property', 'og:image:alt')


def post_images(body, url):
    """Blog-Beitrag: Titelbild + alle Fotos im Text als ImageObject (Alt-Text = Beschreibung,
    Bildunterschrift = caption). Das Titelbild verweist auf #primaryimage."""
    out = []
    credit = re.search(r'Bildnachweis: <span data-no-i18n>([^<]*)</span>', body)
    credit = re.sub(r'^Fotos?:\s*', '', html.unescape(credit.group(1)).strip()) if credit else ''
    for m in re.finditer(r'<figure class="post__(cover|figure)[^"]*"[^>]*>([\s\S]*?)</figure>', body):
        tag = re.search(r'<img\b[^>]*>', m.group(2))
        if not tag:
            continue
        src = BASE + re.search(r'\bsrc="([^"]+)"', tag.group(0)).group(1).lstrip('/')
        alt = re.search(r'\balt="([^"]*)"', tag.group(0))
        alt = html.unescape(alt.group(1)) if alt else ''
        cap = re.search(r'<figcaption>([\s\S]*?)</figcaption>', m.group(2))
        obj = {'@type': 'ImageObject', 'url': src, 'contentUrl': src, 'description': alt,
               'caption': text(cap.group(1)) if cap else alt, 'inLanguage': 'de-DE'}
        if 'ECS Exclusive Commerce Services GmbH' in credit:   # eigene Fotos (heute alle Beiträge)
            obj.update(IMAGE_RIGHTS)
        elif credit:
            obj['creditText'] = credit
        if m.group(1) == 'cover':
            obj['@id'] = url + '#primaryimage'
        out.append(obj)
    return out


def faq_items(body):
    items = []
    for m in re.finditer(r'<details class="accordion-item">([\s\S]*?)</details>', body):
        block = m.group(1)
        q = re.search(r'<span class="accordion__label">([\s\S]*?)</span>', block)
        a = re.search(r'<div class="accordion__body">([\s\S]*?)</div>', block)
        if q and a:
            items.append({'@type': 'Question', 'name': text(q.group(1)),
                          'acceptedAnswer': {'@type': 'Answer', 'text': text(a.group(1))}})
    return items


def build(path):
    src = open(path, encoding='utf-8').read()
    head = src[:src.index('</head>')]
    if re.search(r'<meta name="robots" content="[^"]*noindex', head):
        return None                                  # 404, Rechtliches, Detailseite
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', head)
    if not canon:
        return None
    url = canon.group(1)
    slug = url[len(BASE):]
    title = html.unescape(re.search(r'<title>([\s\S]*?)</title>', head).group(1)).strip()
    desc = meta(head, 'name', 'description')
    body = src[src.index('<main'):src.index('</main>')]
    h1 = text(re.search(r'<h1[^>]*>([\s\S]*?)</h1>', body).group(1))
    img, caption = main_photo(body, head)

    page = {
        '@type': PAGE_TYPE.get(slug, 'WebPage'),
        '@id': url + '#webpage',
        'url': url,
        'name': title,
        'description': desc,
        'inLanguage': 'de-DE',
        'isPartOf': {'@id': SITE_ID},
        'about': {'@id': DEALER_ID},
        'publisher': {'@id': ORG_ID},
        # Suchbegriffe, Marken und Modelle – nur hier, nicht im sichtbaren Text (_tools/seo_begriffe.py)
        'keywords': ', '.join(keywords(slug)),
        'dateModified': modified(path, src),
    }
    kw = meta(head, 'name', 'keywords')          # Blog-Beiträge: Stichworte aus _blog/*.md
    if kw:
        page['keywords'] = ', '.join(dict.fromkeys(keywords(slug) + [k.strip() for k in kw.split(',') if k.strip()]))
    if img:
        page['primaryImageOfPage'] = {'@type': 'ImageObject', '@id': url + '#primaryimage',
                                      'url': img, 'contentUrl': img, 'caption': caption,
                                      'inLanguage': 'de-DE', **IMAGE_RIGHTS}
        page['image'] = {'@id': url + '#primaryimage'}
    graph = [ORGANIZATION, DEALER]
    if not slug:
        graph.append({'@type': 'WebSite', '@id': SITE_ID, 'url': BASE,
                      'name': 'Elegance Car Safi',
                      'alternateName': ['ECS GmbH', 'ECS Exclusive Commerce Services GmbH'],
                      'inLanguage': 'de-DE', 'publisher': {'@id': ORG_ID}})
    else:
        trail = [('Startseite', BASE)]
        home = UEBERSICHT.get(meta(head, 'property', 'article:section'), 'blog')
        parent = PARENT.get(slug) or (home if slug.startswith('blog-') else None)
        if parent:                               # Ankaufseiten unter "Unsere Arbeit", Export-Unterseiten unter "Export", Beiträge unter "Blog"
            trail.append((CRUMB[parent], BASE + parent))
        trail.append((CRUMB.get(slug, h1), url))
        crumbs = {'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': n, 'item': u} for i, (n, u) in enumerate(trail, 1)
        ]}
        page['breadcrumb'] = {'@id': url + '#breadcrumb'}
        graph.append(crumbs)
    graph.append(page)

    if slug in SERVICES:
        name, stype = SERVICES[slug]
        graph.append({'@type': 'Service', '@id': url + '#service', 'name': name, 'serviceType': stype,
                      'description': desc, 'url': url, 'provider': {'@id': DEALER_ID},
                      'areaServed': AREA.get(slug, BUY_COUNTRIES), 'audience': AUDIENCE})
        if brands(slug):
            graph[-1]['brand'] = brands(slug)

    if meta(head, 'property', 'og:type') == 'article':       # Blog-Beitrag
        published = meta(head, 'property', 'article:published_time')
        graph.append({'@type': 'BlogPosting', '@id': url + '#article', 'headline': h1,
                      'description': desc, 'url': url, 'mainEntityOfPage': {'@id': url + '#webpage'},
                      'image': post_images(body, url) or img, 'datePublished': published,
                      'dateModified': meta(head, 'property', 'article:modified_time') or published,
                      'inLanguage': 'de-DE', 'author': {'@id': ORG_ID}, 'publisher': {'@id': ORG_ID},
                      'isPartOf': {'@id': BASE + UEBERSICHT.get(meta(head, 'property', 'article:section'), 'blog') + '#blog'}})
        if themen(slug):                                     # Themen als Entitäten (_tools/seo_entitaeten.py)
            graph[-1]['about'] = themen(slug)
        if meta(head, 'property', 'article:section'):
            graph[-1]['articleSection'] = meta(head, 'property', 'article:section')
        art = re.search(r'<article[^>]*>([\s\S]*?)</article>', body)
        if art:
            graph[-1]['wordCount'] = len(text(art.group(1)).split())
    if slug in BLOG_NAME:
        posts = re.findall(r'<a class="blog-card__link" href="(blog-[a-z0-9-]+)"', body)
        graph.append({'@type': 'Blog', '@id': url + '#blog', 'url': url, 'name': BLOG_NAME[slug],
                      'description': desc, 'inLanguage': 'de-DE', 'publisher': {'@id': ORG_ID},
                      'blogPost': [post_summary(p) for p in dict.fromkeys(posts)]})

    faqs = faq_items(body)
    if faqs:
        graph.append({'@type': 'FAQPage', '@id': url + '#faq', 'url': url, 'mainEntity': faqs})

    if '<video class="film__video"' in body:                  # Erklärfilm
        graph.append(video_object(url))
        page['video'] = {'@id': url + '#video'}
    if not slug:                                             # Startseite: Leistungskatalog
        graph[1] = dict(DEALER, hasOfferCatalog=offer_catalog())

    data = {'@context': 'https://schema.org', '@graph': graph}
    block = (START + '\n' + HEAD_EXTRA + '\n<script type="application/ld+json">\n' +
             json.dumps(data, ensure_ascii=False, indent=1) + '\n</script>\n' + END)

    if START in src:
        new = re.sub(re.escape(START) + r'[\s\S]*?' + re.escape(END), lambda m: block, src, count=1)
    else:
        # alten, handgeschriebenen AutoDealer-Block der Startseite ersetzen
        new = re.sub(r'<script type="application/ld\+json">[\s\S]*?</script>\n?', '', src, count=1) \
            if 'application/ld+json' in head else src
        new = new.replace('</head>', block + '\n</head>', 1)
    if new != src:
        open(path, 'w', encoding='utf-8').write(new)
        return os.path.basename(path)
    return ''


if __name__ == '__main__':
    changed = []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        if '</head>' not in open(p, encoding='utf-8').read():
            continue        # z. B. google…html (Search-Console-Bestätigung)
        r = build(p)
        if r:
            changed.append(r)
    print('\n'.join(changed))
