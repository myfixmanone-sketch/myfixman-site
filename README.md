# MyFixMan website

Static site for myfixman.co.uk (London multi-trade property repairs).

- `content/*.json` – page content (one file per URL), extracted from the GoDaddy site on 8 Dec 2026 (`tools/extract.py`).
- `tools/build.py` – builds `dist/` (HTML, sitemap.xml, robots.txt, `_redirects` with 301s). `STAGING=1` adds noindex everywhere.
- `tools/get-help-app.html` – the app-style "Post your job" form (Web3Forms → FormSubmit → WhatsApp fallback).
- `assets/img/` – the owner's own job photos only.
- `_backup/` – full export of the old GoDaddy site + URL inventory (rollback reference).

Hosting: Cloudflare Pages, build output directory `dist` (no build command).
