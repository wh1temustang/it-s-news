"""Tests for tools/fetch_thumbnail.py: pick the featured image, crop square.

No network: find_image_url works on a snippet of page HTML, square_jpeg
works on bytes made in memory. The image tests skip when Pillow is
absent — the tool then fails loudly at run time instead.
"""
import importlib.util
import io
import unittest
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


if __name__ == "__main__":
    unittest.main()
