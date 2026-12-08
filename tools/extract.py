"""Extract clean page content from the GoDaddy export into content/<slug>.json.

Run once: python3 -I tools/extract.py
Each output file: {path, title, meta, h1, blocks:[{t, html}]} where t is h1-h4, p, li, cta.
"""
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = Path(__file__).resolve().parent.parent
EXPORT = ROOT / "_backup" / "godaddy-export-2026-12-08.json"
OUT = ROOT / "content"

KEEP_INLINE = {"a", "strong", "b", "em", "i", "br"}
SKIP_TEXT = ("This website uses cookies", "Accept", "© 2026 MyFixMan Ltd")


def clean_href(href):
    if not href:
        return None
    href = href.strip()
    href = re.sub(r"^https?://(www\.)?myfixman\.co\.uk", "", href)
    if href in ("", "#"):
        return None
    return href or "/"


def inline_html(el):
    """Render an element's children keeping only simple inline tags."""
    out = []
    for c in el.children:
        if isinstance(c, NavigableString):
            out.append(escape(str(c)))
        elif isinstance(c, Tag):
            name = c.name.lower()
            if name in ("script", "style", "svg", "button", "img"):
                continue
            inner = inline_html(c)
            if name == "a":
                href = clean_href(c.get("href"))
                if href and inner.strip():
                    out.append(f'<a href="{escape(href, True)}">{inner}</a>')
                else:
                    out.append(inner)
            elif name in ("strong", "b"):
                out.append(f"<strong>{inner}</strong>" if inner.strip() else inner)
            elif name in ("em", "i"):
                out.append(f"<em>{inner}</em>" if inner.strip() else inner)
            elif name == "br":
                out.append("<br>")
            else:
                out.append(inner)
    return "".join(out)


def escape(s, quote=False):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if quote:
        s = s.replace('"', "&quot;")
    return s


def norm(html):
    html = re.sub(r"\s+", " ", html).strip()
    html = re.sub(r"(<br>\s*)+$", "", html)
    return html


def extract(page):
    soup = BeautifulSoup(page["html"], "lxml")
    for bad in soup.select("script, style, noscript, iframe, nav, svg"):
        bad.decompose()
    h1s = soup.find_all("h1")
    h1s = [h for h in h1s if "cookies" not in h.get_text()]
    if not h1s:
        return None
    start = h1s[0]
    blocks = []
    seen = set()
    for el in [start] + start.find_all_next(["h1", "h2", "h3", "h4", "h5", "p", "li", "a", "button"]):
        txt = el.get_text(" ", strip=True)
        if not txt:
            continue
        if any(t in txt for t in SKIP_TEXT[2:]):
            break  # footer reached
        if txt.startswith(SKIP_TEXT[0]):
            continue
        name = el.name.lower()
        # skip elements nested inside an already-captured block element
        anc = el.find_parent(["p", "li", "h1", "h2", "h3", "h4", "h5"])
        if anc is not None and id(anc) in seen:
            continue
        if name == "li" and el.find(["p", "li"]):
            continue
        if name == "a":
            # standalone link (button-style CTA) not inside a captured block
            href = clean_href(el.get("href"))
            if href and el.find_parent(["p", "li", "h1", "h2", "h3", "h4"]) is None:
                blocks.append({"t": "cta", "href": href, "text": txt})
                seen.add(id(el))
            continue
        if name == "button":
            # FAQ accordion question
            if len(txt) > 8 and txt.endswith("?"):
                blocks.append({"t": "h3", "html": escape(txt)})
                seen.add(id(el))
            continue
        t = {"h5": "h4"}.get(name, name)
        html = norm(inline_html(el))
        if not html:
            continue
        if blocks and blocks[-1].get("html") == html:
            continue
        blocks.append({"t": t, "html": html})
        seen.add(id(el))
    q = lambda s: soup.select_one(s)
    return {
        "path": page["path"],
        "title": page["title"],
        "meta": page["meta"],
        "h1": h1s[0].get_text(" ", strip=True),
        "blocks": blocks,
    }


def main():
    pages = json.load(open(EXPORT))["pages"]
    OUT.mkdir(exist_ok=True)
    done = set()
    for p in pages:
        if p["path"] in done or p["path"] in ("/ols/products",):
            continue
        done.add(p["path"])
        data = extract(p)
        if not data:
            print("NO H1", p["path"], file=sys.stderr)
            continue
        slug = "index" if p["path"] == "/" else p["path"].strip("/")
        (OUT / f"{slug}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
        print(p["path"], len(data["blocks"]))


if __name__ == "__main__":
    main()
