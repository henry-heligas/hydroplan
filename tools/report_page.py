"""Turn a run's report.html into a shareable page with a validation note at the top.

    uv run python tools/report_page.py out/sdtj --title "San Diego–Tijuana Flood Screen" \\
        --heading "San Diego–Tijuana flood screening" --note docs/notes/sdtj_note.html --out page.html

The output is a page body (title, style and content, no html/head/body tags) suited to publishing as
a web page: the report's own theme-aware styles are kept, the side gutter clears phone safe areas, and
the note (an HTML fragment of <li> items) is shown in a highlighted "Read this first" box above the
summary tiles.
"""

from __future__ import annotations

import argparse
import re

NOTE_CSS = """
.validation { background:var(--callout); border:1px solid var(--line); border-left:4px solid var(--warning); border-radius:8px;
  padding:12px 16px; margin:0 0 24px; }
.validation h2 { margin:0 0 6px; font-size:16px; }
.validation ul { margin:6px 0 0; padding-left:18px; display:grid; gap:4px; }
.validation p { margin:0; color:var(--ink2); }
.validation strong { color:var(--ink); }
a:focus-visible { outline:2px solid var(--info); outline-offset:2px; }
"""


def build(report_html: str, title: str, heading: str | None, note_items: str, intro: str) -> str:
    style = re.search(r"<style>(.*?)</style>", report_html, re.S).group(1)
    main = re.search(r"<main>(.*?)</main>", report_html, re.S).group(1)
    style = style.replace(
        "main { max-width:1080px; margin:0 auto; padding:24px 16px 64px; }",
        "main { max-width:1080px; margin:0 auto; padding-block:24px 64px; "
        "padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); }")
    style = style.replace("figure { margin:0; background:#fcfcfb;", "figure { margin:0; background:var(--fig);")
    light, dark = "--fig:#fcfcfb; --callout:#fff7e6;", "--fig:#fcfcfb; --callout:#2a2312;"
    style = style.replace("--info:#2a78d6; color-scheme: light; }", f"--info:#2a78d6; {light} color-scheme: light; }}", 1)
    style = style.replace("--critical:#e66767; color-scheme: dark; }", f"--critical:#e66767; {dark} color-scheme: dark; }}")
    if style.count("--callout") != 3:
        raise SystemExit("report styles not recognised; update tools/report_page.py to match report.py")
    note = (f'<section class="validation" aria-label="Validation summary"><h2>Read this first: what has been checked</h2>'
            f"<p>{intro}</p><ul>{note_items}</ul></section>")
    main = main.replace('<div class="tiles">', note + '<div class="tiles">', 1)
    if heading:
        main = re.sub(r"<h1>.*?</h1>", f"<h1>{heading}</h1>", main, count=1, flags=re.S)
    return (f'<title>{title}</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
            f"<style>{style}{NOTE_CSS}</style>\n<main>{main}</main>\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("--title", required=True)
    ap.add_argument("--heading")
    ap.add_argument("--note", required=True, help="file with the note's <li> items")
    ap.add_argument("--intro", default="This run was calibrated and tested against independent flood maps.")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(f"{a.run}/report.html", encoding="utf-8") as fh:
        report = fh.read()
    with open(a.note, encoding="utf-8") as fh:
        items = fh.read()
    page = build(report, a.title, a.heading, items, a.intro)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"{len(page):,} bytes -> {a.out}")


if __name__ == "__main__":
    main()
