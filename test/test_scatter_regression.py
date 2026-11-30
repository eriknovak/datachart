"""Tests for the scatter chart's regression mode: one fit overall or per hue group."""

import unittest
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import numpy as np
from matplotlib.collections import PathCollection, PolyCollection
from matplotlib.colors import to_hex

from datachart.charts import ScatterChart
from datachart.config import config
from datachart.constants import REGRESSION_MODE

# three rising groups whose pooled points fall (Simpson's paradox)
GROUPS = ("A", "B", "C")


def simpson_data() -> list:
    """Points whose groups each rise with x while the pooled points fall."""

    rng = np.random.default_rng(0)
    records = []
    for index, group in enumerate(GROUPS):
        x = rng.uniform(0, 4, 20) + 4 * index
        y = 2 * x - 12 * index + rng.normal(0, 0.5, 20)
        records += [
            {"x": float(a), "y": float(b), "group": group} for a, b in zip(x, y)
        ]
    return records


def regression_lines(ax) -> list:
    """The axes' regression lines: every Line2D a scatter chart draws is one."""

    return [line for line in ax.get_lines() if len(line.get_xdata()) > 2]


def markers(ax) -> list:
    """The axes' marker collections, one per hue group and emphasis role."""

    return [c for c in ax.collections if isinstance(c, PathCollection)]


def marker_colors(ax) -> list:
    """The face color of each marker collection, as hex."""

    return [to_hex(collection.get_facecolor()[0]) for collection in markers(ax)]


def bands(ax) -> list:
    """The axes' confidence bands."""

    return [c for c in ax.collections if isinstance(c, PolyCollection)]


def readouts(ax) -> list:
    """The correlation readouts drawn into `ax`."""

    return [text for text in ax.texts if "r = " in text.get_text()]


def slope(line) -> float:
    x, y = line.get_xdata(), line.get_ydata()
    return float((y[-1] - y[0]) / (x[-1] - x[0]))


class TestRegressionModeSetting(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_unknown_mode_raises_domain_error(self):
        with self.assertRaisesRegex(ValueError, "regression_mode"):
            ScatterChart(
                simpson_data(),
                hue="group",
                show_regression=True,
                regression_mode="per-group",
            )

    def test_overall_mode_draws_the_default_pooled_fit(self):
        default = ScatterChart(simpson_data(), hue="group", show_regression=True)
        overall = ScatterChart(
            simpson_data(),
            hue="group",
            show_regression=True,
            regression_mode=REGRESSION_MODE.OVERALL,
        )
        expected = regression_lines(default.axes[0])
        drawn = regression_lines(overall.axes[0])
        self.assertEqual(len(drawn), 1)
        np.testing.assert_allclose(drawn[0].get_ydata(), expected[0].get_ydata())
        self.assertLess(slope(drawn[0]), 0)


class TestGroupRegression(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def figure(self, **kwargs):
        return ScatterChart(
            simpson_data(),
            hue="group",
            show_regression=True,
            regression_mode=REGRESSION_MODE.GROUP,
            **kwargs,
        )

    def test_draws_one_rising_line_per_group(self):
        lines = regression_lines(self.figure().axes[0])
        self.assertEqual(len(lines), len(GROUPS))
        self.assertTrue(all(slope(line) > 0 for line in lines))

    def test_each_line_wears_its_group_color(self):
        ax = self.figure().axes[0]
        line_colors = [to_hex(line.get_color()) for line in regression_lines(ax)]
        self.assertEqual(line_colors, marker_colors(ax))

    def test_each_band_wears_its_group_color_at_the_ci_alpha(self):
        ax = self.figure(show_ci=True).axes[0]
        line_colors = [to_hex(line.get_color()) for line in regression_lines(ax)]
        self.assertEqual(
            [to_hex(band.get_facecolor()[0]) for band in bands(ax)], line_colors
        )
        alpha = config["plot_regression_ci_alpha"]
        self.assertTrue(all(band.get_alpha() == alpha for band in bands(ax)))


class TestGroupCorrelation(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def figure(self, **kwargs):
        return ScatterChart(
            simpson_data(),
            hue="group",
            show_correlation=True,
            regression_mode=REGRESSION_MODE.GROUP,
            **kwargs,
        )

    def test_reports_one_readout_per_group_naming_it(self):
        texts = [text.get_text() for text in readouts(self.figure().axes[0])]
        self.assertEqual([text.split(":")[0] for text in texts], list(GROUPS))
        self.assertTrue(all(float(text.split("= ")[1]) > 0.9 for text in texts))

    def test_each_readout_wears_its_group_color(self):
        ax = self.figure().axes[0]
        text_colors = [to_hex(text.get_color()) for text in readouts(ax)]
        self.assertEqual(text_colors, marker_colors(ax))

    def test_readouts_do_not_overlap(self):
        self.assert_readouts_apart(self.figure(show_regression=True, show_ci=True))

    def test_readouts_with_a_wide_box_padding_do_not_overlap(self):
        config.update({"plot_text_box_style": "round,pad=0.8"})
        try:
            self.assert_readouts_apart(self.figure())
        finally:
            config.reset()

    def test_readouts_move_to_the_corner_clear_of_markers(self):
        figure = self.figure()
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        ax = figure.axes[0]
        centers = np.vstack(
            [
                collection.get_offset_transform().transform(collection.get_offsets())
                for collection in markers(ax)
            ]
        )
        # a marker touches the box when its center is within its radius of it
        radius = np.sqrt(config["plot_scatter_size"]) / 2 * figure.dpi / 72
        for text in readouts(ax):
            box = text.get_bbox_patch().get_window_extent(renderer)
            self.assertEqual(box.padded(radius).count_contains(centers), 0)

    def assert_readouts_apart(self, figure):
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        boxes = [
            text.get_bbox_patch().get_window_extent(renderer)
            for text in readouts(figure.axes[0])
        ]
        for upper, lower in zip(boxes, boxes[1:]):
            self.assertGreater(upper.y0, lower.y1)


class TestGroupRegressionEdges(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_a_group_under_two_finite_points_draws_no_fit(self):
        data = simpson_data() + [
            {"x": 1.0, "y": 1.0, "group": "D"},
            {"x": 2.0, "y": float("nan"), "group": "D"},
        ]
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            ax = ScatterChart(
                data,
                hue="group",
                show_regression=True,
                show_ci=True,
                show_correlation=True,
                regression_mode=REGRESSION_MODE.GROUP,
            ).axes[0]
        self.assertEqual(len(regression_lines(ax)), len(GROUPS))
        self.assertNotIn("D", [text.get_text()[0] for text in readouts(ax)])

    def test_a_group_with_one_x_value_prints_no_correlation(self):
        data = simpson_data() + [
            {"x": 1.0, "y": 1.0, "group": "D"},
            {"x": 1.0, "y": 3.0, "group": "D"},
        ]
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            ax = ScatterChart(
                data,
                hue="group",
                show_correlation=True,
                regression_mode=REGRESSION_MODE.GROUP,
            ).axes[0]
        self.assertEqual([text.get_text()[0] for text in readouts(ax)], list(GROUPS))

    def test_a_two_point_group_draws_its_line_without_a_band(self):
        data = simpson_data() + [
            {"x": 1.0, "y": 1.0, "group": "D"},
            {"x": 2.0, "y": 3.0, "group": "D"},
        ]
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            ax = ScatterChart(
                data,
                hue="group",
                show_regression=True,
                show_ci=True,
                regression_mode=REGRESSION_MODE.GROUP,
            ).axes[0]
        self.assertEqual(len(regression_lines(ax)), len(GROUPS) + 1)
        self.assertEqual(len(bands(ax)), len(GROUPS))

    def test_a_muted_group_fits_in_the_muted_color(self):
        data = [
            dict(record, emphasis="background") if record["group"] == "B" else record
            for record in simpson_data()
        ]
        ax = ScatterChart(
            data,
            hue="group",
            show_regression=True,
            show_correlation=True,
            regression_mode=REGRESSION_MODE.GROUP,
        ).axes[0]
        muted = to_hex(config["muted_color"])
        line_colors = [to_hex(line.get_color()) for line in regression_lines(ax)]
        text_colors = [to_hex(text.get_color()) for text in readouts(ax)]
        self.assertEqual(line_colors[1], muted)
        self.assertEqual(text_colors[1], muted)
        self.assertNotIn(muted, line_colors[::2] + text_colors[::2])

    def test_without_hue_group_mode_draws_the_overall_fit(self):
        data = [{"x": r["x"], "y": r["y"]} for r in simpson_data()]
        kwargs = dict(show_regression=True, show_ci=True, show_correlation=True)
        overall = ScatterChart(data, **kwargs).axes[0]
        group = ScatterChart(
            data, regression_mode=REGRESSION_MODE.GROUP, **kwargs
        ).axes[0]
        self.assertEqual(len(regression_lines(group)), 1)
        np.testing.assert_allclose(
            regression_lines(group)[0].get_ydata(),
            regression_lines(overall)[0].get_ydata(),
        )
        self.assertEqual(
            [t.get_text() for t in readouts(group)],
            [t.get_text() for t in readouts(overall)],
        )

    def test_group_mode_without_a_fit_draws_none(self):
        ax = ScatterChart(
            simpson_data(), hue="group", regression_mode=REGRESSION_MODE.GROUP
        ).axes[0]
        self.assertEqual(regression_lines(ax), [])
        self.assertEqual(readouts(ax), [])


if __name__ == "__main__":
    unittest.main()
