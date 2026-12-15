"""Tests for the temporal x axis: detection, tick formatting, and composition."""

import json
import unittest
import warnings
from datetime import date, datetime, timedelta, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from datachart.charts import (
    BarChart,
    BoxPlot,
    ContourChart,
    Heatmap,
    HexbinChart,
    LineChart,
    ParallelCoords,
    PyramidChart,
    ScatterChart,
    StackedAreaChart,
    SwarmPlot,
    ViolinPlot,
)
from datachart.constants import (
    DATE_FORMAT,
    ORIENTATION,
    SCATTER_PARETO_FRONT,
    VALUE_FORMAT,
)
from datachart.utils import Annotate, Grid, Panel
from datachart.utils._internal.layers import NumpyEncoder, get_chart_hash
from datachart.utils.stats import maximum, minimum

DAYS = [datetime(2024, 1, 1) + timedelta(days=i) for i in range(10)]
LINE_DAYS = [{"x": d, "y": i} for i, d in enumerate(DAYS)]
LINE_NUMS = [{"x": i, "y": i} for i in range(10)]
ISO_DAYS = [{"x": d.strftime("%Y-%m-%d"), "y": i} for i, d in enumerate(DAYS)]
MONTHS = [date(2024, m, 1) for m in (1, 2, 3, 4)]
BAR_MONTHS = [{"label": m, "y": v} for m, v in zip(MONTHS, [3, 5, 4, 6])]
GROUPS = [{"label": m, "value": v} for m in MONTHS for v in (1.0, 2.0, 3.5)]


class Stamp(datetime):
    """A datetime subclass, standing in for a pandas Timestamp."""


def date_locator(axis) -> bool:
    return isinstance(axis.get_major_locator(), mdates.AutoDateLocator)


def concise(axis) -> bool:
    return isinstance(axis.get_major_formatter(), mdates.ConciseDateFormatter)


def tick_labels(axis) -> list:
    axis.axes.figure.canvas.draw()
    return [t.get_text() for t in axis.get_ticklabels()]


class TestEncoder(unittest.TestCase):
    def test_datetime_and_date_encode_to_iso(self):
        payload = {"a": datetime(2024, 1, 2, 3, 4), "b": date(2024, 1, 2)}
        self.assertEqual(
            json.loads(json.dumps(payload, cls=NumpyEncoder)),
            {"a": "2024-01-02T03:04:00", "b": "2024-01-02"},
        )

    def test_numpy_datetime64_encodes(self):
        payload = {"a": np.datetime64("2024-01-02")}
        self.assertEqual(
            json.loads(json.dumps(payload, cls=NumpyEncoder)), {"a": "2024-01-02"}
        )

    def test_chart_hash_is_stable_for_temporal_data(self):
        chart = {"data": LINE_DAYS}
        self.assertEqual(get_chart_hash(chart), get_chart_hash(dict(chart)))


class TestStatsPassThrough(unittest.TestCase):
    def test_numeric_input_still_returns_floats(self):
        self.assertEqual(minimum([3, 1, 2]), 1)
        self.assertIsInstance(minimum([3, 1, 2]), float)
        self.assertEqual(maximum(np.array([3.5, 1.0])), 3.5)

    def test_temporal_input_passes_through(self):
        self.assertEqual(minimum(DAYS), DAYS[0])
        self.assertEqual(maximum(DAYS), DAYS[-1])
        stamps = np.array(["2024-01-05", "2024-01-01"], dtype="datetime64[D]")
        self.assertEqual(minimum(stamps), np.datetime64("2024-01-01"))


class TestDateFormatConstant(unittest.TestCase):
    def test_members(self):
        self.assertEqual(DATE_FORMAT.AUTO, "auto")
        self.assertEqual(DATE_FORMAT.ISO, "%Y-%m-%d")
        self.assertEqual(DATE_FORMAT.YEAR, "%Y")
        self.assertEqual(DATE_FORMAT.YEAR_MONTH, "%Y-%m")
        self.assertEqual(DATE_FORMAT.MONTH_DAY, "%m-%d")
        self.assertEqual(DATE_FORMAT.DAY, "%d")
        self.assertEqual(DATE_FORMAT.TIME, "%H:%M")


class TestTemporalAxis(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_continuous_fronts_take_datetimes(self):
        figures = [
            LineChart(data=LINE_DAYS),
            StackedAreaChart(data=[LINE_DAYS, LINE_DAYS]),
            ScatterChart(data=LINE_DAYS),
        ]
        first, last = mdates.date2num([DAYS[0], DAYS[-1]])
        for fig in figures:
            ax = fig.axes[0]
            self.assertTrue(date_locator(ax.xaxis))
            self.assertTrue(concise(ax.xaxis))
            lo, hi = ax.get_xlim()
            self.assertLessEqual(lo, first)
            self.assertGreaterEqual(hi, last)
        # line and stacked area charts hug their data
        for fig in figures[:2]:
            self.assertEqual(fig.axes[0].get_xlim(), (first, last))

    def test_tick_spacing_follows_elapsed_time(self):
        gaps = [DAYS[0], DAYS[1], DAYS[9]]
        fig = LineChart(data=[{"x": d, "y": 1} for d in gaps])
        line = fig.axes[0].lines[0]
        x = line.get_xdata(orig=False)
        self.assertAlmostEqual((x[2] - x[1]) / (x[1] - x[0]), 8.0)

    def test_numpy_and_timestamp_like_inputs(self):
        stamps = np.array([d.date() for d in DAYS], dtype="datetime64[D]")
        as_numpy = [{"x": s, "y": i} for i, s in enumerate(stamps)]
        as_stamp = [
            {"x": Stamp(d.year, d.month, d.day), "y": i} for i, d in enumerate(DAYS)
        ]
        as_dict = {"x": stamps, "y": np.arange(len(stamps))}
        for data in (as_numpy, as_stamp, as_dict):
            ax = LineChart(data=data).axes[0]
            self.assertTrue(concise(ax.xaxis))
            self.assertAlmostEqual(ax.get_xlim()[0], mdates.date2num(DAYS[0]), places=6)

    def test_gridded_fronts_take_datetimes(self):
        z = np.arange(12.0).reshape(3, 4)
        contour = ContourChart(data={"x": DAYS[:4], "y": [1, 2, 3], "z": z})
        self.assertTrue(concise(contour.axes[0].xaxis))
        self.assertFalse(date_locator(contour.axes[0].yaxis))
        hexbin = HexbinChart(data={"x": DAYS, "y": list(range(10))})
        self.assertTrue(concise(hexbin.axes[0].xaxis))
        heat = Heatmap(data={"x": MONTHS, "y": ["a", "b"], "z": [[1, 2, 3, 4]] * 2})
        self.assertEqual(
            tick_labels(heat.axes[0].xaxis), [m.strftime("%Y-%m-%d") for m in MONTHS]
        )

    def test_iso_strings_stay_categorical(self):
        ax = LineChart(data=ISO_DAYS).axes[0]
        self.assertFalse(date_locator(ax.xaxis))
        self.assertEqual(tick_labels(ax.xaxis), [d["x"] for d in ISO_DAYS])
        # one category per string, in input order, on an integer index
        self.assertEqual(list(ax.get_xticks()), list(range(10)))

    def test_timezone_aware_passes_through(self):
        tz = timezone(timedelta(hours=2))
        aware = [{"x": d.replace(tzinfo=tz), "y": i} for i, d in enumerate(DAYS)]
        ax = LineChart(data=aware).axes[0]
        self.assertTrue(concise(ax.xaxis))
        self.assertEqual(ax.xaxis.get_units(), tz)
        self.assertEqual(ScatterChart(data=aware).axes[0].xaxis.get_units(), tz)
        self.assertAlmostEqual(
            ax.get_xlim()[0], mdates.date2num(DAYS[0].replace(tzinfo=tz)), places=6
        )

    def test_timezone_survives_date_numbers(self):
        tz = timezone(timedelta(hours=5))
        aware = [d.replace(tzinfo=tz) for d in DAYS]
        fig = HexbinChart(data={"x": aware, "y": list(range(10))})
        self.assertEqual(fig.axes[0].xaxis.get_major_locator().tz, tz)

    def test_mixed_temporal_and_numeric_raises(self):
        with self.assertRaisesRegex(ValueError, "temporal"):
            LineChart(data=[LINE_DAYS, LINE_NUMS])
        with self.assertRaisesRegex(ValueError, "temporal"):
            Panel([LineChart(data=LINE_DAYS), ScatterChart(data=LINE_NUMS)])

    def test_scatter_errors_keep_the_labels_of_a_date_value_axis(self):
        data = [{"x": i, "y": d, "yerr": 1} for i, d in enumerate(DAYS)]
        self.assertTrue(concise(ScatterChart(data=data).axes[0].yaxis))

    def test_one_date_on_the_value_axis_is_padded_by_days(self):
        day = mdates.date2num(DAYS[0])
        for front in (LineChart, ScatterChart):
            with self.subTest(front=front.__name__):
                fig = front(data=[{"x": i, "y": DAYS[0]} for i in range(3)])
                self.assertEqual(fig.axes[0].get_ylim(), (day - 1, day + 1))

    def test_a_missing_date_on_the_value_axis_leaves_a_gap(self):
        zone = timezone(timedelta(hours=5))
        columns = {
            "datetime": DAYS[:4],
            "datetime64": [np.datetime64(d) for d in DAYS[:4]],
            "time zone": [d.replace(tzinfo=zone) for d in DAYS[:4]],
        }
        for name, days in columns.items():
            for missing in (0, 1):
                with self.subTest(column=name, missing=missing):
                    data = [
                        {"x": i, "y": None if i == missing else d}
                        for i, d in enumerate(days)
                    ]
                    line = LineChart(data=data).axes[0].lines[0].get_ydata()
                    points = ScatterChart(data=data).axes[0].collections[0]
                    expected = mdates.date2num(days)
                    expected[missing] = np.nan
                    np.testing.assert_array_equal(line, expected)
                    drawn = np.ma.filled(points.get_offsets()[:, 1], np.nan)
                    np.testing.assert_array_equal(drawn, expected)

    def test_hover_keeps_the_dates_of_a_value_axis(self):
        data = [{"x": i, "y": d} for i, d in enumerate([DAYS[0], None, DAYS[2]])]
        for front in (LineChart, ScatterChart):
            with self.subTest(front=front.__name__):
                ((_, resolve),) = front(data=data)._hover_targets
                self.assertEqual(resolve(0)["y"], DAYS[0])

    def test_horizontal_orientation_keeps_the_time_axis(self):
        ax = BarChart(data=BAR_MONTHS, orientation=ORIENTATION.HORIZONTAL).axes[0]
        self.assertEqual(tick_labels(ax.yaxis), [m.isoformat() for m in MONTHS])


class TestGroupLabels(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_group_fronts_format_date_labels(self):
        cases = [
            BarChart(data=BAR_MONTHS),
            BoxPlot(data=GROUPS),
            ViolinPlot(data=GROUPS),
            SwarmPlot(data=GROUPS),
        ]
        for fig in cases:
            ax = fig.axes[0]
            self.assertEqual(tick_labels(ax.xaxis), [m.isoformat() for m in MONTHS])
            self.assertFalse(date_locator(ax.xaxis))
            ticks = ax.get_xticks()
            self.assertEqual(list(ticks), sorted(ticks))
            self.assertLess(max(ticks), 10)

    def test_group_labels_take_a_date_format(self):
        ax = BarChart(data=BAR_MONTHS, xticks_format=DATE_FORMAT.YEAR_MONTH).axes[0]
        self.assertEqual(
            tick_labels(ax.xaxis), ["2024-01", "2024-02", "2024-03", "2024-04"]
        )
        ax = BoxPlot(
            data=GROUPS,
            orientation=ORIENTATION.HORIZONTAL,
            yticks_format=DATE_FORMAT.YEAR_MONTH,
        ).axes[0]
        self.assertEqual(
            tick_labels(ax.yaxis), ["2024-01", "2024-02", "2024-03", "2024-04"]
        )

    def test_datetime_labels_with_a_time_component(self):
        stamps = [datetime(2024, 1, 1, h) for h in (8, 12, 16)]
        ax = BarChart(data=[{"label": s, "y": 1} for s in stamps]).axes[0]
        self.assertEqual(
            tick_labels(ax.xaxis),
            ["2024-01-01 08:00", "2024-01-01 12:00", "2024-01-01 16:00"],
        )

    def test_explicit_positions_keep_date_labels(self):
        ax = BarChart(
            data=BAR_MONTHS, xticks=[0, 2], xticks_format=DATE_FORMAT.YEAR_MONTH
        ).axes[0]
        self.assertEqual(tick_labels(ax.xaxis), ["2024-01", "2024-03"])
        # two sides share the axis; the second side's ticks read the same labels
        slots = [datetime(2024, 1, 1, 6) + timedelta(minutes=15 * i) for i in range(20)]
        side = [{"label": s, "y": 1} for s in slots]
        ax = PyramidChart(
            data=[side, side], yticks=[0, 4, 8, 12, 16], yticks_format=DATE_FORMAT.TIME
        ).axes[0]
        self.assertEqual(
            tick_labels(ax.yaxis), ["06:00", "07:00", "08:00", "09:00", "10:00"]
        )

    def test_pyramid_and_parallel_coords(self):
        left = [{"label": m, "y": v} for m, v in zip(MONTHS, [1, 2, 3, 4])]
        right = [{"label": m, "y": v} for m, v in zip(MONTHS, [2, 3, 4, 5])]
        ax = PyramidChart(data=[left, right]).axes[0]
        self.assertEqual(tick_labels(ax.yaxis), [m.isoformat() for m in MONTHS])
        rows = [{"when": m, "v": i} for i, m in enumerate(MONTHS)]
        fig = ParallelCoords(data=rows)
        texts = [t.get_text() for t in fig.axes[0].texts]
        for m in MONTHS:
            self.assertIn(m.isoformat(), texts)


class TestTicksFormat(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_date_format_on_a_temporal_axis(self):
        ax = LineChart(data=LINE_DAYS, xticks_format=DATE_FORMAT.MONTH_DAY).axes[0]
        fmt = ax.xaxis.get_major_formatter()
        self.assertIsInstance(fmt, mdates.DateFormatter)
        self.assertEqual(fmt(mdates.date2num(DAYS[0])), "01-01")

    def test_value_format_on_a_numeric_axis(self):
        ax = LineChart(data=LINE_DAYS, yticks_format=VALUE_FORMAT.PERCENT).axes[0]
        self.assertEqual(ax.yaxis.get_major_formatter()(0.5), "50.0%")
        ax = ScatterChart(data=LINE_NUMS, xticks_format="{x:.2f}").axes[0]
        self.assertEqual(ax.xaxis.get_major_formatter()(1), "1.00")
        ax = ScatterChart(data=LINE_NUMS, xticks_format="%.1f").axes[0]
        self.assertEqual(ax.xaxis.get_major_formatter()(1), "1.0")

    def test_auto_leaves_a_numeric_axis_alone(self):
        plain = LineChart(data=LINE_NUMS).axes[0]
        auto = LineChart(data=LINE_NUMS, xticks_format=DATE_FORMAT.AUTO).axes[0]
        self.assertEqual(
            type(plain.xaxis.get_major_formatter()),
            type(auto.xaxis.get_major_formatter()),
        )

    def test_bad_format_raises(self):
        with self.assertRaisesRegex(ValueError, "ticks_format"):
            LineChart(data=LINE_NUMS, xticks_format="%Y")
        with self.assertRaisesRegex(ValueError, "holds dates"):
            LineChart(data=LINE_DAYS, xticks_format=VALUE_FORMAT.DECIMAL)
        with self.assertRaisesRegex(ValueError, "holds dates"):
            BarChart(data=BAR_MONTHS, xticks_format=VALUE_FORMAT.DECIMAL)


class TestDateValues(unittest.TestCase):
    """Dates on the value axis of a line or a scatter (ADR 0108)."""

    FRONTS = (LineChart, ScatterChart)
    DATA = [{"x": i, "y": d} for i, d in enumerate(DAYS)]

    def tearDown(self):
        plt.close("all")

    def test_automatic_labels_are_concise_as_on_the_x_axis(self):
        for front in self.FRONTS:
            with self.subTest(front=front.__name__):
                self.assertTrue(concise(front(data=self.DATA).axes[0].yaxis))

    def test_dates_on_both_axes_are_both_labelled(self):
        data = [{"x": d, "y": d} for d in DAYS]
        for front in self.FRONTS:
            with self.subTest(front=front.__name__):
                ax = front(data=data).axes[0]
                self.assertTrue(concise(ax.xaxis) and concise(ax.yaxis))

    def test_ticks_take_a_date_format(self):
        for front in self.FRONTS:
            with self.subTest(front=front.__name__):
                fig = front(data=self.DATA, yticks_format="%d/%m")
                self.assertIn("01/01", tick_labels(fig.axes[0].yaxis))

    def test_a_number_format_raises(self):
        for front in self.FRONTS:
            with self.subTest(front=front.__name__):
                with self.assertRaisesRegex(ValueError, "holds dates"):
                    front(data=self.DATA, yticks_format="{x:.1f}")

    def test_value_labels_print_the_date(self):
        cases = {None: "2024-01-02", DATE_FORMAT.MONTH_DAY: "01-02"}
        for front in self.FRONTS:
            for value_format, expected in cases.items():
                with self.subTest(front=front.__name__, value_format=value_format):
                    fig = front(
                        data=self.DATA,
                        show_values=True,
                        value_step=1,
                        value_format=value_format,
                    )
                    fig.canvas.draw()
                    self.assertIn(expected, [t.get_text() for t in fig.axes[0].texts])

    def test_value_labels_skip_a_missing_date(self):
        data = [{"x": i, "y": d} for i, d in enumerate([DAYS[0], None, DAYS[4]])]
        for front in self.FRONTS:
            with self.subTest(front=front.__name__):
                fig = front(data=data, show_values=True, value_step=1)
                fig.canvas.draw()
                texts = [t.get_text() for t in fig.axes[0].texts if t.get_text()]
                self.assertEqual(texts, ["2024-01-01", "2024-01-05"])

    def test_value_labels_take_a_function(self):
        for front in self.FRONTS:
            with self.subTest(front=front.__name__):
                fig = front(
                    data=self.DATA,
                    show_values=True,
                    value_step=1,
                    value_format=lambda day: f"day {day.day}",
                )
                fig.canvas.draw()
                self.assertIn("day 2", [t.get_text() for t in fig.axes[0].texts])

    def test_value_labels_reject_a_number_format(self):
        for front in self.FRONTS:
            with self.subTest(front=front.__name__):
                with self.assertRaisesRegex(ValueError, "`value_format`.*dates"):
                    front(data=self.DATA, show_values=True, value_format="{x:.1f}")

    def test_a_trend_line_runs_through_the_dates(self):
        data = self.DATA + [{"x": 20, "y": None}]
        ax = ScatterChart(data=data, show_regression=True).axes[0]
        y = ax.lines[0].get_ydata()
        np.testing.assert_allclose(
            [y[0], y[-1]], mdates.date2num([DAYS[0], DAYS[-1]]), atol=1e-6
        )

    def test_a_pareto_front_takes_a_later_date_as_higher(self):
        # (0, day 5) and (4, day 1) beat the point between them
        data = [{"x": x, "y": DAYS[d]} for x, d in ((0, 5), (1, 0), (4, 1))]
        ax = ScatterChart(
            data=data, pareto_front=SCATTER_PARETO_FRONT.MAX_X_MAX_Y
        ).axes[0]
        line = next(l for l in ax.lines if l.get_label() == "Pareto front")
        self.assertEqual(
            {float(v) for v in line.get_ydata()},
            {float(v) for v in mdates.date2num([DAYS[5], DAYS[1]])},
        )

    def test_a_panel_gives_dates_and_numbers_a_side_each(self):
        numbers, dated = LineChart(data=LINE_NUMS), LineChart(data=self.DATA)
        large = LineChart(data=[{"x": r["x"], "y": r["y"] * 1000} for r in LINE_NUMS])
        pinned = {"figure": dated, "y_axis": "right"}
        cases = {
            "three scales": ([numbers, large, dated], 1),
            "dates first": ([dated, numbers, large], 0),
            "dates pinned": ([pinned, numbers], 1),
        }
        for name, (figures, side) in cases.items():
            with self.subTest(name), warnings.catch_warnings():
                warnings.simplefilter("ignore")
                axes = Panel(figures).axes
                self.assertEqual([concise(a.yaxis) for a in axes], [not side, side])

    def test_a_line_without_values_draws_beside_dates(self):
        empty = [{"x": i, "y": None} for i in range(3)]
        ax = LineChart(data=[self.DATA, empty]).axes[0]
        self.assertTrue(concise(ax.yaxis))

    def test_dates_and_numbers_on_one_value_axis_raise(self):
        numbers, dated = LineChart(data=LINE_NUMS), LineChart(data=self.DATA)
        pinned = [{"figure": fig, "y_axis": "left"} for fig in (numbers, dated)]
        nested = [{"figure": Panel([numbers, dated]), "y_axis": "right"}]
        cases = {
            "one chart": lambda: LineChart(data=[self.DATA, LINE_NUMS]),
            "both pinned left": lambda: Panel(pinned),
            "nested and pinned": lambda: Panel(nested),
            "one column": lambda: LineChart(data=self.DATA + [{"x": 20, "y": 5}]),
            "cells sharing y": lambda: Grid([numbers, dated], sharey=True),
        }
        for name, build in cases.items():
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, "value-axis"):
                    build()

    def test_cells_sharing_x_reject_dates_beside_numbers(self):
        charts = [LineChart(data=LINE_DAYS), LineChart(data=LINE_NUMS)]
        with self.assertRaisesRegex(ValueError, "`x`"):
            Grid(charts, sharex=True)

    def test_lines_share_a_date_x_axis(self):
        early, late = LINE_DAYS[:5], [{**r, "y": r["y"] * 1000} for r in LINE_DAYS[3:]]
        cases = {
            "panel": lambda: Panel([LineChart(data=early), LineChart(data=late)]),
            "grid": lambda: Grid(
                [LineChart(data=early), LineChart(data=late)], sharex=True
            ),
            "subplots": lambda: LineChart(
                data=[early, late], subplots=True, sharex=True
            ),
        }
        expected = tuple(mdates.date2num([DAYS[0], DAYS[-1]]))
        for name, build in cases.items():
            with self.subTest(name):
                self.assertEqual(build().axes[0].get_xlim(), expected)

    def test_a_panel_keeps_each_figures_format_on_its_own_axis(self):
        # both percent strings fit dates and numbers alike
        for number_format, expected in (("%g units", "0 units"), ("%d", "0")):
            numbers = LineChart(data=LINE_NUMS, yticks_format=number_format)
            dated = LineChart(data=self.DATA, yticks_format="%d/%m")
            for figures in ([numbers, dated], [dated, numbers]):
                with self.subTest(number_format, dates_first=figures[0] is dated):
                    axes = Panel(figures).axes
                    side = figures.index(numbers)
                    self.assertIn(expected, tick_labels(axes[side].yaxis))
                    self.assertIn("01/01", tick_labels(axes[1 - side].yaxis))

    def test_a_panels_own_format_lands_on_the_axis_it_fits(self):
        figures = [LineChart(data=LINE_NUMS), LineChart(data=self.DATA)]
        for fmt, side, expected in (
            ("%d/%m", 1, "01/01"),
            ("%d.%m.%Y", 1, "01.01.2024"),
            ("{x:.1f}", 0, "0.0"),
            ("%.1f", 0, "0.0"),
        ):
            with self.subTest(fmt):
                axes = Panel(figures, yticks_format=fmt).axes
                self.assertIn(expected, tick_labels(axes[side].yaxis))


class TestExplicitPositions(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_ticks_limits_and_references_take_datetimes(self):
        ticks = [DAYS[0], DAYS[5], DAYS[9]]
        fig = LineChart(
            data=LINE_DAYS,
            xticks=ticks,
            xmin=DAYS[1],
            xmax=DAYS[8],
            vlines={"x": DAYS[4]},
            vspans={"xmin": DAYS[2], "xmax": DAYS[3]},
            hlines={"y": 3, "xmin": DAYS[2], "xmax": DAYS[6]},
        )
        ax = fig.axes[0]
        self.assertEqual(list(ax.get_xticks()), list(mdates.date2num(ticks)))
        self.assertEqual(
            tick_labels(ax.xaxis), ["2024-01-01", "2024-01-06", "2024-01-10"]
        )
        self.assertEqual(ax.get_xlim(), tuple(mdates.date2num([DAYS[1], DAYS[8]])))
        self.assertGreater(len(ax.collections), 0)
        self.assertGreater(len(ax.patches), 0)

    def test_texts_take_datetime_positions_and_targets(self):
        plain = LineChart(
            data=LINE_DAYS, texts={"text": "peak", "x": DAYS[3], "y": 5}
        ).axes[0]
        self.assertEqual(plain.texts[0].xy, (mdates.date2num(DAYS[3]), 5))
        arrow = LineChart(
            data=LINE_DAYS,
            texts={"text": "peak", "x": DAYS[2], "y": 8, "target": (DAYS[7], 7)},
        ).axes[0]
        text = arrow.texts[0]
        self.assertEqual(text.xy, (mdates.date2num(DAYS[7]), 7))
        self.assertEqual(text.xyann, (mdates.date2num(DAYS[2]), 8))
        annotated = Annotate(
            LineChart(data=LINE_DAYS),
            texts={"text": "peak", "x": DAYS[2], "y": 8, "target": (DAYS[7], 7)},
        ).axes[0]
        self.assertEqual(annotated.texts[0].xy, (mdates.date2num(DAYS[7]), 7))

    def test_texts_take_category_positions(self):
        data = [{"x": label, "y": i} for i, label in enumerate("abc")]
        ax = LineChart(
            data=data, texts={"text": "c", "x": "a", "y": 2, "target": ("c", 2)}
        ).axes[0]
        self.assertEqual(ax.texts[0].xy, (2, 2))
        self.assertEqual(ax.texts[0].xyann, (0, 2))

    def test_explicit_ticks_take_a_date_format(self):
        ax = LineChart(
            data=LINE_DAYS, xticks=[DAYS[0], DAYS[9]], xticks_format=DATE_FORMAT.DAY
        ).axes[0]
        self.assertEqual(tick_labels(ax.xaxis), ["01", "10"])


class TestComposition(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_panel_keeps_the_axis_kind(self):
        fig = Panel(
            [
                LineChart(data=LINE_DAYS, xticks_format=DATE_FORMAT.MONTH_DAY),
                ScatterChart(data=LINE_DAYS),
            ]
        )
        ax = fig.axes[0]
        self.assertTrue(date_locator(ax.xaxis))
        self.assertIsInstance(ax.xaxis.get_major_formatter(), mdates.DateFormatter)
        self.assertEqual(
            ax.xaxis.get_major_formatter()(mdates.date2num(DAYS[0])), "01-01"
        )

    def test_panel_takes_a_chart_holding_one_date(self):
        many = LineChart(data=[{"x": i, "y": d} for i, d in enumerate(DAYS)])
        one = ScatterChart(data=[{"x": i, "y": DAYS[0]} for i in range(3)])
        # one date spans nothing, so it shares the other chart's axis
        self.assertEqual(len(Panel([many, one]).axes), 1)

    def test_panel_gives_one_date_and_numbers_their_own_value_axis(self):
        numbers = LineChart(data=[{"x": i, "y": 1000.0 * i} for i in range(4)])
        one = ScatterChart(data=[{"x": i, "y": DAYS[0]} for i in range(4)])
        left, right = Panel([numbers, one]).axes
        self.assertEqual(left.get_ylim(), (0, 3000))
        self.assertTrue(concise(right.yaxis))

    def test_one_number_beside_dates_is_padded_as_a_number(self):
        flat = LineChart(data=[{"x": i, "y": 100} for i in range(4)])
        dated = LineChart(data=[{"x": i, "y": d} for i, d in enumerate(DAYS)])
        left, _ = Panel([flat, dated]).axes
        self.assertEqual(left.get_ylim(), flat.axes[0].get_ylim())

    def test_grid_keeps_the_axis_kind(self):
        fig = Grid([LineChart(data=LINE_DAYS), BarChart(data=BAR_MONTHS)])
        line_ax, bar_ax = fig.axes[:2]
        self.assertTrue(concise(line_ax.xaxis))
        self.assertEqual(tick_labels(bar_ax.xaxis), [m.isoformat() for m in MONTHS])

    def test_subplots_keep_the_axis_kind(self):
        fig = LineChart(data=[LINE_DAYS, LINE_DAYS], subplots=True)
        for ax in fig.axes:
            self.assertTrue(concise(ax.xaxis))


if __name__ == "__main__":
    unittest.main()
