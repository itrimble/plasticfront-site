"""Check the exact static files that GitHub Pages will serve. No network or dependencies."""
import json
import os
import re
import struct
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(os.environ.get("SITE_DIR", Path(__file__).resolve().parents[1])).resolve()
PRIVATE_INPUT = re.compile(
    r"/Users/|/Volumes/|\.env\.local|PRIVATE KEY|"
    r"(?:/{2}|[\s'\"(])(?:[a-z0-9.-]+\.(?:internal|local)|localhost|127\.0\.0\.1|"
    r"10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+)\b", re.I
)
HOST = "plasticfront.remnantsecurity.com"
BASE = f"https://{HOST}/"


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.nodes = []
        self.words = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.words.append(data.strip())

    def tags(self, tag):
        return [attrs for name, attrs in self.nodes if name == tag]


class Deployment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.page = Page(cls.html)
        cls.meta = {a.get("name", a.get("property")): a.get("content") for a in cls.page.tags("meta")}

    def test_domain_and_indexing(self):
        self.assertEqual((ROOT / "CNAME").read_text().strip(), HOST)
        self.assertTrue((ROOT / ".nojekyll").exists())
        self.assertIn(f"Sitemap: {BASE}sitemap.xml", (ROOT / "robots.txt").read_text())
        urls = ET.parse(ROOT / "sitemap.xml").findall(".//{*}loc")
        self.assertEqual([el.text for el in urls], [BASE])
        self.assertEqual([a["href"] for a in self.page.tags("link") if a.get("rel") == "canonical"], [BASE])
        self.assertEqual(self.meta["og:url"], BASE)

    def test_social_card(self):
        for key in ("og:image", "twitter:image"):
            self.assertEqual(self.meta[key], BASE + "og-image.png")
            self.assertIn("Plastic Front", self.meta[key + ":alt"])
        pic = (ROOT / "og-image.png").read_bytes()
        self.assertEqual(pic[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">2I", pic[16:24]), (1200, 630))

    def test_prerender_and_availability(self):
        self.assertEqual(len(self.page.tags("h1")), 1)
        self.assertEqual(self.page.tags("h1")[0]["aria-label"], "Plastic Front")
        self.assertEqual(len(self.page.tags("main")), 1)
        for line in ("In development", "Mac & Linux", "Watch trailer", "Backyard", "Tabletop", "Lunar"):
            self.assertIn(line, self.page.words)
        self.assertNotIn("{{", self.html)
        schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', self.html, re.S)[1])
        self.assertEqual((schema["@type"], schema["url"]), ("VideoGame", BASE))
        self.assertNotIn("offers", schema)
        self.assertNotIn("downloadUrl", schema)
        self.assertFalse(any("download" in attrs for attrs in self.page.tags("a")))

    def test_assets_and_anchors(self):
        ids = [node["id"] for _, node in self.page.nodes if "id" in node]
        self.assertEqual(len(ids), len(set(ids)))
        for tag, node in self.page.nodes:
            for key in ("aria-controls", "aria-labelledby", "aria-describedby"):
                for name in node.get(key, "").split():
                    self.assertIn(name, ids)
            for key in ("href", "src", "data-src", "data-webm", "data-mp4", "poster"):
                if key not in node:
                    continue
                value = node[key]
                if value.startswith("#"):
                    self.assertIn(value[1:], ids)
                elif tag == "a" and value in ("https://remnantsecurity.com/", "mailto:iantrimble@remnantsecurity.com"):
                    continue
                elif tag == "link" and node.get("rel") == "canonical":
                    self.assertEqual(value, BASE)
                else:
                    self.assertFalse(urlsplit(value).netloc or urlsplit(value).scheme, value)
                    path = (ROOT / urlsplit(value).path.lstrip("/")).resolve()
                    self.assertTrue(path.is_relative_to(ROOT) and path.is_file(), value)
        for css in (ROOT / "assets").glob("*.css"):
            for ref in re.findall(r'url\(([^)]+)\)', css.read_text()):
                url = ref.strip("'\"")
                if not url.startswith("data:"):
                    path = ((ROOT if url.startswith("/") else css.parent) / url.lstrip("/")).resolve()
                    self.assertTrue(path.is_relative_to(ROOT) and path.is_file(), url)
        for img in self.page.tags("img"):
            for attr in ("width", "height", "alt"):
                self.assertIn(attr, img)
        self.assertIn("Captured", self.html)
        self.assertIn("<em>", self.html)

    def test_visible_action_labels_are_the_accessible_names(self):
        actions = [b for b in self.page.tags("button") if b.get("class") in {"cta", "theater"}]
        self.assertEqual(len(actions), 5)
        for button in actions:
            self.assertEqual(button.get("aria-haspopup"), "dialog")
            # Use the visible duration, wave count and name in their displayed order.
            self.assertFalse({"aria-label", "aria-labelledby"}.intersection(button))

    def test_preview_has_no_empty_source_elements(self):
        for source in self.page.tags("source"):
            self.assertTrue(source.get("src") or source.get("srcset"), "Source has no URL")
        video, = self.page.tags("video")
        self.assertNotIn("src", video)
        self.assertFalse(self.page.tags("source"), "Attach preview formats only on playback")

    def test_media_budgets_and_controls(self):
        for path in ("red-cap-wide.mp4", "red-cap-tall.mp4", "saturday-lawn.m4a"):
            self.assertIn(b"ftyp", (ROOT / "media" / path).read_bytes()[:20])
        self.assertTrue((ROOT / "media/english.vtt").read_text().startswith("WEBVTT"))
        for tag in ("video", "audio"):
            self.assertTrue(self.page.tags(tag))
            for node in self.page.tags(tag):
                self.assertNotIn("autoplay", node)
                self.assertEqual(node.get("preload"), "none")
        video, = self.page.tags("video")
        self.assertEqual(video.get("data-webm"), "media/field.webm")
        self.assertEqual(video.get("data-mp4"), "media/field.mp4")
        for ext in ("webm", "mp4"):
            size = (ROOT / "media" / f"field.{ext}").stat().st_size
            self.assertTrue(0 < size < 3_000_000)
        files = [p for p in ROOT.rglob("*") if p.suffix in {".webp", ".mp4", ".webm", ".m4a", ".png", ".woff2", ".svg"}
                 and not {"tests", ".github", ".git"}.intersection(p.relative_to(ROOT).parts)]
        self.assertLess(sum(p.stat().st_size for p in files), 15_000_000)

    def test_defenders_and_gallery(self):
        for unit in ("rifleman", "sniper", "mortar", "bazooka", "space_laser"):
            for tier in ("", "_t3a", "_t3b"):
                for angle in range(8):
                    path = ROOT / "units" / f"{unit}{tier}-{angle}.webp"
                    self.assertEqual(path.read_bytes()[8:12], b"WEBP", path.name)
        for shot in ("backyard", "tabletop", "lunar", "Mac-defeat", "Mac-playmat", "Mac-luna",
                     "Mac-opening", "Mac-menu", "Mac-upright"):
            self.assertEqual((ROOT / "screens" / f"{shot}.webp").read_bytes()[8:12], b"WEBP")

    def test_no_private_inputs(self):
        for case in ("https://test.internal/", "//app.local:8100", "http://127.0.0.1:3400/", "http://10.1.1.1"):
            self.assertRegex(case, PRIVATE_INPUT)
        self.assertNotRegex("this.internal=false", PRIVATE_INPUT)
        for name in ("index.html", "robots.txt", "sitemap.xml", "assets/*.js", "assets/*.css"):
            for path in ROOT.glob(name):
                data = path.read_text()
                self.assertNotRegex(data, PRIVATE_INPUT)
                self.assertNotRegex(data, r"(?i)google-analytics\.com|posthog\.com|googletagmanager\.com")
        for p in ROOT.rglob("*"):
            if ".git" not in p.parts:
                self.assertFalse(p.is_symlink(), p)
                self.assertNotIn(p.suffix.lower(), {".env", ".pck", ".dmg", ".zip", ".map", ".ts", ".tsx", ".gd"})
                self.assertFalse(p.name.startswith(".env"))


if __name__ == "__main__":
    unittest.main()
