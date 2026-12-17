"""Shrinks the built site: embedded charts and large inline stylesheets move
into files shared by the pages of a version (ADR 0110)."""

import base64
import hashlib
import io
import os
import re
from pathlib import Path

from PIL import Image

# inline styles below this many characters stay in the page
LARGE_STYLE_LENGTH = 5000
# where the extracted files go, inside the version's own folder
EXTRACTED_FOLDER = "assets/embedded"
# characters of the content hash that name an extracted file
HASH_LENGTH = 20

EMBEDDED_PNG = re.compile(r"data:image/png;base64,([A-Za-z0-9+/=]+)")
INLINE_STYLE = re.compile(r"<style([^>]*)>(.*?)</style>", re.DOTALL)


def _content_name(content, suffix):
    return hashlib.sha256(content).hexdigest()[:HASH_LENGTH] + suffix


def _extract_images(text, folder, link_prefix):
    def extract(match):
        png = base64.b64decode(match.group(1))
        path = folder / _content_name(png, ".webp")
        if not path.exists():
            image = Image.open(io.BytesIO(png))
            mode = "RGBA" if image.has_transparency_data else "RGB"

            # save aside, then rename: an interrupted run leaves no broken image
            # exact: keeps the colours under fully transparent pixels
            folder.mkdir(parents=True, exist_ok=True)
            unfinished = path.with_suffix(".tmp")
            image.convert(mode).save(unfinished, "WEBP", lossless=True, exact=True)
            unfinished.replace(path)
        return link_prefix + path.name

    return EMBEDDED_PNG.sub(extract, text)


def _extract_styles(html, folder, link_prefix):
    def extract(match):
        attributes, css = match.groups()
        if len(css) < LARGE_STYLE_LENGTH:
            return match.group(0)

        # links inside a stylesheet resolve from the stylesheet, not the page
        content = _extract_images(css, folder, link_prefix="").encode("utf8")
        path = folder / _content_name(content, ".css")
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return f'<link rel="stylesheet"{attributes} href="{link_prefix}{path.name}">'

    return INLINE_STYLE.sub(extract, html)


def shrink_site(site_dir):
    """Move embedded PNGs and large inline styles of a built site into files.

    The PNGs become lossless WebP files. Files are named by their content, so
    one used on several pages is stored once, and a second run changes nothing.

    Args:
        site_dir: The folder of one built site version, changed in place.

    """

    folder = Path(site_dir) / EXTRACTED_FOLDER
    for page in sorted(Path(site_dir).rglob("*.html")):
        # bytes in and out: text mode would rewrite the line endings
        html = page.read_bytes().decode("utf8")
        link_prefix = Path(os.path.relpath(folder, page.parent)).as_posix() + "/"

        # styles first: their images need links of their own
        shrunk = _extract_styles(html, folder, link_prefix)
        shrunk = _extract_images(shrunk, folder, link_prefix)
        if shrunk != html:
            page.write_bytes(shrunk.encode("utf8"))


def on_post_build(config):
    shrink_site(config.site_dir)
