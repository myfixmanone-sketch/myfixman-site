"""Build the MyFixMan static site from content/*.json into dist/.

Usage:
  python3 -I tools/build.py            # production build (indexable)
  STAGING=1 python3 -I tools/build.py  # staging build (noindex everywhere)
"""
import html
import json
from urllib.parse import quote
import os
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
DIST = ROOT / "dist"
STAGING = os.environ.get("STAGING") == "1"
SITE = "https://myfixman.co.uk"
PHONE = "07446 464688"
TEL = "+447446464688"
WA = "https://wa.me/447446464688"

# Title overrides found during the 8 Dec 2026 export review.
TITLE_FIX = {
    # "Same-Day" is a guaranteed-availability claim the owner has not approved.
    "/trusted-handyman": "Handyman London | Home Repairs & Odd Jobs | MyFixMan",
}

# Real job photos (owner's own) by page.
PHOTOS = {
    "/painting-and-decorating": "painting-decorating-chelsea-kensington-london-myfixman.jpg",
    "/plastering": "plastering-wall-repairs-london-myfixman.jpg",
    "/flooring": "flooring-fitting-repairs-london-myfixman.jpg",
    "/bathroom-renovation": "bathroom-renovation-repairs-london-myfixman.jpg",
    "/kitchen-renovation": "kitchen-renovation-fitting-london-myfixman.jpg",
    "/trusted-handyman": "tv-mounting-shelving-london-myfixman.jpg",
    "/multiple-home-repairs": "handyman-several-repairs-one-visit-london-myfixman.jpg",
    "/landlord-maintenance": "landlord-maintenance-end-of-tenancy-london-myfixman.jpg",
    "/end-of-tenancy-repairs": "landlord-maintenance-end-of-tenancy-london-myfixman.jpg",
}
PHOTO_ALT = {
    "painting-decorating-chelsea-kensington-london-myfixman.jpg": "Painting and decorating work by MyFixMan in London",
    "plastering-wall-repairs-london-myfixman.jpg": "Plastering and wall repair work by MyFixMan",
    "flooring-fitting-repairs-london-myfixman.jpg": "Flooring fitted by MyFixMan",
    "bathroom-renovation-repairs-london-myfixman.jpg": "Bathroom renovation work by MyFixMan",
    "kitchen-renovation-fitting-london-myfixman.jpg": "Kitchen fitting work by MyFixMan",
    "tv-mounting-shelving-london-myfixman.jpg": "TV mounting and shelving by MyFixMan",
    "handyman-several-repairs-one-visit-london-myfixman.jpg": "MyFixMan handyman work on several repairs",
    "landlord-maintenance-end-of-tenancy-london-myfixman.jpg": "Repairs between tenancies by MyFixMan",
}

NAV = [
    ("Services", [
        ("Handyman", "/trusted-handyman"), ("Plumbing", "/plumbing"), ("Electrical", "/electrical"),
        ("Painting & Decorating", "/painting-and-decorating"), ("Plastering", "/plastering"),
        ("Flooring", "/flooring"), ("Bathroom Renovation", "/bathroom-renovation"),
        ("Kitchen Renovation", "/kitchen-renovation"), ("Property Maintenance", "/property-maintenance"),
        ("Property Refurbishment", "/property-refurbishment"), ("General Building Repairs", "/general-building-repairs"),
    ]),
    ("Landlords", [
        ("Landlord Maintenance", "/landlord-maintenance"), ("End of Tenancy Repairs", "/end-of-tenancy-repairs"),
        ("Overseas Property Owners", "/overseas-property-owners"), ("Several Repairs, One Contact", "/multiple-home-repairs"),
    ]),
    ("Areas", [
        ("Chelsea", "/chelsea-home-services"), ("Kensington", "/kensington-property-care"),
        ("Belgravia & Knightsbridge", "/belgravia-handyman"), ("Mayfair", "/mayfair-property-repairs"),
        ("Westminster & Pimlico", "/westminster-and-pimlico"), ("Notting Hill & Holland Park", "/notting-hill-handyman"),
        ("Fulham", "/fulham-property-repairs"), ("Battersea", "/home-repairs-battersea"),
        ("Wandsworth", "/home-repairs-wandsworth"), ("Putney", "/property-services-putney"),
        ("Wimbledon", "/wimbledon-handyman"), ("Richmond", "/richmond-property-service"),
    ]),
    # Price guides: the daily price-page task appends ("<label>", "/<slug>") here.
    ("Prices", [
        ("Handyman cost in London", "/handyman-cost-london"),
        ("Plumber cost in London", "/plumber-cost-london"),
        ("Electrician cost in London", "/electrician-cost-london"),
        ("Painter cost in London", "/painter-cost-london"),
        ("End of tenancy repair costs", "/end-tenancy-repair-cost"),
        ("Bathroom refit cost in London", "/bathroom-refit-cost"),
        ("Ceiling repair cost after a leak", "/ceiling-repair-cost"),
        ("Plastering cost in London", "/plastering-cost-london"),
        ("Kitchen fitting cost in London", "/kitchen-fitting-cost"),
        ("Flooring cost in London", "/flooring-cost-london"),
        ("Door fitting cost in London", "/door-fitting-cost"),
        ("Bath and shower reseal cost", "/bath-reseal-cost"),
        ("Sash window repair cost", "/sash-window-repair-cost"),
        ("Curtain and blind fitting cost", "/curtain-blind-cost"),
        ("Shelf and picture hanging cost", "/shelf-picture-cost"),
        ("Flat pack assembly cost", "/flat-pack-cost"),
        ("Mould removal cost in London", "/mould-repair-cost"),
        ("Landlord maintenance costs", "/landlord-maintenance-cost"),
        ("Tiling cost in London", "/tiling-cost-london"),
        ("Skirting board cost in London", "/skirting-board-cost"),
        ("Coving and cornice repair cost", "/coving-cornice-cost"),
        ("Loft boarding cost in London", "/loft-boarding-cost"),
        ("Wallpapering cost in London", "/wallpapering-cost"),
        ("Lock change cost in London", "/lock-change-cost"),
        ("Shower installation cost", "/shower-install-cost"),
        ("Radiator replacement cost", "/radiator-cost-london"),
        ("Stud wall cost in London", "/stud-wall-cost"),
        ("Floor sanding cost in London", "/floor-sanding-cost"),
        ("Toilet replacement cost", "/toilet-replacement-cost"),
        ("Exterior painting cost", "/exterior-painting-cost"),
        ("Underfloor heating cost", "/underfloor-heating-cost"),
        ("Appliance installation cost", "/appliance-install-cost"),
        ("Bath replacement cost", "/bath-replacement-cost"),
        ("Rewiring cost in London", "/rewire-cost-london"),
        ("Fuse box replacement cost", "/fuse-box-cost-london"),
        ("Kitchen worktop cost", "/kitchen-worktop-cost"),
        ("Kitchen cabinet painting", "/kitchen-respray-cost"),
        ("Basin and vanity unit cost", "/basin-vanity-cost"),
        ("EICR cost in London", "/eicr-cost-london"),
        ("Wall panelling cost in London", "/wall-panelling-cost"),
        ("Outside tap cost in London", "/outside-tap-cost"),
        ("Artex removal cost in London", "/artex-removal-cost"),
        ("Leak detection cost in London", "/leak-detection-cost"),
        ("Fence repair cost in London", "/fence-repair-cost"),
        ("Drain unblocking cost", "/drain-unblocking-cost"),
        ("Flat refurbishment cost", "/flat-refurbishment-cost"),
        ("Soundproofing cost in London", "/soundproofing-cost"),
        ("Chandelier fitting cost", "/chandelier-fitting-cost"),
        ("Wet room cost in London", "/wet-room-cost"),
        ("Staircase repair cost", "/staircase-repair-cost"),
        ("Repointing cost", "/repointing-cost"),
        ("Window repair cost in London", "/window-repair-cost"),
        ("Gutter repair cost in London", "/gutter-repair-cost"),
        ("Garden lighting cost in London", "/garden-lighting-cost"),
        ("Storage heater cost in London", "/storage-heater-cost"),
        ("Stopcock replacement cost", "/stopcock-replacement-cost"),
        ("Immersion heater cost", "/immersion-heater-cost"),
        ("Water softener cost", "/water-softener-cost"),
        ("Doorbell fitting cost", "/doorbell-install-cost"),
        ("Ceiling fan fitting cost", "/ceiling-fan-cost"),
        ("Electric radiator fitting cost", "/electric-radiator-cost"),
        ("Carpenter cost in London", "/carpenter-cost-london"),
        ("Grab rail fitting cost", "/grab-rail-cost"),
        ("Cooker hood fitting cost", "/cooker-hood-cost"),
        ("Cold water tank cost", "/cold-water-tank-cost"),
        ("Kitchen door replacement cost", "/kitchen-door-cost"),
        ("Downlight installation cost", "/downlight-install-cost"),
        ("Socket installation cost", "/socket-install-cost"),
        ("Boiling water tap fitting cost", "/boiling-tap-cost"),
        ("Decking repair cost", "/decking-repair-cost"),
        ("Shower tray replacement cost", "/shower-tray-cost"),
        ("Render repair cost", "/render-repair-cost"),
        ("Fireplace opening cost", "/fireplace-cost-london"),
        ("Gate repair cost", "/gate-repair-cost"),
        ("Cat flap fitting cost", "/cat-flap-cost"),
        ("Patio door repair cost", "/patio-door-repair-cost"),
        ("Tap replacement cost", "/tap-replacement-cost"),
        ("Floorboard repair cost", "/floorboard-repair-cost"),
        ("Hallway and stairs painting cost", "/hallway-painting-cost"),
        ("Front door painting cost", "/front-door-painting-cost"),
        ("Parquet repair cost", "/parquet-repair-cost"),
        ("TV mounting cost", "/tv-mounting-cost"),
        ("Wardrobe repair cost", "/wardrobe-repair-cost"),
        ("Patio repair cost", "/patio-repair-cost"),
        ("Garden wall repair cost", "/garden-wall-repair-cost"),
        ("Kitchen sink cost", "/kitchen-sink-cost"),
        ("Shower pump cost", "/shower-pump-cost"),
        ("PAT testing cost", "/pat-testing-cost"),
        ("Extractor fan cost", "/extractor-fan-cost"),
        ("Induction hob cost", "/induction-hob-cost"),
        ("Shower screen cost", "/shower-screen-cost"),
        ("Electrical fault finding cost", "/electrical-fault-cost"),
        ("Heated towel rail cost", "/towel-rail-cost"),
        ("Smoke alarm fitting cost", "/smoke-alarm-cost"),
        ("Key safe fitting cost", "/key-safe-cost"),
    ]),
    ("Guides", [
        ("All repair jobs", "/repair-jobs"), ("Ceiling water leak", "/ceiling-water-leak"), ("Leak under kitchen sink", "/leak-under-kitchen-sink"),
        ("Dripping tap", "/dripping-tap"), ("Toilet keeps running", "/toilet-keeps-running"),
        ("Shower sealant leaking", "/shower-sealant-leaking"), ("Black mould in bathroom", "/black-mould-in-bathroom"),
        ("Door not closing", "/door-not-closing"), ("Sash window stuck", "/sash-window-stuck"),
        ("Socket stopped working", "/socket-stopped-working"),
    ]),
]

CSS = """
:root{--navy:#0B1B4D;--orange:#F26B1D;--orange-btn:#C94F12;--green-btn:#1B7A45;--ink:#14213D;--muted:#4A5578;--line:#E3E7F1;--soft:#F5F7FC}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:var(--ink);line-height:1.6;font-size:17px;background:#fff}
a{color:var(--navy)}img{max-width:100%;height:auto;display:block}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
.topbar{background:var(--navy);color:#fff;font-size:14px;text-align:center;padding:7px 12px}
.topbar a{color:#fff;text-decoration:none;font-weight:700}
header.site{border-bottom:1px solid var(--line);background:#fff;position:sticky;top:0;z-index:50}
.hdr{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:66px}
.logo{font-weight:800;font-size:24px;color:var(--navy);text-decoration:none;letter-spacing:-.5px}.logo b{color:var(--orange)}
nav.main{display:flex;gap:4px;align-items:center}
nav.main details{position:relative}
nav.main summary{list-style:none;cursor:pointer;padding:10px 12px;font-weight:600;border-radius:8px}
nav.main summary::-webkit-details-marker{display:none}
nav.main summary:after{content:" ▾";font-size:12px;color:var(--muted)}
nav.main details[open] summary{background:var(--soft)}
nav.main .menu{position:absolute;top:44px;left:0;background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 12px 30px rgba(11,27,77,.12);padding:8px;min-width:260px;z-index:60}
nav.main .menu a{display:block;padding:8px 12px;text-decoration:none;border-radius:8px;color:var(--ink)}
nav.main .menu a:hover{background:var(--soft)}
.btn{display:inline-block;background:var(--orange-btn);color:#fff!important;text-decoration:none;font-weight:800;border-radius:999px;padding:13px 22px;border:0;cursor:pointer}
.btn.ghost{background:#fff;color:var(--navy)!important;border:2px solid var(--navy)}
.btn.wa{background:var(--green-btn)}
.hdr .actions{display:flex;gap:10px;align-items:center}
.hdr .tel{font-weight:800;color:var(--navy);text-decoration:none;white-space:nowrap}
.hero{background:linear-gradient(135deg,var(--navy),#16307a);color:#fff;padding:56px 0 48px}
.hero h1{font-size:clamp(30px,5vw,46px);line-height:1.12;margin:0 0 14px;letter-spacing:-.5px}
.hero p{font-size:19px;max-width:720px;color:#DCE3F7;margin:0 0 22px}
.hero .ctas{display:flex;gap:12px;flex-wrap:wrap}
.sr{position:absolute;left:-9999px}
.jobbox{display:flex;gap:10px;flex-wrap:wrap;background:#fff;border-radius:18px;padding:10px;max-width:720px;box-shadow:0 10px 30px rgba(0,0,0,.18)}
.jobbox input{flex:1 1 260px;border:0;font:inherit;font-size:18px;padding:12px 10px;color:var(--navy);min-width:0}
.jobbox input:focus{outline:2px solid var(--orange);border-radius:10px}
.jobbox .btn{flex:0 0 auto}
.card .jobbox{box-shadow:none;border:1.5px solid var(--line)}
.popular{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 0;max-width:760px}
.popular a{font-size:14px;padding:7px 13px;border-radius:999px;text-decoration:none;font-weight:600;background:rgba(255,255,255,.12);color:#fff;border:1px solid rgba(255,255,255,.35)}
.card .popular a{background:#fff;color:var(--navy);border:1px solid var(--line)}
.hero .small{font-size:15px;margin:14px 0 0;color:#C9D2EE}
.hero .small a{color:#fff}
.trust{display:flex;flex-wrap:wrap;gap:8px 22px;margin-top:22px;font-size:14px;color:#C9D2EE}
main .content{padding:36px 0 56px}
.content h1{font-size:clamp(28px,4.4vw,40px);line-height:1.15;color:var(--navy);margin:0 0 18px}
.content h2{font-size:28px;line-height:1.2;color:var(--navy);margin:36px 0 12px}
.content h3{font-size:21px;line-height:1.3;color:var(--navy);margin:26px 0 8px}
.content h4{font-size:19px;line-height:1.3;color:var(--navy);margin:28px 0 8px}
.content p{margin:0 0 14px;max-width:760px}
.content ul{max-width:760px;padding-left:22px}
.content .cta{margin:20px 0 26px}
.photo{border-radius:16px;overflow:hidden;margin:6px 0 26px;max-width:480px}
.card{background:var(--soft);border:1px solid var(--line);border-radius:18px;padding:22px;margin:34px 0;max-width:760px}
.card h2{margin-top:0}
footer.site{background:var(--navy);color:#C9D2EE;font-size:15px;padding:40px 0 96px}
footer.site a{color:#fff;text-decoration:none}
footer.site .cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:22px}
footer.site h4{color:#fff;margin:0 0 8px;font-size:15px}
footer.site ul{list-style:none;padding:0;margin:0}footer.site li{margin:4px 0}
.mbar{display:none}
.mobnav{display:none;border-top:1px solid var(--line)}
.mobnav details{border-bottom:1px solid var(--line)}
.mobnav summary{padding:12px 20px;font-weight:700;cursor:pointer}
.mobnav a{display:block;padding:8px 32px;text-decoration:none;color:var(--ink)}
@media (max-width:860px){
 nav.main{display:none}.hdr .tel{display:none}
 .mbar{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:70;background:#fff;border-top:1px solid var(--line);padding:8px;gap:8px;box-shadow:0 -6px 20px rgba(11,27,77,.08)}
 .mbar a{flex:1;text-align:center;padding:12px 6px;border-radius:12px;font-weight:800;text-decoration:none;font-size:15px}
 .mbar .call{background:var(--soft);color:var(--navy)}.mbar .wa{background:var(--green-btn);color:#fff}.mbar .post{background:var(--orange-btn);color:#fff}
 .mobnav{display:block}
 .jobbox .btn{flex:1 1 100%}
 header.site{position:static}
 .mobnav details details summary{padding-left:32px;font-weight:600}
 .mobnav details details a{padding-left:48px}
}
"""


def esc(s):
    return html.escape(s, quote=True)


def page_url(path):
    return SITE + ("/" if path == "/" else path)


def jsonld():
    data = {
        "@context": "https://schema.org",
        "@type": "HomeAndConstructionBusiness",
        "@id": SITE + "/#business",
        "name": "MyFixMan",
        "legalName": "MyFixMan Ltd",
        "url": SITE + "/",
        "telephone": TEL,
        "email": "myfixmanone@gmail.com",
        "slogan": "One call. Every trade. Everything fixed.",
        "description": "London multi-trade property repairs: handyman, plumbing, electrical, painting and decorating, plastering, flooring, bathroom and kitchen work, end-of-tenancy and landlord maintenance. Customers name their price; written price before work; 12-month workmanship guarantee.",
        "priceRange": "From £69",
        "currenciesAccepted": "GBP",
        "knowsAbout": ["Handyman services", "Plumbing repairs", "Electrical repairs", "Painting and decorating", "Plastering", "Flooring", "Bathroom renovation", "Kitchen renovation", "Property maintenance", "End of tenancy repairs", "Landlord maintenance"],
        "sameAs": ["https://nextdoor.co.uk/page/2doo4you"],
        "areaServed": ["Chelsea", "Kensington", "Belgravia", "Knightsbridge", "Mayfair", "Westminster", "Pimlico",
                       "Notting Hill", "Holland Park", "Fulham", "Battersea", "Wandsworth", "Putney", "Wimbledon", "Richmond"],
        "openingHoursSpecification": [{
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "opens": "08:00", "closes": "20:00"}],
    }
    return json.dumps(data, ensure_ascii=False)


def strip_tags(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h)).strip()


def page_schema(path, title, meta, blocks):
    """WebPage (+ FAQPage when the page has question headings) for search engines and AI answers."""
    graph = [{"@type": "WebPage", "@id": page_url(path) + "#page", "url": page_url(path),
              "name": title, "description": meta, "inLanguage": "en-GB",
              "isPartOf": {"@type": "WebSite", "@id": SITE + "/#site", "name": "MyFixMan", "url": SITE + "/"},
              "about": {"@id": SITE + "/#business"}, "publisher": {"@id": SITE + "/#business"},
              "dateModified": date.today().isoformat()}]
    faqs, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        if b["t"] in ("h3", "h4") and strip_tags(b["html"]).endswith("?"):
            ans, j = [], i + 1
            while j < len(blocks) and blocks[j]["t"] in ("p", "li"):
                ans.append(strip_tags(blocks[j]["html"]))
                j += 1
            if ans:
                faqs.append({"@type": "Question", "name": strip_tags(b["html"]),
                             "acceptedAnswer": {"@type": "Answer", "text": " ".join(ans)}})
            i = j
            continue
        i += 1
    if len(faqs) >= 2:
        graph.append({"@type": "FAQPage", "@id": page_url(path) + "#faq", "mainEntity": faqs})
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{data}</script>'


def header():
    menus = "".join(
        f'<details><summary>{esc(name)}</summary><div class="menu">'
        + "".join(f'<a href="{href}">{esc(label)}</a>' for label, href in items)
        + "</div></details>" for name, items in NAV if items)
    mob = "".join(
        f'<details><summary>{esc(name)}</summary>'
        + "".join(f'<a href="{href}">{esc(label)}</a>' for label, href in items)
        + "</details>" for name, items in NAV if items)
    return f"""<div class="topbar">Name your price · Reply in minutes, 8am–8pm · 12-month guarantee · <a href="tel:{TEL}">{PHONE}</a></div>
<header class="site"><div class="wrap hdr">
<a class="logo" href="/" aria-label="MyFixMan home">My<b>Fix</b>Man</a>
<nav class="main" aria-label="Main">{menus}<details><summary>About</summary><div class="menu"><a href="/about-myfixman">About MyFixMan</a><a href="/get-help">Get a quote</a></div></details></nav>
<div class="actions"><a class="tel" href="tel:{TEL}">{PHONE}</a><a class="btn" href="/get-help">Post your job</a></div>
</div><nav class="mobnav" aria-label="Menu"><details class="top"><summary>☰ Menu</summary>{mob}<details><summary>About</summary><a href="/about-myfixman">About MyFixMan</a></details></details></nav></header>"""


def footer():
    cols = "".join(
        f"<div><h4>{esc(name)}</h4><ul>" + "".join(f'<li><a href="{href}">{esc(label)}</a></li>' for label, href in items) + "</ul></div>"
        for name, items in NAV if items)
    return f"""<footer class="site"><div class="wrap"><div class="cols">
<div><h4>MyFixMan</h4><ul><li><a href="tel:{TEL}">{PHONE}</a></li><li><a href="{WA}">WhatsApp us</a></li><li><a href="mailto:myfixmanone@gmail.com">myfixmanone@gmail.com</a></li><li><a href="/get-help">Get a quote</a></li><li><a href="/about-myfixman">About us</a></li></ul><p>8am–8pm, 7 days</p></div>
{cols}</div>
<p style="margin-top:28px">© {date.today().year} MyFixMan Ltd. Registered in England and Wales, company no. 17474214.</p></div></footer>
<div class="mbar"><a class="call" href="tel:{TEL}">Call</a><a class="wa" href="{WA}">WhatsApp</a><a class="post" href="/get-help">Post your job</a></div>"""


def doc(path, title, meta, body, extra_head=""):
    robots = '<meta name="robots" content="noindex,nofollow">' if STAGING else ""
    return f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(meta)}">
<link rel="canonical" href="{page_url(path)}">{robots}
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(meta)}"><meta property="og:url" content="{page_url(path)}"><meta property="og:type" content="website">
<style>{CSS}</style>
<script type="application/ld+json">{jsonld()}</script>{extra_head}
</head><body>{header()}<main>{body}</main>{footer()}<script>try{{if(!sessionStorage.getItem('mfmLanding')){{var r=document.referrer,h='';try{{h=r?new URL(r).hostname:'';}}catch(e){{}}if(h!==location.hostname){{sessionStorage.setItem('mfmLanding',location.pathname+(h?' from '+h:' (direct)'));}}}}}}catch(e){{}}</script></body></html>"""


def render_blocks(blocks, skip_first_h1=False):
    out, in_list = [], False
    for b in blocks:
        t = b["t"]
        if t == "h1" and skip_first_h1:
            skip_first_h1 = False
            continue
        if t != "li" and in_list:
            out.append("</ul>")
            in_list = False
        if t == "li":
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{b['html']}</li>")
        elif t == "cta":
            href = b["href"]
            label = b["text"].strip().rstrip("→").strip()
            label = label[:1].upper() + label[1:].lower() if label.isupper() else label
            cls = "btn wa" if "wa.me" in href else "btn"
            out.append(f'<p class="cta"><a class="{cls}" href="{esc(href)}">{esc(label)}</a></p>')
        else:
            out.append(f"<{t}>{b['html']}</{t}>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


POPULAR = [("TV mounting", "Mount my TV on the wall"), ("Leaking tap", "Fix a leaking tap"),
           ("Socket not working", "Socket stopped working"), ("Paint a room", "Paint a room"),
           ("Shelves & pictures", "Put up shelves and pictures"), ("Door won't close", "Door won't close properly"),
           ("Flat-pack assembly", "Assemble flat-pack furniture"), ("End of tenancy repairs", "End of tenancy repairs")]


def jobbox(heading_id="job"):
    chips = "".join(f'<a href="/get-help?job={quote(q)}">{esc(lbl)}</a>' for lbl, q in POPULAR)
    return (f'<form class="jobbox" action="/get-help" method="get">'
            f'<label for="{heading_id}" class="sr">What do you need done?</label>'
            f'<input id="{heading_id}" name="job" type="text" maxlength="200" autocomplete="off" '
            f'placeholder="What do you need done?">'
            f'<button class="btn" type="submit">Get a price</button></form>'
            f'<div class="popular">{chips}</div>')


QUOTE_CARD = f"""<div class="card"><h2>Name your price for this job</h2>
<p>Tell us what needs doing and what you'd like to pay. We reply within minutes, 8am–8pm, 7 days: we accept your price or send a counter-offer with the reason. Nothing goes ahead until you agree.</p>
{jobbox("job2")}
<p style="margin-top:16px">Prefer to talk? <a href="tel:{TEL}">Call {PHONE}</a> or <a href="{WA}">WhatsApp us</a>.</p></div>"""


INDEXNOW_KEY = "7f3c9a1e5b2d4c6e8a0f1b3d5e7c9a2b"


def llms_txt(pages):
    groups = {"Services": [], "Prices": [], "Repair jobs and problems": [], "Areas": [], "Landlords and agents": [], "Other": []}
    nav_group = {}
    for name, items in NAV:
        for _, href in items:
            nav_group[href] = name
    for path, title, meta in sorted(pages):
        if path in ("/", "/get-help"):
            continue
        g = nav_group.get(path, "Repair jobs and problems")
        g = {"Guides": "Repair jobs and problems"}.get(g, g)
        groups.setdefault(g, []).append(f"- [{title}]({page_url(path)}): {meta}")
    out = ["# MyFixMan", "",
           "> MyFixMan Ltd is a London multi-trade property repairs business (company no. 17474214, England and Wales) covering West and South-West London: "
           "Chelsea, Kensington, Belgravia, Knightsbridge, South Kensington, Holland Park, Notting Hill, Westminster, Pimlico, Mayfair, Fulham, Battersea, Wandsworth, Putney, Wimbledon and Richmond.",
           "",
           "Key facts (for accurate answers):",
           "- One point of contact for handyman, plumbing, electrical, painting and decorating, plastering, flooring, bathroom, kitchen, end-of-tenancy and landlord maintenance work.",
           "- Customers post a job and name their price at https://myfixman.co.uk/get-help; MyFixMan replies within minutes, 8am–8pm, 7 days, accepting the price or sending a counter-offer.",
           "- Minimum job £69. Not VAT-registered. No booking fee. Written price before any work; nothing goes ahead until the customer agrees.",
           "- 12-month workmanship guarantee. Fully insured with £5 million public liability cover. Electrical work by qualified, certified electricians.",
           "- Does not do gas or boiler work and does not offer a 24-hour emergency service.",
           f"- Phone/WhatsApp {PHONE}, email myfixmanone@gmail.com.", ""]
    for g, lines in groups.items():
        if lines:
            out += [f"## {g}", ""] + lines + [""]
    return "\n".join(out)


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(ROOT / "assets", DIST / "assets")
    app = (ROOT / "tools" / "get-help-app.html").read_text()
    paths = []
    pages_info = []
    for f in sorted(CONTENT.glob("*.json")):
        d = json.loads(f.read_text())
        path = d["path"]
        title = TITLE_FIX.get(path, d["title"])
        blocks = d["blocks"]
        if path == "/":
            # hero = first h1 + first paragraph + first CTA, rest is body
            h1 = blocks[0]["html"]
            sub = re.sub(r"</?strong>", "", blocks[1]["html"]) if len(blocks) > 1 and blocks[1]["t"] == "p" else ""
            rest = blocks[3:] if len(blocks) > 2 and blocks[2]["t"] == "cta" else blocks[2:]
            body = f"""<section class="hero"><div class="wrap"><h1>{h1}</h1><p>{sub}</p>
{jobbox("job")}
<p class="small">Or <a href="tel:{TEL}">call {PHONE}</a> · <a href="{WA}">WhatsApp us</a></p>
<div class="trust"><span>Written price before work</span><span>Fully insured · £5m public liability</span><span>12-month guarantee</span><span>8am–8pm, 7 days</span></div></div></section>
<div class="wrap content">{render_blocks(rest)}{QUOTE_CARD}</div>"""
        elif path == "/get-help":
            body = f'<div class="wrap content"><h1>{blocks[0]["html"]}</h1>{app}</div>'
        else:
            photo = PHOTOS.get(path)
            img = ""
            if photo:
                img = f'<figure class="photo"><img src="/assets/img/{photo}" alt="{esc(PHOTO_ALT[photo])}" width="1200" height="1200" loading="lazy"></figure>'
            first = blocks[0]
            rest_html = render_blocks(blocks[1:] if first["t"] == "h1" else blocks)
            h1 = first["html"] if first["t"] == "h1" else esc(d["h1"])
            body = f'<div class="wrap content"><h1>{h1}</h1>{img}{rest_html}{QUOTE_CARD}</div>'
        # /slug.html: GitHub Pages serves /slug from it with a 200 (a folder would 301 to /slug/,
        # which wouldn't match the canonical URL without the slash).
        out_file = DIST / "index.html" if path == "/" else DIST / (path.strip("/") + ".html")
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(doc(path, title, d["meta"], body, page_schema(path, title, d["meta"], blocks)))
        pages_info.append((path, title, d["meta"]))
        paths.append(path)
    # 404 page
    (DIST / "404.html").write_text(doc("/404", "Page not found | MyFixMan", "Page not found.",
        f'<div class="wrap content"><h1>Sorry, that page has moved</h1><p>Tell us what needs fixing and we will reply within minutes, 8am–8pm.</p><p><a class="btn" href="/get-help">Post your job</a></p></div>'))
    # GitHub Pages can't send 301s: also write meta-refresh pages for the old URLs.
    for old_path, target in (("/landlords", "/landlord-maintenance"), ("/ols/products", "/")):
        f_ = DIST / (old_path.strip("/") + ".html")
        f_.parent.mkdir(parents=True, exist_ok=True)
        f_.write_text(f'<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Moved | MyFixMan</title><link rel="canonical" href="{page_url(target)}"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={target}"></head><body><p>This page has moved: <a href="{target}">continue</a>.</p></body></html>')
    (DIST / "CNAME").write_text("myfixman.co.uk\n")
    (DIST / ".nojekyll").write_text("")
    # redirects (Cloudflare Pages _redirects, real 301s)
    (DIST / "_redirects").write_text("/landlords /landlord-maintenance 301\n/ols/products / 301\n/home /  301\n")
    # robots + sitemap
    if STAGING:
        (DIST / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    else:
        bots = ["Googlebot", "Bingbot", "Google-Extended", "GPTBot", "OAI-SearchBot", "ChatGPT-User",
                "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Applebot", "Applebot-Extended"]
        rules = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
        (DIST / "robots.txt").write_text(rules + f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
        (DIST / "llms.txt").write_text(llms_txt(pages_info))
        (DIST / (INDEXNOW_KEY + ".txt")).write_text(INDEXNOW_KEY)
    today = date.today().isoformat()
    urls = "".join(f"<url><loc>{page_url(p)}</loc><lastmod>{today}</lastmod></url>" for p in sorted(paths))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    print(f"built {len(paths)} pages -> {DIST} ({'STAGING noindex' if STAGING else 'production'})")


if __name__ == "__main__":
    build()
