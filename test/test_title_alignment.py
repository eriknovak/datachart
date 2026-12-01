"""Titles and subtitles align on the plot area, per the theme (issue #359)."""

import io
import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mimage

from datachart.charts import LineChart, RadialChart
from datachart.config import config
from datachart.utils import Grid, Panel
from datachart.utils._internal.figures import anchor_title, new_figure

LINE = [{"x": x, "y": x * x} for x in range(5)]
RADIAL = [{"label": d, "y": y} for d, y in zip("NESW", [4.0, 7.0, 3.0, 6.0])]

# one pixel of slack: a glyph's side bearing
PIXEL = 1.0
# the tight bounding box pads 0.1 inch: 10 pixels at this dpi, half kept clear
DPI = 100
BORDER = 5
# a channel below this is ink, not the white background
INK = 0.5


def text_extent(figure, text):
    """The window extent of `text`, after the figure has been drawn."""
    figure.canvas.draw()
    return text.get_window_extent(figure.canvas.get_renderer())


def span(axes):
    """The display-space left and right edges of the axes' plot areas, together."""
    boxes = [ax.get_window_extent() for ax in axes]
    return min(box.x0 for box in boxes), max(box.x1 for box in boxes)


def axes_titled(figure, title):
    """The one axes whose own title reads `title`."""
    return next(ax for ax in figure.axes if ax.get_title() == title)


def text_reading(figure, content):
    """The one axes text, such as a nested grid heading, that reads `content`."""
    return next(t for ax in figure.axes for t in ax.texts if t.get_text() == content)


class AlignmentAssertions(unittest.TestCase):
    def tearDown(self):
        config.reset()

    def assertLeftAligned(self, figure, text, axes):
        extent = text_extent(figure, text)
        left, _ = span(axes)
        self.assertAlmostEqual(extent.x0, left, delta=PIXEL)

    def assertCentred(self, figure, text, axes):
        extent = text_extent(figure, text)
        left, right = span(axes)
        self.assertAlmostEqual(
            (extent.x0 + extent.x1) / 2, (left + right) / 2, delta=PIXEL
        )


class TestSinglePlot(AlignmentAssertions):
    def test_left_title_shares_the_plot_left_edge_past_a_ylabel(self):
        figure = LineChart(LINE, title="Squares grow fast", ylabel="Square")
        self.assertLeftAligned(figure, figure._suptitle, figure.axes[:1])

    def test_center_title_centres_on_the_plot_not_the_figure(self):
        config.update({"font_title_alignment": "center"})
        figure = LineChart(LINE, title="Squares grow fast", ylabel="Square")
        self.assertCentred(figure, figure._suptitle, figure.axes[:1])

    def test_fixed_aspect_plot_aligns_on_its_drawn_box(self):
        figure = RadialChart(RADIAL, title="Wind by direction", figsize=(8, 4))
        self.assertLeftAligned(figure, figure._suptitle, figure.axes[:1])

    def test_retitled_figure_stays_left_aligned(self):
        figure = LineChart(LINE, title="Squares", ylabel="Square")
        retitled = figure.suptitle("Squares grow fast")
        self.assertLeftAligned(figure, retitled, figure.axes[:1])

    def test_unknown_alignment_names_the_key_and_value(self):
        config.update({"font_title_alignment": "right"})
        with self.assertRaisesRegex(ValueError, "font_title_alignment.*'right'"):
            LineChart(LINE, title="Squares")

    def test_unset_alignment_aligns_left(self):
        config.update({"font_title_alignment": None})
        figure = LineChart(LINE, title="Squares grow fast", ylabel="Square")
        self.assertLeftAligned(figure, figure._suptitle, figure.axes[:1])


class TestSubplots(AlignmentAssertions):
    SERIES = [[{"x": x, "y": k * x} for x in range(5)] for k in (1, 2, 3)]

    def subplots(self):
        return LineChart(
            self.SERIES,
            subplots=True,
            title="Three slopes",
            subtitle=["one", "two", "three"],
            ylabel="Value",
        )

    def test_left_figure_title_aligns_with_the_leftmost_axes(self):
        figure = self.subplots()
        self.assertLeftAligned(figure, figure._suptitle, figure.axes[:3])

    def test_left_subtitles_align_with_their_own_axes(self):
        figure = self.subplots()
        for ax in figure.axes[:3]:
            with self.subTest(subtitle=ax.get_title()):
                self.assertLeftAligned(figure, ax.title, [ax])

    def test_retitled_subplot_stays_left_aligned(self):
        figure = self.subplots()
        ax = figure.axes[0]
        ax.set_title("renamed")
        self.assertLeftAligned(figure, ax.title, [ax])

    def test_center_figure_title_centres_on_the_axes_span(self):
        config.update({"font_title_alignment": "center"})
        figure = self.subplots()
        self.assertCentred(figure, figure._suptitle, figure.axes[:3])

    def test_center_subtitles_centre_on_their_own_axes(self):
        config.update({"font_title_alignment": "center"})
        figure = self.subplots()
        for ax in figure.axes[:3]:
            with self.subTest(subtitle=ax.get_title()):
                self.assertCentred(figure, ax.title, [ax])


class TestComposition(AlignmentAssertions):
    def charts(self):
        return [
            LineChart(LINE, title=name, ylabel="Square" if name == "a" else None)
            for name in ("a", "b", "c")
        ]

    def test_panel_title_aligns_with_its_plot_area(self):
        first, second, _ = self.charts()
        figure = Panel([first, second], title="Overlay", ylabel_left="Square")
        self.assertLeftAligned(figure, figure._suptitle, figure.axes[:1])

    def test_grid_title_aligns_with_the_leftmost_cell(self):
        a, b, c = self.charts()
        figure = Grid([[a], [b, c]], title="Dashboard")
        cells = [axes_titled(figure, name) for name in ("a", "b", "c")]
        self.assertLeftAligned(figure, figure._suptitle, cells)

    def test_grid_cell_titles_align_with_their_own_cell(self):
        a, b, c = self.charts()
        figure = Grid([[a], [b, c]], title="Dashboard")
        for name in ("a", "b", "c"):
            with self.subTest(cell=name):
                ax = axes_titled(figure, name)
                self.assertLeftAligned(figure, ax.title, [ax])

    def test_nested_grid_heading_aligns_with_its_own_cells(self):
        a, b, c = self.charts()
        figure = Grid([[c, Grid([[a, b]], title="Inner")]], title="Outer")
        inner = [axes_titled(figure, name) for name in ("a", "b")]
        self.assertLeftAligned(figure, text_reading(figure, "Inner"), inner)

    def test_center_nested_heading_centres_on_its_own_cells(self):
        config.update({"font_title_alignment": "center"})
        a, b, c = self.charts()
        figure = Grid([[c, Grid([[a, b]], title="Inner")]], title="Outer")
        inner = [axes_titled(figure, name) for name in ("a", "b")]
        self.assertCentred(figure, text_reading(figure, "Inner"), inner)


class TestNoDrawnAxes(AlignmentAssertions):
    def test_title_with_no_plot_area_keeps_its_centred_place(self):
        figure = new_figure()
        title = figure.suptitle("Nothing drawn")
        anchor_title(title, "left", [])
        figure.canvas.draw()
        self.assertEqual(title.get_horizontalalignment(), "center")


class TestTightSave(AlignmentAssertions):
    def assertInkClearOfTheBorder(self, figure):
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=DPI, bbox_inches="tight")
        buffer.seek(0)
        ink = mimage.imread(buffer)[..., :3].min(axis=2) < INK
        border = (
            ink[:BORDER].any()
            or ink[-BORDER:].any()
            or ink[:, :BORDER].any()
            or ink[:, -BORDER:].any()
        )
        self.assertFalse(border)

    def test_tight_save_keeps_a_long_left_title_inside_the_image(self):
        title = "A long title that runs past the right edge of the plot area " * 2
        figure = LineChart(LINE, title=title, ylabel="Square")
        self.assertInkClearOfTheBorder(figure)

    def test_tight_save_keeps_long_left_subtitles_inside_the_image(self):
        subtitle = "a long subplot subtitle that runs past its plot " * 2
        figure = LineChart(
            [LINE, LINE], subplots=True, title="Two", subtitle=[subtitle, subtitle]
        )
        self.assertInkClearOfTheBorder(figure)


if __name__ == "__main__":
    unittest.main()
