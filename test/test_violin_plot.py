"""Tests for the violin plot (ADR 0019)."""

import unittest
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np

from datachart.charts import BoxPlot, RaincloudPlot, SwarmPlot, ViolinPlot
from datachart.config import config
from datachart.constants import THEME, VIOLIN_INNER
from datachart.utils import Panel


def violin_data(labels="ABC", n=30, split=False):
    rng = np.random.RandomState(3)
    data = []
    for i, lab in enumerate(labels):
        for j, v in enumerate(rng.randn(n) + i):
            point = {"label": lab, "value": float(v)}
            if split:
                point["sex"] = "F" if j % 2 else "M"
            data.append(point)
    return data


def bodies(ax):
    return [c for c in ax.collections if isinstance(c, PolyCollection)]


class TestViolinPlot(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_groups_by_label_in_first_seen_order(self):
        figure = ViolinPlot(violin_data("CAB"))
        ax = figure.axes[0]
        self.assertEqual(len(bodies(ax)), 3)
        self.assertEqual([t.get_text() for t in ax.get_xticklabels()], list("CAB"))
        self.assertEqual(list(ax.get_xticks()), [0, 1, 2])

    def test_inner_modes_draw_expected_marks(self):
        base = len(ViolinPlot(violin_data(), inner="none").axes[0].lines)
        self.assertEqual(base, 0)
        # box: whisker + quartile bar + median dot per violin
        self.assertEqual(len(ViolinPlot(violin_data(), inner="box").axes[0].lines), 9)
        # quartiles: three lines per violin
        self.assertEqual(
            len(ViolinPlot(violin_data(), inner=VIOLIN_INNER.QUARTILES).axes[0].lines),
            9,
        )
        self.assertEqual(
            len(ViolinPlot(violin_data(), inner="median").axes[0].lines), 3
        )

    def test_theme_sets_the_inner_and_a_call_overrides_it(self):
        config.update({"chart_default_violin_inner": VIOLIN_INNER.MEDIAN})
        self.assertEqual(len(ViolinPlot(violin_data()).axes[0].lines), 3)
        self.assertEqual(len(ViolinPlot(violin_data(), inner="box").axes[0].lines), 9)

    def test_a_theme_without_an_inner_draws_the_box(self):
        config.update({"chart_default_violin_inner": None})
        self.assertEqual(len(ViolinPlot(violin_data()).axes[0].lines), 9)

    def test_an_invalid_theme_inner_raises(self):
        config.update({"chart_default_violin_inner": "mean"})
        with self.assertRaisesRegex(ValueError, "chart_default_violin_inner"):
            ViolinPlot(violin_data())

    def test_raincloud_cloud_ignores_the_violin_inner_default(self):
        before = len(RaincloudPlot(violin_data()).axes[0].lines)
        config.update({"chart_default_violin_inner": VIOLIN_INNER.QUARTILES})
        self.assertEqual(len(RaincloudPlot(violin_data()).axes[0].lines), before)

    def test_invalid_inner_raises(self):
        with self.assertRaises(ValueError):
            ViolinPlot(violin_data(), inner="mean")

    def test_split_requires_exactly_two_values(self):
        data = violin_data(split=True)
        for point in data[:3]:
            point["sex"] = "X"
        with self.assertRaises(ValueError):
            ViolinPlot(data, split="sex")
        with self.assertRaises(ValueError):
            ViolinPlot(violin_data(), split="sex")

    def test_split_draws_two_halves_with_legend(self):
        figure = ViolinPlot(violin_data(split=True), split="sex", show_legend=True)
        ax = figure.axes[0]
        halves = bodies(ax)
        self.assertEqual(len(halves), 6)
        # left halves never cross the centre, right halves never go left of it
        left, right = halves[0], halves[1]
        self.assertLessEqual(left.get_paths()[0].vertices[:, 0].max(), 1e-9)
        self.assertGreaterEqual(right.get_paths()[0].vertices[:, 0].min(), -1e-9)
        self.assertNotEqual(
            tuple(left.get_facecolor()[0]), tuple(right.get_facecolor()[0])
        )
        legend = ax.get_legend()
        self.assertEqual([t.get_text() for t in legend.get_texts()], ["M", "F"])

    def test_bandwidth_passthrough(self):
        data = violin_data("A")
        narrow = bodies(ViolinPlot(data, bandwidth=0.1).axes[0])[0]
        wide = bodies(ViolinPlot(data, bandwidth=1.0).axes[0])[0]
        # a wider kernel spreads the density: the peak half-width shrinks
        self.assertGreater(
            np.abs(narrow.get_paths()[0].vertices[:, 0]).max(),
            np.abs(wide.get_paths()[0].vertices[:, 0]).max() * 0.99,
        )
        with self.assertRaises(ValueError):
            ViolinPlot(data, bandwidth="gaussian")

    def test_horizontal_puts_labels_on_y(self):
        figure = ViolinPlot(violin_data(), orientation="horizontal")
        ax = figure.axes[0]
        self.assertEqual([t.get_text() for t in ax.get_yticklabels()], list("ABC"))
        body = bodies(ax)[0].get_paths()[0].vertices
        self.assertLess(np.ptp(body[:, 1]), np.ptp(body[:, 0]))

    def test_empty_data_warns(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            ViolinPlot([])
        self.assertTrue(any("No data points" in str(w.message) for w in caught))

    def test_emphasis_mutes_background_violin(self):
        figure = ViolinPlot(violin_data(), emphasis=["background", None, "highlight"])
        ax = figure.axes[0]
        muted = bodies(ax)[0]
        self.assertEqual(muted.get_alpha(), config["muted_alpha"])
        self.assertEqual(
            matplotlib.colors.to_hex(muted.get_facecolor()[0]).upper(),
            config["muted_color"],
        )
        with self.assertRaises(ValueError):
            ViolinPlot(violin_data(), emphasis=["background"])

    def test_label_value_remap(self):
        data = [{"g": g, "v": v} for g in "AB" for v in (1.0, 2.0, 3.0)]
        figure = ViolinPlot(data, label="g", value="v")
        self.assertEqual(len(bodies(figure.axes[0])), 2)

    def test_single_value_label_raises(self):
        with self.assertRaises(ValueError):
            ViolinPlot([{"label": "A", "value": 1.0}])

    def test_panel_with_box_plot(self):
        data = violin_data()
        figure = Panel(
            [ViolinPlot(data, inner="none"), BoxPlot(data, show_outliers=False)]
        )
        ax = figure.axes[0]
        self.assertEqual(len(bodies(ax)), 3)
        self.assertEqual(len([p for p in ax.patches if hasattr(p, "get_path")]), 3)

    def test_subplots(self):
        figure = ViolinPlot([violin_data(), violin_data("DE")], subplots=True)
        self.assertEqual(len(figure.axes), 2)

    def test_dataset_list_requires_subplots(self):
        for front in (BoxPlot, ViolinPlot):
            for subplots in (None, False):
                with self.subTest(front=front.__name__, subplots=subplots):
                    with self.assertRaisesRegex(ValueError, "require `subplots=True`"):
                        front([violin_data(), violin_data("DE")], subplots=subplots)
            # one dataset in a list is still a single chart
            self.assertEqual(len(front([violin_data()]).axes), 1)

    def test_every_theme_declares_violin_keys(self):
        from datachart.themes import (
            DEFAULT_THEME,
            GREYSCALE_THEME,
            INK_THEME,
            HATCH_THEME,
            MINIMAL_THEME,
            MATERIAL_THEME,
        )

        for theme in (
            DEFAULT_THEME,
            GREYSCALE_THEME,
            INK_THEME,
            HATCH_THEME,
            MINIMAL_THEME,
            MATERIAL_THEME,
        ):
            for key in (
                "plot_violin_color",
                "plot_violin_alpha",
                "plot_violin_linewidth",
                "plot_violin_edgecolor",
                "plot_violin_width",
                "plot_violin_inner_color",
                "plot_violin_inner_linewidth",
                "plot_violin_median_color",
                "plot_violin_median_size",
            ):
                self.assertIn(key, theme)


def legend_texts(ax):
    legend = ax.get_legend()
    return None if legend is None else [t.get_text() for t in legend.get_texts()]


class TestSubtitleLegend(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_subtitle_names_the_layer(self):
        fronts = [
            (BoxPlot, lambda ax: ax.patches[0].get_facecolor()),
            (ViolinPlot, lambda ax: bodies(ax)[0].get_facecolor()[0]),
        ]
        for front, body_color in fronts:
            with self.subTest(front=front.__name__):
                ax = front(violin_data(), subtitle="scores", show_legend=True).axes[0]
                self.assertEqual(legend_texts(ax), ["scores"])
                # the key is drawn like the body it names
                (handle,) = ax.get_legend().legend_handles
                np.testing.assert_allclose(handle.get_facecolor(), body_color(ax))

    def test_no_subtitle_no_entry(self):
        for front in (BoxPlot, ViolinPlot):
            with self.subTest(front=front.__name__):
                ax = front(violin_data(), show_legend=True).axes[0]
                self.assertIsNone(ax.get_legend())

    def test_muted_layer_adds_no_entry(self):
        for front in (BoxPlot, ViolinPlot):
            with self.subTest(front=front.__name__):
                figure = front(
                    violin_data(),
                    subtitle="scores",
                    emphasis=["background"] * 3,
                    show_legend=True,
                )
                self.assertIsNone(figure.axes[0].get_legend())

    def test_composed_layers_name_themselves(self):
        data = violin_data()
        figure = Panel(
            [
                ViolinPlot(data, inner="none", subtitle="density"),
                BoxPlot(data, show_outliers=False, subtitle="quartiles"),
                SwarmPlot(data, subtitle="runs"),
            ],
            show_legend=True,
        )
        self.assertEqual(
            sorted(legend_texts(figure.axes[0])), ["density", "quartiles", "runs"]
        )

    def test_split_keeps_only_its_halves(self):
        figure = ViolinPlot(
            violin_data(split=True), split="sex", subtitle="mass", show_legend=True
        )
        self.assertEqual(legend_texts(figure.axes[0]), ["M", "F"])

    def test_raincloud_keeps_its_group_keys(self):
        figure = RaincloudPlot(violin_data("AB"), subtitle="mass", show_legend=True)
        self.assertEqual(legend_texts(figure.axes[0]), ["A", "B"])


if __name__ == "__main__":
    unittest.main()


class TestLogValueAxis(unittest.TestCase):
    """On a log value axis the body is estimated in log space (issue #175)."""

    def tearDown(self):
        plt.close("all")

    def test_body_is_sampled_in_log_space(self):
        rng = np.random.RandomState(0)
        values = rng.lognormal(3, 1, 300)
        figure = ViolinPlot(
            data=[{"label": "A", "value": float(v)} for v in values], scaley="log"
        )
        (body,) = [
            c for c in figure.axes[0].collections if isinstance(c, PolyCollection)
        ]
        coords = np.unique(body.get_paths()[0].vertices[:, 1])
        ratios = coords[1:] / coords[:-1]
        np.testing.assert_allclose(ratios, ratios[0], rtol=1e-6)
        self.assertAlmostEqual(coords[0], values.min())
        self.assertAlmostEqual(coords[-1], values.max())


class TestViolinCounts(unittest.TestCase):
    def test_split_violin_tick_label_counts_each_half(self):
        data = violin_data(labels="A", n=10, split=True)
        data += [
            {"label": "A", "value": float("nan"), "sex": "M"},
            {"label": "A", "value": 0.5, "sex": "F"},
        ]
        ax = ViolinPlot(data, split="sex", show_count=True).axes[0]
        # the halves count in split order: "M" is seen first, drawn left
        self.assertEqual(ax.get_xticklabels()[0].get_text(), "A\nn = 5 | n = 6")
