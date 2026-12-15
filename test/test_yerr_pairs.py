"""Tests for `[low, high]` error values on the charts that draw `yerr`."""

import unittest
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.container import ErrorbarContainer
from matplotlib.dates import date2num

from datachart.charts import BarChart, LineChart, PyramidChart, RadialChart

VALUES = {"A": 5.0, "B": 9.0, "C": 7.0}


def bars(*errors) -> list:
    """One bar record per error; "absent" leaves the key out."""

    return [
        {"label": label, "y": y, **({} if error == "absent" else {"yerr": error})}
        for (label, y), error in zip(VALUES.items(), errors)
    ]


def error_spans(ax, along: int = 1) -> list:
    """Each drawn error bar's two ends on the value axis, in drawing order."""

    return [
        tuple(sorted(float(end) for end in segment[:, along]))
        for container in ax.containers
        if isinstance(container, ErrorbarContainer)
        for segment in container.lines[2][0].get_segments()
        if np.size(segment)
    ]


def points(*errors) -> list:
    """One line record per error, at x = 0, 1, ...; "absent" leaves the key out."""

    return [
        {"x": x, **{k: v for k, v in record.items() if k != "label"}}
        for x, record in enumerate(bars(*errors))
    ]


def band_spans(ax) -> dict:
    """The error band's two ends on the value axis at each x it covers."""

    (band,) = ax.collections
    vertices = np.concatenate([path.vertices for path in band.get_paths()])
    spans = {}
    for x in np.unique(vertices[:, 0]):
        ends = vertices[vertices[:, 0] == x][:, 1]
        spans[float(x)] = (float(ends.min()), float(ends.max()))
    return spans


class ChartTestCase(unittest.TestCase):
    def tearDown(self):
        plt.close("all")


class TestBarPairs(ChartTestCase):
    def test_a_pair_reaches_low_below_and_high_above(self):
        for mark in ("bar", "lollipop"):
            for orientation, along in (("vertical", 1), ("horizontal", 0)):
                with self.subTest(mark=mark, orientation=orientation):
                    ax = BarChart(
                        bars([1, 3], 2, (0, 4)),
                        show_yerr=True,
                        bar_mark=mark,
                        orientation=orientation,
                    ).axes[0]
                    self.assertEqual(error_spans(ax, along), [(4, 8), (7, 11), (7, 11)])

    def test_columns_of_pairs_draw_like_records(self):
        columns = {
            "label": ["A", "B"],
            "y": [5, 9],
            "yerr": np.array([[1, 3], [2, 2]]),
        }
        ax = BarChart(columns, show_yerr=True).axes[0]
        self.assertEqual(error_spans(ax), [(4, 8), (7, 11)])

    def test_the_value_axis_holds_every_end(self):
        ax = BarChart(bars([1, 3], [1, 20], [1, 1]), show_yerr=True).axes[0]
        self.assertGreaterEqual(ax.get_ylim()[1], 29)

    def test_a_record_without_an_error_draws_none(self):
        for mark in ("bar", "lollipop"):
            for missing in ("absent", None, float("nan")):
                with self.subTest(mark=mark, missing=missing):
                    ax = BarChart(
                        bars([1, 3], missing, 2), show_yerr=True, bar_mark=mark
                    ).axes[0]
                    self.assertEqual(error_spans(ax), [(4, 8), (5, 9)])

    def test_a_record_without_an_error_keeps_its_value_label(self):
        for mark in ("bar", "lollipop"):
            with self.subTest(mark=mark):
                figure = BarChart(
                    bars([1, 3], None, 2),
                    show_yerr=True,
                    show_values=True,
                    bar_mark=mark,
                )
                figure.canvas.draw()
                labels = [t for t in figure.axes[0].texts if t.get_text()]
                bottoms = [label.get_window_extent().y0 for label in labels]
                self.assertEqual(np.isfinite(bottoms).tolist(), [True] * 3)

    def test_a_value_label_clears_the_high_end(self):
        for mark in ("bar", "lollipop"):
            with self.subTest(mark=mark):
                figure = BarChart(
                    bars([1, 3], [1, 3], [1, 3]),
                    show_yerr=True,
                    show_values=True,
                    bar_mark=mark,
                )
                figure.canvas.draw()
                ax = figure.axes[0]
                labels = [t for t in ax.texts if t.get_text()]
                for label, (_, high) in zip(labels, error_spans(ax)):
                    end = ax.transData.transform((0, high))[1]
                    self.assertGreaterEqual(label.get_window_extent().y0, end)

    def test_a_bad_distance_names_the_record_and_the_value(self):
        for error in (-1, [1, -2], [1, 2, 3], ["a", 1]):
            with self.subTest(error=error):
                with self.assertRaises(ValueError) as caught:
                    BarChart(bars(1, error, 1), show_yerr=True)
                self.assertIn("record 'B'", str(caught.exception))
                self.assertIn(repr(error), str(caught.exception))

    def test_hover_reports_the_two_ends(self):
        for mark in ("bar", "lollipop"):
            with self.subTest(mark=mark):
                figure = BarChart(
                    bars([1, 3], "absent", 2), show_yerr=True, bar_mark=mark
                )
                ((_, resolve),) = figure._hover_targets
                self.assertEqual(resolve(0)["interval"], "[4, 8]")
                self.assertNotIn("interval", resolve(1))


class TestPyramidPairs(ChartTestCase):
    def test_high_reaches_away_from_the_centre_on_both_sides(self):
        side = bars([1, 3], [1, 3], [1, 3])
        figure = PyramidChart([side, side], show_yerr=True)
        spans = error_spans(figure.axes[0], along=0)
        self.assertEqual(spans[0], (-8, -4))
        self.assertEqual(spans[3], (4, 8))

    def test_hover_reports_the_two_ends_on_both_sides(self):
        side = bars([1, 3], [1, 3], [1, 3])
        figure = PyramidChart([side, side], show_yerr=True)
        texts = [resolve(0)["interval"] for _, resolve in figure._hover_targets]
        self.assertEqual(texts, ["[4, 8]", "[4, 8]"])

    def test_a_zero_on_the_left_reaches_left(self):
        left = [{"label": "A", "y": 0, "yerr": [0, 3]}]
        right = [{"label": "A", "y": 5}]
        ax = PyramidChart([left, right], show_yerr=True).axes[0]
        self.assertEqual(error_spans(ax, along=0), [(-3, 0)])


class TestLinePairs(ChartTestCase):
    def test_the_band_runs_from_low_below_to_high_above(self):
        ax = LineChart(points([1, 3], 2, (0, 4)), show_yerr=True).axes[0]
        self.assertEqual(band_spans(ax), {0: (4, 8), 1: (7, 11), 2: (7, 11)})

    def test_the_value_axis_holds_every_end(self):
        ax = LineChart(points([1, 3], [1, 20], [1, 1]), show_yerr=True).axes[0]
        self.assertGreaterEqual(ax.get_ylim()[1], 29)

    def test_the_band_counts_errors_in_days_on_a_date_axis(self):
        days = [{"x": i, "y": date(2024, 1, 5), "yerr": [1, 3]} for i in range(2)]
        ax = LineChart(days, show_yerr=True).axes[0]
        low, high = date2num(date(2024, 1, 4)), date2num(date(2024, 1, 8))
        self.assertEqual(band_spans(ax), {0: (low, high), 1: (low, high)})

    def test_the_band_breaks_at_a_record_without_an_error(self):
        for missing in ("absent", None, float("nan")):
            with self.subTest(missing=missing):
                ax = LineChart(points([1, 3], missing, [0, 4]), show_yerr=True).axes[0]
                self.assertEqual(band_spans(ax), {0: (4, 8), 2: (7, 11)})

    def test_a_negative_distance_names_the_point_and_the_value(self):
        for error in (-1, [1, -2]):
            with self.subTest(error=error):
                with self.assertRaises(ValueError) as caught:
                    LineChart(points(1, error, 1), show_yerr=True)
                self.assertIn("point 1", str(caught.exception))
                self.assertIn(repr(error), str(caught.exception))

    def test_hover_reports_the_two_ends(self):
        figure = LineChart(points([1, 3], "absent", 2), show_yerr=True)
        ((_, resolve),) = figure._hover_targets
        self.assertEqual(resolve(0)["interval"], "[4, 8]")
        self.assertNotIn("interval", resolve(1))


class TestRadialPairs(ChartTestCase):
    def test_the_band_runs_from_low_below_to_high_above(self):
        figure = RadialChart(bars([1, 3], 2, (0, 4)), show_yerr=True)
        spans = band_spans(figure.axes[0])
        # the closing point repeats the first one full turn later
        self.assertEqual(list(spans.values()), [(4, 8), (7, 11), (7, 11), (4, 8)])

    def test_the_band_breaks_at_a_record_without_an_error(self):
        figure = RadialChart(bars([1, 3], "absent", (0, 4)), show_yerr=True)
        spans = band_spans(figure.axes[0])
        self.assertEqual(list(spans.values()), [(4, 8), (7, 11), (4, 8)])

    def test_a_bar_reaches_low_below_and_high_above(self):
        figure = RadialChart(bars([1, 3], "absent", 2), mark="bar", show_yerr=True)
        self.assertEqual(error_spans(figure.axes[0]), [(4, 8), (5, 9)])

    def test_a_negative_distance_names_the_record(self):
        for mark in ("line", "bar"):
            with self.subTest(mark=mark):
                with self.assertRaisesRegex(ValueError, "record 'B'"):
                    RadialChart(bars(1, [1, -2], 1), mark=mark, show_yerr=True)

    def test_hover_reports_the_two_ends(self):
        for mark in ("line", "bar"):
            with self.subTest(mark=mark):
                figure = RadialChart(
                    bars([1, 3], "absent", 2), mark=mark, show_yerr=True
                )
                ((_, resolve),) = figure._hover_targets
                self.assertEqual(resolve(0)["interval"], "[4, 8]")
                self.assertNotIn("interval", resolve(1))


if __name__ == "__main__":
    unittest.main()
