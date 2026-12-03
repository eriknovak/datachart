"""Tests for overprinted fills: overlaps show the colours multiplied (ADR 0102)."""

import base64
import io
import os
import re
import struct
import tempfile
import time
import unittest
import warnings
from importlib.util import find_spec

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

from datachart.charts import (
    BarChart,
    LineChart,
    PyramidChart,
    RadialChart,
    ScatterChart,
    ScatterMatrix,
)
from datachart.config import config
from datachart.constants import BAR_MODE, OVERPRINT, THEME
from datachart.utils import Panel, save_figure

# the tolerance of the ticket: 2/255 per channel
TOLERANCE = 2.0

BLUE = [{"label": label, "y": y} for label, y in zip("ABC", [4.0, 6.0, 3.0])]
RED = [{"label": label, "y": y} for label, y in zip("ABC", [6.0, 3.0, 5.0])]
BLUE_STYLE = {"plot_bar_color": "#2B59C3", "plot_bar_alpha": 0.8}
RED_STYLE = {"plot_bar_color": "#E8463A", "plot_bar_alpha": 0.6}


def overlaid_bars(order="blue", **settings):
    """The two overlaid bar series, in `order` ("blue" first or "red" first)."""
    series = [(BLUE, BLUE_STYLE), (RED, RED_STYLE)]
    if order == "red":
        series.reverse()
    return BarChart(
        [data for data, _ in series],
        style=[style for _, style in series],
        bar_mode=BAR_MODE.OVERLAY,
        **settings,
    )


def flat(y):
    """One flat line series at height `y` over x = 0..4."""
    return [{"x": x, "y": float(y)} for x in range(5)]


def two_areas(low=4.0, **settings):
    """Two flat area series, at 6 and at `low`, filled down to zero."""
    return LineChart([flat(6), flat(low)], show_area=True, ymin=0, **settings)


def twin_area_panel(high):
    """A flat area at 4 on the host value axis and the `high` area on the twin."""
    host = LineChart(flat(4), show_area=True)
    twin = LineChart(high, show_area=True)
    return Panel(
        [{"figure": host, "y_axis": "left"}, {"figure": twin, "y_axis": "right"}],
        ymin=0,
    )


def on_and_off(build, **settings):
    """`build(**settings)` called with overprint on, then off."""
    figures = []
    for mode in (OVERPRINT.MULTIPLY, None):
        config.update({"plot_overprint": mode})
        figures.append(build(**settings))
    return figures


def pixel(figure, ax, x, y):
    """The RGB (0-255) of the canvas pixel at data point (x, y)."""
    figure.canvas.draw()
    buffer = np.asarray(figure.canvas.buffer_rgba())
    px, py = ax.transData.transform((x, y))
    row, col = int(buffer.shape[0] - py), int(px)
    return buffer[row, col, :3].astype(float)


def over(backdrop, color, alpha):
    """A fill of `color` and `alpha` multiplied over `backdrop`, per channel."""
    return (1 - alpha) * backdrop + alpha * backdrop * np.asarray(color)


def face(ax):
    return np.asarray(mcolors.to_rgb(ax.get_facecolor()))


def fill(color, alpha):
    return np.asarray(mcolors.to_rgb(color)), alpha


class TestOverprintKey(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_unknown_value_raises_the_constant_check(self):
        """A value outside `OVERPRINT` raises the shared constant-class error."""
        config.update({"plot_overprint": "screen"})
        with self.assertRaisesRegex(
            ValueError, r"Invalid `plot_overprint` value 'screen'"
        ):
            BarChart([BLUE, RED], bar_mode=BAR_MODE.OVERLAY)


class TestOverprintBars(unittest.TestCase):
    def setUp(self):
        config.update({"plot_overprint": OVERPRINT.MULTIPLY})

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def expected_overlap(self, ax):
        blue, red = fill(*BLUE_STYLE.values()), fill(*RED_STYLE.values())
        return 255 * over(over(face(ax), *blue), *red)

    def test_overlap_pixel_is_the_multiply_composite(self):
        """Where two overlaid bars cross, the pixel is the two fills multiplied."""
        figure = overlaid_bars("blue")
        ax = figure.axes[0]
        # both bars cover category A below y = 4
        np.testing.assert_allclose(
            pixel(figure, ax, 0, 2.3), self.expected_overlap(ax), atol=TOLERANCE
        )

    def test_reversed_order_gives_the_same_overlap(self):
        """The overlap colour does not depend on which series is drawn first."""
        figure = overlaid_bars("red")
        ax = figure.axes[0]
        np.testing.assert_allclose(
            pixel(figure, ax, 0, 2.3), self.expected_overlap(ax), atol=TOLERANCE
        )

    def test_fill_over_the_face_alone_keeps_its_colour(self):
        """Where only one fill covers the face, it shows its colour over the face."""
        figure = overlaid_bars("blue")
        ax = figure.axes[0]
        # only the red bar of category A rises past y = 4
        expected = 255 * over(face(ax), *fill(*RED_STYLE.values()))
        np.testing.assert_allclose(pixel(figure, ax, 0, 5.3), expected, atol=TOLERANCE)


class TestOverprintFills(unittest.TestCase):
    def setUp(self):
        config.update({"plot_overprint": OVERPRINT.MULTIPLY})

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_line_area_fills_overprint(self):
        """Two area fills under lines multiply where they cross."""
        figure = two_areas()
        ax = figure.axes[0]
        areas = [c for c in ax.collections if len(c.get_paths())]
        colors = [
            fill(a.get_facecolor()[0][:3], a.get_facecolor()[0][3]) for a in areas
        ]
        expected = 255 * over(over(face(ax), *colors[0]), *colors[1])
        np.testing.assert_allclose(
            pixel(figure, ax, 2.3, 1.3), expected, atol=TOLERANCE
        )

    def test_regression_band_multiplies_over_a_tinted_face(self):
        """A confidence band multiplies over the face, unlike an alpha blend."""
        # over white, multiply and alpha blending agree; a tinted face tells
        config.update({"axes_facecolor": "#F2DFB8"})
        x = np.linspace(0, 10, 30)
        points = [
            {"x": float(v), "y": float(2 * v + 3 * (-1) ** i)} for i, v in enumerate(x)
        ]
        figure = ScatterChart(points, show_regression=True, show_ci=True)
        ax = figure.axes[0]
        band = next(c for c in ax.collections if c.get_alpha() == 0.15)
        color = fill(band.get_facecolor()[0][:3], band.get_alpha())
        # inside the band near its wide end, off the line and the points
        expected = 255 * over(face(ax), *color)
        np.testing.assert_allclose(
            pixel(figure, ax, 0.5, 2.2), expected, atol=TOLERANCE
        )

    def test_lines_stay_above_the_fills(self):
        """A line under another series' fill keeps its own colour, unmultiplied."""
        figure = two_areas(low=3.0)
        ax = figure.axes[0]
        low_line = next(line for line in ax.lines if line.get_ydata()[0] == 3.0)
        expected = 255 * np.asarray(mcolors.to_rgb(low_line.get_color()))
        # the lower line runs under the upper series' fill
        np.testing.assert_allclose(
            pixel(figure, ax, 2.3, 3.0), expected, atol=TOLERANCE
        )

    def test_radial_area_fills_overprint(self):
        """Two radial area fills multiply where they cross, over the round face."""
        # over white, multiply and alpha blending agree; a tinted face tells
        config.update({"axes_facecolor": "#F2DFB8"})
        spokes = list("NESW")
        series = [
            [{"label": d, "y": 6.0} for d in spokes],
            [{"label": d, "y": 4.0} for d in spokes],
        ]
        figure = RadialChart(series, show_area=True)
        ax = figure.axes[0]
        areas = [c for c in ax.collections if len(c.get_paths())]
        colors = [
            fill(a.get_facecolor()[0][:3], a.get_facecolor()[0][3]) for a in areas
        ]
        expected = 255 * over(over(face(ax), *colors[0]), *colors[1])
        # inside both fills, off the spokes and the grid rings
        np.testing.assert_allclose(
            pixel(figure, ax, np.pi / 4 + 0.2, 1.3), expected, atol=TOLERANCE
        )

    def test_twin_axis_fills_multiply_with_host_fills(self):
        """A fill on the twin value axis multiplies with one on the host axis."""
        config.update({"axes_facecolor": "#F2DFB8", "plot_area_alpha": 0.7})
        figure = twin_area_panel(flat(400))
        host, twin = figure.get_axes()
        colors = [
            fill(c.get_facecolor()[0][:3], c.get_facecolor()[0][3])
            for ax in (host, twin)
            for c in ax.collections
            if len(c.get_paths())
        ]
        expected = 255 * over(over(face(host), *colors[0]), *colors[1])
        np.testing.assert_allclose(
            pixel(figure, host, 2.3, 1.3), expected, atol=TOLERANCE
        )

    def test_a_reused_figure_overprints_only_its_own_fills(self):
        """A figure composed again after a rule-carrying Panel draws no ghost fills."""
        config.update({"axes_facecolor": "#F2DFB8", "plot_area_alpha": 0.7})
        low = LineChart(flat(4), show_area=True)
        high = LineChart(flat(6), show_area=True)
        Panel([low, high], emphasis_rule={"top": 1}, ymin=0)
        figure = Panel([low], ymin=0)
        ax = figure.axes[0]
        area = next(c for c in ax.collections if len(c.get_paths()))
        color = fill(area.get_facecolor()[0][:3], area.get_facecolor()[0][3])
        expected = 255 * over(face(ax), *color)
        np.testing.assert_allclose(
            pixel(figure, ax, 2.3, 1.3), expected, atol=TOLERANCE
        )

    def test_density_fills_on_the_matrix_diagonal_overprint(self):
        """Two hue groups' density fills on the diagonal multiply where they cross."""
        rng = np.random.default_rng(7)
        size = 200
        data = {
            "a": rng.normal(0, 1, size).tolist(),
            "b": rng.normal(0, 1, size).tolist(),
            "group": ["p"] * (size // 2) + ["q"] * (size // 2),
        }
        figure = ScatterMatrix(data=data, hue="group", diagonal="kde")
        # the first diagonal cell's density axes: one curve per hue group
        ax = next(ax for ax in figure.axes if len(ax.lines) == 2)
        fills = [c for c in ax.collections if len(c.get_paths())]
        colors = [
            fill(c.get_facecolor()[0][:3], c.get_facecolor()[0][3]) for c in fills
        ]
        self.assertEqual(len(colors), 2)
        expected = 255 * over(over(face(ax), *colors[0]), *colors[1])
        # low under both curves, off the grid lines
        np.testing.assert_allclose(
            pixel(figure, ax, 0.0, 0.03), expected, atol=TOLERANCE
        )

    def test_pyramid_bars_draw_as_with_overprint_off(self):
        """A pyramid's two sides never overlap, so its bars do not overprint."""
        config.update({"axes_facecolor": "#F2DFB8"})
        ages = ["0-14", "15-29", "30-44"]
        sides = [
            [{"label": a, "y": v} for a, v in zip(ages, [12, 18, 22])],
            [{"label": a, "y": v} for a, v in zip(ages, [11, 19, 24])],
        ]
        on = PyramidChart(sides)
        config.update({"plot_overprint": None})
        off = PyramidChart(sides)
        # inside the left side's middle bar
        for figure in (on, off):
            figure.canvas.draw()
        np.testing.assert_allclose(
            pixel(on, on.axes[0], -9.0, 1.0),
            pixel(off, off.axes[0], -9.0, 1.0),
            atol=TOLERANCE,
        )


class TestOverprintOff(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_key_none_adds_no_composite(self):
        """With the key None, a drawn chart gains no composite artist."""
        figure = two_areas()
        figure.canvas.draw()
        self.assertEqual([artist for ax in figure.axes for artist in ax.artists], [])


class TestOverprintKeepsTheChart(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_legend_swatches_draw_as_with_overprint_off(self):
        """The legend's swatches keep their colours: they are never overprinted."""
        on, off = on_and_off(overlaid_bars, subtitle=["blue", "red"], show_legend=True)
        for figure in (on, off):
            figure.canvas.draw()
        handles = on.axes[0].get_legend().legend_handles
        self.assertEqual(len(handles), 2)
        self.assertEqual(len(off.axes[0].get_legend().legend_handles), 2)
        renderer = on.canvas.get_renderer()
        ax_on, ax_off = on.axes[0], off.axes[0]
        for handle in handles:
            x, y = handle.get_window_extent(renderer).get_points().mean(axis=0)
            point = ax_on.transData.inverted().transform((x, y))
            np.testing.assert_allclose(
                pixel(on, ax_on, *point), pixel(off, ax_off, *point), atol=TOLERANCE
            )

    def test_data_limits_match_overprint_off(self):
        """Autoscaling reads the overprinted marks as it reads them today."""
        on, off = on_and_off(overlaid_bars)
        self.assertEqual(on.axes[0].get_xlim(), off.axes[0].get_xlim())
        self.assertEqual(on.axes[0].get_ylim(), off.axes[0].get_ylim())

    def test_muted_colours_are_muted_before_they_multiply(self):
        """A background-emphasis series multiplies in its muted colour."""
        config.update({"plot_overprint": OVERPRINT.MULTIPLY})
        figure = overlaid_bars(emphasis=[None, "background"])
        ax = figure.axes[0]
        blue, red = (
            (patch.get_facecolor()[:3], patch.get_facecolor()[3])
            for patch in (ax.patches[0], ax.patches[3])
        )
        self.assertNotEqual(red[0], mcolors.to_rgb(RED_STYLE["plot_bar_color"]))
        expected = 255 * over(over(face(ax), *blue), *red)
        np.testing.assert_allclose(pixel(figure, ax, 0, 2.3), expected, atol=TOLERANCE)

    def test_error_bars_draw_above_the_fills(self):
        """An error bar under another series' fill keeps its own colour."""
        # a light bar: a black one multiplied would stay black and pass
        config.update(
            {"plot_overprint": OVERPRINT.MULTIPLY, "plot_bar_error_color": "#F2C14E"}
        )
        records = [{**record, "yerr": 0.5} for record in BLUE]
        figure = BarChart(
            [records, RED],
            style=[BLUE_STYLE, RED_STYLE],
            bar_mode=BAR_MODE.OVERLAY,
            show_yerr=True,
        )
        ax = figure.axes[0]
        bars = next(c for c in ax.collections if len(c.get_segments()))
        expected = 255 * np.asarray(bars.get_colors()[0][:3])
        # the blue error bar at A runs from 3.5 to 4.5, under the red fill
        np.testing.assert_allclose(pixel(figure, ax, 0, 4.3), expected, atol=TOLERANCE)


def png_width(data: bytes) -> int:
    """The pixel width in a PNG's header."""
    return struct.unpack(">I", data[16:20])[0]


class TestOverprintVectorOutput(unittest.TestCase):
    SAVE_DPI = 150
    # the composite is cropped to its covered pixels, a few short at each edge
    EDGE_PIXELS = 3

    def setUp(self):
        # registered first, so a save that raises still resets the config
        self.addCleanup(config.set_theme, THEME.DEFAULT)
        self.addCleanup(plt.close, "all")
        config.update({"plot_overprint": OVERPRINT.MULTIPLY})
        self.figure = two_areas(title="Two colours")
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        pdf, svg = save_figure(
            self.figure,
            os.path.join(self.folder.name, "chart"),
            dpi=self.SAVE_DPI,
            fmt=["pdf", "svg"],
        )
        with open(pdf, "rb") as file:
            self.pdf = file.read()
        with open(svg, encoding="utf-8") as file:
            self.svg = file.read()
        # the fills span the axes, so the composite spans its width
        ax = self.figure.axes[0]
        self.width = ax.bbox.width / self.figure.dpi * self.SAVE_DPI

    def test_pdf_embeds_one_image_at_the_save_dpi_and_vector_text(self):
        """The PDF holds the composite as one image; its text stays fonts."""
        # one drawn image, whose transparency is its soft mask; a palette
        # inside the image dictionary may hold any byte, so match no span
        self.assertEqual(len(re.findall(rb"/SMask \d+ 0 R", self.pdf)), 1)
        width = int(re.search(rb"/Subtype /Image /Width (\d+)", self.pdf).group(1))
        self.assertAlmostEqual(width, self.width, delta=self.EDGE_PIXELS)
        self.assertIn(b"/Type /Font", self.pdf)

    def test_svg_embeds_one_image_at_the_save_dpi_and_vector_text(self):
        """The SVG holds the composite as one image; its text stays glyph paths."""
        images = re.findall(
            r'<image[^>]*xlink:href="data:image/png;base64,([^"]+)"', self.svg
        )
        self.assertEqual(len(images), 1)
        width = png_width(base64.b64decode(images[0]))
        self.assertAlmostEqual(width, self.width, delta=self.EDGE_PIXELS)
        # matplotlib writes each text as a group of glyph references
        self.assertRegex(self.svg, r'<g id="text_\d+">[\s\S]*?<use xlink:href="#')


def show_interactive(figure) -> list:
    """Show `figure` with the hover extra; the overprint warnings it raised."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        figure.show(interactive=True)
    return [w for w in caught if "overprint" in str(w.message)]


@unittest.skipUnless(find_spec("mplcursors"), "needs the interactive extra")
class TestOverprintInteractive(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_hover_renders_overprint_off_with_one_warning(self):
        """Under the hover extra the fills blend as with overprint off, once warned."""
        on, off = on_and_off(overlaid_bars)
        caught = show_interactive(on)
        self.assertEqual(len(caught), 1)
        ax_on, ax_off = on.axes[0], off.axes[0]
        np.testing.assert_allclose(
            pixel(on, ax_on, 0, 2.3), pixel(off, ax_off, 0, 2.3), atol=TOLERANCE
        )
        # a second show of the same figure warns no more
        self.assertEqual(show_interactive(on), [])

    def test_hover_screen_matches_overprint_off_on_a_twin_axis(self):
        """On screen, every fill draws in its own axes at its own zorder again."""
        config.update({"plot_area_alpha": 0.7})
        rising = [{"x": x, "y": 300.0 + 50 * x} for x in range(5)]
        shown, off = on_and_off(twin_area_panel, high=rising)
        show_interactive(shown)
        canvases = []
        for figure in (shown, off):
            figure.canvas.draw()
            canvases.append(np.asarray(figure.canvas.buffer_rgba())[..., :3])
        np.testing.assert_allclose(*canvases, atol=TOLERANCE)

    def test_a_save_after_hover_stays_overprinted(self):
        """Saving a figure shown with the hover extra still multiplies its fills."""
        config.update({"plot_overprint": OVERPRINT.MULTIPLY})
        shown, fresh = overlaid_bars(), overlaid_bars()
        show_interactive(shown)
        ax = shown.axes[0]
        buffer = io.BytesIO()
        shown.savefig(buffer, format="rgba", dpi=shown.dpi)
        width, height = shown.canvas.get_width_height()
        saved = np.frombuffer(buffer.getvalue(), np.uint8).reshape(height, width, 4)
        px, py = ax.transData.transform((0, 2.3))
        np.testing.assert_allclose(
            saved[int(height - py), int(px), :3].astype(float),
            pixel(fresh, fresh.axes[0], 0, 2.3),
            atol=TOLERANCE,
        )


class TestOverprintRenderTime(unittest.TestCase):
    # the ticket's bound: saving a 6 x 4 inch chart of two overlapping areas
    # as a PNG at 150 dpi takes at most twice as long with overprint on; the
    # chart is built outside the clock, and vector saves are not bound (ADR 0102)
    MAX_RATIO = 2.0
    RUNS = 15

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def median_render(self, mode) -> float:
        """The median seconds to save the chart as a PNG with `mode`."""
        config.update({"plot_overprint": mode})
        x = np.arange(40)
        lines = [
            [{"x": int(i), "y": float(v)} for i, v in zip(x, 5 + 3 * np.sin(x / 4 + k))]
            for k in (0, 2)
        ]
        times = []
        for _ in range(self.RUNS):
            figure = LineChart(lines, show_area=True, figsize=(6, 4))
            start = time.perf_counter()
            figure.savefig(io.BytesIO(), format="png", dpi=150)
            times.append(time.perf_counter() - start)
            plt.close(figure)
        return float(np.median(times))

    def test_overprint_at_most_doubles_the_render_time(self):
        """Overprint on saves the two-area chart as a PNG in at most twice the time."""
        # a warm-up, so imports and font caches count against neither mode
        self.median_render(None)
        off = self.median_render(None)
        on = self.median_render(OVERPRINT.MULTIPLY)
        self.assertLessEqual(on / off, self.MAX_RATIO, f"on {on:.4f}s, off {off:.4f}s")
