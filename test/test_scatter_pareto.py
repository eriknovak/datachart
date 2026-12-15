"""Tests for the scatter chart's Pareto front."""

import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection

from datachart.charts import ScatterChart
from datachart.constants import SCATTER_PARETO_FRONT
from datachart.utils import Panel

# points with no two sharing a value on either axis
POINTS = [
    {"x": 1, "y": 4},
    {"x": 2, "y": 8},
    {"x": 3, "y": 1},
    {"x": 5, "y": 5},
    {"x": 7, "y": 9},
    {"x": 8, "y": 2},
    {"x": 9, "y": 6},
]

# the step vertices of each direction's front, worked out by hand
STEPS = {
    SCATTER_PARETO_FRONT.MIN_X_MAX_Y: [(1, 4), (2, 4), (2, 8), (7, 8), (7, 9)],
    SCATTER_PARETO_FRONT.MAX_X_MAX_Y: [(7, 9), (7, 6), (9, 6)],
    SCATTER_PARETO_FRONT.MIN_X_MIN_Y: [(1, 4), (3, 4), (3, 1)],
    SCATTER_PARETO_FRONT.MAX_X_MIN_Y: [(3, 1), (3, 2), (8, 2), (8, 6), (9, 6)],
}
MIN_MAX = SCATTER_PARETO_FRONT.MIN_X_MAX_Y


def fronts(ax) -> list:
    """The Pareto front lines drawn into `ax`."""

    return [line for line in ax.get_lines() if line.get_label() == "Pareto front"]


def vertices(line) -> list:
    return [(float(x), float(y)) for x, y in zip(*line.get_data())]


def legend_texts(ax) -> list:
    return [text.get_text() for text in ax.get_legend().get_texts()]


class TestParetoFront(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_each_direction_steps_on_the_dominated_side(self):
        for direction, expected in STEPS.items():
            with self.subTest(direction=direction):
                ax = ScatterChart(POINTS, pareto_front=direction).axes[0]
                (line,) = fronts(ax)
                self.assertEqual(vertices(line), expected)

    def test_no_front_by_default(self):
        self.assertEqual(fronts(ScatterChart(POINTS).axes[0]), [])

    def test_ties_keep_only_the_point_that_is_not_beaten(self):
        pairs = [(1, 2), (1, 3), (2, 3), (1, 3), (4, 5)]
        data = [{"x": x, "y": y} for x, y in pairs]
        (line,) = fronts(ScatterChart(data, pareto_front=MIN_MAX).axes[0])
        self.assertEqual(vertices(line), [(1, 3), (4, 3), (4, 5)])

    def test_a_single_front_point_draws_no_line_or_legend_entry(self):
        data = [*POINTS, {"x": 0, "y": 10}]
        ax = ScatterChart(
            data, subtitle="a", pareto_front=MIN_MAX, show_legend=True
        ).axes[0]
        self.assertEqual(legend_texts(ax), ["a"])

    def test_points_missing_a_value_or_size_are_left_out(self):
        best = {"x": 0.5, "y": 20}
        cases = {
            "nan y": ([*POINTS, {"x": 0, "y": float("nan")}], {}),
            "infinite y": ([*POINTS, {"x": 0, "y": float("inf")}], {}),
            "missing size": ([*({**p, "s": 1} for p in POINTS), best], {"size": "s"}),
        }
        for name, (data, kwargs) in cases.items():
            with self.subTest(name):
                ax = ScatterChart(data, pareto_front=MIN_MAX, **kwargs).axes[0]
                self.assertEqual(vertices(fronts(ax)[0]), STEPS[MIN_MAX])

    def test_the_line_runs_under_every_marker(self):
        data = [{**p, "emphasis": "background"} for p in POINTS[:3]] + POINTS[3:]
        ax = ScatterChart(data, pareto_front=MIN_MAX).axes[0]
        markers = [c for c in ax.collections if isinstance(c, PathCollection)]
        self.assertEqual(len(markers), 2)
        lowest = min(collection.get_zorder() for collection in markers)
        self.assertLess(fronts(ax)[0].get_zorder(), lowest)

    def test_a_log_axis_keeps_the_steps_in_data_space(self):
        ax = ScatterChart(POINTS, pareto_front=MIN_MAX, scalex="log").axes[0]
        self.assertEqual(ax.get_xscale(), "log")
        self.assertEqual(vertices(fronts(ax)[0]), STEPS[MIN_MAX])

    def test_hue_groups_share_one_front_and_legend_entry(self):
        data = [{**p, "g": "ab"[i % 2]} for i, p in enumerate(POINTS)]
        ax = ScatterChart(data, hue="g", pareto_front=MIN_MAX, show_legend=True).axes[0]
        (line,) = fronts(ax)
        self.assertEqual(vertices(line), STEPS[MIN_MAX])
        self.assertEqual(sorted(legend_texts(ax)), ["Pareto front", "a", "b"])

    def test_series_share_one_front_also_when_the_first_is_muted(self):
        ax = ScatterChart(
            [POINTS[:3], POINTS[3:]],
            subtitle=["a", "b"],
            emphasis=["background", None],
            pareto_front=MIN_MAX,
            show_legend=True,
        ).axes[0]
        (line,) = fronts(ax)
        self.assertEqual(vertices(line), STEPS[MIN_MAX])
        self.assertIn("Pareto front", legend_texts(ax))

    def test_composed_charts_share_one_front(self):
        charts = [
            ScatterChart(points, pareto_front=MIN_MAX)
            for points in (POINTS[:3], POINTS[3:])
        ]
        (line,) = fronts(Panel(charts).axes[0])
        self.assertEqual(vertices(line), STEPS[MIN_MAX])

    def test_the_line_runs_under_a_composed_chart_placed_lower(self):
        upper, lower = (
            ScatterChart(points, pareto_front=MIN_MAX)
            for points in (POINTS[:3], POINTS[3:])
        )
        ax = Panel([{"figure": upper, "z_order": 5}, lower]).axes[0]
        markers = [c for c in ax.collections if isinstance(c, PathCollection)]
        lowest = min(collection.get_zorder() for collection in markers)
        self.assertLess(fronts(ax)[0].get_zorder(), lowest)

    def test_each_subplot_draws_its_own_front(self):
        figure = ScatterChart([POINTS, POINTS[3:]], pareto_front=MIN_MAX, subplots=True)
        drawn = [vertices(line) for ax in figure.axes for line in fronts(ax)]
        self.assertEqual(drawn, [STEPS[MIN_MAX], [(5, 5), (7, 5), (7, 9)]])


if __name__ == "__main__":
    unittest.main()
