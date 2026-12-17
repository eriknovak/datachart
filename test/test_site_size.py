"""Tests for shrinking the built docs site and checking its size (ADR 0110)."""

import base64
import io
import re
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

# the docs hooks are scripts, not a package
HOOK_FILE = Path(__file__).parents[1] / "docs" / "hooks" / "site_size.py"
hook = runpy.run_path(str(HOOK_FILE))
check_site_size, shrink_site = hook["check_site_size"], hook["shrink_site"]

MEGABYTE = 10**6
# long enough to be moved out of the page
LARGE_CSS = ".cell{color:#123456}\n" * 300


def png_bytes():
    """A PNG of random colours, with colour kept under its transparent pixels."""
    pixels = np.random.default_rng(0).integers(0, 256, (12, 9, 4), dtype=np.uint8)
    pixels[:4, :, 3] = 0
    buffer = io.BytesIO()
    Image.fromarray(pixels, "RGBA").save(buffer, "PNG")
    return buffer.getvalue()


def data_uri(png):
    return "data:image/png;base64," + base64.b64encode(png).decode()


def pixels_of(source):
    return np.asarray(Image.open(source).convert("RGBA"))


class TestShrinkSite(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.site = Path(folder.name)

    def write_page(self, path, body):
        page = self.site / path
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(f"<html><body>{body}</body></html>", encoding="utf8")
        return page

    def image_links(self, page):
        links = re.findall(r'<img src="([^"]+)"', page.read_text(encoding="utf8"))
        return [(page.parent / link).resolve() for link in links]

    def test_transparent_image_keeps_its_pixels(self):
        png = png_bytes()
        page = self.write_page("index.html", f'<img src="{data_uri(png)}">')

        shrink_site(self.site)

        [image] = self.image_links(page)
        self.assertEqual(image.suffix, ".webp")
        np.testing.assert_array_equal(pixels_of(image), pixels_of(io.BytesIO(png)))

    def test_image_on_pages_at_two_depths_is_stored_once(self):
        tag = f'<img src="{data_uri(png_bytes())}">'
        top = self.write_page("index.html", tag)
        deep = self.write_page("guides/charts/line/index.html", tag)

        shrink_site(self.site)

        self.assertEqual(self.image_links(top), self.image_links(deep))
        self.assertEqual(len(list(self.site.rglob("*.webp"))), 1)

    def test_large_style_becomes_a_stylesheet_at_the_same_position(self):
        page = self.write_page(
            "guide/index.html",
            f'<p>a</p><style type="text/css">{LARGE_CSS}</style><p>b</p>',
        )

        shrink_site(self.site)

        html = page.read_text(encoding="utf8")
        [link] = re.findall(
            r'<p>a</p><link rel="stylesheet" type="text/css" href="([^"]+)"><p>b</p>',
            html,
        )
        stylesheet = page.parent / link
        self.assertEqual(stylesheet.read_text(encoding="utf8"), LARGE_CSS)

    def test_image_inside_a_moved_style_resolves_from_the_stylesheet(self):
        png = png_bytes()
        css = LARGE_CSS + f".tab{{background:url({data_uri(png)})}}"
        self.write_page("guide/line/index.html", f"<style>{css}</style>")

        shrink_site(self.site)

        [stylesheet] = self.site.rglob("*.css")
        [link] = re.findall(r"url\(([^)]+)\)", stylesheet.read_text(encoding="utf8"))
        np.testing.assert_array_equal(
            pixels_of(stylesheet.parent / link), pixels_of(io.BytesIO(png))
        )

    def test_small_style_stays_inline(self):
        page = self.write_page("index.html", "<style>.a{color:red}</style>")
        before = page.read_bytes()

        shrink_site(self.site)

        self.assertEqual(page.read_bytes(), before)

    def test_second_run_changes_nothing(self):
        tag = f'<img src="{data_uri(png_bytes())}">'
        self.write_page("guide/index.html", f"<style>{LARGE_CSS}</style>{tag}")
        shrink_site(self.site)
        before = self.snapshot()

        shrink_site(self.site)

        self.assertEqual(self.snapshot(), before)

    def test_rerun_after_an_interrupted_save_keeps_the_pixels(self):
        png = png_bytes()
        page = self.write_page("index.html", f'<img src="{data_uri(png)}">')

        def interrupted_save(image, path, *args, **kwargs):
            Path(path).write_bytes(b"")
            raise KeyboardInterrupt

        with mock.patch.object(Image.Image, "save", interrupted_save):
            with self.assertRaises(KeyboardInterrupt):
                shrink_site(self.site)
        shrink_site(self.site)

        [image] = self.image_links(page)
        np.testing.assert_array_equal(pixels_of(image), pixels_of(io.BytesIO(png)))

    def snapshot(self):
        return {p: p.read_bytes() for p in self.site.rglob("*") if p.is_file()}


class TestCheckSiteSize(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.pages = Path(folder.name)

    def write_version(self, name, megabytes):
        """A version folder holding one sparse file, which takes no disk space."""
        folder = self.pages / name / "assets"
        folder.mkdir(parents=True)
        with open(folder / "chart.webp", "wb") as file:
            file.truncate(megabytes * MEGABYTE)

    def test_symlinked_version_counts_as_a_full_copy(self):
        self.write_version("1.2.0", 300)
        (self.pages / "latest").symlink_to("1.2.0")

        self.assertEqual(check_site_size(self.pages), 600 * MEGABYTE)

    def test_rejects_a_site_over_the_cap_and_names_each_size(self):
        self.write_version("1.2.0", 400)
        self.write_version("dev", 150)
        (self.pages / "latest").symlink_to("1.2.0")

        with self.assertRaises(ValueError) as caught:
            check_site_size(self.pages)

        message = str(caught.exception)
        for part in ("950.0 MB", "1.2.0: 400.0 MB", "latest: 400.0", "dev: 150.0"):
            self.assertIn(part, message)


if __name__ == "__main__":
    unittest.main()
