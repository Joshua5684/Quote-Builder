#!/usr/bin/env python3
"""Build the quote page.

Makes three files in dist/:
  quote-builder.html          plain page (search only works when served from genebiosystems.com)
  page.quote-builder.liquid   the same page as a Shopify page template, for Joshua to paste in
  test-in-browser.txt         code to paste into the browser console on genebiosystems.com;
                              turns that tab into the quote page so live search can be tried
                              without Shopify admin access (nothing changes on the website)
"""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src" / "quote-builder.html"
LOGO = ROOT / "assets" / "logo.png"
DIST = ROOT / "dist"


def main() -> None:
    html = SRC.read_text(encoding="utf-8")
    logo = "data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode("ascii")
    assert "__LOGO_DATA_URI__" in html
    html = html.replace("__LOGO_DATA_URI__", logo)
    # {% raw %} stops Shopify from reading anything in the page as template code.
    assert "{% endraw" not in html
    liquid = "{% layout none %}\n{% raw %}\n" + html + "{% endraw %}\n"

    # Console test: replace the current genebiosystems.com tab with the quote page.
    # Same website, so the store's search answers it. A reload brings the normal page back.
    console = (
        "// GeneBio quote builder - TEST ONLY. Paste into the console on www.genebiosystems.com.\n"
        "(() => {\n"
        "  if (!/(^|\\.)genebiosystems\\.com$/.test(location.hostname)) {\n"
        "    alert('Open www.genebiosystems.com first, then paste this in that tab.');\n"
        "    return;\n"
        "  }\n"
        f"  const html = {json.dumps(html, ensure_ascii=True)};\n"
        "  document.open();\n"
        "  document.write(html);\n"
        "  document.close();\n"
        "})();\n"
    )

    DIST.mkdir(exist_ok=True)
    (DIST / "quote-builder.html").write_text(html, encoding="utf-8")
    (DIST / "page.quote-builder.liquid").write_text(liquid, encoding="utf-8")
    (DIST / "test-in-browser.txt").write_text(console, encoding="utf-8")
    for f in sorted(DIST.iterdir()):
        print(f"{f.name}: {f.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
