# Chekhov — Five Stories (EPUB)

A small, hand-built EPUB of five of Anton Chekhov's best short stories, made to
read comfortably on e-ink readers such as the **Kobo Libra**.

**Download:** [`Chekhov-Five-Stories.epub`](./Chekhov-Five-Stories.epub)

## Contents

| # | Story | Year |
|---|-------|------|
| 1 | The Lady with the Dog | 1899 |
| 2 | The Bet | 1889 |
| 3 | Gooseberries | 1898 |
| 4 | The Death of a Government Clerk | 1883 |
| 5 | Vanka | 1886 |

## Features

- Original cover art and a matching gold-on-teal design language.
- Decorative fleurons at each chapter opening and as scene/section breaks.
- Drop caps, justified text, a linked table of contents.
- EPUB 3 with an EPUB 2 (`toc.ncx`) fallback — passes `epubcheck` cleanly and
  loads well on Kobo, Kindle (via conversion), Apple Books, and Calibre.

## Sources & licensing

All translations are in the **public domain**:

- *The Lady with the Dog*, *Gooseberries*, and *The Death of a Government Clerk*
  — Constance Garnett (The Tales of Chekhov).
- *The Bet* and *Vanka* — from *Best Russian Short Stories* (1917).

Texts transcribed by Wikisource.

## Building it yourself

```sh
pip install Pillow
python3 build.py
```

`build.py` renders the cover (`make_cover.py`), writes all EPUB parts, and zips
`Chekhov-Five-Stories.epub`. Story text lives in `stories.json`.

## Getting it onto a Kobo

Plug the Kobo in via USB and copy `Chekhov-Five-Stories.epub` into the root of
the device (or any folder). Eject; the Kobo will import it into your library.
