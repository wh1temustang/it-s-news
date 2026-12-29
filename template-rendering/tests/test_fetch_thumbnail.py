"""Tests for tools/fetch_thumbnail.py: pick the featured image, crop square.

No network: find_image_url works on a snippet of page HTML, square_jpeg
works on bytes made in memory. The image tests skip when Pillow is
absent — the tool then fails loudly at run time instead.
"""
import importlib.util
import io
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

TOOLS = Path(__file__).parent.parent / "tools" / "fetch_thumbnail.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("fetch_thumbnail", TOOLS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

tool = load_tool()


class FindImageUrlTests(unittest.TestCase):
    def test_picks_og_image(self):
        html = ('<html><head><meta property="og:image" '
                'content="https://example.com/hero.jpg"></head></html>')
        self.assertEqual(tool.find_image_url(html, "https://example.com/a"),
                         "https://example.com/hero.jpg")

    def test_falls_back_to_twitter_image(self):
        html = ('<meta name="twitter:image" '
                'content="https://example.com/tw.jpg">')
        self.assertEqual(tool.find_image_url(html, "https://example.com/a"),
                         "https://example.com/tw.jpg")

    def test_resolves_a_relative_url(self):
        html = ('<meta property="og:image" content="/img/hero.jpg">')
        self.assertEqual(tool.find_image_url(html, "https://example.com/a/b"),
                         "https://example.com/img/hero.jpg")

    def test_no_image_tag_means_none(self):
        self.assertIsNone(tool.find_image_url("<html></html>",
                                              "https://example.com/a"))

    def test_reads_the_secure_url_form(self):
        html = '<meta property="og:image:secure_url" content="https://example.com/s.jpg">'
        self.assertEqual(tool.find_image_url(html, "https://example.com/a"),
                         "https://example.com/s.jpg")

    def test_falls_back_to_image_src_then_json_ld(self):
        link = '<link rel="image_src" href="https://example.com/l.jpg?w=1&amp;h=2">'
        self.assertEqual(tool.find_image_url(link, "https://example.com/a"),
                         "https://example.com/l.jpg?w=1&h=2")
        ld = ('<script type="application/ld+json">{"@type":"NewsArticle",'
              '"image":{"@type":"ImageObject","url":"https://example.com/ld.jpg"}}</script>')
        self.assertEqual(tool.find_image_url(ld, "https://example.com/a"),
                         "https://example.com/ld.jpg")
        ld_list = '{"image": ["https://example.com/one.jpg", "https://example.com/two.jpg"]}'
        self.assertEqual(tool.find_image_url(ld_list, "https://example.com/a"),
                         "https://example.com/one.jpg")

    def test_og_image_wins_over_the_others(self):
        html = ('<link rel="image_src" href="https://example.com/l.jpg">'
                '{"image": "https://example.com/ld.jpg"}'
                '<meta property="og:image" content="https://example.com/og.jpg">')
        self.assertEqual(tool.find_image_url(html, "https://example.com/a"),
                         "https://example.com/og.jpg")


class ExplainTests(unittest.TestCase):
    """A failed fetch says whose refusal it was, and what to do."""

    URL = "https://news.example.com/story"

    def test_the_sandbox_proxy_refusing_a_host_names_the_host(self):
        exc = urllib.error.URLError(OSError("Tunnel connection failed: 403 Forbidden"))
        err = tool.explain(self.URL, exc)
        self.assertEqual(err.blocked_host, "news.example.com")
        self.assertIn("allowed websites", err.hint)
        self.assertIn("without error codes", err.hint)

    def test_the_site_refusing_a_script_points_to_image_url(self):
        exc = urllib.error.HTTPError(self.URL, 403, "Forbidden", {}, None)
        err = tool.explain(self.URL, exc)
        self.assertEqual(err.blocked_host, "")
        self.assertIn("--image-url", err.hint)

    def test_a_timeout_is_not_a_block(self):
        err = tool.explain(self.URL, urllib.error.URLError(TimeoutError("timed out")))
        self.assertEqual(err.blocked_host, "")


class MainTests(unittest.TestCase):
    def setUp(self):
        self._fetch = tool.fetch
        self.asked = []

    def tearDown(self):
        tool.fetch = self._fetch

    def test_image_url_skips_the_article_page(self):
        png = b"\x89PNG\r\n\x1a\n" + b"\0" * 64
        def fake(url, accept=""):
            self.asked.append(url)
            return png
        tool.fetch = fake
        image = tool.Image
        tool.Image = None  # as without Pillow: the picture is kept as it is
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "p.jpg"
                with redirect_stdout(io.StringIO()):
                    code = tool.main(["https://news.example.com/a", str(out),
                                      "--image-url", "https://img.example.com/p.png"])
                self.assertEqual(code, 0)
                self.assertEqual(out.read_bytes(), png)
        finally:
            tool.Image = image
        self.assertEqual(self.asked, ["https://img.example.com/p.png"])

    def test_a_blocked_host_is_printed_for_the_agent(self):
        def fake(url, accept=""):
            raise tool.explain(url, urllib.error.URLError(
                OSError("Tunnel connection failed: 403 Forbidden")))
        tool.fetch = fake
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, redirect_stderr(err):
            code = tool.main(["https://news.example.com/a", str(Path(tmp) / "t.jpg")])
        self.assertEqual(code, 1)
        self.assertIn("blocked host: news.example.com", err.getvalue())
        self.assertIn("hint:", err.getvalue())


class AsIsTests(unittest.TestCase):
    """Without Pillow, a picture an edition can embed is kept unchanged."""

    def test_keeps_a_small_jpeg(self):
        jpeg = b"\xff\xd8\xff\xe0" + b"\0" * 100
        self.assertEqual(tool.as_is(jpeg), jpeg)

    def test_refuses_what_an_edition_would_refuse(self):
        with self.assertRaises(RuntimeError):
            tool.as_is(b"<html>not a picture</html>")
        with self.assertRaises(RuntimeError):
            tool.as_is(b"\xff\xd8\xff" + b"\0" * (tool.MAX_EMBED + 1))

    def test_the_cap_matches_the_edition(self):
        from itsnews_common import edition
        self.assertEqual(tool.MAX_EMBED, edition.MAX_IMAGE_BYTES)


@unittest.skipIf(Image is None, "Pillow not installed")
class SquareJpegTests(unittest.TestCase):
    def _photo(self, width, height, colour=(200, 30, 30)):
        image = Image.new("RGB", (width, height), colour)
        buf = io.BytesIO()
        image.save(buf, "PNG")
        return buf.getvalue()

    def test_a_wide_photo_becomes_a_small_square_jpeg(self):
        out = tool.square_jpeg(self._photo(800, 400))
        image = Image.open(io.BytesIO(out))
        self.assertEqual(image.size, (224, 224))
        self.assertEqual(image.format, "JPEG")
        self.assertLess(len(out), 25 * 1024)

    def test_a_small_photo_is_upscaled_to_the_square(self):
        image = Image.open(io.BytesIO(tool.square_jpeg(self._photo(100, 60))))
        self.assertEqual(image.size, (224, 224))

    def test_non_image_bytes_fail(self):
        with self.assertRaises(Exception):
            tool.square_jpeg(b"not an image at all")

    def test_a_tiff_is_refused(self):
        """Only news photo formats reach Pillow's decoders (GHSA-rr9w-vmjp-9cg9)."""
        buf = io.BytesIO()
        Image.new("I", (8, 8)).save(buf, "TIFF")
        for convert in (tool.square_jpeg, tool.wide_jpeg):
            with self.assertRaises(OSError):
                convert(buf.getvalue())

    def test_webp_and_gif_still_work(self):
        for fmt in ("WEBP", "GIF"):
            buf = io.BytesIO()
            Image.new("RGB", (300, 200), (10, 120, 40)).save(buf, fmt)
            self.assertEqual(Image.open(io.BytesIO(tool.wide_jpeg(buf.getvalue()))).format, "JPEG")


if __name__ == "__main__":
    unittest.main()
