"""Tests for the lollipop bar mark: stems, dots, labels, legend, composition."""

import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.colors import to_hex
from matplotlib.container import ErrorbarContainer
from matplotlib.lines import Line2D

from datachart.charts import BarChart, LineChart
from datachart.config import config
from datachart.constants import BAR_MARK, THEME
from datachart.utils import Grid, Panel

VALUES = [4.0, 9.0, 2.0, 6.0]
RANKING = [{"label": k, "y": v} for k, v in zip("ABCD", VALUES)]
ERRORS = [dict(r, yerr=0.5) for r in RANKING]
SECOND_VALUES = [3.0, 5.0, 7.0, 1.0]
SECOND = [{"label": k, "y": v} for k, v in zip("ABCD", SECOND_VALUES)]
SECOND_ERRORS = [dict(r, yerr=0.5) for r in SECOND]
CROSSING = [{"label": k, "y": v} for k, v in zip("ABC", [3.0, -1.5, 2.0])]


def stems(ax) -> list:
    return [c for c in ax.collections if isinstance(c, LineCollection)]


def dots(ax) -> list:
    return [c for c in ax.collections if isinstance(c, PathCollection)]


def grid_visible(ax, axis: str) -> bool:
    lines = ax.yaxis.get_gridlines() if axis == "y" else ax.xaxis.get_gridlines()
    return any(line.get_visible() for line in lines)


def stem_positions(ax) -> list:
    return sorted(s[0][0] for c in stems(ax) for s in c.get_segments())


def value_texts(ax) -> list:
    return [t for t in ax.texts if t.get_text()]


def zero_lines(ax) -> list:
    return [
        line
        for line in ax.lines
        if line.get_xdata()[0] == 0 == line.get_xdata()[-1]
        or line.get_ydata()[0] == 0 == line.get_ydata()[-1]
    ]


def legend_keys(ax) -> tuple:
    """The legend's stem lines and its dots, each in entry order."""

    lines = ax.get_legend().findobj(Line2D)
    stem_lines = [l for l in lines if l.get_marker() in ("None", None, "")]
    dot_marks = [l for l in lines if l.get_marker() == "o"]
    return stem_lines, dot_marks


class TestBarMarkSetting(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_rejects_an_unknown_mark(self):
        with self.assertRaisesRegex(ValueError, "bar_mark"):
            BarChart(RANKING, bar_mark="pin")

    def test_takes_the_lollipop_constant(self):
        figure = BarChart(RANKING, bar_mark=BAR_MARK.LOLLIPOP)
        self.assertEqual(len(figure.axes), 1)

    def test_an_unset_dot_size_takes_the_matplotlib_marker_size(self):
        ax = BarChart(
            RANKING, bar_mark="lollipop", style={"plot_bar_dot_size": None}
        ).axes[0]
        expected = plt.rcParams["lines.markersize"] ** 2
        self.assertAlmostEqual(dots(ax)[0].get_sizes()[0], expected)


class TestLollipopMarks(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_vertical_stems_rise_from_zero_to_each_value(self):
        ax = BarChart(RANKING, bar_mark="lollipop").axes[0]
        segments = stems(ax)[0].get_segments()
        np.testing.assert_allclose([s[0] for s in segments], [[i, 0] for i in range(4)])
        np.testing.assert_allclose([s[1] for s in segments], list(enumerate(VALUES)))

    def test_horizontal_stems_run_from_zero_to_each_value(self):
        ax = BarChart(RANKING, bar_mark="lollipop", orientation="horizontal").axes[0]
        segments = stems(ax)[0].get_segments()
        np.testing.assert_allclose([s[0] for s in segments], [[0, i] for i in range(4)])
        np.testing.assert_allclose(
            [s[1] for s in segments], [[v, i] for i, v in enumerate(VALUES)]
        )

    def test_dots_sit_at_each_value(self):
        for orientation, swap in (("vertical", False), ("horizontal", True)):
            with self.subTest(orientation=orientation):
                ax = BarChart(
                    RANKING, bar_mark="lollipop", orientation=orientation
                ).axes[0]
                expected = np.array(list(enumerate(VALUES)), dtype=float)
                expected = expected[:, ::-1] if swap else expected
                np.testing.assert_allclose(dots(ax)[0].get_offsets(), expected)

    def test_stem_and_dot_take_the_series_color(self):
        bar = BarChart(RANKING).axes[0].patches[0]
        ax = BarChart(RANKING, bar_mark="lollipop").axes[0]
        stem_color = to_hex(stems(ax)[0].get_colors()[0])
        self.assertEqual(stem_color, to_hex(dots(ax)[0].get_facecolors()[0]))
        # the bar's color at its alpha, laid opaque over the white axes
        r, g, b, a = bar.get_facecolor()
        expected = to_hex(tuple(a * c + (1 - a) for c in (r, g, b)))
        self.assertEqual(stem_color, expected)

    def test_no_bars_are_drawn(self):
        ax = BarChart(RANKING, bar_mark="lollipop").axes[0]
        self.assertEqual(len(ax.patches), 0)

    def test_frame_matches_the_bars(self):
        for orientation in ("vertical", "horizontal"):
            with self.subTest(orientation=orientation):
                bar = BarChart(RANKING, orientation=orientation).axes[0]
                pop = BarChart(
                    RANKING, bar_mark="lollipop", orientation=orientation
                ).axes[0]
                np.testing.assert_allclose(pop.get_xlim(), bar.get_xlim())
                np.testing.assert_allclose(pop.get_ylim(), bar.get_ylim())

    def test_a_muted_record_mutes_its_stem_and_dot(self):
        data = [
            dict(r, emphasis="background") if r["label"] == "A" else r for r in RANKING
        ]
        ax = BarChart(data, bar_mark="lollipop").axes[0]
        muted = [c for c in stems(ax) if len(c.get_segments()) == 1][0]
        muted_dot = [d for d in dots(ax) if len(d.get_offsets()) == 1][0]
        self.assertEqual(
            to_hex(muted.get_colors()[0]), to_hex(muted_dot.get_facecolors()[0])
        )
        self.assertLess(muted.get_zorder(), max(c.get_zorder() for c in stems(ax)))

    def test_the_category_grid_is_dropped(self):
        config.update({"chart_default_show_grid": "both"})
        vertical = BarChart(RANKING, bar_mark="lollipop").axes[0]
        self.assertTrue(grid_visible(vertical, "y"))
        self.assertFalse(grid_visible(vertical, "x"))
        horizontal = BarChart(
            RANKING, bar_mark="lollipop", orientation="horizontal"
        ).axes[0]
        self.assertTrue(grid_visible(horizontal, "x"))
        self.assertFalse(grid_visible(horizontal, "y"))

    def test_an_explicit_grid_is_kept(self):
        ax = BarChart(
            RANKING, bar_mark="lollipop", orientation="horizontal", show_grid="y"
        ).axes[0]
        self.assertTrue(grid_visible(ax, "y"))

    def test_a_dot_reports_its_category_and_value_on_hover(self):
        figure = BarChart(RANKING, bar_mark="lollipop", subtitle="share")
        targets = figure._hover_targets
        self.assertEqual([type(a) for a, _ in targets], [PathCollection])
        artist, resolver = targets[0]
        self.assertEqual(resolver(1), {"label": "share", "x": 1, "y": 9.0})

    def test_a_series_muted_record_by_record_keeps_its_legend_entry(self):
        low = [{"label": k, "y": 1.0} for k in "AB"]
        high = [{"label": k, "y": 20.0} for k in "AB"]
        for mark in ("bar", "lollipop"):
            with self.subTest(mark=mark):
                ax = BarChart(
                    [low, high],
                    subtitle=["low", "high"],
                    emphasis_rule={"above": 10},
                    show_legend=True,
                    bar_mark=mark,
                ).axes[0]
                texts = [t.get_text() for t in ax.get_legend().get_texts()]
                self.assertEqual(texts, ["low", "high"])


class TestGroupedAndErrors(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_grouped_stems_sit_closer_than_grouped_bars(self):
        bars = BarChart([RANKING, SECOND]).axes[0]
        centres = sorted(p.get_x() + p.get_width() / 2 for p in bars.patches)
        ax = BarChart([RANKING, SECOND], bar_mark="lollipop").axes[0]
        bar_gap = centres[1] - centres[0]
        stem_gap = stem_positions(ax)[1] - stem_positions(ax)[0]
        self.assertAlmostEqual(stem_gap, bar_gap / 2)

    def test_dots_are_hollow_under_error_bars(self):
        ax = BarChart(ERRORS, bar_mark="lollipop", show_yerr=True).axes[0]
        dot = dots(ax)[0]
        self.assertEqual(to_hex(dot.get_facecolors()[0]), to_hex(ax.get_facecolor()))
        self.assertNotEqual(to_hex(dot.get_edgecolors()[0]), to_hex(ax.get_facecolor()))

    def test_dots_are_filled_without_error_bars(self):
        ax = BarChart(ERRORS, bar_mark="lollipop").axes[0]
        dot = dots(ax)[0]
        self.assertEqual(
            to_hex(dot.get_facecolors()[0]), to_hex(dot.get_edgecolors()[0])
        )

    def test_error_bars_centre_on_their_dots(self):
        for orientation in ("vertical", "horizontal"):
            with self.subTest(orientation=orientation):
                ax = BarChart(
                    [ERRORS, SECOND_ERRORS],
                    bar_mark="lollipop",
                    show_yerr=True,
                    orientation=orientation,
                ).axes[0]
                centres = [
                    tuple(np.mean(segment, axis=0))
                    for container in ax.containers
                    if isinstance(container, ErrorbarContainer)
                    for segment in container.lines[2][0].get_segments()
                ]
                offsets = [tuple(o) for d in dots(ax) for o in d.get_offsets()]
                self.assertEqual(len(centres), len(offsets))
                for point in offsets:
                    self.assertTrue(any(np.allclose(point, c) for c in centres), point)

    def test_a_record_without_an_error_value_raises(self):
        data = [ERRORS[0], RANKING[1], *ERRORS[2:]]
        with self.assertRaisesRegex(ValueError, "4 records carry `y`, but 3"):
            BarChart(data, bar_mark="lollipop", show_yerr=True)


class TestLabelsAndZero(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_a_value_label_sits_past_the_dot_on_the_stem_side(self):
        for orientation in ("horizontal", "vertical"):
            with self.subTest(orientation=orientation):
                figure = BarChart(
                    CROSSING,
                    bar_mark="lollipop",
                    orientation=orientation,
                    show_values=True,
                )
                ax = figure.axes[0]
                figure.canvas.draw()
                renderer = figure.canvas.get_renderer()
                along = 0 if orientation == "horizontal" else 1
                radius = config["plot_bar_dot_size"] / 2 * figure.dpi / 72
                centres = ax.transData.transform(dots(ax)[0].get_offsets())
                values = [r["y"] for r in CROSSING]
                for text, centre, value in zip(value_texts(ax), centres, values):
                    box = text.get_window_extent(renderer).get_points()
                    if value > 0:
                        self.assertGreater(box[0][along], centre[along] + radius)
                    else:
                        self.assertLess(box[1][along], centre[along] - radius)

    def test_a_muted_lollipop_prints_no_value(self):
        data = [
            dict(r, emphasis="background") if r["label"] == "A" else r for r in CROSSING
        ]
        ax = BarChart(data, bar_mark="lollipop", show_values=True).axes[0]
        self.assertEqual(sorted(t.get_text() for t in value_texts(ax)), ["-1.5", "2"])

    def test_values_crossing_zero_draw_a_zero_line(self):
        for orientation in ("horizontal", "vertical"):
            with self.subTest(orientation=orientation):
                ax = BarChart(
                    CROSSING, bar_mark="lollipop", orientation=orientation
                ).axes[0]
                self.assertEqual(len(zero_lines(ax)), 1)

    def test_values_on_one_side_of_zero_draw_no_zero_line(self):
        ax = BarChart(RANKING, bar_mark="lollipop").axes[0]
        self.assertEqual(zero_lines(ax), [])

    def test_bars_crossing_zero_draw_no_zero_line(self):
        ax = BarChart(CROSSING).axes[0]
        self.assertEqual(zero_lines(ax), [])

    def test_a_value_label_clears_its_error_bar(self):
        data = [
            {"label": "A", "y": 3.0, "yerr": 2.0},
            {"label": "B", "y": -2.0, "yerr": 1.5},
        ]
        for orientation in ("horizontal", "vertical"):
            with self.subTest(orientation=orientation):
                figure = BarChart(
                    data,
                    bar_mark="lollipop",
                    show_yerr=True,
                    show_values=True,
                    orientation=orientation,
                )
                ax = figure.axes[0]
                figure.canvas.draw()
                renderer = figure.canvas.get_renderer()
                along = 0 if orientation == "horizontal" else 1
                for text, (value, error) in zip(
                    value_texts(ax), ((3.0, 2.0), (-2.0, 1.5))
                ):
                    end = [0.0, 0.0]
                    end[along] = value + np.sign(value) * error
                    end_px = ax.transData.transform(end)[along]
                    box = text.get_window_extent(renderer)
                    near = box.x0 if along == 0 else box.y0
                    far = box.x1 if along == 0 else box.y1
                    if value > 0:
                        self.assertGreaterEqual(near, end_px)
                    else:
                        self.assertLessEqual(far, end_px)

    def test_a_value_label_sits_past_its_dot_on_a_reversed_axis(self):
        # the second case's error bars reach past the dots (#381)
        errors = [dict(r, yerr=1.0) for r in CROSSING]
        for orientation in ("vertical", "horizontal"):
            for data in (CROSSING, errors):
                with self.subTest(orientation=orientation, errors=data is errors):
                    along = 0 if orientation == "horizontal" else 1
                    limits = (
                        {"xmin": 5, "xmax": -4}
                        if along == 0
                        else {"ymin": 5, "ymax": -4}
                    )
                    figure = BarChart(
                        data,
                        bar_mark="lollipop",
                        orientation=orientation,
                        show_values=True,
                        show_yerr=data is errors,
                        **limits,
                    )
                    ax = figure.axes[0]
                    figure.canvas.draw()
                    renderer = figure.canvas.get_renderer()
                    radius = config["plot_bar_dot_size"] / 2 * figure.dpi / 72
                    zero = ax.transData.transform((0, 0))[along]
                    for text, record in zip(value_texts(ax), data):
                        value = record["y"]
                        point, reach = [0.0, 0.0], [0.0, 0.0]
                        point[along] = value
                        reach[along] = value + np.sign(value) * record.get("yerr", 0)
                        centre = ax.transData.transform(point)[along]
                        reach_px = ax.transData.transform(reach)[along]
                        box = text.get_window_extent(renderer)
                        near, far = (
                            (box.x0, box.x1) if along == 0 else (box.y0, box.y1)
                        )
                        # past the dot edge and the error bar end, away from zero
                        if centre > zero:
                            self.assertGreater(near, max(centre + radius, reach_px))
                        else:
                            self.assertLess(far, min(centre - radius, reach_px))

    def test_a_value_past_a_user_limit_prints_no_label(self):
        ax = BarChart(RANKING, bar_mark="lollipop", show_values=True, ymax=5).axes[0]
        shown = sorted(t.get_text() for t in value_texts(ax) if t.get_visible())
        self.assertEqual(shown, ["2", "4"])

    def test_an_error_bar_end_past_a_user_limit_prints_no_label(self):
        data = [
            {"label": "A", "y": 4.0, "yerr": 3.0},
            {"label": "B", "y": 2.0, "yerr": 0.5},
        ]
        ax = BarChart(
            data, bar_mark="lollipop", show_yerr=True, show_values=True, ymax=5
        ).axes[0]
        shown = [t.get_text() for t in value_texts(ax) if t.get_visible()]
        self.assertEqual(shown, ["2"])


class TestLegendHandle(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def legend_ax(self, **kwargs):
        return BarChart(
            [ERRORS, SECOND_ERRORS],
            subtitle=["first", "second"],
            show_legend=True,
            bar_mark="lollipop",
            **kwargs,
        ).axes[0]

    def test_each_key_is_a_stem_with_its_dot_at_the_end(self):
        stem_lines, dot_marks = legend_keys(self.legend_ax())
        self.assertEqual((len(stem_lines), len(dot_marks)), (2, 2))
        for stem, dot in zip(stem_lines, dot_marks):
            self.assertEqual(dot.get_xdata()[0], max(stem.get_xdata()))
            self.assertEqual(
                to_hex(stem.get_color()), to_hex(dot.get_markeredgecolor())
            )

    def test_the_key_dot_is_filled_without_error_bars(self):
        _, dot_marks = legend_keys(self.legend_ax())
        for dot in dot_marks:
            self.assertEqual(
                to_hex(dot.get_markerfacecolor()), to_hex(dot.get_markeredgecolor())
            )

    def test_the_key_dot_is_hollow_with_error_bars(self):
        ax = self.legend_ax(show_yerr=True)
        _, dot_marks = legend_keys(ax)
        for dot in dot_marks:
            self.assertEqual(
                to_hex(dot.get_markerfacecolor()), to_hex(ax.get_facecolor())
            )

    def test_a_grid_wide_legend_draws_the_stem_and_dot(self):
        figure = Grid(
            [
                BarChart(
                    [RANKING, SECOND], subtitle=["first", "second"], bar_mark="lollipop"
                ),
                BarChart(
                    [RANKING, SECOND], subtitle=["first", "second"], bar_mark="lollipop"
                ),
            ],
            show_legend=True,
        )
        legends = [ax.get_legend() for ax in figure.axes if ax.get_legend() is not None]
        markers = [l.get_marker() for g in legends for l in g.findobj(Line2D)]
        self.assertIn("o", markers)


class TestStackAndComposition(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_stacked_lollipops_raise_naming_both_values(self):
        with self.assertRaisesRegex(
            ValueError, "bar_mode='stack'.*bar_mark='lollipop'"
        ):
            BarChart([RANKING, SECOND], bar_mark="lollipop", bar_mode="stack")

    def test_a_stacked_panel_of_lollipops_raises(self):
        figures = [
            BarChart(RANKING, bar_mark="lollipop"),
            BarChart(SECOND, bar_mark="lollipop"),
        ]
        with self.assertRaisesRegex(ValueError, "bar_mark='lollipop'"):
            Panel(figures, bar_mode="stack")

    def test_a_panel_redraws_the_stems_and_dots(self):
        line = LineChart([{"x": i, "y": v} for i, v in enumerate(SECOND_VALUES)])
        figure = Panel([BarChart(RANKING, bar_mark="lollipop"), line])
        ax = figure.axes[0]
        np.testing.assert_allclose(
            [s[1] for s in stems(ax)[0].get_segments()], list(enumerate(VALUES))
        )
        np.testing.assert_allclose(dots(ax)[0].get_offsets(), list(enumerate(VALUES)))

    def test_a_panel_keeps_the_dot_hover(self):
        line = LineChart([{"x": i, "y": v} for i, v in enumerate(SECOND_VALUES)])
        figure = Panel([BarChart(RANKING, bar_mark="lollipop"), line])
        self.assertIn(PathCollection, [type(a) for a, _ in figure._hover_targets])

    def test_a_grid_cell_redraws_the_stems_and_dots(self):
        figure = Grid(
            [
                BarChart(RANKING, bar_mark="lollipop"),
                BarChart(SECOND, bar_mark="lollipop"),
            ]
        )
        for ax, values in zip(figure.axes, (VALUES, SECOND_VALUES)):
            np.testing.assert_allclose(
                dots(ax)[0].get_offsets(), list(enumerate(values))
            )
            self.assertEqual(len(stems(ax)[0].get_segments()), len(values))

    def test_a_panel_draws_the_zero_line_under_the_stems(self):
        line = LineChart([{"x": i, "y": v} for i, v in enumerate([1.0, 2.0, 1.5])])
        ax = Panel([BarChart(CROSSING, bar_mark="lollipop"), line]).axes[0]
        lowest = min(c.get_zorder() for c in stems(ax))
        self.assertLess(zero_lines(ax)[0].get_zorder(), lowest)

    def test_a_panel_drops_the_category_grid_under_lollipops(self):
        ax = Panel(
            [BarChart(RANKING, bar_mark="lollipop", orientation="horizontal")]
        ).axes[0]
        self.assertFalse(grid_visible(ax, "y"))


if __name__ == "__main__":
    unittest.main()
