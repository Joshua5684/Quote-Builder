# GeneBio Quote Builder

Quote page for GeneBio Systems sales reps. Reps search products by description or
catalog number; the page fills description, Cat. #, size, list price from
genebiosystems.com and lays out the quote like the usual Excel quotation.

**Ready-to-use files are in `dist/`. Start with `dist/FOR-JOSHUA.txt`.**

## Files
- `src/quote-builder.html` — the source (one file: HTML + CSS + JS). Logo is a placeholder `__LOGO_DATA_URI__`.
- `assets/logo.png` — logo pulled from the sample PDF.
- `build.py` — writes `dist/quote-builder.html` and `dist/page.quote-builder.liquid` (Shopify page template: `{% layout none %}` + `{% raw %}`).
- `dist/FOR-JOSHUA.txt` — install steps + rep notes.
- `work/` is local scratch (screenshots, logs) and is not in git, except `work/fixtures.json`, which the mock server needs.
- `tools/mock_server.py` — offline stand-in for the store (`python3 -I tools/mock_server.py 8797`, then open http://127.0.0.1:8797/). Uses real captured responses in `work/fixtures.json`. Query "slow" → 429 once, "boom" → 500. `/__stats` counts requests.

## How search works
- Must be served from genebiosystems.com: `/search/suggest.json` has no CORS, so it fails from any other origin (file://, GitHub Pages...). `/products/<handle>.js` and `/products.json` are CORS-open, but you can't map a SKU to a handle without search.
- Catalog number = variant SKU, size = variant title. Suggest results list only the *matched* variants and omit `sku`, so the page fetches `/products/<handle>.js` (cents) to read SKUs: for catalog-number-like queries it checks up to 3 products with matched variants and preselects the exact SKU.
- List price = compare_at_price if higher than price, else price. Special = list × (1 − discount%), unless typed by hand.
- Debounce 350 ms, min 2 chars, promise caches, one retry on 429 honouring Retry-After.
- The catalogue is huge (~2,580 product sitemaps), so no full download.

## Rebuild
`python3 build.py` after editing `src/`, then commit and push (`dist/` is committed so Joshua can grab the files from GitHub). `test-in-browser.txt` is console code that turns a genebiosystems.com tab into the page (live search, no admin login needed); verified on the live site 2026-12-01. To test it from here use `browser_run_code_unsafe` + `page.addScriptTag({path})`: fetching it from a localhost server trips Firefox's local-network permission prompt and hangs.
