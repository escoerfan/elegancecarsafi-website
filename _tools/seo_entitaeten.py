"""Themen der Blog-Beiträge als eindeutige Entitäten (nicht sichtbar).

schema.py schreibt daraus BlogPosting.about: Name + sameAs auf den deutschen Wikipedia-Artikel
und das Wikidata-Objekt. So erkennen Google und KI-Dienste eindeutig, worüber ein Beitrag
schreibt (z. B. „Retarder“ = Dauerbremse beim LKW, nicht etwas anderes).

Titel und Wikidata-Nummern am 10.12.2026 über die Wikipedia-/Wikidata-API geprüft
(keine Begriffsklärungsseiten). Maut bewusst nicht (17.12.2026): nur Neuigkeit, kein SEO-Ziel.
Neue Beiträge: Slug ergänzen, Titel vorher prüfen.
"""
from urllib.parse import quote

# Wikipedia-Titel (de) -> Wikidata-Nummer
ENTITAETEN = {
    'Abrollcontainer-Transportsystem': 'Q331526',
    'Abrollbehälter': 'Q331519',
    'Absetzmulde': 'Q1447111',
    'Mercedes-Benz Actros': 'Q1475733',
    'Mercedes-Benz Arocs': 'Q4474760',
    'Mercedes-Benz Antos': 'Q918676',
    'Mercedes-Benz Atego': 'Q962694',
    'Mercedes-Benz Sprinter': 'Q930495',
    'MAN Truck & Bus': 'Q708667',
    'Volvo FH': 'Q1809816',
    'Volvo FM': 'Q582522',
    'Zugmaschine': 'Q59569',
    'Brennstoffemissionshandelsgesetz': 'Q77568672',
    'Übereinkommen über die internationale Beförderung gefährlicher Güter auf der Straße': 'Q900482',
    'Abgasnorm': 'Q1745938',
    'Fahrmischer': 'Q20470',
    'Autobetonpumpe': 'Q65227637',
    'Nutzfahrzeug': 'Q580939',
    'Fuhrpark': 'Q1432007',
    'Lastkraftwagen': 'Q43193',
    'Omnibus': 'Q5638',
    'Linienbus': 'Q1381851',
    'Reisebus': 'Q12334006',
    'Kleinbus': 'Q13222551',
    'Grenzübergang Kapitan Andreewo–Kapıkule': 'Q1545893',
    'Zulässige Gesamtmasse': 'Q228895',
    'Schwertransport': 'Q680421',
    'EU-Fahrzeugklasse': 'Q1274575',
    'Retarder': 'Q1779780',
    'Dauerbremse': 'Q1172859',
    'Motorbremse': 'Q176705',
}

# Beitrag -> Themen (wichtigstes zuerst)
THEMEN = {
    'blog-abrollkipper': ['Abrollcontainer-Transportsystem', 'Abrollbehälter', 'Lastkraftwagen'],
    'blog-absetzkipper': ['Absetzmulde', 'Lastkraftwagen'],
    'blog-actros-mp1-bis-mp5': ['Mercedes-Benz Actros', 'Zugmaschine'],
    'blog-aenderungen-2027-lkw-bus': ['Brennstoffemissionshandelsgesetz',
                                      'Übereinkommen über die internationale Beförderung gefährlicher Güter auf der Straße',
                                      'Abgasnorm'],
    'blog-arocs-oder-actros': ['Mercedes-Benz Arocs', 'Mercedes-Benz Actros'],
    'blog-betonmischer-lkw-ankauf-verkauf': ['Fahrmischer'],
    'blog-betonpumpe-ankauf-verkauf': ['Autobetonpumpe', 'Fahrmischer'],
    'blog-euro-normen-lkw-bus': ['Abgasnorm', 'Lastkraftwagen', 'Omnibus'],
    'blog-fahrzeugeinkauf-jahreswechsel-2026-2027': ['Nutzfahrzeug'],
    'blog-flottenverkauf-im-paket': ['Fuhrpark', 'Nutzfahrzeug'],
    'blog-kipper-lkw-ankauf-verkauf': ['Lastkraftwagen', 'Absetzmulde', 'Abrollcontainer-Transportsystem'],
    'blog-lieferzeiten-neue-lkw-busse': ['Lastkraftwagen', 'Omnibus', 'Reisebus'],
    'blog-linienbus-ueberlandbus-reisebus': ['Linienbus', 'Reisebus', 'Omnibus'],
    'blog-lkw-ankauf': ['Lastkraftwagen', 'Nutzfahrzeug'],
    'blog-lkw-inzahlungnahme': ['Lastkraftwagen', 'Nutzfahrzeug'],
    'blog-lkw-stau-grenze-tuerkei-bulgarien': ['Grenzübergang Kapitan Andreewo–Kapıkule'],
    'blog-lkw-tonnenklassen': ['Zulässige Gesamtmasse', 'Lastkraftwagen', 'Schwertransport'],
    'blog-man-12-tonner': ['MAN Truck & Bus', 'Lastkraftwagen'],
    'blog-mercedes-antos': ['Mercedes-Benz Antos'],
    'blog-mercedes-atego': ['Mercedes-Benz Atego'],
    'blog-mercedes-sprinter-519-bus': ['Mercedes-Benz Sprinter', 'Kleinbus'],
    'blog-nutzfahrzeug-verkaufen': ['Nutzfahrzeug', 'Lastkraftwagen'],
    'blog-nutzfahrzeuge-fahrzeugklassen': ['EU-Fahrzeugklasse', 'Nutzfahrzeug', 'Omnibus'],
    'blog-nutzfahrzeuge-im-alltag': ['Nutzfahrzeug', 'Lastkraftwagen', 'Omnibus'],
    'blog-retarder-lkw': ['Retarder', 'Dauerbremse', 'Motorbremse'],
    'blog-wir-kaufen-actros-mp1-mp3': ['Mercedes-Benz Actros', 'Lastkraftwagen'],
    'blog-wir-kaufen-antos': ['Mercedes-Benz Antos', 'Lastkraftwagen'],
    'blog-wir-kaufen-betonmischer': ['Fahrmischer', 'Lastkraftwagen'],
    'blog-wir-kaufen-man-abrollkipper': ['MAN Truck & Bus', 'Abrollcontainer-Transportsystem', 'Lastkraftwagen'],
    'blog-wir-kaufen-volvo-sattelzugmaschinen': ['Volvo FH', 'Volvo FM', 'Zugmaschine'],
    'blog-volvo-sattelzugmaschinen': ['Volvo FH', 'Volvo FM', 'Zugmaschine'],
}


def themen(slug):
    """Liste von schema.org-Thing-Objekten für BlogPosting.about (leer, wenn nichts hinterlegt)."""
    out = []
    for titel in THEMEN.get(slug, []):
        qid = ENTITAETEN[titel]
        out.append({'@type': 'Thing', 'name': titel, 'sameAs': [
            'https://de.wikipedia.org/wiki/' + quote(titel.replace(' ', '_'), safe="()_,'-"),
            'https://www.wikidata.org/wiki/' + qid]})
    return out
