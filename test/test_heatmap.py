"""Tests for the heatmap chart: the `{x, y, z}` data shape and axis labels."""

import unittest
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colors

from datachart.charts import Heatmap
from datachart.config import config
from datachart.constants import COLOR_NORM, HEATMAP_ORDER, THEME
from datachart.utils import Grid

Z = [[1, 2, 3], [4, 5, 6]]
SIGNED = [[-3, -1, 0], [1, 2, 3]]


def _tick_labels(ax, axis):
    return [t.get_text() for t in getattr(ax, f"get_{axis}ticklabels")()]


class TestHeatmapData(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_bare_list_raises(self):
        with self.assertRaises(ValueError) as cm:
            Heatmap(Z)
        self.assertIn("a dict with `z`", str(cm.exception))

    def test_bare_list_of_lists_raises(self):
        with self.assertRaises(ValueError):
            Heatmap([Z, Z])

    def test_missing_z_raises(self):
        with self.assertRaises(ValueError):
            Heatmap({"x": [1, 2, 3]})

    def test_ragged_rows_name_the_row(self):
        for z in ([[1, 2], [3]], [["a", "b"], ["c"]]):
            with self.subTest(z=z):
                with self.assertRaisesRegex(ValueError, r"row 1 has 1 value.*2"):
                    Heatmap({"z": z})

    def test_x_length_mismatch_raises(self):
        with self.assertRaises(ValueError) as cm:
            Heatmap({"x": ["a", "b"], "z": Z})
        self.assertIn("column", str(cm.exception))

    def test_y_length_mismatch_raises(self):
        with self.assertRaises(ValueError) as cm:
            Heatmap({"y": ["r"], "z": Z})
        self.assertIn("row", str(cm.exception))

    def test_non_2d_z_raises(self):
        with self.assertRaises(ValueError):
            Heatmap({"z": [1, 2, 3]})

    def test_none_cells_render(self):
        figure = Heatmap({"z": [[1, None], [3, 4]]})
        self.assertEqual(len(figure.axes[0].images), 1)


class TestHeatmapLabels(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_x_y_become_tick_labels(self):
        figure = Heatmap({"x": ["a", "b", "c"], "y": ["r1", "r2"], "z": Z})
        figure.canvas.draw()
        ax = figure.axes[0]
        self.assertEqual(_tick_labels(ax, "x"), ["a", "b", "c"])
        self.assertEqual(_tick_labels(ax, "y"), ["r1", "r2"])
        self.assertEqual(list(ax.get_xticks()), [0, 1, 2])
        self.assertEqual(list(ax.get_yticks()), [0, 1])

    def test_numeric_labels_stay_labels(self):
        figure = Heatmap({"x": [0, 1, 5], "z": Z})
        figure.canvas.draw()
        ax = figure.axes[0]
        self.assertEqual(_tick_labels(ax, "x"), ["0", "1", "5"])
        self.assertEqual(list(ax.get_xticks()), [0, 1, 2])

    def test_explicit_xticklabels_win_over_x(self):
        figure = Heatmap(
            {"x": ["a", "b", "c"], "z": Z},
            xticks=[0, 2],
            xticklabels=["first", "last"],
        )
        figure.canvas.draw()
        ax = figure.axes[0]
        self.assertEqual(_tick_labels(ax, "x"), ["first", "last"])

    def test_xticklabels_alone_replace_x_at_cell_positions(self):
        figure = Heatmap({"x": ["a", "b", "c"], "z": Z}, xticklabels=["A", "B", "C"])
        figure.canvas.draw()
        ax = figure.axes[0]
        self.assertEqual(_tick_labels(ax, "x"), ["A", "B", "C"])
        self.assertEqual(list(ax.get_xticks()), [0, 1, 2])

    def test_absent_x_y_gives_index_labels(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            figure = Heatmap({"z": Z})
        figure.canvas.draw()
        ax = figure.axes[0]
        # cells are categories: one tick per cell, at its centre, by index
        self.assertEqual(_tick_labels(ax, "x"), [str(i) for i in range(len(Z[0]))])
        self.assertEqual(_tick_labels(ax, "y"), [str(i) for i in range(len(Z))])
        self.assertEqual(list(ax.get_xticks()), list(range(len(Z[0]))))

    def test_tick_rotation_applies_to_x_labels(self):
        figure = Heatmap({"x": ["a", "b", "c"], "z": Z}, xtickrotate=45)
        figure.canvas.draw()
        ax = figure.axes[0]
        self.assertEqual(ax.get_xticklabels()[0].get_rotation(), 45)

    def test_multi_chart_labels_per_subplot(self):
        figure = Heatmap(
            [{"x": ["a", "b", "c"], "z": Z}, {"y": ["p", "q"], "z": Z}],
            subplots=True,
        )
        figure.canvas.draw()
        self.assertEqual(_tick_labels(figure.axes[0], "x"), ["a", "b", "c"])
        self.assertEqual(_tick_labels(figure.axes[1], "y"), ["p", "q"])


class TestMarksOutsideUserLimits(unittest.TestCase):
    """A cropped cell's value is skipped (issue #174)."""

    def tearDown(self):
        plt.close("all")

    def test_cell_values_past_xmax_are_hidden(self):
        figure = Heatmap({"z": Z}, show_values=True, xmax=0.5)
        shown = [t.get_text() for t in figure.axes[0].texts if t.get_visible()]
        self.assertEqual(sorted(shown), ["1", "4"])

    def test_cell_values_past_a_lone_xmin_beyond_the_grid_are_hidden(self):
        # the lone limit lands past the far end and flips the x axis
        figure = Heatmap({"z": Z}, show_values=True, xmin=100)
        shown = [t.get_text() for t in figure.axes[0].texts if t.get_visible()]
        self.assertEqual(shown, [])


class TestCenteredNorm(unittest.TestCase):
    """A centred norm fixes `vcenter` in the middle of a diverging map (ADR 0056)."""

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_centered_norm_builds_a_centered_norm(self):
        image = Heatmap({"z": SIGNED}, norm=COLOR_NORM.CENTERED).axes[0].images[0]
        self.assertIsInstance(image.norm, colors.CenteredNorm)
        self.assertEqual(image.norm.vcenter, 0)

    def test_vcenter_moves_the_centre(self):
        image = (
            Heatmap({"z": SIGNED}, norm=COLOR_NORM.CENTERED, vcenter=2)
            .axes[0]
            .images[0]
        )
        self.assertEqual(image.norm.vcenter, 2)

    def test_autoscaled_halfrange_is_symmetric_about_the_centre(self):
        image = Heatmap({"z": SIGNED}, norm=COLOR_NORM.CENTERED).axes[0].images[0]
        self.assertEqual((image.norm.vmin, image.norm.vmax), (-3, 3))

    def test_bounds_fold_into_the_larger_half_range(self):
        image = (
            Heatmap({"z": SIGNED}, norm=COLOR_NORM.CENTERED, vmin=-1, vmax=4)
            .axes[0]
            .images[0]
        )
        self.assertEqual(image.norm.halfrange, 4)

    def test_twoslope_norm_keeps_the_bounds_apart(self):
        image = (
            Heatmap({"z": SIGNED}, norm=COLOR_NORM.TWOSLOPE, vmin=-1, vmax=4)
            .axes[0]
            .images[0]
        )
        self.assertIsInstance(image.norm, colors.TwoSlopeNorm)
        self.assertEqual(
            (image.norm.vmin, image.norm.vcenter, image.norm.vmax), (-1, 0, 4)
        )

    def test_other_norms_still_pass_through_with_their_bounds(self):
        image = Heatmap({"z": Z}, norm=COLOR_NORM.LOG, vmin=1, vmax=6).axes[0].images[0]
        self.assertIsInstance(image.norm, colors.LogNorm)
        self.assertEqual((image.norm.vmin, image.norm.vmax), (1, 6))

    def test_twoslope_bounds_missing_the_centre_raise(self):
        with self.assertRaises(ValueError) as cm:
            Heatmap({"z": Z}, norm=COLOR_NORM.TWOSLOPE, vmin=1, vmax=6)
        self.assertIn("vcenter", str(cm.exception))


class TestDivergingColormap(unittest.TestCase):
    """A centred norm takes the theme's diverging colormap (ADR 0056)."""

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def _cmap(self, **kwargs):
        return Heatmap({"z": SIGNED}, **kwargs).axes[0].images[0].cmap.name

    def test_sequential_norm_keeps_the_theme_colormap(self):
        self.assertEqual(self._cmap(), config["plot_heatmap_cmap"])

    def test_centered_norm_takes_the_theme_diverging_colormap(self):
        self.assertEqual(
            self._cmap(norm=COLOR_NORM.CENTERED), config["plot_heatmap_cmap_diverging"]
        )

    def test_twoslope_norm_takes_the_theme_diverging_colormap(self):
        self.assertEqual(
            self._cmap(norm=COLOR_NORM.TWOSLOPE), config["plot_heatmap_cmap_diverging"]
        )

    def test_chart_colormap_wins_over_the_theme_diverging_one(self):
        self.assertEqual(
            self._cmap(norm=COLOR_NORM.CENTERED, style={"plot_heatmap_cmap": "Greens"}),
            "Greens",
        )

    def test_chart_diverging_colormap_wins_over_the_theme(self):
        self.assertEqual(
            self._cmap(
                norm=COLOR_NORM.CENTERED,
                style={"plot_heatmap_cmap_diverging": "Spectral"},
            ),
            "Spectral",
        )

    def test_theme_sequential_colormap_never_applies_under_a_centred_norm(self):
        config.update({"plot_heatmap_cmap": "Greens"})
        self.assertNotEqual(self._cmap(norm=COLOR_NORM.CENTERED), "Greens")

    def test_a_config_without_a_diverging_map_falls_back_to_the_sequential_one(self):
        config.update(
            {"plot_heatmap_cmap": "Greens", "plot_heatmap_cmap_diverging": None}
        )
        self.assertEqual(self._cmap(norm=COLOR_NORM.CENTERED), "Greens")


class TestCenteredColorbar(unittest.TestCase):
    """The colorbar marks the centre a centred norm holds fixed."""

    def tearDown(self):
        plt.close("all")

    def _bar_ticks(self, **kwargs):
        figure = Heatmap({"z": SIGNED}, show_colorbar=True, **kwargs)
        figure.canvas.draw()
        bar = [ax for ax in figure.axes if ax is not figure.axes[0]][0]
        return [float(t) for t in bar.get_yticks()]

    def test_user_ticks_replace_the_centre_tick(self):
        ticks = self._bar_ticks(
            norm=COLOR_NORM.CENTERED, vcenter=1, colorbar={"ticks": [-2, 2]}
        )
        self.assertEqual(ticks, [-2.0, 2.0])

    def test_colorbar_ticks_include_the_centre(self):
        figure = Heatmap(
            {"z": SIGNED}, norm=COLOR_NORM.CENTERED, vcenter=1, show_colorbar=True
        )
        figure.canvas.draw()
        bar = [ax for ax in figure.axes if ax is not figure.axes[0]][0]
        self.assertIn(1.0, [float(t) for t in bar.get_yticks()])


class TestCenteredValueSteps(unittest.TestCase):
    """An etched value scale breaks a step on the centre, never across it."""

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def _step_ranges(self, **kwargs):
        config.set_theme(THEME.QUILL)
        figure = Heatmap({"z": SIGNED}, show_colorbar=True, **kwargs)
        legend = figure.axes[0].get_children()
        (legend,) = [c for c in legend if hasattr(c, "get_texts")]
        return [t.get_text() for t in legend.get_texts()]

    def test_a_step_edge_lands_on_the_centre(self):
        ranges = self._step_ranges(norm=COLOR_NORM.CENTERED)
        self.assertTrue(any(r.startswith("0 ") for r in ranges), ranges)

    def test_even_steps_stay_even_without_a_centre(self):
        ranges = self._step_ranges()
        self.assertFalse(any(r.startswith("0 ") for r in ranges[1:]), ranges)


class TestCellValuesFitTheCells(unittest.TestCase):
    """Cell values print only when the widest one fits a cell at the theme size."""

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def _draw(self, n, **limits):
        z = np.random.RandomState(0).rand(n, n).round(2).tolist()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            figure = Heatmap(
                {"z": z}, show_values=True, value_format="{x:.2f}", **limits
            )
        texts = [t for t in figure.axes[0].texts if t.get_visible()]
        return texts, [w for w in caught if w.category is UserWarning]

    def test_two_decimal_values_fill_a_16_by_16_grid_without_warning(self):
        texts, caught = self._draw(16)
        self.assertEqual((len(texts), caught), (256, []))

    def test_a_40_by_40_grid_writes_no_values_and_warns_once(self):
        texts, caught = self._draw(40)
        self.assertEqual((len(texts), len(caught)), (0, 1))

    def test_a_40_by_40_grid_zoomed_to_10_by_10_writes_its_values_without_warning(
        self,
    ):
        # the y axis runs down the rows, so `ymin` names its bottom edge
        texts, caught = self._draw(40, xmax=9.5, ymin=9.5)
        self.assertEqual((len(texts), caught), (100, []))

    def test_equal_limits_skip_the_fit_check_without_a_runtime_warning(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            figure = Heatmap(
                {"z": [[1, 2, 3, 4]] * 4}, show_values=True, xmin=2, xmax=2
            )
        messages = [str(w.message) for w in caught]
        self.assertFalse([w for w in caught if w.category is RuntimeWarning])
        self.assertFalse([m for m in messages if m.startswith("Cell values left out")])
        self.assertEqual(len(figure.axes[0].texts), 16)


GAPPED = [[1, None, 3], [4, 5, float("nan")]]


def _missing_cells(figure):
    """The figure's missing-cell collections, over all its axes."""

    return [
        collection
        for ax in figure.axes
        for collection in ax.collections
        if collection.get_gid() == "missing-cells"
    ]


def _hatch_color(collection):
    # matplotlib < 3.11 has no hatch colour getter: the hatch takes the edge
    getter = getattr(collection, "get_hatchcolor", collection.get_edgecolor)
    return colors.to_hex(getter()[0])


class TestMissingCells(unittest.TestCase):
    def tearDown(self):
        plt.close("all")
        config.reset()

    def test_missing_cells_draw_as_one_hatched_layer_under_the_image(self):
        figure = Heatmap({"z": GAPPED})
        (cells,) = _missing_cells(figure)
        centres = sorted(
            tuple(path.vertices[:4].mean(axis=0)) for path in cells.get_paths()
        )
        self.assertEqual(centres, [(1.0, 0.0), (2.0, 1.0)])
        self.assertEqual(
            colors.to_hex(cells.get_facecolor()[0]),
            colors.to_hex(config["plot_heatmap_missing_color"]),
        )
        self.assertEqual(cells.get_hatch(), config["plot_heatmap_missing_hatch"])
        self.assertEqual(
            _hatch_color(cells), colors.to_hex(config["plot_heatmap_edge_color"])
        )
        self.assertLess(cells.get_zorder(), figure.axes[0].images[0].get_zorder())

    def test_no_missing_cell_draws_no_layer(self):
        self.assertEqual(_missing_cells(Heatmap({"z": Z})), [])

    def test_the_chart_style_wins_over_the_theme(self):
        style = {
            "plot_heatmap_missing_color": "#FF0000",
            "plot_heatmap_missing_hatch": "xx",
        }
        (cells,) = _missing_cells(Heatmap({"z": GAPPED}, style=style))
        self.assertEqual(colors.to_hex(cells.get_facecolor()[0]), "#ff0000")
        self.assertEqual(cells.get_hatch(), "xx")

    def test_both_keys_none_draw_no_layer(self):
        style = {"plot_heatmap_missing_color": None, "plot_heatmap_missing_hatch": None}
        self.assertEqual(_missing_cells(Heatmap({"z": GAPPED}, style=style)), [])

    def test_a_none_colour_with_a_hatch_draws_a_clear_face(self):
        style = {"plot_heatmap_missing_color": None}
        (cells,) = _missing_cells(Heatmap({"z": GAPPED}, style=style))
        self.assertFalse(cells.get_facecolor()[:, 3].any())
        self.assertEqual(cells.get_hatch(), config["plot_heatmap_missing_hatch"])

    def test_emphasis_fades_the_missing_cells_and_never_outlines_them(self):
        figure = Heatmap({"z": GAPPED}, emphasis_rule={"top": 2})
        ax = figure.axes[0]
        (cells,) = _missing_cells(figure)
        outlined = {(patch.get_x() + 0.5, patch.get_y() + 0.5) for patch in ax.patches}
        self.assertEqual(outlined, {(0.0, 1.0), (1.0, 1.0)})
        self.assertAlmostEqual(cells.get_alpha(), ax.images[0].get_alpha().min())

    def test_a_grid_cell_redraws_the_missing_cells(self):
        grid = Grid([Heatmap({"z": GAPPED})])
        (cells,) = _missing_cells(grid)
        self.assertEqual(len(cells.get_paths()), 2)


# two blocks of rows, interleaved: rows 0 and 2 are alike, rows 1 and 3 too
BLOCKS = {
    "x": ["c0", "c1", "c2", "c3"],
    "y": ["r0", "r1", "r2", "r3"],
    "z": [[9, 1, 9, 1], [1, 8, 1, 8], [8, 2, 9, 1], [2, 9, 1, 9]],
}


# the alike rows and columns of BLOCKS, as pairs
ROW_PAIRS = {frozenset({"r0", "r2"}), frozenset({"r1", "r3"})}
COLUMN_PAIRS = {frozenset({"c0", "c2"}), frozenset({"c1", "c3"})}


def _halves(labels):
    """The two halves of four labels, as a set of pairs."""

    return {frozenset(labels[:2]), frozenset(labels[2:])}


def _pixels(figure):
    figure.canvas.draw()
    return np.asarray(figure.canvas.buffer_rgba()).copy()


class TestHeatmapOrder(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_input_order_draws_the_same_figure(self):
        unset = _pixels(Heatmap(BLOCKS, show_values=True))
        given = _pixels(Heatmap(BLOCKS, show_values=True, order=HEATMAP_ORDER.INPUT))
        np.testing.assert_array_equal(unset, given)

    def test_an_unknown_order_raises(self):
        with self.assertRaisesRegex(ValueError, "Invalid `order` value 'sorted'"):
            Heatmap(BLOCKS, order="sorted")

    def _drawn(self, figure):
        """Each drawn cell keyed by its (y label, x label) pair."""

        ax = figure.axes[0]
        z = np.asarray(ax.images[0].get_array())
        ys, xs = _tick_labels(ax, "y"), _tick_labels(ax, "x")
        return (
            ys,
            xs,
            {(y, x): z[i][j] for i, y in enumerate(ys) for j, x in enumerate(xs)},
        )

    def _input_cells(self):
        return {
            (y, x): BLOCKS["z"][i][j]
            for i, y in enumerate(BLOCKS["y"])
            for j, x in enumerate(BLOCKS["x"])
        }

    def test_cluster_rows_puts_alike_rows_together(self):
        ys, xs, cells = self._drawn(Heatmap(BLOCKS, order=HEATMAP_ORDER.CLUSTER_ROWS))
        self.assertEqual(xs, BLOCKS["x"])
        self.assertEqual(_halves(ys), ROW_PAIRS)
        self.assertEqual(cells, self._input_cells())

    def test_cluster_columns_puts_alike_columns_together(self):
        ys, xs, cells = self._drawn(
            Heatmap(BLOCKS, order=HEATMAP_ORDER.CLUSTER_COLUMNS)
        )
        self.assertEqual(ys, BLOCKS["y"])
        self.assertEqual(_halves(xs), COLUMN_PAIRS)
        self.assertEqual(cells, self._input_cells())

    def test_cluster_reorders_both_axes_and_repeats(self):
        first = self._drawn(Heatmap(BLOCKS, order=HEATMAP_ORDER.CLUSTER))
        second = self._drawn(Heatmap(BLOCKS, order=HEATMAP_ORDER.CLUSTER))
        self.assertNotEqual(first[0], BLOCKS["y"])
        self.assertNotEqual(first[1], BLOCKS["x"])
        self.assertEqual(first[2], self._input_cells())
        self.assertEqual(first[:2], second[:2])

    def test_unnamed_cells_tick_at_their_input_index(self):
        ax = Heatmap({"z": BLOCKS["z"]}, order=HEATMAP_ORDER.CLUSTER_ROWS).axes[0]
        rows = [int(label) for label in _tick_labels(ax, "y")]
        z = np.asarray(ax.images[0].get_array())
        for i, row in enumerate(rows):
            self.assertEqual(list(z[i]), BLOCKS["z"][row])

    def test_cell_values_and_emphasis_follow_their_cells(self):
        roles = [[None] * 4 for _ in range(4)]
        roles[1][1] = "highlight"
        figure = Heatmap(
            {**BLOCKS, "emphasis": roles},
            show_values=True,
            order=HEATMAP_ORDER.CLUSTER,
        )
        ax = figure.axes[0]
        ys, xs = _tick_labels(ax, "y"), _tick_labels(ax, "x")
        for text in ax.texts:
            j, i = text.get_position()
            y, x = ys[round(i)], xs[round(j)]
            expected = BLOCKS["z"][BLOCKS["y"].index(y)][BLOCKS["x"].index(x)]
            self.assertEqual(text.get_text(), str(expected))
        (outline,) = ax.patches
        cell = (round(outline.get_y() + 0.5), round(outline.get_x() + 0.5))
        self.assertEqual((ys[cell[0]], xs[cell[1]]), ("r1", "c1"))

    def test_cell_names_given_as_tick_labels_move_with_their_cells(self):
        figure = Heatmap(
            {"z": BLOCKS["z"]},
            yticklabels=BLOCKS["y"],
            order=HEATMAP_ORDER.CLUSTER_ROWS,
        )
        ys, _, cells = self._drawn(figure)
        self.assertEqual({y for y, _ in cells}, set(BLOCKS["y"]))
        for i, y in enumerate(ys):
            row = np.asarray(figure.axes[0].images[0].get_array())[i]
            self.assertEqual(list(row), BLOCKS["z"][BLOCKS["y"].index(y)])

    def test_tick_positions_on_a_clustered_axis_raise(self):
        for labels in (["c0", "c2"], None):
            with self.subTest(labels=labels):
                with self.assertRaisesRegex(ValueError, "`xticks` would mark"):
                    Heatmap(
                        BLOCKS,
                        xticks=[0, 2],
                        xticklabels=labels,
                        order=HEATMAP_ORDER.CLUSTER_COLUMNS,
                    )

    def test_tick_labels_not_one_per_cell_on_a_clustered_axis_raise(self):
        with self.assertRaisesRegex(ValueError, "name each of the 4 cells, not 2"):
            Heatmap(
                {"z": BLOCKS["z"]},
                yticklabels=np.array(["a", "b"]),
                order=HEATMAP_ORDER.CLUSTER_ROWS,
            )

    def test_a_missing_cell_still_clusters_and_stays_missing(self):
        z = [list(row) for row in BLOCKS["z"]]
        z[2][1] = None
        ys, _, cells = self._drawn(
            Heatmap({**BLOCKS, "z": z}, order=HEATMAP_ORDER.CLUSTER_ROWS)
        )
        self.assertEqual(_halves(ys), ROW_PAIRS)
        self.assertTrue(np.isnan(cells[("r2", "c1")]))

    def test_a_single_row_keeps_its_axis_and_clusters_the_other(self):
        data = {"x": BLOCKS["x"], "y": ["r0"], "z": [[9, 1, 8, 2]]}
        ys, xs, _ = self._drawn(Heatmap(data, order=HEATMAP_ORDER.CLUSTER))
        self.assertEqual(ys, ["r0"])
        self.assertEqual(_halves(xs), COLUMN_PAIRS)

    def test_a_single_cell_draws(self):
        ys, xs, _ = self._drawn(Heatmap({"z": [[5]]}, order=HEATMAP_ORDER.CLUSTER))
        self.assertEqual((ys, xs), (["0"], ["0"]))

    def test_each_subplot_is_ordered_on_its_own(self):
        # the second grid pairs rows 0 with 1 and 2 with 3
        other = {
            **BLOCKS,
            "z": [[9, 1, 9, 1], [8, 2, 9, 1], [1, 8, 1, 8], [2, 9, 1, 9]],
        }
        figure = Heatmap(
            [BLOCKS, other], subplots=True, order=HEATMAP_ORDER.CLUSTER_ROWS
        )
        expected = [ROW_PAIRS, {frozenset({"r0", "r1"}), frozenset({"r2", "r3"})}]
        for ax, pairs in zip(figure.axes, expected):
            self.assertEqual(_halves(_tick_labels(ax, "y")), pairs)

    def test_an_empty_subplot_beside_a_filled_one_draws(self):
        empty = {"z": [[None, None], [None, None]]}
        figure = Heatmap([BLOCKS, empty], subplots=True, order=HEATMAP_ORDER.CLUSTER)
        self.assertEqual(_tick_labels(figure.axes[1], "y"), ["0", "1"])

    def test_a_grid_shaped_like_a_distance_matrix_clusters_quietly(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            Heatmap(
                {"z": [[0, 1, 2], [1, 0, 3], [2, 3, 0]]}, order=HEATMAP_ORDER.CLUSTER
            )

    def test_a_clustered_axis_the_subplots_share_raises(self):
        for share, order in [
            ("sharey", HEATMAP_ORDER.CLUSTER_ROWS),
            ("sharex", HEATMAP_ORDER.CLUSTER_COLUMNS),
            ("sharey", HEATMAP_ORDER.CLUSTER),
        ]:
            with self.subTest(share=share, order=order):
                with self.assertRaisesRegex(ValueError, f"`{share}=True`"):
                    # two datasets draw two subplots without `subplots=True`
                    Heatmap([BLOCKS, BLOCKS], order=order, **{share: True})

    def test_a_tuple_of_datasets_sharing_a_clustered_axis_raises(self):
        with self.assertRaisesRegex(ValueError, "`sharey=True`"):
            Heatmap((BLOCKS, BLOCKS), sharey=True, order=HEATMAP_ORDER.CLUSTER_ROWS)

    def test_a_shared_axis_in_input_order_draws(self):
        Heatmap(
            [BLOCKS, BLOCKS],
            subplots=True,
            sharey=True,
            order=HEATMAP_ORDER.CLUSTER_COLUMNS,
        )


class TestHeatmapCellText(unittest.TestCase):
    def tearDown(self):
        config.reset()
        plt.close("all")

    def test_default_cell_text_keeps_three_significant_figures(self):
        figure = Heatmap({"z": [[23.4567, 0.012345], [80.0, -2.5]]}, show_values=True)
        texts = [t.get_text() for t in figure.axes[0].texts]
        self.assertEqual(texts, ["23.5", "0.0123", "80", "\u22122.5"])

    def test_none_in_a_format_list_falls_back_to_the_default(self):
        figure = Heatmap(
            [{"z": [[23.4567]]}, {"z": [[23.4567]]}],
            show_values=True,
            value_format=[None, "{x:.2f}"],
            subplots=True,
        )
        texts = [t.get_text() for ax in figure.axes for t in ax.texts]
        self.assertEqual(texts, ["23.5", "23.46"])


if __name__ == "__main__":
    unittest.main()
