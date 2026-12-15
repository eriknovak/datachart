"""Tests for stack groups: series stacked in one bar slot of a grouped bar chart."""

import unittest
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from datachart.charts import BarChart
from datachart.utils import Panel


def series(*values) -> list:
    return [{"label": label, "y": y} for label, y in zip("ABC", values)]


REUSED = series(4.0, 2.0)
DRAWN = series(1.0, 3.0)
OTHER = series(6.0, 5.0)
POOLS = [REUSED, DRAWN, OTHER]
GROUPS = ["pool", "pool", None]


class TestStackGroupSetting(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_rejects_the_modes_without_slots(self):
        for mode in ("stack", "overlay"):
            with self.subTest(mode=mode):
                with self.assertRaisesRegex(
                    ValueError, f"stack_group.*bar_mode='{mode}'"
                ):
                    BarChart(POOLS, stack_group=GROUPS, bar_mode=mode)

    def test_rejects_the_lollipop_mark(self):
        with self.assertRaisesRegex(ValueError, "stack_group.*lollipop"):
            BarChart(POOLS, stack_group=GROUPS, bar_mark="lollipop")

    def test_rejects_a_name_that_is_no_string(self):
        with self.assertRaisesRegex(ValueError, "stack_group.*1"):
            BarChart(POOLS, stack_group=[1, 1, None])


def bars(ax) -> list:
    """Each series' bar patches, in series order."""

    return [list(container.patches) for container in ax.containers]


def centers(patches) -> list:
    return [round(p.get_x() + p.get_width() / 2, 6) for p in patches]


class TestStackGroupBars(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_a_stack_group_shares_one_of_two_slots(self):
        reused, drawn, other = bars(BarChart(POOLS, stack_group=GROUPS).axes[0])
        self.assertEqual(centers(reused), centers(drawn))
        width = reused[0].get_width()
        self.assertAlmostEqual(other[0].get_width(), width)
        self.assertAlmostEqual(centers(other)[0] - centers(reused)[0], width)
        # the two slots center on the category position
        self.assertAlmostEqual(centers(other)[0] + centers(reused)[0], 0)

    def test_parts_stack_in_series_order(self):
        reused, drawn, other = bars(BarChart(POOLS, stack_group=GROUPS).axes[0])
        self.assertEqual([p.get_y() for p in reused], [0, 0])
        self.assertEqual([p.get_y() for p in drawn], [4, 2])
        self.assertEqual([p.get_y() for p in other], [0, 0])

    def test_a_slot_sits_where_its_first_series_comes(self):
        ax = BarChart([REUSED, OTHER, DRAWN], stack_group=["pool", None, "pool"]).axes[
            0
        ]
        reused, other, drawn = bars(ax)
        self.assertEqual(centers(reused), centers(drawn))
        self.assertLess(centers(reused)[0], centers(other)[0])

    def test_each_part_keeps_its_color_and_legend_entry(self):
        ax = BarChart(
            POOLS,
            stack_group=GROUPS,
            subtitle=["reused", "drawn", "other"],
            show_legend=True,
        ).axes[0]
        colors = {patches[0].get_facecolor() for patches in bars(ax)}
        self.assertEqual(len(colors), 3)
        entries = [t.get_text() for t in ax.get_legend().get_texts()]
        self.assertEqual(entries, ["reused", "drawn", "other"])

    def test_horizontal_parts_stack_along_the_value_axis(self):
        ax = BarChart(POOLS, stack_group=GROUPS, orientation="horizontal").axes[0]
        reused, drawn, _ = bars(ax)
        self.assertEqual([p.get_x() for p in drawn], [4, 2])
        self.assertEqual(reused[0].get_y(), drawn[0].get_y())

    def test_a_lone_series_draws_a_plain_bar(self):
        grouped = bars(BarChart(REUSED, stack_group="pool").axes[0])[0]
        plain = bars(BarChart(REUSED).axes[0])[0]
        self.assertEqual(
            [p.get_bbox().bounds for p in grouped],
            [p.get_bbox().bounds for p in plain],
        )

    def test_mixed_signs_stack_away_from_zero(self):
        data = [series(5.0), series(-2.0), series(3.0), series(-1.0)]
        spans = [(0, 5), (-2, 0), (5, 8), (-3, -2)]
        for setting in ({"stack_group": "all"}, {"bar_mode": "stack"}):
            with self.subTest(**setting):
                drawn = bars(BarChart(data, **setting).axes[0])
                ends = [tuple(sorted(p[0].get_bbox().intervaly)) for p in drawn]
                self.assertEqual(ends, spans)


class TestStackGroupPanel(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_figures_naming_one_stack_group_stack_together(self):
        pool = BarChart([REUSED, OTHER], stack_group=["pool", None])
        added = BarChart(DRAWN, stack_group="pool")
        reused, other, drawn = bars(Panel([pool, added]).axes[0])
        self.assertEqual(centers(reused), centers(drawn))
        self.assertNotEqual(centers(reused), centers(other))
        self.assertEqual([p.get_y() for p in drawn], [4, 2])

    def test_a_name_on_both_value_axes_takes_a_slot_on_each(self):
        left = BarChart([REUSED, DRAWN], stack_group="pool")
        right = BarChart(series(0.1, 0.2), stack_group="pool")
        figure = Panel([left, {"figure": right, "y_axis": "right"}])
        (reused, drawn), (small,) = (bars(ax) for ax in figure.axes)
        self.assertEqual(centers(reused), centers(drawn))
        self.assertLess(centers(reused)[0], centers(small)[0])
        self.assertEqual([p.get_y() for p in small], [0, 0])

    def test_rejects_the_modes_without_slots(self):
        grouped = BarChart(POOLS, stack_group=GROUPS)
        for mode in ("stack", "overlay"):
            with self.subTest(mode=mode):
                with self.assertRaisesRegex(
                    ValueError, f"stack_group.*bar_mode='{mode}'"
                ):
                    Panel([grouped, BarChart(OTHER)], bar_mode=mode)

    def test_the_thin_bar_warning_counts_slots(self):
        parts = [BarChart(series(i + 1.0), stack_group="pool") for i in range(8)]
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message="Bar width")
            Panel(parts)

    def test_the_thin_bar_warning_names_no_mode_stack_groups_reject(self):
        lone = [BarChart(series(i + 1.0)) for i in range(7)]
        with self.assertWarnsRegex(UserWarning, "Consider using Grid"):
            Panel([BarChart(REUSED, stack_group="pool"), *lone])
