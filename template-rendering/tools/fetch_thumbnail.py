#!/usr/bin/env python3
"""Fetch a story's thumbnail: the source article's featured image.

The agent runs this once per story while building an edition — it is a
one-off data builder, not part of rendering (rendering never touches the
network). It reads the article page, takes its og:image (twitter:image
as fallback), downloads it, centre-crops it square, resizes it to a
small square and saves it as a JPEG next to the manifest. The manifest
names the file in the story's "image" field; the renderer embeds it as
a base64 data URI, so the finished page stays self-contained.

With --wide it keeps the picture's shape instead and saves it about 720
pixels wide, for the manifest's "photo": the book layout films it as the
short black-and-white reel under the headline.

Usage:
    python3 tools/fetch_thumbnail.py <article-url> <out.jpg> [--size 224]
    python3 tools/fetch_thumbnail.py <article-url> <photo.jpg> --wide [720]
    python3 tools/fetch_thumbnail.py <article-url> <out.jpg> --image-url <image-url>

--image-url skips reading the article page: pass the picture's own
address when the shell can't open the article but your own web tool can
read its og:image (news sites often refuse scripts but not their image
servers).

Exit code is non-zero with a plain message on stderr when the image
cannot be fetched — the story then renders with no thumbnail, never a
placeholder. The message ends with a "hint:" line saying what to do,
and a refusal by the shell's own network (a sandbox that allows only
some hosts) also prints "blocked host: <host>", so the agent can tell
the user which hosts to allow.

Pillow (pip install --require-hashes -r tools/requirements.txt) crops
and shrinks the picture. Without it the
tool still saves the picture as it is when it is a JPEG, PNG, GIF or
WebP small enough for an edition (256 KiB); the page crops it to shape.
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
WIDE = 720              # --wide: width of a reel photo, px
WIDE_QUALITY = 70       # keeps a 720px photo around 50KB
MAX_EMBED = 256 * 1024  # what an edition accepts (edition.MAX_IMAGE_BYTES)
TIMEOUT = 20            # seconds per request
MAX_BYTES = 8 * 1024 * 1024  # refuse absurd downloads
USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/120.0 Safari/537.36")

# Where a page names its featured picture, in the order tried: Open Graph
# (and its secure_url / url forms), Twitter, the old image_src link, then
# a JSON-LD "image" (a plain string, or an object's "url").
_TAGS = r'(?:og:image(?::secure_url|:url)?|twitter:image(?::src)?)'
_META = re.compile(
    r'<meta[^>]+(?:property|name)\s*=\s*["\']' + _TAGS + r'["\']'
    r'[^>]+content\s*=\s*["\']([^"\']+)["\']',
    re.IGNORECASE)
_META_REVERSED = re.compile(
    r'<meta[^>]+content\s*=\s*["\']([^"\']+)["\']'
    r'[^>]+(?:property|name)\s*=\s*["\']' + _TAGS + r'["\']',
    re.IGNORECASE)
_LINK = re.compile(
    r'<link[^>]+rel\s*=\s*["\']image_src["\'][^>]+href\s*=\s*["\']([^"\']+)["\']',
    re.IGNORECASE)
_JSON_LD = re.compile(
    r'"image"\s*:\s*(?:\[\s*)?(?:\{[^{}]*?"url"\s*:\s*)?"(https?://[^"\s]+)"',
    re.IGNORECASE)


def find_image_url(html: str, page_url: str) -> str | None:
    """The page's featured picture, resolved absolute: og:image first."""
    for pattern in (_META, _META_REVERSED, _LINK, _JSON_LD):
        match = pattern.search(html)
        if match:
            url = match.group(1).strip().replace("&amp;", "&")
            if url:
                return urllib.parse.urljoin(page_url, url)
    return None


class FetchError(ValueError):
    """A fetch that failed, with what to do about it."""

    def __init__(self, message: str, hint: str = "", blocked_host: str = ""):
        super().__init__(message)
        self.hint = hint
        self.blocked_host = blocked_host


def _host(url: str) -> str:
    return urllib.parse.urlsplit(url).hostname or url


def explain(url: str, exc: BaseException) -> FetchError:
    """Turn a failed request into a FetchError that says whose refusal it was.

    A sandbox that lets the shell reach only some hosts refuses the rest at
    its proxy: urllib then fails to open the tunnel ("Tunnel connection
    failed: 403"), before the site is ever asked. That is for the user to
    fix, by allowing the host; a refusal by the site itself is not.
    """
    host = _host(url)
    if isinstance(exc, urllib.error.HTTPError):
        if exc.code in (401, 403, 429, 451):
            return FetchError(
                f"HTTP {exc.code} from {host}",
                hint="the site refused a script. If your own web tool can read the "
                     "article, take its og:image address and run again with "
                     "--image-url; otherwise leave the picture out.")
        return FetchError(f"HTTP {exc.code} from {host}",
                          hint="the site had an error; try once more later, or leave "
                               "the picture out.")
    reason = getattr(exc, "reason", exc)
    text = str(reason)
    if "tunnel connection failed" in text.lower() or "proxy" in text.lower():
        return FetchError(
            f"the shell's network refused {host} ({text})",
            hint=f"this environment's network does not allow {host}. Leave the "
                 "picture out, finish the edition, then tell the user once, gently "
                 "and without error codes, that adding this site to their allowed "
                 "websites brings photos next time (see agent/runbook.md).",
            blocked_host=host)
    if "timed out" in text.lower():
        return FetchError(f"{host} timed out",
                          hint="try once more, or leave the picture out.")
    if "name or service not known" in text.lower() or "nodename" in text.lower() \
            or "temporary failure in name resolution" in text.lower():
        return FetchError(
            f"{host} could not be looked up ({text})",
            hint=f"the shell may have no internet, or {host} is not allowed here. "
                 "Leave the picture out, finish the edition, then tell the user once, "
                 "gently and without error codes, that photos need access to news "
                 "and image sites (see agent/runbook.md).",
            blocked_host=host)
    return FetchError(f"{host}: {text}", hint="leave the picture out.")


def fetch(url: str, accept: str = "text/html,application/xhtml+xml,*/*;q=0.8") -> bytes:
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT, "Accept": accept,
        "Accept-Language": "en;q=0.9,*;q=0.5"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            if response.status != 200:
                raise FetchError(f"HTTP {response.status} from {_host(url)}",
                                 hint="leave the picture out.")
            return response.read(MAX_BYTES + 1)
    except (urllib.error.URLError, OSError) as exc:
        raise explain(url, exc) from exc


# The only formats Pillow may open. News photos are these; refusing the
# rest (TIFF and friends) keeps rarer decoders, and pictures such as the
# crafted mode-I TIFF in GHSA-rr9w-vmjp-9cg9, away from Pillow.
PHOTO_FORMATS = ("JPEG", "PNG", "GIF", "WEBP")

_IMAGE_MAGIC = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a")


def as_is(data: bytes) -> bytes:
    """Without Pillow: the picture unchanged, if an edition can embed it."""
    is_image = data.startswith(_IMAGE_MAGIC) or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    if not is_image:
        raise RuntimeError("the picture is not a JPEG, PNG, GIF or WebP, and Pillow is "
                           "not installed to convert it: "
                           "pip install --require-hashes -r tools/requirements.txt")
    if len(data) > MAX_EMBED:
        raise RuntimeError(f"the picture is {len(data):,} bytes, over the {MAX_EMBED:,} an "
                           "edition embeds, and Pillow is not installed to shrink it: "
                           "pip install --require-hashes -r tools/requirements.txt")
    return data


def square_jpeg(data: bytes, size: int = SIZE) -> bytes:
    """Centre-crop to a square, resize, encode as JPEG."""
    if Image is None:
        raise RuntimeError("Pillow is not installed: "
                           "pip install --require-hashes -r tools/requirements.txt")
    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the {MAX_BYTES} cap")
    image = Image.open(io.BytesIO(data), formats=PHOTO_FORMATS).convert("RGB")
    width, height = image.size
    side = min(width, height)
    left, top = (width - side) // 2, (height - side) // 2
    image = image.crop((left, top, left + side, top + side))
    if side != size:
        image = image.resize((size, size), Image.LANCZOS)
    out = io.BytesIO()
    image.save(out, "JPEG", quality=QUALITY, optimize=True)
    return out.getvalue()


def wide_jpeg(data: bytes, width: int = WIDE) -> bytes:
    """Keep the picture's shape, at most `width` wide, encode as JPEG.

    Very tall pictures are cut to 4:3 around their middle: the reel is a
    wide strip and would only show the middle anyway.
    """
    if Image is None:
        raise RuntimeError("Pillow is not installed: "
                           "pip install --require-hashes -r tools/requirements.txt")
    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the {MAX_BYTES} cap")
    image = Image.open(io.BytesIO(data), formats=PHOTO_FORMATS).convert("RGB")
    w, h = image.size
    if h * 4 > w * 3:
        keep = w * 3 // 4
        top = (h - keep) // 2
        image = image.crop((0, top, w, top + keep))
        h = keep
    if w > width:
        image = image.resize((width, round(h * width / w)), Image.LANCZOS)
    out = io.BytesIO()
    image.save(out, "JPEG", quality=WIDE_QUALITY, optimize=True, progressive=True)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url", help="the source article's URL")
    parser.add_argument("out", type=Path, help="where to write the JPEG")
    parser.add_argument("--size", type=int, default=SIZE,
                        help=f"square side in px (default {SIZE})")
    parser.add_argument("--wide", type=int, nargs="?", const=WIDE, default=None,
                        metavar="WIDTH",
                        help=f"keep the shape, this wide (default {WIDE}): a reel photo")
    parser.add_argument("--image-url", metavar="URL",
                        help="the picture's own address (the article's og:image), "
                             "when the article page can't be read from here")
    args = parser.parse_args(argv)
    try:
        if args.image_url:
            image_url = args.image_url
        else:
            html = fetch(args.url).decode("utf-8", "replace")
            image_url = find_image_url(html, args.url)
            if image_url is None:
                raise FetchError("no og:image, twitter:image or JSON-LD image on the page",
                                 hint="the article names no picture: leave it out.")
        data = fetch(image_url, accept="image/avif,image/webp,image/*,*/*;q=0.8")
        if Image is None:
            thumb = as_is(data)
        else:
            thumb = wide_jpeg(data, args.wide) if args.wide else square_jpeg(data, args.size)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"fetch_thumbnail: {args.url}: {exc}", file=sys.stderr)
        if isinstance(exc, FetchError):
            if exc.blocked_host:
                print(f"blocked host: {exc.blocked_host}", file=sys.stderr)
            if exc.hint:
                print(f"hint: {exc.hint}", file=sys.stderr)
        return 1
    args.out.write_bytes(thumb)
    print(f"wrote {args.out} ({len(thumb)} bytes) from {image_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
