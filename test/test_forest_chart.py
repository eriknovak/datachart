"""Tests for the forest chart: validation, marks, blocks, value column, composition."""

import unittest
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.colors import to_hex
from matplotlib.markers import MarkerStyle

from datachart.charts import BoxPlot, DumbbellChart, ForestChart
from datachart.config import config
from datachart.constants import EMPHASIS, ORIENTATION, SORT, THEME
from datachart.utils import DatachartFigure, Grid, Panel


def records():
    return [
        {"label": "A", "estimate": -1.2, "low": -3.4, "high": 0.9},
        {"label": "B", "estimate": -3.8, "low": -6.9, "high": -0.6},
        {"label": "C", "estimate": 0.4, "low": -1.8, "high": 2.7},
    ]


def scatters(ax):
    """Every scatter collection: estimates, caps and arrowheads."""

    return [c for c in ax.collections if isinstance(c, PathCollection)]


def markers(ax):
    """The estimate collections: caps and arrowheads take other sizes."""

    size = config["plot_forest_size"]
    return [c for c in scatters(ax) if c.get_clip_on() and c.get_sizes()[0] == size]


def caps(ax):
    """The end-cap collections: clipped, at a size of their own."""

    size = config["plot_forest_size"]
    return [c for c in scatters(ax) if c.get_clip_on() and c.get_sizes()[0] != size]


def tips(ax):
    """The arrowhead collections: drawn unclipped at the frame."""

    return [c for c in scatters(ax) if not c.get_clip_on()]


def cap_ends(ax):
    return sorted(x for c in caps(ax) for x in c.get_offsets()[:, 0])


def missing(label, **extra):
    """A record without an estimate."""

    return {"label": label, "estimate": None, "low": None, "high": None, **extra}


def wide_names(n=8):
    """Records whose names fit a narrow column neither flat nor wrapped."""

    return [
        {"label": f"Supercalifragilistic{i}", "estimate": 0, "low": -1, "high": 1}
        for i in range(n)
    ]


def spaced_names(n):
    """Records whose names wrap at their spaces."""

    return [
        {"label": f"Corpus number {i}", "estimate": 0, "low": -1, "high": 1}
        for i in range(n)
    ]


def rule_ends(figure):
    """The display x of every rule segment's ends, once drawn."""

    figure.canvas.draw()
    return [
        c.get_transform().transform(np.asarray(seg))[:, 0]
        for c in rules(figure.axes[0])
        for seg in c.get_segments()
    ]


# reference lines draw as line collections too, at their own z-order
REF_LINE_ZORDER = 3.5


# the rules between group blocks sit under the marks
RULE_ZORDER = 2


def intervals(ax):
    return [
        c
        for c in ax.collections
        if isinstance(c, LineCollection)
        and c.get_zorder() not in (REF_LINE_ZORDER, RULE_ZORDER)
    ]


def rules(ax):
    return [
        c
        for c in ax.collections
        if isinstance(c, LineCollection) and c.get_zorder() == RULE_ZORDER
    ]


def grouped_records():
    return [
        {"label": "NER-1", "estimate": -1.2, "low": -3.4, "high": 0.9, "group": "NE"},
        {"label": "REL-1", "estimate": -6.1, "low": -9.8, "high": -2.5, "group": "RE"},
        {"label": "NER-2", "estimate": -3.8, "low": -6.9, "high": -0.6, "group": "NE"},
        {"label": "EV-1", "estimate": 1.5, "low": -0.9, "high": 4.2, "group": "EV"},
    ]


def segments(ax):
    return [np.asarray(seg) for c in intervals(ax) for seg in c.get_segments()]


def cells(ax):
    """The value column's texts by row, left to right, as (text, ha) pairs."""

    by_row = {}
    for t in ax.texts:
        by_row.setdefault(t.get_position()[1], []).append(t)
    return {
        row: [(t.get_text(), t.get_horizontalalignment()) for t in texts]
        for row, texts in by_row.items()
    }


def cell_alphas(ax):
    """Each value cell's alpha by row."""

    return {t.get_position()[1]: t.get_alpha() for t in ax.texts}


def category_labels(ax, horizontal=True):
    ticks = ax.get_yticklabels() if horizontal else ax.get_xticklabels()
    return [t.get_text() for t in ticks]


class TestForestValidation(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def assertRaisesWith(self, fragments, data, **kwargs):
        with self.assertRaises(ValueError) as cm:
            ForestChart(data, **kwargs)
        for fragment in fragments:
            self.assertIn(fragment, str(cm.exception))

    def test_empty_data_raises(self):
        self.assertRaisesWith(["non-empty list"], [])

    def test_missing_bound_key_names_the_record_and_the_key(self):
        data = [{"label": "A", "estimate": 1, "high": 2}]
        self.assertRaisesWith(["data[0]", "`low`"], data)

    def test_low_above_estimate_names_the_record_and_the_field(self):
        data = [{"label": "SloREL", "estimate": -6.1, "low": -2.0, "high": -1.0}]
        self.assertRaisesWith(["'SloREL'", "`low`", "`estimate`"], data)

    def test_estimate_above_high_names_the_record_and_the_field(self):
        data = [{"label": "SloREL", "estimate": 3.0, "low": -2.0, "high": 1.0}]
        self.assertRaisesWith(["'SloREL'", "`estimate`", "`high`"], data)

    def test_non_numeric_bound_raises(self):
        data = [{"label": "A", "estimate": 1, "low": "0", "high": 2}]
        self.assertRaisesWith(["`low`", "'A'"], data)

    def test_bool_bound_raises(self):
        data = [{"label": "A", "estimate": 1, "low": 0, "high": True}]
        self.assertRaisesWith(["`high`", "'A'"], data)

    def test_missing_bound_beside_an_estimate_raises(self):
        data = [{"label": "A", "estimate": 1, "low": 0, "high": None}]
        self.assertRaisesWith(["`high`", "'A'"], data)

    def test_duplicate_label_raises(self):
        data = records() + [{"label": "A", "estimate": 0, "low": 0, "high": 0}]
        self.assertRaisesWith(["Duplicate label 'A'"], data)

    def test_non_string_group_raises(self):
        data = [{"label": "A", "estimate": 1, "low": 0, "high": 2, "group": 3}]
        self.assertRaisesWith(["`group`", "'A'"], data)

    def test_invalid_record_emphasis_raises(self):
        data = [{"label": "A", "estimate": 1, "low": 0, "high": 2, "emphasis": "x"}]
        self.assertRaisesWith(["'A'", "emphasis"], data)

    def test_every_estimate_missing_raises(self):
        data = [missing("A")]
        self.assertRaisesWith(["nothing to draw"], data)

    def test_invalid_marker_raises(self):
        self.assertRaisesWith(["marker"], records(), marker="bogus")

    def test_missing_estimate_keeps_its_row(self):
        data = records() + [{"label": "D", "estimate": None, "low": 1, "high": 0}]
        figure = ForestChart(data)
        self.assertIsInstance(figure, DatachartFigure)
        self.assertEqual(category_labels(figure.axes[0]), ["A", "B", "C", "D"])
        offsets = markers(figure.axes[0])[0].get_offsets()
        self.assertEqual(len(offsets), 3)

    def test_numpy_numbers_accepted(self):
        data = [
            {
                "label": "A",
                "estimate": np.float64(1.0),
                "low": np.int64(0),
                "high": np.float32(2.0),
            }
        ]
        self.assertIsInstance(ForestChart(data), DatachartFigure)

    def test_remapped_keys(self):
        data = [{"name": "A", "mean": 1, "lo": 0, "hi": 2}]
        figure = ForestChart(data, label="name", estimate="mean", low="lo", high="hi")
        self.assertEqual(category_labels(figure.axes[0]), ["A"])


class TestForestMarks(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_markers_sit_at_the_estimates_on_their_rows(self):
        ax = ForestChart(records()).axes[0]
        offsets = markers(ax)[0].get_offsets()
        np.testing.assert_allclose(offsets[:, 0], [-1.2, -3.8, 0.4])
        np.testing.assert_allclose(offsets[:, 1], [0, 1, 2])

    def test_first_row_at_top_when_horizontal(self):
        ax = ForestChart(records()).axes[0]
        self.assertTrue(ax.yaxis_inverted())
        self.assertEqual(category_labels(ax), ["A", "B", "C"])

    def test_intervals_run_from_low_to_high(self):
        ax = ForestChart(records()).axes[0]
        spans = [(seg[0, 0], seg[1, 0], seg[0, 1]) for seg in segments(ax)]
        np.testing.assert_allclose(
            spans, [(-3.4, 0.9, 0), (-6.9, -0.6, 1), (-1.8, 2.7, 2)]
        )

    def test_asymmetric_interval_keeps_its_bounds(self):
        data = [{"label": "A", "estimate": 1.0, "low": 0.5, "high": 4.0}]
        seg = segments(ForestChart(data).axes[0])[0]
        np.testing.assert_allclose(seg[:, 0], [0.5, 4.0])

    def test_both_ends_are_capped_by_default(self):
        ax = ForestChart(records()).axes[0]
        self.assertEqual(cap_ends(ax), sorted([-3.4, 0.9, -6.9, -0.6, -1.8, 2.7]))

    def test_cap_size_zero_draws_no_caps(self):
        ax = ForestChart(records(), style={"plot_forest_cap_size": 0}).axes[0]
        self.assertEqual(caps(ax), [])

    def test_interval_cut_by_the_limit_ends_in_an_arrowhead_at_the_frame(self):
        ax = ForestChart(records(), xmin=-5).axes[0]
        self.assertEqual(len(tips(ax)), 1)
        np.testing.assert_allclose(tips(ax)[0].get_offsets(), [[-5, 1]])

    def test_cut_end_draws_no_cap(self):
        ax = ForestChart(records(), xmin=-5).axes[0]
        self.assertNotIn(-6.9, cap_ends(ax))

    def test_cut_interval_stops_at_the_frame(self):
        ax = ForestChart(records(), xmin=-5).axes[0]
        self.assertAlmostEqual(segments(ax)[1][0, 0], -5)

    def test_arrowhead_points_out_of_a_reversed_axis(self):
        ax = ForestChart(records(), xmin=5, xmax=-5).axes[0]
        tip = tips(ax)[0]
        np.testing.assert_allclose(tip.get_offsets(), [[-5, 1]])
        # the low end sits at the right frame, so its arrowhead points right
        right = MarkerStyle(">")
        expected = right.get_path().transformed(right.get_transform()).vertices
        np.testing.assert_allclose(tip.get_paths()[0].vertices, expected)

    def test_no_arrowhead_inside_the_limits(self):
        ax = ForestChart(records()).axes[0]
        self.assertEqual(tips(ax), [])

    def test_unfilled_marker_strokes_without_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            ax = ForestChart(records(), marker="x").axes[0]
        widths = markers(ax)[0].get_linewidths()
        # the floor of a hollow marker's stroke, in points
        self.assertGreaterEqual(min(widths), 1.2)

    def test_marks_draw_above_reference_lines(self):
        ax = ForestChart(records(), vlines={"x": 0}).axes[0]
        lines = [c for c in ax.collections if c.get_zorder() == REF_LINE_ZORDER]
        self.assertEqual(len(lines), 1)
        self.assertEqual(len(intervals(ax)), 1)
        for artist in intervals(ax) + scatters(ax):
            self.assertGreater(artist.get_zorder(), REF_LINE_ZORDER)

    def test_muted_marks_draw_above_reference_lines(self):
        ax = ForestChart(records(), vlines={"x": 0}, emphasis_rule={"below": -2}).axes[
            0
        ]
        for artist in intervals(ax) + scatters(ax):
            self.assertGreater(artist.get_zorder(), REF_LINE_ZORDER)

    def test_interval_color_follows_the_estimate(self):
        ax = ForestChart(records()).axes[0]
        mark = to_hex(markers(ax)[0].get_facecolor()[0])
        self.assertEqual(to_hex(intervals(ax)[0].get_colors()[0]), mark)

    def test_interval_color_style_overrides(self):
        ax = ForestChart(
            records(), style={"plot_forest_interval_color": "#123456"}
        ).axes[0]
        self.assertEqual(to_hex(intervals(ax)[0].get_colors()[0]), "#123456")

    def test_vertical_flips_axes(self):
        ax = ForestChart(records(), orientation="vertical").axes[0]
        offsets = markers(ax)[0].get_offsets()
        np.testing.assert_allclose(offsets[:, 1], [-1.2, -3.8, 0.4])
        seg = segments(ax)[0]
        np.testing.assert_allclose(seg[:, 1], [-3.4, 0.9])
        self.assertEqual(category_labels(ax, horizontal=False), ["A", "B", "C"])

    def test_missing_estimate_draws_no_interval(self):
        data = records() + [missing("D")]
        self.assertEqual(len(segments(ForestChart(data).axes[0])), 3)


class TestForestBlocks(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_blocks_draw_in_first_seen_group_order_under_header_rows(self):
        ax = ForestChart(grouped_records()).axes[0]
        self.assertEqual(
            category_labels(ax),
            ["NE", "NER-1", "NER-2", "RE", "REL-1", "EV", "EV-1"],
        )

    def test_header_rows_draw_no_mark(self):
        ax = ForestChart(grouped_records()).axes[0]
        rows = sorted(markers(ax)[0].get_offsets()[:, 1])
        self.assertEqual(rows, [1, 2, 4, 6])

    def test_headers_are_bold_and_rows_are_not(self):
        ax = ForestChart(grouped_records()).axes[0]
        weights = {t.get_text(): t.get_fontweight() for t in ax.get_yticklabels()}
        self.assertEqual(weights["NE"], "bold")
        self.assertNotEqual(weights["NER-1"], "bold")

    def test_rows_are_indented_under_their_flush_left_header(self):
        figure = ForestChart(grouped_records())
        figure.canvas.draw()
        labels = {t.get_text(): t for t in figure.axes[0].get_yticklabels()}
        renderer = figure.canvas.get_renderer()
        header = labels["NE"].get_window_extent(renderer).x0
        row = labels["NER-1"].get_window_extent(renderer).x0
        self.assertEqual(labels["NE"].get_horizontalalignment(), "left")
        indent = config["plot_forest_indent"]
        self.assertAlmostEqual(row - header, indent * figure.dpi / 72, places=3)

    def test_names_sit_left_of_the_frame(self):
        figure = ForestChart(grouped_records())
        figure.canvas.draw()
        ax = figure.axes[0]
        renderer = figure.canvas.get_renderer()
        for label in ax.get_yticklabels():
            self.assertLess(label.get_window_extent(renderer).x1, ax.bbox.x0)

    def test_names_keep_their_build_font_when_composed_under_another_theme(self):
        # the quill theme's serif face is narrower than the default's
        data = [
            {
                "label": "Slovene Legal Relations Corpus (2024 test set)",
                "estimate": 1,
                "low": 0,
                "high": 2,
                "group": "RE",
            },
        ]
        config.set_theme(THEME.QUILL)
        try:
            source = ForestChart(data)
        finally:
            config.set_theme(THEME.DEFAULT)
        # the name gap of the composed figure is the source's own
        gaps = []
        for figure in (source, Grid([source])):
            figure.canvas.draw()
            ax = figure.axes[0]
            renderer = figure.canvas.get_renderer()
            labels = ax.get_yticklabels()
            right = max(t.get_window_extent(renderer).x1 for t in labels)
            gaps.append((ax.bbox.x0 - right) * 72 / figure.dpi)
        self.assertAlmostEqual(gaps[1], gaps[0], delta=0.5)

    def test_one_rule_between_each_pair_of_blocks(self):
        ax = ForestChart(grouped_records()).axes[0]
        rows = sorted({seg[0][1] for c in rules(ax) for seg in c.get_segments()})
        self.assertEqual(rows, [2.5, 4.5])

    def test_rule_runs_from_the_names_across_the_plot(self):
        figure = ForestChart(grouped_records())
        figure.canvas.draw()
        ax = figure.axes[0]
        renderer = figure.canvas.get_renderer()
        left = min(t.get_window_extent(renderer).x0 for t in ax.get_yticklabels())
        ends = rule_ends(figure)
        self.assertAlmostEqual(min(e.min() for e in ends), left, delta=1)
        self.assertAlmostEqual(max(e.max() for e in ends), ax.bbox.x1, delta=1)

    def test_rule_width_zero_draws_none(self):
        ax = ForestChart(grouped_records(), style={"plot_forest_rule_width": 0}).axes[0]
        self.assertEqual(rules(ax), [])

    def test_a_group_may_share_its_name_with_a_row(self):
        data = [
            {"label": "NE", "estimate": 1, "low": 0, "high": 2, "group": "NE"},
            {"label": "B", "estimate": 1, "low": 0, "high": 2, "group": "NE"},
        ]
        ax = ForestChart(data).axes[0]
        self.assertEqual(category_labels(ax), ["NE", "NE", "B"])

    def test_rows_without_a_group_form_one_block(self):
        data = grouped_records()[:2] + [
            {"label": "X", "estimate": 0, "low": -1, "high": 1},
            {"label": "Y", "estimate": 0, "low": -1, "high": 1},
        ]
        ax = ForestChart(data).axes[0]
        self.assertEqual(
            category_labels(ax), ["NE", "NER-1", "RE", "REL-1", "", "X", "Y"]
        )
        self.assertEqual(len({s[0][1] for c in rules(ax) for s in c.get_segments()}), 2)

    def test_ungrouped_rows_draw_no_headers_or_rules(self):
        ax = ForestChart(records()).axes[0]
        self.assertEqual(category_labels(ax), ["A", "B", "C"])
        self.assertEqual(rules(ax), [])

    def test_ungrouped_chart_opens_with_a_top_slot_under_a_legend(self):
        ax = ForestChart(records(), show_legend=True).axes[0]
        self.assertEqual(category_labels(ax), ["", "A", "B", "C"])

    def test_category_axis_ends_on_the_outer_slots(self):
        ax = ForestChart(grouped_records()).axes[0]
        self.assertEqual(sorted(ax.get_ylim()), [-0.5, 6.5])

    def test_vertical_blocks_sit_side_by_side(self):
        ax = ForestChart(grouped_records(), orientation="vertical").axes[0]
        self.assertEqual(
            category_labels(ax, horizontal=False), ["NER-1", "NER-2", "REL-1", "EV-1"]
        )


class TestForestValueColumn(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_no_column_by_default(self):
        self.assertEqual(len(ForestChart(records()).axes[0].texts), 0)

    def test_each_row_splits_into_estimate_and_bracket(self):
        ax = ForestChart(records(), show_values=True, value_format="{x:.1f}").axes[0]
        self.assertEqual(
            cells(ax)[1], [("\u22123.8", "right"), ("[\u22126.9, \u22120.6]", "left")]
        )

    def test_estimates_share_a_right_edge_and_brackets_a_left_edge(self):
        figure = ForestChart(records(), show_values=True)
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        ax = figure.axes[0]
        ests = [t for t in ax.texts if t.get_horizontalalignment() == "right"]
        brackets = [t for t in ax.texts if t.get_horizontalalignment() == "left"]
        rights = {round(t.get_window_extent(renderer).x1, 3) for t in ests}
        lefts = {round(t.get_window_extent(renderer).x0, 3) for t in brackets}
        self.assertEqual(len(rights), 1)
        self.assertEqual(len(lefts), 1)
        self.assertLess(rights.pop(), lefts.pop())

    def test_column_sits_past_the_far_spine_inside_the_figure(self):
        figure = ForestChart(records(), show_values=True, values_title="Diff")
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        ax = figure.axes[0]
        for t in ax.texts:
            box = t.get_window_extent(renderer)
            self.assertGreater(box.x0, ax.bbox.x1)
            self.assertLessEqual(box.x1, figure.bbox.x1)

    def test_custom_text_fills_the_whole_cell(self):
        data = records()
        data[2] = {**data[2], "text": "excluded: leakage"}
        ax = ForestChart(data, show_values=True).axes[0]
        self.assertEqual(cells(ax)[2], [("excluded: leakage", "left")])

    def test_missing_estimate_reads_na(self):
        data = records() + [missing("D")]
        ax = ForestChart(data, show_values=True).axes[0]
        self.assertEqual(cells(ax)[3], [("n/a", "left")])

    def test_value_format_applies_to_the_cells(self):
        ax = ForestChart(records(), show_values=True, value_format="{x:+.2f}").axes[0]
        self.assertEqual(cells(ax)[2][0][0], "+0.40")

    def test_heading_sits_level_with_the_top_of_the_frame(self):
        figure = ForestChart(records(), show_values=True, values_title="Diff [95% CI]")
        figure.canvas.draw()
        ax = figure.axes[0]
        heading = next(t for t in ax.texts if t.get_text() == "Diff [95% CI]")
        self.assertEqual(heading.get_fontweight(), "bold")
        box = heading.get_window_extent(figure.canvas.get_renderer())
        self.assertAlmostEqual(box.y1, ax.bbox.y1, delta=1)

    def test_theme_default_prints_the_column(self):
        config.update({"chart_default_show_values": True})
        try:
            ax = ForestChart(records()).axes[0]
        finally:
            config.set_theme(THEME.DEFAULT)
        self.assertEqual(len(ax.texts), 6)

    def test_show_values_false_overrides_the_theme_default(self):
        config.update({"chart_default_show_values": True})
        try:
            ax = ForestChart(records(), show_values=False).axes[0]
        finally:
            config.set_theme(THEME.DEFAULT)
        self.assertEqual(len(ax.texts), 0)

    def test_heading_needs_show_values(self):
        ax = ForestChart(records(), values_title="Diff").axes[0]
        self.assertEqual(len(ax.texts), 0)

    def test_rules_run_across_the_column(self):
        figure = ForestChart(grouped_records(), show_values=True)
        figure.canvas.draw()
        ax = figure.axes[0]
        renderer = figure.canvas.get_renderer()
        right = max(t.get_window_extent(renderer).x1 for t in ax.texts)
        ends = rule_ends(figure)
        self.assertAlmostEqual(max(e.max() for e in ends), right, delta=2)

    def test_overlaid_forests_print_one_column_from_the_first(self):
        second = [{**r, "estimate": 0.0, "low": -1.0, "high": 1.0} for r in records()]
        ax = ForestChart(
            [records(), second], show_values=True, values_title="Diff"
        ).axes[0]
        headings = [t for t in ax.texts if t.get_text() == "Diff"]
        self.assertEqual(len(headings), 1)
        # the heading opens a top slot, so row B sits at slot 2
        self.assertEqual(
            cells(ax)[2], [("\u22123.8", "right"), ("[\u22126.9, \u22120.6]", "left")]
        )

    def test_second_overlaid_forest_keeps_its_rules_off_the_column(self):
        wide = grouped_records()
        wide[0] = {**wide[0], "text": "a rather long custom cell for this row"}
        second = ForestChart(wide, show_values=True)
        second.canvas.draw()
        figure = Panel([ForestChart(grouped_records(), show_values=True), second])
        figure.canvas.draw()
        ax = figure.axes[0]
        renderer = figure.canvas.get_renderer()
        right = max(t.get_window_extent(renderer).x1 for t in ax.texts)
        ends = rule_ends(figure)
        self.assertLessEqual(max(e.max() for e in ends), right + 2)

    def test_forests_on_twin_axes_print_one_column(self):
        far = [
            {
                **r,
                "estimate": r["estimate"] * 100,
                "low": r["low"] * 100,
                "high": r["high"] * 100,
            }
            for r in records()
        ]
        figure = Panel(
            [
                ForestChart(records(), show_values=True, values_title="Diff"),
                ForestChart(far, show_values=True, values_title="Diff"),
            ],
            auto_secondary_axis=3.0,
        )
        self.assertEqual(len(figure.axes), 2)
        headings = [t for ax in figure.axes for t in ax.texts if t.get_text() == "Diff"]
        self.assertEqual(len(headings), 1)

    def test_subplots_each_print_their_column(self):
        figure = ForestChart([records(), records()], show_values=True, subplots=True)
        self.assertTrue(all(len(ax.texts) == 6 for ax in figure.axes))

    def test_layout_keeps_the_column_inside_a_narrow_figure(self):
        data = records()
        data[0] = {**data[0], "text": "a rather long custom cell for this row"}
        figure = ForestChart(data, show_values=True, figsize=(4, 3))
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        for t in figure.axes[0].texts:
            self.assertLessEqual(t.get_window_extent(renderer).x1, figure.bbox.x1)


def drawn(figure):
    figure.canvas.draw()
    return figure.axes[0], figure.canvas.get_renderer()


class TestForestVertical(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_cells_sit_above_the_frame_on_two_lines(self):
        figure = ForestChart(
            records(), orientation="vertical", show_values=True, value_format="{x:.1f}"
        )
        ax, renderer = drawn(figure)
        texts = {t.get_text(): t for t in ax.texts}
        cell = texts["\u22123.8\n[\u22126.9, \u22120.6]"]
        self.assertEqual(cell.get_horizontalalignment(), "center")
        self.assertEqual(cell.get_position()[0], 1)
        self.assertGreater(cell.get_window_extent(renderer).y0, ax.bbox.y1)

    def test_custom_text_and_missing_estimate_take_one_line(self):
        data = records()
        data[0] = {**data[0], "text": "excluded"}
        data[1] = missing("B")
        ax = ForestChart(data, orientation="vertical", show_values=True).axes[0]
        self.assertLessEqual({"excluded", "n/a"}, {t.get_text() for t in ax.texts})

    def test_heading_sits_left_of_the_cells_on_two_lines(self):
        figure = ForestChart(
            records(),
            orientation="vertical",
            show_values=True,
            values_title="Difference [95% CI]",
        )
        ax, renderer = drawn(figure)
        heading = next(t for t in ax.texts if t.get_text().startswith("Difference"))
        self.assertEqual(heading.get_text(), "Difference\n[95% CI]")
        self.assertLess(heading.get_window_extent(renderer).x1, ax.bbox.x0)

    def test_heading_keeps_a_given_line_break(self):
        ax = ForestChart(
            records(), orientation="vertical", show_values=True, values_title="A B\nC"
        ).axes[0]
        self.assertIn("A B\nC", [t.get_text() for t in ax.texts])

    def test_one_bold_name_per_group(self):
        ax, _ = drawn(ForestChart(grouped_records(), orientation="vertical"))
        names = [t for t in ax.texts if t.get_text() in ("NE", "RE", "EV")]
        self.assertEqual(sorted(t.get_text() for t in names), ["EV", "NE", "RE"])
        self.assertTrue(all(t.get_fontweight() == "bold" for t in names))

    def test_group_names_sit_under_the_column_names(self):
        ax, renderer = drawn(ForestChart(grouped_records(), orientation="vertical"))
        lowest = min(t.get_window_extent(renderer).y0 for t in ax.get_xticklabels())
        for name in ax.texts:
            self.assertLess(name.get_window_extent(renderer).y1, lowest)

    def test_bracket_centres_on_its_columns(self):
        ax, _ = drawn(ForestChart(grouped_records(), orientation="vertical"))
        # the NE bracket spans the two columns at 0 and 1
        ne = next(t for t in ax.texts if t.get_text() == "NE")
        self.assertAlmostEqual(ne.get_position()[0], 0.5)

    def test_brackets_stay_inside_the_figure(self):
        figure = ForestChart(grouped_records(), orientation="vertical")
        ax, renderer = drawn(figure)
        for t in ax.texts:
            self.assertGreaterEqual(t.get_window_extent(renderer).y0, figure.bbox.y0)

    def test_ungrouped_vertical_draws_no_brackets(self):
        ax, _ = drawn(ForestChart(records(), orientation="vertical"))
        self.assertEqual(len(ax.texts), 0)

    def test_names_that_fit_stay_flat(self):
        ax, _ = drawn(ForestChart(records(), orientation="vertical"))
        self.assertTrue(all(t.get_rotation() == 0 for t in ax.get_xticklabels()))

    def test_names_too_wide_wrap_at_spaces(self):
        data = spaced_names(4)
        ax, _ = drawn(ForestChart(data, orientation="vertical", figsize=(5, 4)))
        self.assertEqual(ax.get_xticklabels()[0].get_text(), "Corpus\nnumber\n0")
        self.assertEqual(ax.get_xticklabels()[0].get_rotation(), 0)

    def test_names_too_wide_even_wrapped_rotate(self):
        data = wide_names()
        ax, _ = drawn(ForestChart(data, orientation="vertical", figsize=(5, 4)))
        label = ax.get_xticklabels()[0]
        self.assertEqual(label.get_text(), "Supercalifragilistic0")
        self.assertEqual(label.get_rotation(), 35)

    def test_themed_rotation_is_kept(self):
        data = wide_names()
        config.update({"axes_xticks_label_rotate": 45})
        try:
            figure = ForestChart(data, orientation="vertical", figsize=(5, 4))
        finally:
            config.set_theme(THEME.DEFAULT)
        ax, _ = drawn(figure)
        self.assertEqual(ax.get_xticklabels()[0].get_rotation(), 45)

    def test_overlaid_vertical_forests_fit_the_names_once(self):
        data = spaced_names(8)
        figure = Panel(
            [
                ForestChart(data, orientation="vertical"),
                ForestChart(data, orientation="vertical"),
            ],
            figsize=(5, 4),
        )
        ax, _ = drawn(figure)
        label = ax.get_xticklabels()[0]
        self.assertEqual(
            (label.get_text(), label.get_rotation()), ("Corpus number 0", 35)
        )

    def test_overlaid_grouped_vertical_forests_bracket_each_group_once(self):
        figure = Panel(
            [
                ForestChart(grouped_records(), orientation="vertical"),
                ForestChart(grouped_records(), orientation="vertical"),
            ]
        )
        ax, _ = drawn(figure)
        names = [t.get_text() for t in ax.texts]
        self.assertEqual(sorted(names), ["EV", "NE", "RE"])

    def test_grouped_forest_overlaid_after_an_ungrouped_one_keeps_its_brackets(self):
        figure = Panel(
            [
                ForestChart(records(), orientation="vertical"),
                ForestChart(grouped_records(), orientation="vertical"),
            ]
        )
        ax, _ = drawn(figure)
        self.assertEqual(sorted(t.get_text() for t in ax.texts), ["EV", "NE", "RE"])

    def test_overlaid_forests_with_different_groups_bracket_them_all(self):
        other = [{**r, "label": r["label"] + "x", "group": "XX"} for r in records()]
        figure = Panel(
            [
                ForestChart(grouped_records(), orientation="vertical"),
                ForestChart(other, orientation="vertical"),
            ]
        )
        ax, _ = drawn(figure)
        self.assertEqual(
            sorted(t.get_text() for t in ax.texts), ["EV", "NE", "RE", "XX"]
        )

    def test_explicit_rotation_is_kept(self):
        data = wide_names()
        ax, _ = drawn(
            ForestChart(data, orientation="vertical", figsize=(5, 4), xtickrotate=90)
        )
        self.assertEqual(ax.get_xticklabels()[0].get_rotation(), 90)


def gridlines(ax, axis):
    lines = ax.xaxis.get_gridlines() if axis == "x" else ax.yaxis.get_gridlines()
    return [line for line in lines if line.get_visible()]


def mark_colors(ax):
    """Each estimate's face color by row, across the estimate collections."""

    out = {}
    for c in markers(ax):
        for (_, y), face in zip(c.get_offsets(), c.get_facecolors()):
            out.setdefault(y, []).append(to_hex(face, keep_alpha=True))
    return out


THEMES = [
    THEME.DEFAULT,
    THEME.DARK,
    THEME.GREYSCALE,
    THEME.INK,
    THEME.HATCH,
    THEME.MINIMAL,
    THEME.MATERIAL,
    THEME.SKETCH,
    THEME.QUILL,
]


class TestForestThemes(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_every_theme_renders(self):
        for theme in THEMES:
            with self.subTest(theme=theme):
                config.set_theme(theme)
                for orientation in (ORIENTATION.HORIZONTAL, ORIENTATION.VERTICAL):
                    figure = ForestChart(
                        grouped_records(),
                        orientation=orientation,
                        show_values=True,
                        values_title="Difference",
                        vlines={"x": 0},
                    )
                    figure.canvas.draw()
                    self.assertEqual(len(markers(figure.axes[0])), 1)
                    plt.close(figure)


class TestForestSort(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_input_order_by_default(self):
        ax = ForestChart(records()).axes[0]
        self.assertEqual(category_labels(ax), ["A", "B", "C"])

    def test_ascending_sorts_by_estimate(self):
        ax = ForestChart(records(), sort=SORT.ASCENDING).axes[0]
        self.assertEqual(category_labels(ax), ["B", "A", "C"])

    def test_descending_sorts_within_each_group_keeping_group_order(self):
        data = grouped_records() + [
            {"label": "NER-3", "estimate": 5.0, "low": 4, "high": 6, "group": "NE"}
        ]
        ax = ForestChart(data, sort=SORT.DESCENDING).axes[0]
        self.assertEqual(
            category_labels(ax),
            ["NE", "NER-3", "NER-1", "NER-2", "RE", "REL-1", "EV", "EV-1"],
        )

    def test_missing_estimate_sorts_last(self):
        data = [missing("X")] + records()
        ax = ForestChart(data, sort=SORT.ASCENDING).axes[0]
        self.assertEqual(category_labels(ax), ["B", "A", "C", "X"])

    def test_shared_axis_subplots_follow_the_first_order(self):
        # the second list alone would sort C, A, B
        second = [
            {**r, "estimate": -r["estimate"], "low": -r["high"], "high": -r["low"]}
            for r in records()
        ]
        figure = ForestChart(
            [records(), second], subplots=True, sharey=True, sort=SORT.ASCENDING
        )
        offsets = markers(figure.axes[1])[0].get_offsets()
        rows = dict(zip(offsets[:, 0].round(1), offsets[:, 1]))
        self.assertEqual(rows, {3.8: 0, 1.2: 1, -0.4: 2})


class TestForestEmphasis(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_rule_highlights_matches_and_mutes_the_rest(self):
        ax = ForestChart(records(), emphasis_rule={"below": -2}).axes[0]
        colors = mark_colors(ax)
        muted = to_hex(config["muted_color"])
        self.assertNotEqual(colors[1][0][:7], muted)
        self.assertEqual(colors[0][0][:7], muted)
        self.assertEqual(colors[2][0][:7], muted)

    def test_rule_mutes_the_cells_of_muted_rows(self):
        ax = ForestChart(records(), emphasis_rule={"below": -2}, show_values=True).axes[
            0
        ]
        alphas = cell_alphas(ax)
        self.assertEqual(alphas[1], 1.0)
        self.assertEqual(alphas[0], config["muted_alpha"])

    def test_muted_rows_fade_their_marker_edge(self):
        style = {"plot_forest_edge_width": 1.0, "plot_forest_edge_color": "#000000"}
        ax = ForestChart(records(), emphasis_rule={"below": -2}, style=style).axes[0]
        alphas = {
            y: c.get_edgecolors()[0][3] for c in markers(ax) for _, y in c.get_offsets()
        }
        self.assertEqual(alphas[0], config["muted_alpha"])
        self.assertEqual(alphas[1], 1.0)

    def test_highlight_draws_over_the_muted_rows(self):
        ax = ForestChart(records(), emphasis_rule={"below": -2}).axes[0]
        by_row = {}
        for c in markers(ax):
            for _, y in c.get_offsets():
                by_row.setdefault(y, c.get_zorder())
        self.assertGreater(by_row[1], by_row[0])

    def test_record_role_wins_over_the_rule(self):
        data = records()
        data[0] = {**data[0], "emphasis": EMPHASIS.HIGHLIGHT}
        ax = ForestChart(data, emphasis_rule={"below": -2}).axes[0]
        self.assertNotEqual(mark_colors(ax)[0][0][:7], to_hex(config["muted_color"]))

    def test_missing_estimate_never_matches_a_rule(self):
        data = records() + [missing("D")]
        figure = ForestChart(data, emphasis_rule={"top": 1}, show_values=True)
        alphas = cell_alphas(figure.axes[0])
        self.assertEqual(alphas[3], config["muted_alpha"])

    def test_background_chart_draws_muted(self):
        ax = ForestChart(records(), emphasis=EMPHASIS.BACKGROUND).axes[0]
        muted = to_hex(config["muted_color"])
        self.assertTrue(all(c[0][:7] == muted for c in mark_colors(ax).values()))


class TestForestGroupStyle(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_rows_share_one_color_by_default(self):
        ax = ForestChart(grouped_records()).axes[0]
        self.assertEqual(len({c[0] for c in mark_colors(ax).values()}), 1)

    def test_group_style_colors_its_group(self):
        ax = ForestChart(
            grouped_records(),
            group_style={
                "RE": {"plot_forest_color": "#B5563A", "plot_forest_marker": "D"}
            },
        ).axes[0]
        colors = mark_colors(ax)
        self.assertEqual(colors[4][0][:7], "#b5563a")
        self.assertNotEqual(colors[1][0][:7], "#b5563a")

    def test_group_style_marks_its_group(self):
        ax = ForestChart(
            grouped_records(), group_style={"RE": {"plot_forest_marker": "D"}}
        ).axes[0]
        diamond = MarkerStyle("D")
        expected = diamond.get_path().transformed(diamond.get_transform()).vertices
        styled = next(c for c in markers(ax) if 4 in c.get_offsets()[:, 1])
        np.testing.assert_allclose(styled.get_paths()[0].vertices, expected)

    def test_group_style_reaches_the_interval(self):
        ax = ForestChart(
            grouped_records(), group_style={"RE": {"plot_forest_color": "#B5563A"}}
        ).axes[0]
        colors = [to_hex(c) for i in intervals(ax) for c in i.get_colors()]
        self.assertIn("#b5563a", colors)

    def test_group_style_naming_an_unknown_group_raises(self):
        with self.assertRaises(ValueError) as cm:
            ForestChart(grouped_records(), group_style={"XX": {}})
        self.assertIn("'XX'", str(cm.exception))

    def test_group_style_must_hold_style_dicts(self):
        with self.assertRaises(ValueError) as cm:
            ForestChart(grouped_records(), group_style={"RE": "red"})
        self.assertIn("'RE'", str(cm.exception))

    def test_group_style_keeps_the_chart_z_order(self):
        ax = ForestChart(
            grouped_records(), group_style={"RE": {"plot_forest_zorder": 10}}
        ).axes[0]
        zorder = config["plot_forest_zorder"]
        self.assertEqual({c.get_zorder() for c in markers(ax)}, {zorder})


class TestForestHover(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_hover_shows_the_name_estimate_and_interval(self):
        figure = ForestChart(records(), value_format="{x:.1f}")
        artist, resolve = figure._hover_targets[0]
        self.assertEqual(
            resolve(1),
            {
                "label": "B",
                "estimate": "\u22123.8",
                "interval": "[\u22126.9, \u22120.6]",
            },
        )


class TestForestComposition(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_metadata_transport(self):
        figure = ForestChart(records())
        self.assertEqual(figure._chart_metadata["type"], "forestchart")

    def test_subplots_draw_one_panel_per_list(self):
        figure = ForestChart([records(), records()], subplots=True)
        self.assertEqual(len([ax for ax in figure.axes if markers(ax)]), 2)

    def test_two_lists_overlay_in_cycle_colors(self):
        other = [{**r, "label": r["label"] + "2"} for r in records()]
        ax = ForestChart([records(), other], subtitle=["one", "two"]).axes[0]
        colors = mark_colors(ax)
        self.assertNotEqual(colors[0][0], colors[3][0])

    def test_grid_cell(self):
        figure = Grid([[ForestChart(records()), ForestChart(grouped_records())]])
        self.assertEqual(len([ax for ax in figure.axes if markers(ax)]), 2)

    def test_panel_with_box_plot_shares_categories(self):
        boxes = [{"label": lbl, "value": v} for lbl in "AB" for v in (1, 2, 3, 4)]
        figure = Panel(
            [BoxPlot(boxes, orientation=ORIENTATION.HORIZONTAL), ForestChart(records())]
        )
        self.assertEqual(category_labels(figure.axes[0]), ["A", "B", "C"])

    def test_panel_with_dumbbell_shares_categories(self):
        dumbbells = [
            {"label": "C", "start": 0, "end": 1},
            {"label": "D", "start": 1, "end": 2},
        ]
        figure = Panel([ForestChart(records()), DumbbellChart(dumbbells)])
        self.assertEqual(category_labels(figure.axes[0]), ["A", "B", "C", "D"])

    def test_grid_runs_along_the_values(self):
        for figure in (ForestChart(records()), Panel([ForestChart(records())])):
            ax = figure.axes[0]
            self.assertTrue(gridlines(ax, "x"))
            self.assertFalse(gridlines(ax, "y"))


if __name__ == "__main__":
    unittest.main()
