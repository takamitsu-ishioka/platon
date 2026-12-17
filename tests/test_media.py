"""Standard-library regression tests for local event images and legacy input."""
import base64
import copy
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import build, render, validate
from inline import fragment

SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><circle cx="5" cy="5" r="4" fill="red"/></svg>'
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC")
LEGACY = {"title": "test", "date_label": "date", "summary": "summary",
          "provenance": "test", "decisions": [], "events": [{"speaker": "A", "text": "text"}]}
BASE_NAMES = {"index.html", "style.css", "replay.js", "replay_data.js", "replay.json"}


class TestMedia(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "media").mkdir()
        (self.root / "media/a.svg").write_bytes(SVG)
        (self.root / "media/b.png").write_bytes(PNG)
        self.data = copy.deepcopy(LEGACY)
        self.data["events"][0]["images"] = [
            {"src": "media/a.svg", "alt": '<tag> " ☀'},
            {"src": "media/b.png", "alt": "png"},
        ]

    def tearDown(self):
        self.temp.cleanup()

    def test_strong(self):
        data = copy.deepcopy(LEGACY)
        self.assertNotIn('class="strong"', render(data))
        data["events"][0]["strong"] = True
        validate(data)
        self.assertIn('<p class="strong">text</p>', render(data))
        for bad in (False, 1, "true", None):
            data["events"][0]["strong"] = bad
            with self.assertRaises(ValueError):
                validate(data)

    def test_audio(self):
        data = copy.deepcopy(LEGACY)
        data["events"][0].update(commentary="note", audio={"text": "media/v1.mp3", "commentary": "media/v2.mp3"})
        with self.assertRaises(ValueError):  # no credit
            validate(data)
        data["audio_credit"] = "<voice>"
        (self.root / "media/v1.mp3").write_bytes(b"\xff\xfb\x90\x00one")
        with self.assertRaises(OSError):  # v2 is missing
            self.build(data, "missing.zip")
        (self.root / "media/v2.mp3").write_bytes(b"ID3two")
        with zipfile.ZipFile(self.build(data, "audio.zip")) as archive:
            self.assertEqual(archive.read("media/v2.mp3"), b"ID3two")
            self.assertIn("&lt;voice&gt;", archive.read("index.html").decode())
        inline = fragment(data, self.root)
        self.assertIn("data:audio/mpeg;base64,", inline)
        self.assertNotIn("media/v1.mp3", inline)
        (self.root / "media/v2.mp3").write_bytes(b"RIFFxxxx")
        with self.assertRaises(ValueError):
            self.build(data, "bad.zip")
        for bad in ({}, {"text": "v.mp3"}, {"text": "media/v.wav"}, {"text": "media/../v.mp3"}, {"other": "media/v1.mp3"}, "media/v1.mp3", None):
            data["events"][0]["audio"] = bad
            with self.assertRaises(ValueError):
                validate(data)
        choice = [{"voice": "a", "src": "media/v1.mp3"}, {"voice": "b", "src": "media/v2.mp3"}]
        data["events"][0]["audio"] = {"text": choice}
        validate(data)
        for bad in ([], [choice[0], choice[0]], [{"voice": "a"}], [{"voice": "", "src": "media/v1.mp3"}], [{"voice": "a", "src": "../v1.mp3"}]):
            data["events"][0]["audio"] = {"text": bad}
            with self.assertRaises(ValueError):
                validate(data)
        data["events"][0]["audio"] = {"commentary": "media/v2.mp3"}
        del data["events"][0]["commentary"]
        with self.assertRaises(ValueError):
            validate(data)
        with self.assertRaises(ValueError):  # a credit without audio
            validate(dict(LEGACY, audio_credit="x"))

    def test_hold_ms(self):
        data = copy.deepcopy(LEGACY)
        for good in (1, 1500, 60000):
            data["events"][0]["hold_ms"] = good
            validate(data)
        for bad in (0, -1, 60001, 1.5, "1500", True, None):
            data["events"][0]["hold_ms"] = bad
            with self.assertRaises(ValueError):
                validate(data)

    def build(self, data, name="result.zip"):
        source = self.root / "replay.json"
        source.write_text(json.dumps(data), encoding="utf-8")
        output = self.root / name
        build(source, output)
        return output

    def test_legacy(self):
        validate(LEGACY)
        with zipfile.ZipFile(self.build(LEGACY)) as archive:
            self.assertEqual(set(archive.namelist()), BASE_NAMES)
            self.assertEqual(json.loads(archive.read("replay.json")), LEGACY)
            self.assertNotIn('<div class="event-images">', archive.read("index.html").decode())
        self.assertIn("window.PLATON_EVENTS", fragment(LEGACY, self.root))

    def test_zip_media_and_repeatability(self):
        self.data["events"].append(copy.deepcopy(self.data["events"][0]))
        a = self.build(self.data)
        b = self.build(self.data, "repeat.zip")
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(set(archive.namelist()), BASE_NAMES | {"media/a.svg", "media/b.png"})
            self.assertEqual(archive.read("media/a.svg"), SVG)
            self.assertEqual(archive.read("media/b.png"), PNG)
            self.assertEqual(json.loads(archive.read("replay.json")), self.data)
            markup = archive.read("index.html").decode()
            self.assertEqual(markup.count('src="media/a.svg"'), 2)
            self.assertIn('alt="&lt;tag&gt; &quot; ☀"', markup)
            self.assertEqual(json.loads(archive.read("replay_data.js").decode().removeprefix("window.PLATON_EVENTS = ").removesuffix(";\n")), self.data["events"])

    def test_inline(self):
        before = copy.deepcopy(self.data)
        html = fragment(self.data, self.root)
        self.assertEqual(before, self.data)
        self.assertIn("data:image/svg+xml;base64," + base64.b64encode(SVG).decode(), html)
        self.assertIn("data:image/png;base64," + base64.b64encode(PNG).decode(), html)
        self.assertNotIn('src="media/', html)
        self.assertIn('alt="&lt;tag&gt; &quot; ☀"', html)

    def test_inline_english(self):
        self.data["lang"] = "en"
        html = fragment(self.data, self.root)
        self.assertIn('document.documentElement.lang = "en"', html)
        self.assertIn('aria-label="Dialogue replay"><div class="speaker">', html)
        self.assertIn("Transcript (full text)", html)
        for wording in ("対話メモ", "決定事項", "記録なし"):
            self.assertNotIn(wording, html)

    def test_card(self):
        self.assertNotIn("<meta property=", render(LEGACY))
        data = copy.deepcopy(LEGACY)
        data["summary"] = '"><script>bad()</script>'
        data["card"] = {"url": "https://example.com/platon/test/", "image": {"src": "media/b.png", "alt": "card"}}
        with zipfile.ZipFile(self.build(data)) as archive:
            self.assertEqual(set(archive.namelist()), BASE_NAMES | {"media/b.png"})
            markup = archive.read("index.html").decode()
        self.assertIn('property="og:image" content="https://example.com/platon/test/media/b.png"', markup)
        self.assertIn('name="twitter:card" content="summary_large_image"', markup)
        self.assertNotIn("<script>bad()", markup)
        self.assertNotIn("og:image", fragment(data, self.root))
        good = data["card"]
        for bad in (None, {}, {"url": good["url"]}, {**good, "extra": 1}, {**good, "url": "http://example.com/"},
                    {**good, "url": "https://example.com/page"}, {**good, "url": 'https://example.com/"/'},
                    {**good, "image": {"src": "media/a.svg", "alt": "svg"}}):
            data["card"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate(data)

    def test_bad_paths(self):
        for src in ("../a.svg", "media/../a.svg", "/media/a.svg", "https://example.com/a.svg",
                    "media/a.html", "media/sub/a.svg", "media/a.svg?x", "media\\a.svg",
                    "media/a.svg\n"):
            with self.subTest(src=src):
                self.data["events"][0]["images"][0]["src"] = src
                with self.assertRaises(ValueError):
                    validate(self.data)

    def test_invalid_schema(self):
        for images in (None, "media/a.svg", [{}], [{"src": "media/a.svg", "alt": ""}],
                       [{"src": "media/a.svg", "alt": "ok", "extra": "bad"}]):
            with self.subTest(images=images):
                self.data["events"][0]["images"] = images
                with self.assertRaises(ValueError):
                    validate(self.data)

    def test_missing_and_symlink(self):
        path = self.root / "media/a.svg"
        path.unlink()
        with self.assertRaises(OSError):
            self.build(self.data)
        self.assertFalse((self.root / "result.zip").exists())
        path.symlink_to(self.root / "media/b.png")
        with self.assertRaises(ValueError):
            self.build(self.data)
        self.assertFalse((self.root / "result.zip").exists())

    def test_active_svg_rejected(self):
        variants = [
            '<script>evil()</script>',
            '<rect onclick="evil()"/>',
            '<image href="https://example.com/x"/>',
            '<foreignObject><div/></foreignObject>',
            '<rect style="fill:url(https://example.com/x)"/>',
            '<rect fill="url(https://example.com/x)"/>',
            '<rect fill="u\\72l(https://example.com/x)"/>',
            '<style>text{fill:red}</style>',
            '<?xml-stylesheet href="https://example.com/x"?>',
        ]
        path = self.root / "media/a.svg"
        for inner in variants:
            with self.subTest(inner=inner):
                path.write_text('<svg xmlns="http://www.w3.org/2000/svg">'+inner+'</svg>', encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.build(self.data)
                self.assertFalse((self.root / "result.zip").exists())
        path.write_text('<!DOCTYPE svg [<!ENTITY x "x">]><svg xmlns="http://www.w3.org/2000/svg">&x;</svg>')
        with self.assertRaises(ValueError):
            self.build(self.data)

    def test_bad_png(self):
        for invalid in (b"not PNG", PNG[:-12], PNG[:45] + bytes([PNG[45] ^ 1]) + PNG[46:]):
            with self.subTest(invalid=invalid):
                (self.root / "media/b.png").write_bytes(invalid)
                with self.assertRaises(ValueError):
                    self.build(self.data)

    def test_script_escape(self):
        self.data["events"][0]["text"] = "</script><script>bad()</script>"
        self.data["events"][0]["images"][0]["alt"] = "</script><script>bad()</script>"
        html = fragment(self.data, self.root)
        self.assertNotIn("<script>bad()</script>", html)
        self.assertIn(r"\u003c/script\u003e", html)


if __name__ == "__main__":
    unittest.main()
