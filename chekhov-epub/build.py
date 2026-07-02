#!/usr/bin/env python3
"""Build a Kobo-friendly EPUB of five Chekhov stories.

Reads stories.json (list of blocks per story), renders the cover via
make_cover.py, writes all EPUB parts and zips a valid .epub.
"""
import json, os, re, shutil, zipfile, subprocess, html

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
OEBPS = os.path.join(BUILD, "OEBPS")
OUT = os.path.join(HERE, "Chekhov-Five-Stories.epub")

BOOK_ID = "urn:uuid:8f2a1c60-4e0b-4b7e-9d3a-c0ffee5570e6"
TITLE = "Five Stories"
AUTHOR = "Anton Chekhov"

# ---- story order + metadata -------------------------------------------------
STORIES = [
    {"key": "The Lady with the Dog",            "year": "1899",
     "epigraph": "A love that neither of them looked for, and neither could escape."},
    {"key": "The Bet",                          "year": "1889",
     "epigraph": "What price would a man set on fifteen years of his life?"},
    {"key": "Gooseberries",                     "year": "1898",
     "epigraph": "On happiness, and the man with the little hammer."},
    {"key": "The Death of a Government Clerk",  "year": "1883",
     "epigraph": "A single sneeze, and the boundless terror of a small man."},
    {"key": "Vanka",                            "year": "1886",
     "epigraph": "A letter to Grandfather, in the village, addressed to no one."},
]

ROMAN = ["ONE", "TWO", "THREE", "FOUR", "FIVE"]

# ---- ornaments (inline SVG) -------------------------------------------------
GOLD = "#9a7d33"

CHAPTER_ORNAMENT = (
    '<svg class="orn" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 46" '
    'width="200" height="35" role="presentation">'
    '<g fill="none" stroke="{c}" stroke-width="1.4">'
    '<path d="M130 10 C116 22 116 24 130 36 C144 24 144 22 130 10 Z"/>'
    '<line x1="34" y1="23" x2="108" y2="23"/>'
    '<line x1="152" y1="23" x2="226" y2="23"/>'
    '</g>'
    '<g fill="{c}">'
    '<path d="M130 17 l6 6 -6 6 -6 -6 z"/>'
    '<circle cx="115" cy="23" r="2.6"/><circle cx="145" cy="23" r="2.6"/>'
    '<path d="M34 23 l-9 -4 0 8 z"/><path d="M226 23 l9 -4 0 8 z"/>'
    '</g></svg>'
).format(c=GOLD)

DIVIDER_ORNAMENT = (
    '<svg class="orn" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 26" '
    'width="150" height="20" role="presentation">'
    '<g fill="{c}">'
    '<path d="M100 4 l7 9 -7 9 -7 -9 z"/>'
    '<path d="M62 8 l5 5 -5 5 -5 -5 z"/>'
    '<path d="M138 8 l5 5 -5 5 -5 -5 z"/>'
    '</g>'
    '<g stroke="{c}" stroke-width="1">'
    '<line x1="24" y1="13" x2="52" y2="13"/>'
    '<line x1="148" y1="13" x2="176" y2="13"/>'
    '</g></svg>'
).format(c=GOLD)

# ---- CSS --------------------------------------------------------------------
CSS = """/* Chekhov -- Five Stories. Kept deliberately simple for e-ink readers. */
@page { margin: 0; }

body {
  margin: 0 5%;
  padding: 0;
  font-family: serif;
  line-height: 1.5;
  text-align: justify;
  widows: 2;
  orphans: 2;
}

h1, h2, p, div { -webkit-hyphens: auto; hyphens: auto; }

p {
  margin: 0;
  text-indent: 1.3em;
}
/* first paragraph of a section is not indented */
p.first, p.nofirst, .after-orn + p, .chapline p:first-child {
  text-indent: 0;
}
p.first { text-indent: 0; }

/* ---------- chapter opening ---------- */
.chapter-head {
  text-align: center;
  margin: 2.4em 0 1.6em 0;
  page-break-before: always;
}
.chap-label {
  font-size: 0.8em;
  letter-spacing: 0.35em;
  text-transform: uppercase;
  color: #7a6428;
  margin: 0 0 0.6em 0;
  text-indent: 0;
}
h1.chap-title {
  font-size: 1.9em;
  font-weight: normal;
  line-height: 1.2;
  margin: 0.1em 0 0.5em 0;
}
.epigraph {
  font-style: italic;
  font-size: 0.95em;
  color: #555;
  margin: 0.4em auto 1.1em auto;
  max-width: 22em;
  text-indent: 0;
}
.orn { display: block; margin: 0.7em auto; }
.orn-wrap { text-align: center; margin: 1.1em 0; }

/* scene / section break */
.scene-break { text-align: center; margin: 1.6em 0; }

/* drop cap */
.dropcap {
  float: left;
  font-size: 3.1em;
  line-height: 0.76;
  padding: 0.02em 0.09em 0 0;
  font-weight: bold;
  color: #1c3a38;
}

/* ---------- title page ---------- */
.title-page { text-align: center; page-break-after: always; }
.tp-space { height: 22%; }
.tp-author {
  font-size: 1.3em; letter-spacing: 0.25em; text-transform: uppercase;
  color: #7a6428; margin: 0; text-indent: 0;
}
.tp-title {
  font-size: 3.1em; font-weight: bold; margin: 0.5em 0 0.2em 0;
  line-height: 1.1; text-indent: 0;
}
.tp-sub { font-style: italic; font-size: 1.15em; color: #555; margin: 0.2em 0 0 0; text-indent: 0; }

/* ---------- contents ---------- */
.toc-title { text-align: center; font-size: 1.7em; font-weight: normal;
  margin: 1.6em 0 0.4em 0; }
nav ol, .toc ol { list-style: none; margin: 0; padding: 0; }
nav li, .toc li { margin: 0.9em 0; text-align: center; text-indent: 0; }
.toc a { text-decoration: none; color: #1c3a38; font-size: 1.2em; }
.toc .toc-year { display: block; font-style: italic; font-size: 0.85em; color: #888; }

/* ---------- colophon ---------- */
.colophon { text-align: center; page-break-before: always; font-size: 0.95em; color: #444; }
.colophon p { text-indent: 0; margin: 0.8em 0; }
.colophon .small { font-size: 0.85em; color: #777; }
"""

# ---- helpers ----------------------------------------------------------------

def esc(s):
    return html.escape(s, quote=False)

XHTML_HEAD = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<!DOCTYPE html>\n'
    '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
    'lang="en" xml:lang="en">\n<head>\n<meta charset="utf-8"/>\n'
    '<title>{title}</title>\n'
    '<meta name="viewport" content="width=device-width"/>\n'
    '<link rel="stylesheet" type="text/css" href="{css}"/>\n</head>\n<body{bodyattr}>\n'
)


def page(title, body, css="../styles/style.css", bodyattr=""):
    return XHTML_HEAD.format(title=esc(title), css=css, bodyattr=bodyattr) + body + "\n</body>\n</html>\n"


def render_chapter(idx, story):
    blocks = STORIES_DATA[story["key"]]
    parts = []
    parts.append('<section epub:type="chapter">')
    parts.append('<div class="chapter-head">')
    parts.append(f'<p class="chap-label">Story {ROMAN[idx]}</p>')
    parts.append(f'<h1 class="chap-title">{esc(story["key"])}</h1>')
    parts.append(f'<p class="epigraph">{esc(story["epigraph"])}</p>')
    parts.append(f'<div class="orn-wrap">{CHAPTER_ORNAMENT}</div>')
    parts.append('</div>')

    first_para_done = False
    for kind, text in blocks:
        if kind == "divider":
            parts.append(f'<div class="scene-break">{DIVIDER_ORNAMENT}</div>')
            first_para_done = False  # first para after a break: no indent, no dropcap
            continue
        text = esc(text)
        if not first_para_done:
            # drop cap on the very first paragraph of the whole story
            if idx_first_para(parts):
                m = re.match(r'([\"“\'‘]?)([A-Za-z])(.*)', text, re.S)
                if m:
                    lead, letter, rest = m.groups()
                    text = f'{lead}<span class="dropcap">{letter}</span>{rest}'
            parts.append(f'<p class="first">{text}</p>')
            first_para_done = True
        else:
            parts.append(f'<p>{text}</p>')
    parts.append('</section>')
    return page(story["key"], "\n".join(parts))


# track whether we've emitted the story's very first paragraph (for dropcap)
_dropcap_state = {}

def idx_first_para(parts):
    # dropcap only once per chapter: true if no <p class="first"> emitted yet
    return not any('class="first"' in p for p in parts)


# ---- title / contents / colophon -------------------------------------------

def title_page():
    body = (
        '<div class="title-page">\n'
        '<div class="tp-space"></div>\n'
        f'<p class="tp-author">{esc(AUTHOR)}</p>\n'
        f'<div class="orn-wrap">{CHAPTER_ORNAMENT}</div>\n'
        f'<p class="tp-title">{esc(TITLE)}</p>\n'
        '<p class="tp-sub">Selected Short Fiction</p>\n'
        f'<div class="orn-wrap" style="margin-top:2em">{DIVIDER_ORNAMENT}</div>\n'
        '</div>'
    )
    return page(TITLE, body)


def contents_page():
    items = []
    for i, s in enumerate(STORIES):
        items.append(
            f'<li><a href="ch{i+1}.xhtml">{esc(s["key"])}'
            f'<span class="toc-year">{esc(s["year"])}</span></a></li>'
        )
    # Heading + ornament live OUTSIDE <nav> so the toc nav keeps its strict
    # content model (heading? + ol), which epubcheck enforces.
    body = (
        '<div class="toc">\n'
        '<h1 class="toc-title">Contents</h1>\n'
        f'<div class="orn-wrap">{DIVIDER_ORNAMENT}</div>\n'
        '<nav epub:type="toc" id="toc">\n'
        '<ol>\n' + "\n".join(items) + '\n</ol>\n'
        '</nav>\n'
        '</div>'
    )
    return page("Contents", body)


def colophon_page():
    body = (
        '<div class="colophon">\n'
        f'<div class="orn-wrap">{CHAPTER_ORNAMENT}</div>\n'
        f'<p><strong>{esc(TITLE)}</strong><br/>{esc(AUTHOR)} (1860–1904)</p>\n'
        '<p>Five stories, chosen for a first acquaintance with Chekhov: the ache of '
        '<em>The Lady with the Dog</em>, the cold arithmetic of <em>The Bet</em>, the '
        'unease of <em>Gooseberries</em>, the comic dread of <em>The Death of a '
        'Government Clerk</em>, and the small heartbreak of <em>Vanka</em>.</p>\n'
        '<p class="small">English translations in the public domain. '
        '“The Lady with the Dog,” “Gooseberries,” and “The Death of a Government Clerk” '
        'are from the Constance Garnett editions (The Tales of Chekhov). '
        '“The Bet” and “Vanka” are from <em>Best Russian Short Stories</em> (1917). '
        'Texts transcribed by Wikisource.</p>\n'
        f'<div class="orn-wrap">{DIVIDER_ORNAMENT}</div>\n'
        '<p class="small">Edition prepared 2026.</p>\n'
        '</div>'
    )
    return page("About this edition", body)


def cover_page():
    body = (
        '<div style="text-align:center; margin:0; padding:0;">\n'
        '<img src="../images/cover.png" alt="Five Stories by Anton Chekhov" '
        'style="max-width:100%; height:100%;"/>\n'
        '</div>'
    )
    return page("Cover", body, bodyattr=' class="cover"')


# ---- OPF / NCX --------------------------------------------------------------

def content_opf():
    manifest = [
        '<item id="css" href="styles/style.css" media-type="text/css"/>',
        '<item id="cover-image" href="images/cover.png" media-type="image/png" properties="cover-image"/>',
        '<item id="cover" href="text/cover.xhtml" media-type="application/xhtml+xml"/>',
        '<item id="title" href="text/title.xhtml" media-type="application/xhtml+xml" properties="svg"/>',
        '<item id="nav" href="text/nav.xhtml" media-type="application/xhtml+xml" properties="nav svg"/>',
        '<item id="colophon" href="text/colophon.xhtml" media-type="application/xhtml+xml" properties="svg"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
    ]
    spine = [
        '<itemref idref="cover" linear="yes"/>',
        '<itemref idref="title"/>',
        '<itemref idref="nav"/>',
    ]
    for i in range(len(STORIES)):
        manifest.append(
            f'<item id="ch{i+1}" href="text/ch{i+1}.xhtml" '
            f'media-type="application/xhtml+xml" properties="svg"/>')
        spine.append(f'<itemref idref="ch{i+1}"/>')
    spine.append('<itemref idref="colophon"/>')

    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
        'unique-identifier="bookid" xml:lang="en">\n'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>\n'
        f'<dc:title>{esc(TITLE)}</dc:title>\n'
        f'<dc:creator id="author">{esc(AUTHOR)}</dc:creator>\n'
        '<meta refines="#author" property="role" scheme="marc:relators">aut</meta>\n'
        '<dc:language>en</dc:language>\n'
        '<dc:date>2026-01-01</dc:date>\n'
        '<dc:publisher>Public Domain</dc:publisher>\n'
        '<dc:subject>Short stories, Russian</dc:subject>\n'
        '<dc:description>Five selected short stories by Anton Chekhov.</dc:description>\n'
        '<meta property="dcterms:modified">2026-01-01T00:00:00Z</meta>\n'
        '<meta name="cover" content="cover-image"/>\n'
        '</metadata>\n'
        '<manifest>\n' + "\n".join(manifest) + '\n</manifest>\n'
        '<spine toc="ncx">\n' + "\n".join(spine) + '\n</spine>\n'
        '<guide>\n'
        '<reference type="cover" title="Cover" href="text/cover.xhtml"/>\n'
        '<reference type="toc" title="Contents" href="text/nav.xhtml"/>\n'
        '</guide>\n'
        '</package>\n'
    )


def toc_ncx():
    navpoints = []
    order = 1
    def np(label, src):
        nonlocal order
        s = (f'<navPoint id="np{order}" playOrder="{order}">'
             f'<navLabel><text>{esc(label)}</text></navLabel>'
             f'<content src="{src}"/></navPoint>')
        order += 1
        return s
    navpoints.append(np("Title Page", "text/title.xhtml"))
    navpoints.append(np("Contents", "text/nav.xhtml"))
    for i, s in enumerate(STORIES):
        navpoints.append(np(s["key"], f"text/ch{i+1}.xhtml"))
    navpoints.append(np("About this edition", "text/colophon.xhtml"))
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
        '<head>\n'
        f'<meta name="dtb:uid" content="{BOOK_ID}"/>\n'
        '<meta name="dtb:depth" content="1"/>\n'
        '<meta name="dtb:totalPageCount" content="0"/>\n'
        '<meta name="dtb:maxPageNumber" content="0"/>\n'
        '</head>\n'
        f'<docTitle><text>{esc(TITLE)}</text></docTitle>\n'
        f'<docAuthor><text>{esc(AUTHOR)}</text></docAuthor>\n'
        '<navMap>\n' + "\n".join(navpoints) + '\n</navMap>\n'
        '</ncx>\n'
    )


# ---- write everything -------------------------------------------------------

def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    global STORIES_DATA
    STORIES_DATA = json.load(open(os.path.join(HERE, "stories.json"), encoding="utf-8"))

    # fresh build dir (keep cover if already rendered by make_cover)
    if os.path.exists(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(os.path.join(OEBPS, "text"), exist_ok=True)
    os.makedirs(os.path.join(OEBPS, "styles"), exist_ok=True)
    os.makedirs(os.path.join(OEBPS, "images"), exist_ok=True)
    os.makedirs(os.path.join(BUILD, "META-INF"), exist_ok=True)

    # render cover
    subprocess.check_call(["python3", os.path.join(HERE, "make_cover.py")], cwd=HERE)

    # mimetype + container
    write(os.path.join(BUILD, "mimetype"), "application/epub+zip")
    write(os.path.join(BUILD, "META-INF", "container.xml"),
          '<?xml version="1.0" encoding="utf-8"?>\n'
          '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
          '<rootfiles>\n<rootfile full-path="OEBPS/content.opf" '
          'media-type="application/oebps-package+xml"/>\n</rootfiles>\n</container>\n')

    write(os.path.join(OEBPS, "styles", "style.css"), CSS)
    write(os.path.join(OEBPS, "text", "cover.xhtml"), cover_page())
    write(os.path.join(OEBPS, "text", "title.xhtml"), title_page())
    write(os.path.join(OEBPS, "text", "nav.xhtml"), contents_page())
    write(os.path.join(OEBPS, "text", "colophon.xhtml"), colophon_page())
    for i, s in enumerate(STORIES):
        write(os.path.join(OEBPS, "text", f"ch{i+1}.xhtml"), render_chapter(i, s))
    write(os.path.join(OEBPS, "content.opf"), content_opf())
    write(os.path.join(OEBPS, "toc.ncx"), toc_ncx())

    # zip: mimetype first (stored), then the rest (deflated)
    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w") as z:
        z.write(os.path.join(BUILD, "mimetype"), "mimetype", compress_type=zipfile.ZIP_STORED)
        for root, _, files in os.walk(BUILD):
            for fn in files:
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, BUILD)
                if rel == "mimetype":
                    continue
                z.write(full, rel, compress_type=zipfile.ZIP_DEFLATED)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
