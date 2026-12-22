"""URLs in speaker text become links in the static transcript; everything else stays escaped plain text."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import linkify


class LinkifyTest(unittest.TestCase):
    def test_url_becomes_link_and_trailing_punctuation_stays_text(self):
        self.assertEqual(
            linkify("見て: https://example.com/live.html。(https://a.b/c)."),
            '見て: <a href="https://example.com/live.html" target="_blank" rel="noopener">https://example.com/live.html</a>。'
            '(<a href="https://a.b/c" target="_blank" rel="noopener">https://a.b/c</a>).')

    def test_markup_is_escaped(self):
        self.assertEqual(
            linkify('<b>x</b> https://e.com/?a=1&b="2"'),
            '&lt;b&gt;x&lt;/b&gt; <a href="https://e.com/?a=1&amp;b=" target="_blank" rel="noopener">https://e.com/?a=1&amp;b=</a>&quot;2&quot;')

    def test_other_schemes_and_bare_scheme_stay_text(self):
        self.assertEqual(linkify("javascript:alert(1) https:// ftp://x"), "javascript:alert(1) https:// ftp://x")

    def test_text_without_url_is_plain_escaped(self):
        self.assertEqual(linkify("a < b"), "a &lt; b")


if __name__ == "__main__":
    unittest.main()
