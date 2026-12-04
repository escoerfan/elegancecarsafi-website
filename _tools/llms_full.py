#!/usr/bin/env python3
"""Erzeugt llms-full.txt: den sichtbaren deutschen Text der wichtigsten Seiten als Markdown.

Für KI-Suchen und KI-Assistenten (ChatGPT, Claude, Perplexity, Gemini, Copilot):
llms.txt ist die Übersicht mit Links, llms-full.txt der Volltext in einer Datei.
Gelesen wird nur der Inhalt von <main>. Ausgelassen werden Formulare, Buttons, Bilder,
Grafiken (SVG), Mockups (mk-*, tl-visual) und alles mit aria-hidden="true".
So steht in der Datei nur, was auch auf der Website zu lesen ist.

Aufruf:  python3 _tools/llms_full.py   (läuft auch im pre-commit-Hook)
"""
import html, os, re
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://elegancecarsafi.com/'
OUT = os.path.join(ROOT, 'llms-full.txt')

# Reihenfolge = Reihenfolge in der Datei
PAGES = [
    ('index', 'Startseite'),
    ('ueber-uns', 'Über uns'),
    ('nutzfahrzeug-ankauf', 'Ankauf'),
    ('unsere-arbeit', 'Ankauf'),
    ('lkw-verkaufen', 'Ankauf'),
    ('reisebus-verkaufen', 'Ankauf'),
    ('linienbus-verkaufen', 'Ankauf'),
    ('transporter-verkaufen', 'Ankauf'),
    ('bau-und-kommunalfahrzeuge-verkaufen', 'Ankauf'),
    ('fuhrpark-verkaufen', 'Ankauf'),
    ('gebrauchte-nutzfahrzeuge', 'Handel'),
    ('nutzfahrzeughandel', 'Handel'),
    ('lkw-handel', 'Handel'),
    ('omnibushandel', 'Handel'),
    ('baumaschinenhandel', 'Handel'),
    ('export', 'Export'),
    ('export-eu', 'Export'),
    ('export-drittland', 'Export'),
    ('faq', 'Häufige Fragen'),
    ('kontakt', 'Kontakt'),
]

SKIP_TAGS = {'script', 'style', 'svg', 'form', 'button', 'noscript', 'picture', 'img', 'video',
             'nav', 'select', 'label', 'input', 'textarea', 'iframe', 'template'}
VOID = {'br', 'img', 'input', 'source', 'meta', 'link', 'hr', 'wbr', 'track', 'area', 'col', 'embed'}
SKIP_CLASS = re.compile(r'(^|\s)(mk-[\w-]*|tl-visual[\w-]*|eyebrow|btn[\w-]*|sticky-cta[\w-]*|skip-link)(\s|$)')
BLOCK = {'p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'dt', 'dd', 'summary', 'figcaption', 'blockquote', 'td', 'th'}


class Main(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_main = False
        self.skip = 0          # Tiefe innerhalb übersprungener Elemente
        self.stack = []        # (tag, skipped?)
        self.blocks = []       # (art, text)
        self.cur = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'main':
            self.in_main = True
            return
        if not self.in_main or tag in VOID:
            if tag == 'br' and self.cur is not None:
                self.cur[1].append(' ')
            return
        skip = (tag in SKIP_TAGS or a.get('aria-hidden') == 'true' or 'hidden' in a
                or bool(SKIP_CLASS.search(a.get('class') or '')))
        self.stack.append((tag, skip))
        if skip:
            self.skip += 1
            return
        if self.skip == 0 and tag in BLOCK:
            self.flush()
            self.cur = [tag, []]

    def handle_endtag(self, tag):
        if tag == 'main':
            self.flush()
            self.in_main = False
            return
        if not self.in_main or tag in VOID:
            return
        # bis zum passenden Tag zurückgehen (verzeiht fehlende End-Tags)
        while self.stack:
            t, skipped = self.stack.pop()
            if skipped:
                self.skip -= 1
            if t == tag:
                break
        if self.skip == 0 and tag in BLOCK:
            self.flush()

    def handle_data(self, data):
        if not self.in_main or self.skip:
            return
        if self.cur is None:
            if data.strip():          # loser Text (z. B. in div), als Absatz
                self.cur = ['p', []]
            else:
                return
        self.cur[1].append(data)

    def flush(self):
        if self.cur is None:
            return
        text = re.sub(r'\s+', ' ', ''.join(self.cur[1])).strip()
        if text:
            self.blocks.append((self.cur[0], text))
        self.cur = None


def page_md(name):
    src = open(os.path.join(ROOT, name + '.html'), encoding='utf-8').read()
    title = html.unescape(re.search(r'<title>(.*?)</title>', src, re.S).group(1).strip())
    desc = re.search(r'<meta name="description" content="([^"]*)"', src)
    p = Main()
    p.feed(src)
    url = BASE if name == 'index' else BASE + name
    out = ['## ' + title, '', 'URL: ' + url]
    if desc:
        out.append('Kurzbeschreibung: ' + html.unescape(desc.group(1)))
    out.append('')
    seen = set()
    for kind, text in p.blocks:
        # doppelte Texte (Laufband mit Bewertungen läuft zweimal) und Ladehinweise auslassen
        if text in seen and kind not in ('h3', 'h4', 'h5', 'dt') or text.startswith('Bestand wird geladen'):
            continue
        seen.add(text)
        if out[-1].startswith('- ') and kind != 'li':
            out.append('')
        if kind == 'h1':
            out += ['### ' + text, '']
        elif kind in ('h2', 'summary'):
            out += ['#### ' + text, '']
        elif kind in ('h3', 'h4', 'h5', 'dt'):
            out += ['**' + text + '**', '']
        elif kind == 'li':
            out.append('- ' + text)
        else:
            out += [text, '']
    return '\n'.join(out).rstrip() + '\n'


def main():
    head = open(os.path.join(ROOT, 'llms.txt'), encoding='utf-8').read().split('\n## ')[0].rstrip()
    parts = [head, '',
             'Dies ist der vollständige Text der wichtigsten Seiten von https://elegancecarsafi.com '
             '(automatisch erzeugt aus der Website, Stand siehe Git). '
             'Die Übersicht mit allen Links steht in https://elegancecarsafi.com/llms.txt. '
             'Ratgeber-Beiträge: https://elegancecarsafi.com/blog', '']
    section = None
    for name, group in PAGES:
        if group != section:
            parts += ['', '# ' + group, '']
            section = group
        parts += [page_md(name), '---', '']
    text = '\n'.join(parts).rstrip() + '\n'
    old = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    if text != old:
        open(OUT, 'w', encoding='utf-8').write(text)
        print('llms-full.txt')


if __name__ == '__main__':
    main()
