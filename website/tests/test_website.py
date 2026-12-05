from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("prepare", ROOT / "prepare.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class WebsiteTest(unittest.TestCase):
    def build(self, ga_id=""):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        out = Path(temp.name) / "site"
        module.prepare(module.DEFAULT_URL, out, ga_id)
        return out

    def test_pages_links_and_metadata(self):
        out = self.build()
        for lang, path in module.LANGS.items():
            page = out / path / "index.html"
            text = page.read_text()
            self.assertNotIn("$", text.split("<body")[1].replace("$1", ""), lang)
            tags = Page(text).tags
            ids = [a["id"] for _, a in tags if "id" in a]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(sum(t == "h1" for t, _ in tags), 1)
            self.assertEqual(tags[0][1].get("lang"), lang)
            for tag, attrs in tags:
                if tag == "img":
                    self.assertIn("alt", attrs)
                for key in ("src", "href"):
                    target = attrs.get(key)
                    if target is None:
                        continue
                    url = urlsplit(target)
                    if url.scheme or url.netloc:
                        continue
                    if url.path:
                        resolved = (page.parent / unquote(url.path)).resolve()
                        self.assertTrue(resolved.is_file() or (resolved / "index.html").is_file(), f"{lang}: {target}")
                    if url.fragment:
                        self.assertIn(url.fragment, ids)
            schema = text.split('<script type="application/ld+json">')[1].split("</script>")[0]
            self.assertEqual(json.loads(schema)["@graph"][0]["name"], "WordHunter")
            self.assertIn(f'href="{module.DEFAULT_URL}/{path}"', text)

    def test_sitemap_and_robots(self):
        out = self.build()
        locs = [e[0].text for e in ET.parse(out / "sitemap.xml").getroot()]
        self.assertEqual(locs, [f"{module.DEFAULT_URL}/{p}" for p in module.LANGS.values()])
        self.assertIn("sitemap.xml", (out / "robots.txt").read_text())

    def test_analytics_off_without_id(self):
        out = self.build()
        text = (out / "index.html").read_text()
        self.assertIn('<meta name="wh-ga-id" content="">', text)
        self.assertNotIn("googletagmanager.com/gtag/js?id=G-", text)

    def test_analytics_id_validated(self):
        self.assertIn('content="G-ABC123XYZ9"', (self.build("G-ABC123XYZ9") / "index.html").read_text())
        with self.assertRaises(ValueError):
            self.build('G-1"><script>')

    def test_strings_match(self):
        en = json.loads((ROOT / "src/en.json").read_text())
        for code in module.LANGS:
            other = json.loads((ROOT / f"src/{code}.json").read_text())
            self.assertEqual(set(en), set(other), code)
            self.assertEqual(other["lang"], code)

    def test_language_menu_and_direction(self):
        out = self.build()
        for code, path in module.LANGS.items():
            text = (out / path / "index.html").read_text()
            self.assertIn(f'dir="{"rtl" if code == "ar" else "ltr"}"', text.split(">", 2)[1])
            self.assertEqual(text.count('rel="alternate" hreflang='), len(module.LANGS) + 1)
            self.assertEqual(text.count('aria-current="page"'), 2)  # menu and footer
            self.assertNotIn("4,811", text)
            self.assertNotIn("4.811", text)


if __name__ == "__main__":
    unittest.main()

    def test_seo_metadata(self):
        import re
        out = self.build()
        self.assertTrue((out / "googlec8ae21e69f0ed9f8.html").exists())
        for lang, path in module.LANGS.items():
            text = (out / path / "index.html").read_text()
            title = re.search(r"<title>(.*?)</title>", text).group(1).replace("&amp;", "&")
            description = re.search(r'<meta name="description" content="(.*?)">', text).group(1)
            self.assertLessEqual(len(title), 60, lang)
            self.assertLessEqual(len(description), 155, lang)
            self.assertEqual(text.count("<h1"), 1, lang)
            self.assertNotRegex(text, r"(?i)ahmet\s+[oö]zkan")
            self.assertNotIn("<li>Mac</li>", text)
            graph = json.loads(re.search(r'ld\+json">(.*?)</script>', text).group(1))["@graph"]
            types = [node["@type"] for node in graph]
            self.assertEqual(types, ["SoftwareApplication", "FAQPage", "WebSite"], lang)
            self.assertEqual(len(graph[1]["mainEntity"]), 6)
            self.assertNotIn("aggregateRating", json.dumps(graph))
            self.assertEqual(text.count("<details><summary>"), 6, lang)
