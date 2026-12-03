"""Tests for rounded bar data ends and rounded heatmap tiles (issue #389)."""

import unittest
from datetime import date, timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import QuadMesh
from matplotlib.image import AxesImage
from matplotlib.patches import Rectangle
from matplotlib.path import Path

from datachart.charts import BarChart, CalendarHeatmap, Heatmap, PyramidChart
from datachart.config import config
from datachart.constants import THEME


def records(values: list) -> list:
    """One bar record per value, labelled A, B, C and on."""

    return [{"label": chr(65 + i), "y": v} for i, v in enumerate(values)]


BARS = records([3.0, 5.0, 4.0])
SIGNED = records([3.0, -2.0, 4.0])
HEAT = {"z": [[0.0, 0.5, 0.2], [0.8, 1.0, 0.4]]}
RADIUS = 6.0
# the heatmap edge width, the gap between rounded tiles
GAP = 4.0


def bar_patches(figure) -> list:
    """The bars of the figure's first axes, after a draw."""

    figure.canvas.draw()
    return [p for p in figure.axes[0].patches if isinstance(p, Rectangle)]


def display_outline(patch) -> Path:
    """The patch's outline in display pixels."""

    return patch.get_transform().transform_path(patch.get_path())


def has_vertex(path: Path, point) -> bool:
    return bool(np.any(np.all(np.isclose(path.vertices, point, atol=1e-6), axis=1)))


def px(figure, points: float) -> float:
    return points * figure.dpi / 72.0


def is_rounded(bar) -> bool:
    return Path.CURVE4 in display_outline(bar).codes


def images(ax) -> list:
    return [a for a in ax.get_children() if isinstance(a, AxesImage)]


def tiles(ax, gid: str = "cell-tiles"):
    found = [c for c in ax.collections if c.get_gid() == gid]
    return found[0] if found else None


def tile_boxes(collection) -> list:
    """Each tile's display extent as (x0, y0, x1, y1)."""

    transform = collection.get_transform()
    return [
        transform.transform_path(path).get_extents().extents
        for path in collection.get_paths()
    ]


class RadiusCase(unittest.TestCase):
    """A test case drawn under `KEYS`, the theme keys it sets, reset after."""

    KEYS = {}

    def setUp(self):
        config.update(self.KEYS)

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")


class TestCornerRadiusInput(RadiusCase):
    """A corner radius is a number of points >= 0, or None."""

    def test_negative_bar_radius_raises_naming_key_and_value(self):
        config.update({"plot_bar_corner_radius": -2})
        with self.assertRaisesRegex(ValueError, r"plot_bar_corner_radius.*-2"):
            BarChart(BARS)

    def test_text_heatmap_radius_raises_naming_key_and_value(self):
        config.update({"plot_heatmap_corner_radius": "big"})
        with self.assertRaisesRegex(ValueError, r"plot_heatmap_corner_radius.*'big'"):
            Heatmap(HEAT)

    def test_zero_radius_is_accepted(self):
        config.update({"plot_bar_corner_radius": 0, "plot_heatmap_corner_radius": 0})
        BarChart(BARS)
        Heatmap(HEAT)


class TestRoundedBarEnds(RadiusCase):
    """A bar rounds its data end and keeps its baseline corners square."""

    KEYS = {"plot_bar_corner_radius": RADIUS}

    def assertRoundsEnd(self, figure, bar, end: str):
        """`end` names the display side of the data end: top, bottom, left, right."""

        outline = display_outline(bar)
        (x0, y0), (x1, y1) = outline.get_extents().get_points()
        r = px(figure, RADIUS)
        ends = {
            "top": (
                [(x0, y1), (x1, y1)],
                [(x1, y1 - r), (x1 - r, y1)],
                [(x0, y0), (x1, y0)],
            ),
            "bottom": (
                [(x0, y0), (x1, y0)],
                [(x1, y0 + r), (x1 - r, y0)],
                [(x0, y1), (x1, y1)],
            ),
            "right": (
                [(x1, y0), (x1, y1)],
                [(x1 - r, y1), (x1, y1 - r)],
                [(x0, y0), (x0, y1)],
            ),
            "left": (
                [(x0, y0), (x0, y1)],
                [(x0 + r, y1), (x0, y1 - r)],
                [(x1, y0), (x1, y1)],
            ),
        }
        curved, arc_ends, square = ends[end]
        self.assertIn(Path.CURVE4, outline.codes)
        for corner in curved:
            self.assertFalse(has_vertex(outline, corner), f"{end} corner {corner}")
        for point in arc_ends:
            self.assertTrue(has_vertex(outline, point), f"arc end {point}")
        for corner in square:
            self.assertTrue(has_vertex(outline, corner), f"baseline corner {corner}")

    def test_positive_bar_rounds_its_top(self):
        figure = BarChart(SIGNED)
        self.assertRoundsEnd(figure, bar_patches(figure)[0], "top")

    def test_negative_bar_rounds_its_bottom(self):
        figure = BarChart(SIGNED)
        self.assertRoundsEnd(figure, bar_patches(figure)[1], "bottom")

    def test_horizontal_bars_round_their_far_end(self):
        figure = BarChart(SIGNED, orientation="horizontal")
        bars = bar_patches(figure)
        self.assertRoundsEnd(figure, bars[0], "right")
        self.assertRoundsEnd(figure, bars[1], "left")

    def test_radius_holds_in_points_at_another_dpi(self):
        figure = BarChart(SIGNED)
        figure.set_dpi(200)
        self.assertRoundsEnd(figure, bar_patches(figure)[0], "top")

    def test_pyramid_bars_round_their_outer_ends(self):
        figure = PyramidChart([BARS, records([2.0, 4.0, 6.0])])
        bars = bar_patches(figure)
        self.assertRoundsEnd(figure, bars[0], "left")
        self.assertRoundsEnd(figure, bars[-1], "right")

    def test_missing_bar_keeps_the_plain_outline(self):
        missing = bar_patches(BarChart(records([3.0, -2.0, 4.0, None])))[-1]
        self.assertNotIn(Path.CURVE4, missing.get_path().codes)

    def test_legend_swatches_stay_square(self):
        figure = BarChart([BARS, SIGNED], subtitle=["a", "b"], show_legend=True)
        figure.canvas.draw()
        for swatch in figure.axes[0].get_legend().get_patches():
            self.assertNotIn(Path.CURVE4, swatch.get_path().codes)

    def test_value_labels_keep_their_place(self):
        config.set_theme(THEME.DEFAULT)
        square = BarChart(SIGNED, show_values=True)
        square.canvas.draw()
        config.update({"plot_bar_corner_radius": RADIUS})
        rounded = BarChart(SIGNED, show_values=True)
        rounded.canvas.draw()
        place = lambda f: [t.get_window_extent().bounds for t in f.axes[0].texts]
        self.assertEqual(len(place(square)), len(SIGNED))
        np.testing.assert_allclose(place(rounded), place(square))


class TestRoundedStacks(RadiusCase):
    """Only the outer segment of a stack rounds its data end."""

    KEYS = {"plot_bar_corner_radius": RADIUS}

    def test_inner_segments_stay_square(self):
        top = records([2.0, 1.0, 3.0])
        bars = bar_patches(BarChart([BARS, top], bar_mode="stack"))
        self.assertEqual([is_rounded(b) for b in bars], [False] * 3 + [True] * 3)

    def test_segment_under_an_empty_one_ends_the_stack(self):
        top = records([2.0, 0.0, None])
        bars = bar_patches(BarChart([BARS, top], bar_mode="stack"))
        self.assertEqual(
            [is_rounded(b) for b in bars], [False, True, True, True, False, False]
        )


class TestCornerClamp(RadiusCase):
    """The radius shrinks to half the bar's width and to its length."""

    KEYS = {"plot_bar_corner_radius": RADIUS}

    def test_short_bar_rounds_to_its_length(self):
        figure = BarChart(records([100.0, 1.0]))
        short = bar_patches(figure)[1]
        outline = display_outline(short)
        (x0, y0), (x1, y1) = outline.get_extents().get_points()
        self.assertLess(y1 - y0, px(figure, RADIUS))
        self.assertTrue(has_vertex(outline, (x1 - (y1 - y0), y1)))
        self.assertTrue(has_vertex(outline, (x1, y0)))

    def test_thin_bar_rounds_to_half_its_width_after_a_resize(self):
        figure = BarChart(BARS, style={"plot_bar_width": 0.1})
        wide = display_outline(bar_patches(figure)[0])
        (x0, _), (x1, y1) = wide.get_extents().get_points()
        self.assertGreater(x1 - x0, 2 * px(figure, RADIUS))
        figure.set_size_inches(2.0, 4.0)
        thin = display_outline(bar_patches(figure)[0])
        (x0, _), (x1, y1) = thin.get_extents().get_points()
        self.assertLess(x1 - x0, 2 * px(figure, RADIUS))
        self.assertTrue(has_vertex(thin, ((x0 + x1) / 2, y1)))
        self.assertTrue(has_vertex(thin, (x1, y1 - (x1 - x0) / 2)))

    def test_zero_length_bar_draws_as_today(self):
        zero = bar_patches(BarChart(records([3.0, 5.0, 4.0, 0.0])))[-1]
        self.assertFalse(is_rounded(zero))


class TestSquareCornersByDefault(RadiusCase):
    """With both keys None, bars stay rectangles and the heatmap one image."""

    def test_bars_draw_plain_rectangles(self):
        figure = BarChart(SIGNED)
        for bar in bar_patches(figure):
            self.assertIs(type(bar), Rectangle)
            self.assertNotIn(Path.CURVE4, display_outline(bar).codes)

    def test_heatmap_draws_one_opaque_image_and_no_tiles(self):
        ax = Heatmap(HEAT).axes[0]
        self.assertEqual(len(images(ax)), 1)
        self.assertGreater(np.min(images(ax)[0].get_alpha()), 0)
        self.assertIsNone(tiles(ax))


class TestRoundedHeatmapTiles(RadiusCase):
    """A set radius draws each heatmap cell as a rounded, inset tile."""

    KEYS = {"plot_heatmap_corner_radius": RADIUS, "plot_heatmap_edge_width": GAP}

    def draw(self, data, **kwargs):
        figure = Heatmap(data, **kwargs)
        figure.canvas.draw()
        return figure, figure.axes[0]

    def test_one_tile_per_present_cell(self):
        data = {"z": [[0.0, None, 0.2], [0.8, 1.0, 0.4]]}
        _, ax = self.draw(data)
        self.assertEqual(len(tiles(ax).get_paths()), 5)
        self.assertEqual(len(tiles(ax, "missing-cells").get_paths()), 1)
        # the image stays as the hover target, drawn clear
        self.assertEqual(np.max(images(ax)[0].get_alpha()), 0)

    def test_tiles_sit_one_edge_width_apart(self):
        figure, ax = self.draw(HEAT)
        first, second = tile_boxes(tiles(ax))[:2]
        self.assertAlmostEqual(second[0] - first[2], px(figure, GAP))
        self.assertIn(Path.CURVE4, tiles(ax).get_paths()[0].codes)

    def test_radius_clamps_to_half_the_shorter_side(self):
        config.update({"plot_heatmap_corner_radius": 1000.0})
        _, ax = self.draw(HEAT)
        collection = tiles(ax)
        outline = collection.get_transform().transform_path(collection.get_paths()[0])
        x0, y0, x1, y1 = outline.get_extents().extents
        half = min(x1 - x0, y1 - y0) / 2
        # a side as long as the diameter has no straight run left
        self.assertTrue(
            has_vertex(outline, (x0 + half, y0)) or has_vertex(outline, (x0, y0 + half))
        )
        self.assertFalse(has_vertex(outline, (x0, y0)))

    def test_colorbar_and_value_labels_match_square_cells(self):
        config.update({"plot_heatmap_corner_radius": None})
        square, square_ax = self.draw(HEAT, show_values=True, show_colorbar=True)
        config.update({"plot_heatmap_corner_radius": RADIUS})
        rounded, rounded_ax = self.draw(HEAT, show_values=True, show_colorbar=True)
        self.assertEqual(len(rounded.axes), len(square.axes))
        texts = lambda ax: [
            (t.get_position(), t.get_text(), t.get_color()) for t in ax.texts
        ]
        self.assertEqual(texts(rounded_ax), texts(square_ax))
        self.assertEqual(len(texts(square_ax)), 6)

    def test_colorbar_keeps_the_cell_alpha(self):
        config.update({"plot_heatmap_alpha": 0.5})
        figure, _ = self.draw(HEAT, show_colorbar=True)
        colorbar = figure.axes[1]
        solids = [c for c in colorbar.collections if isinstance(c, QuadMesh)]
        self.assertEqual([c.get_alpha() for c in solids], [0.5])

    def test_tile_colours_follow_the_colormap(self):
        _, ax = self.draw(HEAT)
        image = images(ax)[0]
        expected = image.cmap(image.norm(np.ravel(HEAT["z"])))
        np.testing.assert_allclose(tiles(ax).get_facecolors()[:, :3], expected[:, :3])

    def test_calendar_cells_stay_square(self):
        start = date(2024, 1, 1)
        dates = [start + timedelta(days=i) for i in range(30)]
        figure = CalendarHeatmap({"date": dates, "value": list(range(30))})
        figure.canvas.draw()
        self.assertIsNone(tiles(figure.axes[0]))


if __name__ == "__main__":
    unittest.main()
