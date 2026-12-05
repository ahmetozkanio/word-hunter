"""Render the WordHunter pages and copy only public files into a Pages artifact.

python3 website/prepare.py --url https://ahmetozkanio.github.io/word-hunter --output /tmp/site [--ga-id G-XXXXXXX]
"""
import argparse
import json
import re
import shutil
from datetime import date
from html import unescape
from pathlib import Path
from string import Template
from urllib.parse import urlsplit
from xml.sax.saxutils import escape

ROOT = Path(__file__).parent
DEFAULT_URL = "https://ahmetozkanio.github.io/word-hunter"
STORE_URL = "https://apps.apple.com/app/id6747953351"
# Locale code (as in src/<code>.json and hreflang) -> path below the site root.
LANGS = {"en": "", "tr": "tr/", "de": "de/", "es": "es/", "fr": "fr/", "pt-BR": "pt-br/",
         "ru": "ru/", "ja": "ja/", "zh-Hans": "zh-hans/", "ar": "ar/", "hi": "hi/"}
RTL = {"ar"}
SHORT = {"pt-BR": "PT", "zh-Hans": "中文"}


def plain(text):
    return re.sub(r"<[^>]+>", "", unescape(text))


def schema(strings, url, canonical):
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "SoftwareApplication", "name": "WordHunter",
             "alternateName": "Learn Words: Widget Vocabulary",
             "description": plain(strings["description"]), "inLanguage": strings["lang"],
             "applicationCategory": "EducationalApplication",
             "operatingSystem": "iOS 17.6 or later, iPadOS 17.6 or later", "url": canonical,
             "image": f"{url}/assets/social-card.jpg", "downloadUrl": STORE_URL, "installUrl": STORE_URL,
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
             "author": {"@type": "Person", "name": "ahmetozkanio"}},
            {"@type": "FAQPage", "inLanguage": strings["lang"], "mainEntity": [
                {"@type": "Question", "name": plain(strings[f"q{i}"]),
                 "acceptedAnswer": {"@type": "Answer", "text": plain(strings[f"a{i}"])}}
                for i in range(1, 7)]},
            {"@type": "WebSite", "name": "WordHunter", "url": f"{url}/"},
        ],
    }
    text = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    return f'<script type="application/ld+json">{text}</script>'


def strings_for(lang):
    return json.loads((ROOT / "src" / f"{lang}.json").read_text())


def render(lang, url, ga_id):
    strings = strings_for(lang)
    path = LANGS[lang]
    root = "../" * path.count("/")
    canonical = f"{url}/{path}"
    names = {code: strings_for(code)["native"] for code in LANGS}

    def href(code):
        return (root + LANGS[code]) or "./"

    items = "\n".join(
        f'            <li><a href="{href(code)}" hreflang="{code}" lang="{code}"'
        + (' aria-current="page"' if code == lang else "") + f">{names[code]}</a></li>"
        for code in LANGS)
    links = "\n".join(
        f'      <a href="{href(code)}" hreflang="{code}" lang="{code}"'
        + (' aria-current="page"' if code == lang else "") + f">{names[code]}</a>"
        for code in LANGS)
    alternates = "\n".join(
        [f'  <link rel="alternate" hreflang="{code}" href="{url}/{p}">' for code, p in LANGS.items()]
        + [f'  <link rel="alternate" hreflang="x-default" href="{url}/">'])
    values = dict(strings, site=url, canonical=canonical, root=root, ga_id=ga_id,
                  store_url=STORE_URL, home=root or "./", dir="rtl" if lang in RTL else "ltr",
                  lang_short=SHORT.get(lang, lang.split("-")[0].upper()),
                  lang_items=items, lang_links=links, alternates=alternates,
                  schema=schema(strings, url, canonical))
    return Template((ROOT / "src" / "page.html").read_text()).substitute(values)


def prepare(url, output, ga_id=""):
    url = url.rstrip("/")
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.query or parsed.fragment
            or parsed.username or parsed.password
            or any(c.isspace() or c in '<>"\'&\\' for c in url)):
        raise ValueError("Use an absolute HTTPS site URL without query, fragment, or credentials")
    if ga_id and not re.fullmatch(r"G-[A-Z0-9]{4,16}", ga_id):
        raise ValueError("GA4 measurement IDs look like G-XXXXXXXXXX")
    source = ROOT / "public"
    output = Path(output).resolve()
    if output == source.resolve() or source.resolve() in output.parents:
        raise ValueError("Output must be outside the public source directory")
    # Refuse an existing output so stale files never enter a Pages artifact.
    shutil.copytree(source, output)
    for lang, path in LANGS.items():
        target = output / path / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(lang, url, ga_id))
    today = date.today().isoformat()
    alternates = "".join(
        f'    <xhtml:link rel="alternate" hreflang="{code}" href="{escape(url)}/{p}"/>\n' for code, p in LANGS.items()
    ) + f'    <xhtml:link rel="alternate" hreflang="x-default" href="{escape(url)}/"/>\n'
    entries = "".join(
        f"  <url>\n    <loc>{escape(url)}/{p}</loc>\n    <lastmod>{today}</lastmod>\n{alternates}  </url>\n"
        for p in LANGS.values())
    (output / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + entries + "</urlset>\n")
    (output / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {url}/sitemap.xml\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--ga-id", default="", help="Optional GA4 measurement ID; analytics stay off without it")
    args = parser.parse_args()
    prepare(args.url, args.output, args.ga_id.strip())
