"""A numeric scatter hue colors its points on a sequential scale (issue #352).

A hue whose values are all numbers draws along one colormap spanning the
smallest to the largest value, as parallel coordinates do; any other hue
keeps one palette color per level.
"""

import unittest
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

from datachart.charts import ParallelCoords, ScatterChart
from datachart.utils import Panel
from datachart.config import config
from datachart.constants import THEME
from datachart.utils._internal.colors import create_color_cycle, get_colormap

# forty hue levels: more than any palette cycles through
LEVELS = 40

NUMERIC = [{"x": float(i), "y": float(i % 7), "t": float(i)} for i in range(LEVELS)]


def face_colors(figure) -> np.ndarray:
    """The RGBA face color of every point, in the order the records give."""

    (points,) = figure.axes[0].collections
    return points.get_facecolors()


class TestNumericHueColors(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_points_follow_the_colormap_from_low_to_high(self):
        cmap = get_colormap(config["color_scatter_hue_continuous"])
        expected = cmap(np.linspace(0, 1, LEVELS))
        colors = face_colors(ScatterChart(NUMERIC, hue="t"))
        np.testing.assert_allclose(colors[:, :3], expected[:, :3])

    def test_an_unset_ramp_falls_back_to_the_singular_ramp(self):
        config.update({"color_scatter_hue_continuous": None})
        cmap = get_colormap(config["color_general_singular"])
        colors = face_colors(ScatterChart(NUMERIC, hue="t"))
        np.testing.assert_allclose(colors[-1][:3], cmap(1.0)[:3])

    def test_a_numeric_hue_emits_no_palette_overflow_warning(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            ScatterChart(NUMERIC, hue="t")
        self.assertEqual([str(w.message) for w in caught], [])

    def test_a_numeric_hue_draws_no_legend_entry_per_level(self):
        figure = ScatterChart(NUMERIC, hue="t", subtitle="flats", show_legend=True)
        legend = figure.axes[0].get_legend()
        self.assertEqual([text.get_text() for text in legend.get_texts()], ["flats"])

    def test_numeric_points_draw_the_theme_outline(self):
        (points,) = ScatterChart(NUMERIC, hue="t").axes[0].collections
        edge = mcolors.to_rgb(config["plot_scatter_hue_edge_color"])
        np.testing.assert_allclose(points.get_edgecolors()[0][:3], edge)

    def test_a_point_missing_its_hue_draws_muted(self):
        rows = [dict(NUMERIC[0], t=None)] + NUMERIC[1:]
        colors = face_colors(ScatterChart(rows, hue="t"))
        np.testing.assert_allclose(colors[0][:3], mcolors.to_rgb(config["muted_color"]))

    def test_a_point_without_the_hue_key_draws_muted(self):
        rows = [{"x": 0.0, "y": 0.0}] + NUMERIC[1:]
        colors = face_colors(ScatterChart(rows, hue="t"))
        np.testing.assert_allclose(colors[0][:3], mcolors.to_rgb(config["muted_color"]))

    def test_a_hue_the_log_norm_cannot_map_draws_muted(self):
        rows = [dict(NUMERIC[0], t=0.0)] + NUMERIC[1:]
        colors = face_colors(ScatterChart(rows, hue="t", norm="log"))
        np.testing.assert_allclose(colors[0][:3], mcolors.to_rgb(config["muted_color"]))

    def test_a_single_value_hue_sits_mid_scale(self):
        rows = [dict(row, t=5.0) for row in NUMERIC]
        cmap = get_colormap(config["color_scatter_hue_continuous"])
        colors = face_colors(ScatterChart(rows, hue="t"))
        np.testing.assert_allclose(colors[0][:3], cmap(0.5)[:3])

    def test_a_single_value_hue_sits_mid_scale_under_a_centred_norm(self):
        rows = [dict(row, t=0.0) for row in NUMERIC]
        cmap = get_colormap(config["plot_heatmap_cmap_diverging"])
        colors = face_colors(ScatterChart(rows, hue="t", norm="centered"))
        np.testing.assert_allclose(colors[0][:3], cmap(0.5)[:3])


def colorbars(figure) -> list:
    """Every colorbar drawn on a figure."""

    figure.canvas.draw()
    return [ax._colorbar for ax in figure.axes if hasattr(ax, "_colorbar")]


class TestColorbar(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_a_numeric_hue_shows_a_colorbar_on_the_right(self):
        figure = ScatterChart(NUMERIC, hue="t", colorbar={"label": "t"})
        (bar,) = colorbars(figure)
        self.assertGreaterEqual(
            bar.ax.get_position().x0, figure.axes[0].get_position().x1
        )
        self.assertEqual(bar.ax.get_ylabel(), "t")

    def test_show_colorbar_false_draws_no_colorbar(self):
        figure = ScatterChart(NUMERIC, hue="t", show_colorbar=False)
        self.assertEqual(colorbars(figure), [])

    def test_a_categorical_hue_draws_no_colorbar(self):
        rows = [dict(row, t=str(int(row["t"]) % 3)) for row in NUMERIC]
        self.assertEqual(colorbars(ScatterChart(rows, hue="t")), [])

    def test_the_colorbar_takes_the_points_opacity(self):
        (bar,) = colorbars(ScatterChart(NUMERIC, hue="t"))
        self.assertEqual(bar.solids.get_alpha(), config["plot_scatter_alpha"])

    def test_vmin_and_vmax_pin_the_scale(self):
        (bar,) = colorbars(ScatterChart(NUMERIC, hue="t", vmin=-10, vmax=100))
        self.assertEqual((bar.vmin, bar.vmax), (-10, 100))


class TestSharedScale(unittest.TestCase):
    """Several numeric-hue series on one axes share one scale and one colorbar."""

    LOW = [{"x": float(i), "y": float(i), "t": float(i)} for i in range(5)]
    HIGH = [{"x": float(i), "y": float(i) + 1, "t": float(10 * i)} for i in range(5)]

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_series_in_one_chart_share_one_colorbar_over_every_record(self):
        figure = ScatterChart([self.LOW, self.HIGH], hue="t")
        (bar,) = colorbars(figure)
        self.assertEqual((bar.vmin, bar.vmax), (0.0, 40.0))

    def test_composed_charts_share_one_colorbar_over_every_record(self):
        figure = Panel(
            [ScatterChart(self.LOW, hue="t"), ScatterChart(self.HIGH, hue="t")]
        )
        (bar,) = colorbars(figure)
        self.assertEqual((bar.vmin, bar.vmax), (0.0, 40.0))

    def test_a_numeric_hue_composes_with_a_scatter_without_hue(self):
        plain = [{"x": float(i), "y": 2.0 * i} for i in range(5)]
        figure = Panel([ScatterChart(self.LOW, hue="t"), ScatterChart(plain)])
        self.assertEqual(len(figure.axes[0].collections), 2)
        self.assertEqual(len(colorbars(figure)), 1)

    def test_the_first_numeric_chart_owns_the_colorbar_setting(self):
        figure = Panel(
            [
                ScatterChart(self.LOW, hue="t", colorbar={"label": "t"}),
                ScatterChart(self.HIGH, hue="t", show_colorbar=False),
            ]
        )
        (bar,) = colorbars(figure)
        self.assertEqual(bar.ax.get_ylabel(), "t")

    def test_series_sharing_the_scale_draw_distinct_markers(self):
        ax = ScatterChart([self.LOW, self.HIGH], hue="t").axes[0]
        paths = [points.get_paths()[0].vertices.tolist() for points in ax.collections]
        self.assertNotEqual(paths[0], paths[1])

    def test_a_numeric_hue_legend_swatch_is_neutral(self):
        figure = ScatterChart(
            [self.LOW, self.HIGH], hue="t", subtitle=["low", "high"], show_legend=True
        )
        muted = mcolors.to_rgb(config["muted_color"])
        for handle in figure.axes[0].get_legend().legend_handles:
            np.testing.assert_allclose(handle.get_facecolor()[0][:3], muted)

    def test_a_hollow_marker_swatch_is_outlined_neutral(self):
        config.set_theme(THEME.QUILL)
        figure = ScatterChart(
            [self.LOW, self.HIGH], hue="t", subtitle=["low", "high"], show_legend=True
        )
        muted = mcolors.to_rgb(config["muted_color"])
        handles = figure.axes[0].get_legend().legend_handles
        hollow = [h for h in handles if not len(h.get_facecolors())]
        self.assertTrue(hollow)
        for handle in hollow:
            np.testing.assert_allclose(handle.get_edgecolors()[0][:3], muted)

    def test_a_twin_axis_shares_the_scale_and_colorbar(self):
        big = [
            {"x": float(i), "y": 1000.0 * (i + 1), "t": float(10 * i)} for i in range(5)
        ]
        figure = Panel([ScatterChart(self.LOW, hue="t"), ScatterChart(big, hue="t")])
        (bar,) = colorbars(figure)
        self.assertEqual((bar.vmin, bar.vmax), (0.0, 40.0))

    def test_many_numeric_series_emit_no_palette_overflow_warning(self):
        series = [
            [dict(row, t=float(k * i)) for i, row in enumerate(self.LOW)]
            for k in range(8)
        ]
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            ScatterChart(series, hue="t")
        self.assertEqual([str(w.message) for w in caught], [])

    def test_only_the_colorbar_owner_moves_the_axis_label(self):
        figure = ScatterChart(
            [self.LOW, self.HIGH],
            hue="t",
            ylabel="y",
            colorbar=[None, {"location": "left"}],
        )
        self.assertEqual(figure.axes[0].get_ylabel(), "")

    def test_a_later_series_checks_its_two_slope_bounds(self):
        with self.assertRaises(ValueError):
            ScatterChart(
                [self.LOW, self.HIGH],
                hue="t",
                norm=[None, "twoslope"],
                vmin=[None, 5.0],
                vmax=[None, 1.0],
            )

    def test_each_series_colors_on_the_shared_scale(self):
        ax = ScatterChart([self.LOW, self.HIGH], hue="t").axes[0]
        low = ax.collections[0].get_facecolors()
        cmap = get_colormap(config["color_scatter_hue_continuous"])
        # t = 4 tops its own series but sits a tenth up the shared 0 to 40
        np.testing.assert_allclose(low[4][:3], cmap(0.1)[:3])


class TestEmphasis(unittest.TestCase):
    """Emphasis mutes points; it never rescales the colors of the rest (#210)."""

    LOW = [{"x": float(i), "y": float(i), "t": float(i)} for i in range(5)]
    HIGH = [{"x": float(i), "y": float(i) + 9, "t": float(10 * i)} for i in range(5)]

    def tearDown(self):
        plt.close("all")

    def test_an_emphasis_rule_mutes_a_series_and_keeps_the_scale(self):
        # the lowest mean y wins, so the series holding the maximum hue mutes
        figure = ScatterChart(
            [self.LOW, self.HIGH], hue="t", emphasis_rule={"bottom": 1}
        )
        (bar,) = colorbars(figure)
        self.assertEqual((bar.vmin, bar.vmax), (0.0, 40.0))
        muted = mcolors.to_rgb(config["muted_color"])
        high = figure.axes[0].collections[1].get_facecolors()
        np.testing.assert_allclose(high[:, :3], np.tile(muted, (len(high), 1)))

    def test_muted_records_draw_grey_and_highlighted_keep_the_normal_edge(self):
        rows = [
            dict(row, emphasis="highlight" if row["t"] >= 30 else "background")
            for row in self.HIGH
        ]
        figure = ScatterChart(rows, hue="t")
        (bar,) = colorbars(figure)
        self.assertEqual((bar.vmin, bar.vmax), (0.0, 40.0))
        by_face = {
            tuple(np.round(points.get_facecolors()[0][:3], 6)): points
            for points in figure.axes[0].collections
        }
        muted = tuple(np.round(mcolors.to_rgb(config["muted_color"]), 6))
        self.assertIn(muted, by_face)
        highlighted = [p for face, p in by_face.items() if face != muted]
        edge = mcolors.to_rgb(config["plot_scatter_hue_edge_color"])
        np.testing.assert_allclose(highlighted[0].get_edgecolors()[0][:3], edge)


class TestRegression(unittest.TestCase):
    """A numeric hue holds no groups: the fit runs once over every point."""

    def tearDown(self):
        plt.close("all")

    def test_group_mode_fits_one_line_and_one_readout(self):
        ax = ScatterChart(
            NUMERIC,
            hue="t",
            show_regression=True,
            show_correlation=True,
            regression_mode="group",
        ).axes[0]
        self.assertEqual(len(ax.lines), 1)
        readouts = [t.get_text() for t in ax.texts if "r = " in t.get_text()]
        self.assertEqual(len(readouts), 1)
        self.assertNotIn(":", readouts[0])


class TestCentredNorm(unittest.TestCase):
    """A centred norm takes the diverging colormap, symmetric around its centre."""

    SIGNED = [{"x": float(i), "y": float(i), "t": float(i - 10)} for i in range(15)]

    def tearDown(self):
        plt.close("all")

    def test_a_centred_norm_is_symmetric_around_vcenter(self):
        figure = ScatterChart(self.SIGNED, hue="t", norm="centered", vcenter=0)
        (bar,) = colorbars(figure)
        self.assertEqual((bar.vmin, bar.vmax), (-10, 10))

    def test_a_centred_norm_draws_in_the_diverging_colormap(self):
        figure = ScatterChart(self.SIGNED, hue="t", norm="centered", vcenter=0)
        cmap = get_colormap(config["plot_heatmap_cmap_diverging"])
        # the lowest value, -10, sits at the low end of the symmetric scale
        np.testing.assert_allclose(face_colors(figure)[0][:3], cmap(0.0)[:3])


class TestSharedDecision(unittest.TestCase):
    """The scatter and parallel coordinates decide numeric or categorical alike."""

    CASES = {
        "floats": [1.5, 2.0, 7.25],
        "numpy integers": [np.int64(1), np.int64(4), np.int64(9)],
        "strings": ["a", "b", "c"],
        "bools": [True, False, True],
        "missing beside numbers": [1.0, None, 3.0],
        "a bool beside numbers": [1.5, True, 3.0],
    }

    def tearDown(self):
        plt.close("all")

    def test_scatter_and_parallel_coords_agree(self):
        for name, hues in self.CASES.items():
            rows = [
                {"x": float(i), "y": float(i), "z": float(i), "t": hue}
                for i, hue in enumerate(hues)
            ]
            with self.subTest(case=name):
                scatter = ScatterChart(rows, hue="t")
                parallel = ParallelCoords(rows, hue="t", dimensions=["x", "y"])
                scatter_layer = scatter._chart_metadata["panel"].layers[0]
                parallel_layer = parallel._chart_metadata["panel"].layers[0]
                self.assertEqual(
                    scatter_layer.numeric_hue_values() is not None,
                    parallel_layer.continuous_hue,
                )


class TestCategoricalHue(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_string_hues_keep_one_palette_color_and_legend_entry_per_level(self):
        rows = [
            {"x": float(i), "y": float(i), "t": level}
            for i, level in enumerate("abcabc")
        ]
        ax = ScatterChart(rows, hue="t", show_legend=True).axes[0]
        cycle = create_color_cycle(config["color_general_multiple"], 3)
        expected = [mcolors.to_rgb(cycle[i]["color"]) for i in range(3)]
        drawn = [
            mcolors.to_rgb(points.get_facecolors()[0]) for points in ax.collections
        ]
        np.testing.assert_allclose(drawn, expected)
        texts = [text.get_text() for text in ax.get_legend().get_texts()]
        self.assertEqual(texts, ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()
