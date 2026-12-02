#!/usr/bin/env python3
"""Local stand-in for genebiosystems.com so the quote page can be tested offline.

Serves dist/quote-builder.html at / and fakes the two store endpoints the page uses:
  /search/suggest.json   (Shopify predictive search)
  /products/<handle>.js  (Shopify product details)
Real responses captured from the site live in work/fixtures.json; a few made-up
products cover the other cases (sale price, single size, several sizes).

Special searches: "slow" answers HTTP 429 once, "boom" answers HTTP 500.
GET /__stats shows how many requests each endpoint got.

Usage: python3 -I tools/mock_server.py [port]
"""
import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "dist" / "quote-builder.html"
FIXTURES = json.loads((ROOT / "work" / "fixtures.json").read_text(encoding="utf-8"))

CATALOG = dict(FIXTURES["products"])


def fake_product(handle, title, variants):
    return {
        "handle": handle,
        "title": title,
        "vendor": "Gene Bio Systems",
        "variants": [
            {"id": abs(hash((handle, i))) % 10**12, "title": t, "sku": sku, "price": price,
             "compare_at_price": compare, "available": True}
            for i, (t, sku, price, compare) in enumerate(variants)
        ],
    }


CATALOG["taq-dna-polymerase-test"] = fake_product(
    "taq-dna-polymerase-test", "Taq DNA Polymerase (5 U/µL)",
    [("500 U", "T1001", 9500, 12000), ("2500 U", "T1002", 39000, None)])  # first size on sale
CATALOG["ladder-100bp-test"] = fake_product(
    "ladder-100bp-test", "100 bp DNA Ladder, Ready-to-Use",
    [("Default Title", "L2100", 6350, None)])  # single size
CATALOG["pcr-tubes-test"] = fake_product(
    "pcr-tubes-test", "PCR Tubes 0.2 mL, Flat Cap (case of 1000)",
    [("Clear", "PT-0200-C", 4500, None), ("Assorted colours", "PT-0200-A", 5200, None)])

STATS = {"page": 0, "suggest": 0, "product": 0}
SLOW_SEEN = set()


def suggest_result(handle, matched_variants):
    p = CATALOG[handle]
    prices = [v["price"] / 100 for v in p["variants"]]
    return {
        "handle": handle,
        "title": p["title"],
        "price": f"{min(prices):.2f}",
        "price_min": f"{min(prices):.2f}",
        "price_max": f"{max(prices):.2f}",
        "available": True,
        "url": f"/products/{handle}",
        # the real site lists only the sizes that matched, and leaves out their SKU
        "variants": [{"id": v["id"], "title": v["title"], "price": f"{v['price'] / 100:.2f}"}
                     for v in matched_variants],
    }


def search(q):
    ql = q.lower()
    hits = []
    for handle, p in CATALOG.items():
        matched = [v for v in p["variants"] if (v.get("sku") or "").lower().startswith(ql)]
        words = ql.split()
        if matched or all(w in p["title"].lower() for w in words):
            hits.append(suggest_result(handle, matched))
    # the real search also returns loosely related products; mimic that
    if hits and any(ch.isdigit() for ch in q):
        hits.append(suggest_result("anti-kat3b-p300-ep300-antibody-picoband-r", []))
    return hits[:10]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("mock: " + fmt % args + "\n")

    def send(self, code, body, ctype="application/json", headers=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(url.path)
        if path in ("/", "/pages/quote-builder"):
            STATS["page"] += 1
            return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if path == "/__stats":
            return self.send(200, json.dumps(STATS))
        if path == "/search/suggest.json":
            STATS["suggest"] += 1
            qs = urllib.parse.parse_qs(url.query)
            q = qs.get("q", [""])[0]
            if q == "slow" and q not in SLOW_SEEN:
                SLOW_SEEN.add(q)
                return self.send(429, json.dumps({"errors": "Too many requests"}), headers={"Retry-After": "1"})
            if q == "boom":
                return self.send(500, "{}")
            products = search(q)
            return self.send(200, json.dumps({"resources": {"results": {"products": products}}}))
        if path.startswith("/products/") and path.endswith(".js"):
            STATS["product"] += 1
            handle = path[len("/products/"):-3]
            if handle in CATALOG:
                return self.send(200, json.dumps(CATALOG[handle]))
            return self.send(404, "{}")
        return self.send(404, "not found", "text/plain")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8797
    print(f"mock GeneBio on http://127.0.0.1:{port}/", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
