"""Tests for stack groups: series stacked in one bar slot of a grouped bar chart."""

import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from datachart.charts import BarChart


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
                with self.assertRaisesRegex(ValueError, f"stack_group.*bar_mode='{mode}'"):
                    BarChart(POOLS, stack_group=GROUPS, bar_mode=mode)

    def test_rejects_the_lollipop_mark(self):
        with self.assertRaisesRegex(ValueError, "stack_group.*lollipop"):
            BarChart(POOLS, stack_group=GROUPS, bar_mark="lollipop")

    def test_rejects_a_name_that_is_no_string(self):
        with self.assertRaisesRegex(ValueError, "stack_group.*1"):
            BarChart(POOLS, stack_group=[1, 1, None])
