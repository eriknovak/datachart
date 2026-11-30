import ast
import inspect
import unittest
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from datachart.charts import (
    BarChart,
    BoxPlot,
    DumbbellChart,
    Histogram,
    LineChart,
    PyramidChart,
    RidgelinePlot,
    ScatterChart,
    StackedAreaChart,
    SwarmPlot,
    ViolinPlot,
)
from datachart.utils import Grid, Panel
from datachart.utils._internal.chart_kinds import CHART_KINDS, LAYER_POLICIES
from datachart.utils._internal.layers import Layer, panel


def _named_classes(node) -> list:
    """The names an isinstance call's class argument lists."""

    items = node.elts if isinstance(node, ast.Tuple) else [node]
    return [
        item.id if isinstance(item, ast.Name) else item.attr
        for item in items
        if isinstance(item, (ast.Name, ast.Attribute))
    ]


def _concrete_layer_names() -> set:
    """The names of every class below `Layer`, however deep."""

    names, pending = set(), [Layer]
    while pending:
        for sub in pending.pop().__subclasses__():
            names.add(sub.__name__)
            pending.append(sub)
    return names


class TestPanelChecks(unittest.TestCase):
    def test_panel_names_no_concrete_layer_class(self):
        concrete = _concrete_layer_names()
        tree = ast.parse(inspect.getsource(panel))
        for call in ast.walk(tree):
            if not (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Name)
                and call.func.id == "isinstance"
            ):
                continue
            for name in _named_classes(call.args[1]):
                with self.subTest(name=name, line=call.lineno):
                    self.assertNotIn(name, concrete)

    def test_every_policy_defaults_off_on_the_layer(self):
        for name in LAYER_POLICIES:
            with self.subTest(policy=name):
                self.assertIs(getattr(Layer, name), False)

    def test_built_layers_carry_their_row_policies(self):
        chart = {"data": [{"task": "a", "start": 0, "end": 2}]}
        kind = CHART_KINDS["ganttchart"]
        for layer in kind.build_layers([chart], {}):
            for name in LAYER_POLICIES:
                with self.subTest(policy=name):
                    self.assertEqual(getattr(layer, name), getattr(kind, name))


# ================================================
# Cut Value Axis
# ================================================

BARS = [{"label": label, "y": y} for label, y in zip("abc", (80, 99, 60))]
NEGATIVE_BARS = [{"label": b["label"], "y": -b["y"]} for b in BARS]
THOUSANDS = [{"label": b["label"], "y": b["y"] * 1000} for b in BARS]
POINTS = [{"x": x, "y": y} for x, y in zip(range(3), (80, 99, 60))]
GROUPS = [{"label": g, "value": float(v)} for g in "AB" for v in range(60, 66)]
SPANS = [{"label": "A", "start": 60, "end": 70}, {"label": "B", "start": 65, "end": 80}]


def _cut_value_axis_warnings(make) -> list:
    """The cut value axis warnings a figure raises while it renders."""

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        figure = make()
    plt.close(figure)
    return [w for w in caught if "length from zero" in str(w.message)]


class TestCutValueAxisWarning(unittest.TestCase):
    def test_bars_above_a_raised_lower_limit_warn_once(self):
        (warning,) = _cut_value_axis_warnings(lambda: BarChart(data=BARS, ymin=50))
        self.assertIs(warning.category, UserWarning)
        message = str(warning.message)
        self.assertRegex(message, r"\bvalue axis \(y\) lower limit is 50\b")
        self.assertIn("line or dumbbell chart", message)

    def test_warning_points_at_the_callers_line(self):
        (warning,) = _cut_value_axis_warnings(lambda: BarChart(data=BARS, ymin=50))
        self.assertEqual(warning.filename, __file__)

    def test_limits_that_keep_zero_stay_silent(self):
        for limits in ({}, {"ymin": 0}, {"ymin": -5}, {"ymax": 50}):
            with self.subTest(limits=limits), warnings.catch_warnings():
                warnings.simplefilter("error")
                plt.close(BarChart(data=BARS, **limits))

    def test_reversed_limits_that_keep_zero_stay_silent(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            plt.close(BarChart(data=BARS, ymin=110, ymax=0))

    def test_warning_prints_the_limit_as_given(self):
        data = [{"label": b["label"], "y": b["y"] * 100_000} for b in BARS]
        (warning,) = _cut_value_axis_warnings(
            lambda: BarChart(data=data, ymin=1_234_567)
        )
        self.assertIn("lower limit is 1234567,", str(warning.message))

    def test_horizontal_bars_warn_on_the_x_axis(self):
        make = lambda: BarChart(data=BARS, orientation="horizontal", xmin=50)
        (warning,) = _cut_value_axis_warnings(make)
        self.assertRegex(
            str(warning.message), r"\bvalue axis \(x\) lower limit is 50\b"
        )

    def test_negative_bars_warn_on_an_upper_limit_below_zero(self):
        (warning,) = _cut_value_axis_warnings(
            lambda: BarChart(data=NEGATIVE_BARS, ymax=-50)
        )
        self.assertRegex(
            str(warning.message), r"\bvalue axis \(y\) upper limit is -50\b"
        )

    def test_log_value_axis_stays_silent(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            plt.close(BarChart(data=BARS, ymin=50, scaley="log"))

    def test_histogram_warns(self):
        data = [{"x": float(v)} for v in range(100)]
        (warning,) = _cut_value_axis_warnings(lambda: Histogram(data=data, ymin=2))
        self.assertRegex(str(warning.message), r"\bvalue axis \(y\) lower limit is 2\b")

    def test_cumulative_outline_histogram_stays_silent(self):
        # an outline of cumulative shares reads as a curve, by position
        data = [{"x": float(v)} for v in range(100)]
        style = {"plot_hist_type": "step"}
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            plt.close(Histogram(data=data, style=style, show_cumulative=True, ymin=50))

    def test_stacked_cumulative_outline_histograms_warn(self):
        # a stack of outlines draws filled, from zero
        data = [[{"x": float(v)} for v in range(100)]] * 2
        make = lambda: Histogram(
            data=data,
            style={"plot_hist_type": "step"},
            bar_mode="stack",
            show_cumulative=True,
            ymin=50,
        )
        self.assertEqual(len(_cut_value_axis_warnings(make)), 1)

    def test_pyramid_warns_under_a_grid_limit(self):
        # the front mirrors its value limit around zero; a grid limit cuts it
        make = lambda: Grid([PyramidChart(data=[BARS, BARS])], xmin=50)
        (warning,) = _cut_value_axis_warnings(make)
        self.assertRegex(
            str(warning.message), r"\bvalue axis \(x\) lower limit is 50\b"
        )

    def test_stacked_area_warns(self):
        data = [POINTS, POINTS]
        (warning,) = _cut_value_axis_warnings(
            lambda: StackedAreaChart(data=data, ymin=50)
        )
        self.assertRegex(
            str(warning.message), r"\bvalue axis \(y\) lower limit is 50\b"
        )

    def test_composed_bars_warn_once(self):
        make = lambda: Panel([BarChart(data=BARS), BarChart(data=BARS)], ymin=50)
        (warning,) = _cut_value_axis_warnings(make)
        self.assertRegex(
            str(warning.message), r"\bvalue axis \(y\) lower limit is 50\b"
        )

    def test_horizontal_composition_names_the_value_axis_by_role(self):
        # a composition's `ymin` sets the value axis, drawn as x when horizontal
        bars = BarChart(data=BARS, orientation="horizontal")
        (warning,) = _cut_value_axis_warnings(lambda: Panel([bars], ymin=50))
        self.assertRegex(
            str(warning.message), r"\bvalue axis \(x\) lower limit is 50\b"
        )

    def test_subplots_with_one_limit_warn_once(self):
        make = lambda: BarChart(data=[BARS, BARS], subplots=True, ymin=50)
        self.assertEqual(len(_cut_value_axis_warnings(make)), 1)

    def test_twin_value_axes_warn_once_each(self):
        right = {"figure": BarChart(data=THOUSANDS), "y_axis": "right"}
        make = lambda: Panel([BarChart(data=BARS), right], ymin=50, ymin_right=50000)
        messages = sorted(str(w.message) for w in _cut_value_axis_warnings(make))
        self.assertEqual(len(messages), 2)
        self.assertRegex(
            messages[0], r"^The secondary value axis \(y\) lower limit is 50000\b"
        )
        self.assertRegex(messages[1], r"^The value axis \(y\) lower limit is 50\b")

    def test_marks_without_length_from_zero_stay_silent(self):
        fronts = {
            "line": lambda: LineChart(data=POINTS, ymin=50),
            "scatter": lambda: ScatterChart(data=POINTS, ymin=50),
            "dumbbell": lambda: DumbbellChart(data=SPANS, xmin=50),
            "box": lambda: BoxPlot(data=GROUPS, ymin=50),
            "violin": lambda: ViolinPlot(data=GROUPS, ymin=50),
            "swarm": lambda: SwarmPlot(data=GROUPS, ymin=50),
            "ridgeline": lambda: RidgelinePlot(data=GROUPS, xmin=50),
        }
        for name, make in fronts.items():
            with self.subTest(front=name):
                self.assertEqual(_cut_value_axis_warnings(make), [])


if __name__ == "__main__":
    unittest.main()
