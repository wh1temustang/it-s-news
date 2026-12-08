#!/usr/bin/env python3
"""Fetch a story's thumbnail: the source article's featured image.

The agent runs this once per story while building an edition — it is a
one-off data builder, not part of rendering (rendering never touches the
network). It reads the article page, takes its og:image (twitter:image
as fallback), downloads it, centre-crops it square, resizes it to a
small square and saves it as a JPEG next to the manifest. The manifest
names the file in the story's "image" field; the renderer embeds it as
a base64 data URI, so the finished page stays self-contained.

Usage:
    python3 tools/fetch_thumbnail.py <article-url> <out.jpg> [--size 224]

Exit code is non-zero with a plain message on stderr when the image
cannot be fetched — the story then renders with no thumbnail, never a
placeholder. Needs Pillow (pip install pillow).
"""
from __future__ import annotations

import argparse
import io
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover - import-time guard
    Image = None  # type: ignore[assignment]

SIZE = 224              # square side, px (112px shown at 2x for retina)
QUALITY = 78            # JPEG quality: keeps a 224px photo under ~25KB
TIMEOUT = 20            # seconds per request
MAX_BYTES = 8 * 1024 * 1024  # refuse absurd downloads
USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/120.0 Safari/537.36")

_META = re.compile(
    r'<meta[^>]+(?:property|name)\s*=\s*["\'](?:og:image|twitter:image)["\']'
    r'[^>]+content\s*=\s*["\']([^"\']+)["\']',
    re.IGNORECASE)
_META_REVERSED = re.compile(
    r'<meta[^>]+content\s*=\s*["\']([^"\']+)["\']'
    r'[^>]+(?:property|name)\s*=\s*["\'](?:og:image|twitter:image)["\']',
    re.IGNORECASE)


def find_image_url(html: str, page_url: str) -> str | None:
    """The page's og:image (twitter:image fallback), resolved absolute."""
    for pattern in (_META, _META_REVERSED):
        match = pattern.search(html)
        if match:
            url = match.group(1).strip()
            if url:
                return urllib.parse.urljoin(page_url, url)
    return None


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            if response.status != 200:
                raise ValueError(f"HTTP {response.status}")
            return response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise ValueError(str(exc.reason)) from exc


def square_jpeg(data: bytes, size: int = SIZE) -> bytes:
    """Centre-crop to a square, resize, encode as JPEG."""
    if Image is None:
        raise RuntimeError("Pillow is not installed: pip install pillow")
    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the {MAX_BYTES} cap")
    image = Image.open(io.BytesIO(data)).convert("RGB")
    width, height = image.size
    side = min(width, height)
    left, top = (width - side) // 2, (height - side) // 2
    image = image.crop((left, top, left + side, top + side))
    if side != size:
        image = image.resize((size, size), Image.LANCZOS)
    out = io.BytesIO()
    image.save(out, "JPEG", quality=QUALITY, optimize=True)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url", help="the source article's URL")
    parser.add_argument("out", type=Path, help="where to write the JPEG")
    parser.add_argument("--size", type=int, default=SIZE,
                        help=f"square side in px (default {SIZE})")
    args = parser.parse_args(argv)
    try:
        html = fetch(args.url).decode("utf-8", "replace")
        image_url = find_image_url(html, args.url)
        if image_url is None:
            raise ValueError("no og:image or twitter:image on the page")
        data = fetch(image_url)
        thumb = square_jpeg(data, args.size)
    except (ValueError, RuntimeError) as exc:
        print(f"fetch_thumbnail: {args.url}: {exc}", file=sys.stderr)
        return 1
    args.out.write_bytes(thumb)
    print(f"wrote {args.out} ({len(thumb)} bytes) from {image_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
