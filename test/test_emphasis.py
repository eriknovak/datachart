"""Tests for the per-chart emphasis mechanism (ADR 0009) and theme renames."""

from datetime import date
import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import to_hex, to_rgba, to_rgba_array

from datachart.charts import (
    BarChart,
    BoxPlot,
    ContourChart,
    DumbbellChart,
    ForestChart,
    GanttChart,
    Heatmap,
    HexbinChart,
    Histogram,
    LineChart,
    ParallelCoords,
    RadialChart,
    RaincloudPlot,
    RidgelinePlot,
    ScatterChart,
    StackedAreaChart,
    SwarmPlot,
    ViolinPlot,
)
from datachart.config import config
from datachart.constants import BAR_MARK, RADIAL_TYPE, THEME
from datachart.utils import Grid, Panel
from datachart.utils._internal.layers import (
    HIGHLIGHT_HALO_WIDTH,
    HIGHLIGHT_WIDTH_SCALE,
    MarkHalo,
)

# a pixel this far from the ground, in 0-255 steps, shows a color
TINTED = 20

LINE1 = [{"x": i, "y": i} for i in range(5)]
LINE2 = [{"x": i, "y": 2 * i} for i in range(5)]
LINE3 = [{"x": i, "y": 2.5 * i} for i in range(5)]
BAR1 = [{"label": c, "y": v} for c, v in zip("ABC", [3.0, 5.0, 4.0])]
BAR2 = [{"label": c, "y": v} for c, v in zip("ABC", [2.0, 6.0, 1.0])]
HIST1 = [{"x": float(v)} for v in [0, 1, 1, 2, 2, 2, 3, 3, 4]]
HIST2 = [{"x": float(v)} for v in [2, 3, 3, 4, 4, 4, 5, 5, 6]]
SCAT1 = [{"x": i, "y": i} for i in range(8)]
SCAT2 = [{"x": i, "y": 2 * i} for i in range(8)]


def data_lines(ax):
    """The axes' data lines (legend proxies excluded)."""
    return list(ax.lines)


class TestThemeRenames(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_new_theme_constants(self):
        self.assertEqual(THEME.INK, "ink")
        self.assertEqual(THEME.HATCH, "hatch")
        for name in ("PUBLICATION", "ACADEMIC", "BACKGROUND"):
            self.assertFalse(hasattr(THEME, name))

    def test_emphasis_constants(self):
        from datachart.constants import EMPHASIS

        self.assertEqual(EMPHASIS.BACKGROUND, "background")
        self.assertEqual(EMPHASIS.HIGHLIGHT, "highlight")

    def test_new_themes_apply(self):
        for theme in (THEME.INK, THEME.HATCH):
            config.set_theme(theme)
            self.assertEqual(config.theme, theme)

    def test_theme_exports(self):
        from datachart import themes

        self.assertTrue(hasattr(themes, "INK_THEME"))
        self.assertTrue(hasattr(themes, "HATCH_THEME"))
        for name in ("PUBLICATION_THEME", "ACADEMIC_THEME", "BACKGROUND_THEME"):
            self.assertFalse(hasattr(themes, name))

    def test_hatch_uses_ink_sans_stack(self):
        from datachart.themes import HATCH_THEME, INK_THEME

        self.assertEqual(HATCH_THEME["font_general_family"], "sans-serif")
        self.assertEqual(
            HATCH_THEME["font_general_sansserif"],
            INK_THEME["font_general_sansserif"],
        )
        self.assertIsNone(HATCH_THEME["font_general_serif"])
        # the hatch identity stays: one hatch per series (ADR 0073)
        self.assertEqual(
            HATCH_THEME["plot_hatch_cycle"], ["", "//", "..", "xx", "\\", "--"]
        )

    def test_muted_attrs_in_every_theme(self):
        from datachart.themes import (
            DEFAULT_THEME,
            GREYSCALE_THEME,
            HATCH_THEME,
            INK_THEME,
            MATERIAL_THEME,
            MINIMAL_THEME,
        )

        for theme in (
            DEFAULT_THEME,
            GREYSCALE_THEME,
            INK_THEME,
            HATCH_THEME,
            MINIMAL_THEME,
            MATERIAL_THEME,
        ):
            self.assertIn("muted_color", theme)
            self.assertIn("muted_alpha", theme)
        self.assertEqual(DEFAULT_THEME["muted_color"], "#CFCFCF")


class TestEmphasisValidation(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_invalid_value_raises(self):
        with self.assertRaises(ValueError):
            LineChart([LINE1, LINE2], emphasis=["background", "bold"])

    def test_heatmap_rejects_emphasis(self):
        with self.assertRaises(ValueError):
            Heatmap({"z": [[1.0, 2.0], [3.0, 4.0]]}, emphasis="background")

    def test_panel_rejects_invalid_emphasis(self):
        fig = LineChart(LINE1)
        with self.assertRaises(ValueError):
            Panel([{"figure": fig, "emphasis": "bold"}])


class TestMutedTransform(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_background_line_is_muted(self):
        figure = LineChart(
            [LINE1, LINE2],
            subtitle=["ctx", "main"],
            emphasis=["background", None],
        )
        bg, fg = data_lines(figure.axes[0])
        self.assertEqual(bg.get_color(), config["muted_color"])
        self.assertEqual(bg.get_alpha(), config["muted_alpha"])
        self.assertLess(bg.get_linewidth(), fg.get_linewidth())
        self.assertLess(bg.get_zorder(), fg.get_zorder())

    def test_muted_overrides_explicit_style_color(self):
        figure = LineChart(
            [LINE1, LINE2],
            emphasis=["background", None],
            style=[{"plot_line_color": "#FF0000"}, None],
        )
        bg = data_lines(figure.axes[0])[0]
        self.assertEqual(bg.get_color(), config["muted_color"])

    def test_muted_color_follows_theme(self):
        config.update({"muted_color": "#ABCDEF"})
        figure = LineChart([LINE1, LINE2], emphasis=["background", None])
        bg = data_lines(figure.axes[0])[0]
        self.assertEqual(bg.get_color(), "#ABCDEF")

    def test_highlight_line_is_in_front(self):
        figure = LineChart([LINE1, LINE2], emphasis=[None, "highlight"])
        base, hi = data_lines(figure.axes[0])
        self.assertGreater(hi.get_zorder(), base.get_zorder())

    def test_highlight_keeps_cycle_color_and_legend(self):
        plain = LineChart([LINE1, LINE2], show_legend=True)
        emphasized = LineChart(
            [LINE1, LINE2], emphasis=[None, "highlight"], show_legend=True
        )
        plain_colors = [l.get_color() for l in data_lines(plain.axes[0])]
        emph_colors = [l.get_color() for l in data_lines(emphasized.axes[0])]
        self.assertEqual(plain_colors, emph_colors)

    def test_no_emphasis_matches_current_output(self):
        with_kwarg = LineChart([LINE1, LINE2], emphasis=None)
        without = LineChart([LINE1, LINE2])
        for a, b in zip(data_lines(with_kwarg.axes[0]), data_lines(without.axes[0])):
            self.assertEqual(a.get_color(), b.get_color())
            self.assertEqual(a.get_linewidth(), b.get_linewidth())
            self.assertEqual(a.get_zorder(), b.get_zorder())

    def test_background_bar_is_muted(self):
        figure = BarChart([BAR1, BAR2], emphasis=["background", None])
        bg_patch = figure.axes[0].containers[0].patches[0]
        self.assertEqual(bg_patch.get_alpha(), config["muted_alpha"])

    def test_background_scatter_is_muted(self):
        figure = ScatterChart([SCAT1, SCAT2], emphasis=["background", None])
        bg = figure.axes[0].collections[0]
        self.assertEqual(bg.get_alpha(), config["muted_alpha"])


class TestHighlightCue(unittest.TestCase):
    """A highlight takes its cue unless every other mark is muted (ADR 0109)."""

    def tearDown(self):
        plt.close("all")

    @staticmethod
    def _width_scale(ax, index=-1):
        """The stroke of the axes' line at `index`, over a plain line's."""

        return data_lines(ax)[index].get_linewidth() / config["plot_line_width"]

    def test_highlight_beside_muted_lines_keeps_its_stroke(self):
        figure = LineChart([LINE1, LINE2], emphasis=["background", "highlight"])
        self.assertAlmostEqual(self._width_scale(figure.axes[0]), 1.0)

    def test_highlight_with_nothing_muted_is_wider(self):
        figure = LineChart([LINE1, LINE2], emphasis=[None, "highlight"])
        self.assertAlmostEqual(self._width_scale(figure.axes[0]), HIGHLIGHT_WIDTH_SCALE)

    def test_highlight_beside_muted_and_unset_lines_is_wider(self):
        figure = LineChart(
            [LINE1, LINE2, LINE3], emphasis=["background", None, "highlight"]
        )
        self.assertAlmostEqual(self._width_scale(figure.axes[0]), HIGHLIGHT_WIDTH_SCALE)

    def test_subplots_of_one_call_share_the_answer(self):
        figure = LineChart(
            [LINE1, LINE2], emphasis=["background", "highlight"], subplots=True
        )
        self.assertAlmostEqual(self._width_scale(figure.axes[1]), 1.0)

    def test_panel_decides_over_all_its_figures(self):
        bars, line = BarChart(BAR1), LineChart(LINE1)
        for role, scale in (("background", 1.0), (None, HIGHLIGHT_WIDTH_SCALE)):
            with self.subTest(bars=role):
                panel = Panel(
                    [
                        {"figure": bars, "emphasis": role},
                        {"figure": line, "emphasis": "highlight"},
                    ]
                )
                (ax,) = [ax for ax in panel.axes if data_lines(ax)]
                self.assertAlmostEqual(self._width_scale(ax), scale)

    def test_record_roles_count_as_muted_marks(self):
        rows = [dict(r, emphasis="background") for r in BAR1]
        panel = Panel(
            [
                {"figure": BarChart(rows)},
                {"figure": LineChart(LINE1), "emphasis": "highlight"},
            ]
        )
        (ax,) = [ax for ax in panel.axes if data_lines(ax)]
        self.assertAlmostEqual(self._width_scale(ax), 1.0)

    def test_record_without_a_value_is_no_unset_mark(self):
        roles = ["highlight", "background", None]
        values = [1.0, 2.0, None]
        spans = [(0.0, 2.0), (1.0, 3.0), (None, None)]
        figures = {
            "bar": BarChart(
                [
                    {"label": c, "y": v, "emphasis": r}
                    for c, v, r in zip("ABC", values, roles)
                ]
            ),
            "scatter": ScatterChart(
                [
                    {"x": i, "y": v, "emphasis": r}
                    for i, (v, r) in enumerate(zip(values, roles))
                ]
            ),
            "forest": ForestChart(
                [
                    {"label": c, "estimate": v, "low": lo, "high": hi, "emphasis": r}
                    for c, v, (lo, hi), r in zip("ABC", values, spans, roles)
                ]
            ),
        }
        for front, figure in figures.items():
            with self.subTest(front=front):
                ax = figure.axes[0]
                marks = ax.patches if front == "bar" else ax.collections
                self.assertFalse(any(_outlines(mark) for mark in marks))

    def test_grid_cells_decide_for_themselves(self):
        muted = LineChart([LINE1, LINE2], emphasis=["background", "highlight"])
        unmuted = LineChart([LINE1, LINE2], emphasis=[None, "highlight"])
        first, second = Grid([[muted, unmuted]]).axes
        self.assertAlmostEqual(self._width_scale(first), 1.0)
        self.assertAlmostEqual(self._width_scale(second), HIGHLIGHT_WIDTH_SCALE)


def _outlines(artist) -> bool:
    """Whether a filled artist is outlined in the theme's text color."""

    edge = np.atleast_2d(to_rgba_array(artist.get_edgecolor()))
    ink = to_rgba(config["font_general_color"])[:3]
    width = np.max(artist.get_linewidth())
    return bool(len(edge) and width > 0 and np.allclose(edge[0][:3], ink))


def _filled_pairs(role) -> dict:
    """Per filled front: the fills of a mark with `role`, then a highlighted one."""

    roles = [role, "highlight"]
    records = [{"label": c, "y": 2.0, "emphasis": r} for c, r in zip("AB", roles)]
    groups = [
        {"label": c, "value": float(v)} for c in "AB" for v in [1, 2, 2, 3, 3, 3, 4]
    ]
    tasks = [
        {
            "task": c,
            "start": date(2024, 1, 1),
            "end": date(2024, 1, 9),
            "progress": 0.5,
            "emphasis": r,
        }
        for c, r in zip("AB", roles)
    ]

    def containers(figure):
        return [c.patches[0] for c in figure.axes[0].containers]

    return {
        "bar": containers(BarChart([BAR1, BAR2], emphasis=roles)),
        "bar records": BarChart(records).axes[0].containers[0].patches,
        "histogram": containers(Histogram([HIST1, HIST2], emphasis=roles)),
        "area": StackedAreaChart([LINE1, LINE2], emphasis=roles).axes[0].collections,
        "violin": ViolinPlot(groups, emphasis=roles).axes[0].collections,
        "radial bar": containers(
            RadialChart([BAR1, BAR2], mark=RADIAL_TYPE.BAR, emphasis=roles)
        ),
        "gantt": GanttChart(tasks).axes[0].containers[0].patches,
    }


class TestCueOverBackdrops(unittest.TestCase):
    def tearDown(self):
        config.reset()

    def test_filled_contour_under_muted_points_calls_for_no_cue(self):
        points = [dict(p, emphasis="background") for p in SCAT1]
        points[3]["emphasis"] = "highlight"
        grid = {"z": [[float(i + j) for j in range(8)] for i in range(8)]}
        for fill, has_cue in ((True, False), (False, True)):
            with self.subTest(fill=fill):
                figure = Panel([ContourChart(grid, fill=fill), ScatterChart(points)])
                marks = figure.axes[0].collections
                marker = max(marks, key=lambda mark: mark.get_zorder())
                self.assertEqual(_outlines(marker), has_cue)

    def test_backdrop_given_the_background_role_keeps_the_cue(self):
        bins = HexbinChart({"x": [0.0, 1.0, 2.0, 2.0], "y": [0.0, 1.0, 2.0, 3.0]})
        figure = Panel(
            [
                {"figure": bins, "emphasis": "background"},
                {"figure": ScatterChart(SCAT1), "emphasis": "highlight"},
            ]
        )
        self.assertTrue(_outlines(figure.axes[0].collections[-1]))


class TestFilledHighlight(unittest.TestCase):
    """A filled highlight is outlined unless every other mark is muted (ADR 0109)."""

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_outline_only_beside_marks_that_are_not_muted(self):
        for role, outlined in (("background", False), (None, True)):
            for front, marks in _filled_pairs(role).items():
                with self.subTest(front=front, beside=role):
                    self.assertFalse(_outlines(marks[0]))
                    self.assertEqual(_outlines(marks[1]), outlined)

    def test_outline_shows_in_a_theme_that_draws_marks_edgeless(self):
        config.set_theme(THEME.MATERIAL)
        for front, marks in _filled_pairs(None).items():
            with self.subTest(front=front):
                self.assertTrue(_outlines(marks[1]))

    def test_ridge_outline_only_beside_rows_that_are_not_muted(self):
        rows = [{"label": c, "value": float(v)} for c in "AB" for v in range(5)]
        ink = to_hex(config["font_general_color"])
        for role, outlined in (("background", False), (None, True)):
            with self.subTest(beside=role):
                figure = RidgelinePlot(rows, emphasis=[role, "highlight"])
                colors = {to_hex(line.get_color()) for line in figure.axes[0].lines}
                self.assertEqual(ink in colors, outlined)

    def test_ridge_without_a_curve_outlines_its_fill(self):
        rows = [{"label": c, "value": float(v)} for c in "AB" for v in range(5)]
        figure = RidgelinePlot(rows, show_outline=False, emphasis=[None, "highlight"])
        plain, highlighted = figure.axes[0].collections
        self.assertEqual(plain.get_linewidth()[0], 0)
        self.assertTrue(_outlines(highlighted))

    def test_ridge_without_a_fill_widens_its_curve(self):
        rows = [{"label": c, "value": float(v)} for c in "AB" for v in range(5)]
        figure = RidgelinePlot(
            rows, fill=False, inner=None, emphasis=[None, "highlight"]
        )
        plain, highlighted = figure.axes[0].lines
        self.assertEqual(highlighted.get_color(), plain.get_color())
        self.assertAlmostEqual(
            highlighted.get_linewidth(), plain.get_linewidth() * HIGHLIGHT_WIDTH_SCALE
        )

    def test_flat_ridge_widens_its_lines_in_their_color(self):
        rows = [{"label": "A", "value": float(v)} for v in range(5)]
        rows += [{"label": c, "value": 2.0} for c in "BC" for _ in range(5)]
        figure = RidgelinePlot(rows, inner=None, emphasis=[None, None, "highlight"])
        # a flat row draws its spike and its baseline
        lines = figure.axes[0].lines
        plain, highlighted = lines[1:3], lines[3:5]
        for before, after in zip(plain, highlighted):
            self.assertEqual(after.get_color(), before.get_color())
            self.assertAlmostEqual(
                after.get_linewidth(), before.get_linewidth() * HIGHLIGHT_WIDTH_SCALE
            )

    def test_flat_violin_widens_its_line_in_its_color(self):
        rows = [{"label": c, "value": 2.0} for c in "AB" for _ in range(5)]
        figure = ViolinPlot(rows, inner=None, emphasis=[None, "highlight"])
        plain, highlighted = figure.axes[0].collections
        np.testing.assert_allclose(highlighted.get_edgecolor(), plain.get_edgecolor())
        self.assertAlmostEqual(
            highlighted.get_linewidth()[0],
            plain.get_linewidth()[0] * HIGHLIGHT_WIDTH_SCALE,
        )

    def test_legend_key_leaves_the_outline_out(self):
        records = [dict(r) for r in BAR1]
        records[0]["emphasis"] = "highlight"
        figure = BarChart(records, subtitle="s", show_legend=True)
        (key,) = figure.axes[0].get_legend().get_patches()
        self.assertFalse(_outlines(key))

    def test_gantt_progress_bar_takes_no_outline(self):
        task = {"task": "A", "start": date(2024, 1, 1), "end": date(2024, 1, 9)}
        figure = GanttChart(
            [{**task, "progress": 0.5, "emphasis": "highlight"}, {**task, "task": "B"}]
        )
        tasks, progress = figure.axes[0].containers
        self.assertTrue(_outlines(tasks.patches[0]))
        self.assertEqual(progress.patches[0].get_linewidth(), 0)

    def test_highlighted_lollipop_stem_is_wider(self):
        records = [dict(r) for r in BAR1]
        records[0]["emphasis"] = "highlight"
        plain, highlighted = [
            c
            for c in BarChart(records, bar_mark=BAR_MARK.LOLLIPOP).axes[0].collections
            if isinstance(c, LineCollection)
        ]
        self.assertAlmostEqual(
            highlighted.get_linewidth()[0],
            plain.get_linewidth()[0] * HIGHLIGHT_WIDTH_SCALE,
        )


def _marker_pairs(role) -> dict:
    """One chart per marker front: a mark with `role` beside a highlighted one."""

    roles = {"a": role, "b": "highlight"}
    spokes = [[{"label": s, "y": y} for s in "xyz"] for y in (1, 2)]
    return {
        "scatter": ScatterChart(
            [{"x": i, "y": i, "emphasis": r} for i, r in enumerate(roles.values())]
        ),
        "swarm": SwarmPlot(
            [{"label": k, "value": 1.0, "emphasis": r} for k, r in roles.items()]
        ),
        "dumbbell": DumbbellChart(
            [
                {"label": k, "start": 1, "end": 2, "emphasis": r}
                for k, r in roles.items()
            ]
        ),
        "forest": ForestChart(
            [
                {"label": k, "estimate": 2, "low": 1, "high": 3, "emphasis": r}
                for k, r in roles.items()
            ]
        ),
        "radial": RadialChart(
            spokes, mark=RADIAL_TYPE.SCATTER, emphasis=list(roles.values())
        ),
    }


def _outlined_markers(ax) -> list:
    """The axes' filled marker collections that carry the outline."""

    return [
        c
        for c in ax.collections
        if len(c.get_offsets()) and len(c.get_facecolors()) and _outlines(c)
    ]


class TestMarkerHighlight(unittest.TestCase):
    """A highlighted marker is outlined unless every other mark is muted."""

    def tearDown(self):
        plt.close("all")
        config.reset()

    def test_no_outline_beside_muted_marks(self):
        for name, figure in _marker_pairs("background").items():
            with self.subTest(front=name):
                self.assertEqual(_outlined_markers(figure.axes[0]), [])

    def test_outline_beside_unset_marks(self):
        for name, figure in _marker_pairs(None).items():
            with self.subTest(front=name):
                self.assertTrue(_outlined_markers(figure.axes[0]))

    def test_outline_shows_in_a_theme_that_draws_marks_edgeless(self):
        config.set_theme(THEME.MATERIAL)
        for name, figure in _marker_pairs(None).items():
            with self.subTest(front=name):
                self.assertTrue(_outlined_markers(figure.axes[0]))

    def test_unfilled_marker_takes_a_wider_stroke(self):
        figure = ScatterChart(
            [LINE1, LINE1],
            emphasis=[None, "highlight"],
            style={"plot_scatter_marker": "x"},
        )
        plain, highlighted = figure.axes[0].collections
        self.assertGreater(highlighted.get_linewidths()[0], plain.get_linewidths()[0])


def _has_halo(artist) -> bool:
    """Whether an artist glows in its own color."""

    halos = [a for a in artist.axes.artists if isinstance(a, MarkHalo)]
    return any(halo.mark is artist for halo in halos)


class TestHighlightHalo(unittest.TestCase):
    """A highlight whose outline could not be seen glows instead (ADR 0109)."""

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    @staticmethod
    def _boxes(role):
        rows = [{"label": c, "value": float(v)} for c in "AB" for v in range(5)]
        return BoxPlot(rows, emphasis=[role, "highlight"]).axes[0].patches

    def test_box_glows_at_its_normal_stroke(self):
        plain, highlighted = self._boxes(None)
        self.assertFalse(_has_halo(plain))
        self.assertTrue(_has_halo(highlighted))
        self.assertEqual(highlighted.get_linewidth(), plain.get_linewidth())

    def test_no_halo_beside_muted_boxes(self):
        self.assertFalse(_has_halo(self._boxes("background")[1]))

    def test_dark_rim_glows_instead_of_taking_an_outline(self):
        config.set_theme(THEME.HATCH)
        marks = _filled_pairs(None)
        for front in ("bar", "bar records", "violin", "radial bar", "gantt"):
            with self.subTest(front=front):
                self.assertFalse(_has_halo(marks[front][0]))
                self.assertTrue(_has_halo(marks[front][1]))

    def test_marks_that_touch_keep_the_outline(self):
        config.set_theme(THEME.HATCH)
        marks = _filled_pairs(None)
        stacked = BarChart([BAR1, BAR2], emphasis=[None, "highlight"], bar_mode="stack")
        marks["stacked bar"] = [c.patches[0] for c in stacked.axes[0].containers]
        for front in ("histogram", "area", "stacked bar"):
            with self.subTest(front=front):
                self.assertFalse(_has_halo(marks[front][1]))
                self.assertTrue(_outlines(marks[front][1]))

    def test_lone_series_in_stack_mode_glows_like_plain_bars(self):
        records = [dict(BAR1[0], emphasis="highlight"), *BAR1[1:]]
        config.set_theme(THEME.HATCH)
        ax = BarChart(records, bar_mode="stack").axes[0]
        self.assertTrue(_has_halo(ax.patches[0]))

    def test_marker_without_a_face_takes_no_halo(self):
        rows = [
            {"label": c, "estimate": x, "low": x - 1, "high": x + 1, "emphasis": role}
            for c, x, role in (("a", 1, "highlight"), ("b", 2, None))
        ]
        config.set_theme(THEME.DARK)
        ax = ForestChart(rows, style={"plot_forest_marker": "x"}).axes[0]
        self.assertFalse([a for a in ax.artists if isinstance(a, MarkHalo)])

    def test_two_highlighted_series_take_one_look(self):
        # the minimal theme draws a dark series beside lighter ones
        roles = ["highlight", "highlight", None]
        config.set_theme(THEME.MINIMAL)
        figures = {
            "scatter": ScatterChart([SCAT1, SCAT2, SCAT1], emphasis=roles),
            "bar": BarChart([BAR1, BAR2, BAR1], emphasis=roles),
            "panel": Panel([ScatterChart([SCAT1, SCAT2, SCAT1], emphasis=roles)]),
        }
        for name, figure in figures.items():
            with self.subTest(front=name):
                ax = figure.axes[0]
                marks = [c.patches[0] for c in ax.containers] or ax.collections
                plain = next(m for m in marks if not _has_halo(m))
                glowing = [m for m in marks if _has_halo(m)]
                self.assertEqual(len(glowing), 2)
                for mark in glowing:
                    self.assertEqual(
                        np.max(mark.get_linewidth()), np.max(plain.get_linewidth())
                    )

    def test_subplots_take_one_look(self):
        roles = ["highlight", "highlight"]
        styles = [{"plot_bar_color": color} for color in ("#7C4DFF", "#111111")]
        figure = BarChart([BAR1, BAR2], emphasis=roles, style=styles, subplots=True)
        for source in (figure, Grid([[figure]])):
            with self.subTest(nested=source is not figure):
                bars = [ax.containers[0].patches[0] for ax in source.axes]
                self.assertTrue(all(map(_has_halo, bars)))

    def test_later_composition_leaves_an_earlier_one_alone(self):
        rule = {"above": -1.0}
        light, dark = ScatterChart(SCAT1), ScatterChart(
            SCAT2, style={"plot_scatter_color": "#111111"}
        )
        first = Panel([light, ScatterChart(SCAT2)], emphasis_rule=rule)
        Panel([light, dark], emphasis_rule=rule)
        marks = first.axes[0].collections
        self.assertFalse(any(map(_has_halo, marks)))
        self.assertTrue(all(map(_outlines, marks)))

    def test_swapped_bar_without_an_edge_stays_without_one(self):
        series = [[dict(BAR1[0], emphasis="highlight"), *BAR1[1:]] for _ in range(2)]
        styles = [
            {"plot_bar_color": color, "plot_bar_edge_color": "none"}
            for color in ("#7C4DFF", "#111111")
        ]
        ax = BarChart(series, style=styles).axes[0]
        picked, plain = ax.containers[0].patches[:2]
        self.assertTrue(_has_halo(picked))
        self.assertEqual(picked.get_edgecolor(), plain.get_edgecolor())

    def test_swapped_task_keeps_its_progress_flush_with_its_edge(self):
        tasks = [
            {
                "task": c,
                "start": date(2024, 1, 1),
                "end": date(2024, 1, 9),
                "progress": 0.5,
                "group": c,
                "emphasis": "highlight",
            }
            for c in "ABCDE"
        ]
        config.set_theme(THEME.MINIMAL)
        ax = GanttChart(tasks).axes[0]
        bars, progress = (c.patches for c in ax.containers[:2])
        self.assertTrue(all(map(_has_halo, bars)))
        points = ax.figure.dpi / 72
        for bar, done in zip(bars, progress):
            left = [p.get_window_extent().x0 / points for p in (bar, done)]
            self.assertAlmostEqual(left[1] - left[0], bar.get_linewidth() / 2)

    def test_forest_edge_color_may_be_a_list(self):
        rows = [
            {"label": c, "estimate": x, "low": x - 1, "high": x + 1, "emphasis": role}
            for c, x, role in (("a", 1, "highlight"), ("b", 2, None))
        ]
        ax = ForestChart(rows, style={"plot_forest_edge_color": [0, 0, 0]}).axes[0]
        self.assertTrue(any(map(_has_halo, ax.collections)))

    def test_raincloud_group_takes_one_look(self):
        rows = [{"label": c, "value": float(v)} for c in "AB" for v in range(8)]
        ax = RaincloudPlot(rows, emphasis=["highlight", None]).axes[0]
        self.assertFalse(any(map(_outlines, ax.collections)))
        self.assertEqual(sum(isinstance(a, MarkHalo) for a in ax.artists), 3)

    def test_halo_survives_the_engraved_fill(self):
        config.set_theme(THEME.QUILL)
        for front, marks in _filled_pairs(None).items():
            if front in ("histogram", "area"):
                continue
            with self.subTest(front=front):
                self.assertTrue(_has_halo(marks[1]))

    def test_dark_markers_glow(self):
        config.set_theme(THEME.QUILL)
        for name, figure in _marker_pairs(None).items():
            with self.subTest(front=name):
                markers = [c for c in figure.axes[0].collections if _has_halo(c)]
                self.assertTrue(markers)

    def test_outline_that_shows_takes_no_halo(self):
        for name, figure in _marker_pairs(None).items():
            with self.subTest(front=name):
                self.assertFalse(any(map(_has_halo, figure.axes[0].collections)))

    def test_halo_of_a_small_marker_leaves_no_gap(self):
        points = [
            {"x": x, "y": 1, "emphasis": r} for x, r in ((1, "highlight"), (2, None))
        ]
        config.set_theme(THEME.HATCH)
        figure = ScatterChart(
            points, style={"plot_scatter_size": 2}, figsize=(4, 3), show_grid=False
        )
        figure.canvas.draw()
        ax = figure.axes[0]
        x, y = ax.transData.transform((1, 1))
        image = np.asarray(figure.canvas.buffer_rgba()).astype(int)
        row = image[image.shape[0] - int(y), int(x) : int(x + 5 * figure.dpi / 72), :3]
        ground = 255 * np.array(to_rgba(ax.get_facecolor())[:3])
        self.assertTrue((np.abs(row - ground).max(axis=1) > TINTED).all())

    def test_halo_sits_behind_every_other_mark(self):
        records = [dict(r) for r in BAR1]
        records[0]["emphasis"] = "highlight"
        config.set_theme(THEME.HATCH)
        ax = BarChart(records).axes[0]
        (halo,) = [a for a in ax.artists if isinstance(a, MarkHalo)]
        self.assertLess(halo.get_zorder(), min(p.get_zorder() for p in ax.patches))

    def test_halo_is_as_wide_at_every_dpi(self):
        points = [
            {"x": x, "y": 1, "emphasis": r} for x, r in ((1, "highlight"), (2, None))
        ]
        config.set_theme(THEME.HATCH)
        figure = ScatterChart(
            points, figsize=(4, 3), show_grid=False, xmin=0, xmax=3, ymin=0, ymax=2
        )
        ax = figure.axes[0]
        ground = 255 * np.array(to_rgba(ax.get_facecolor())[:3])
        marker = np.sqrt(ax.collections[0].get_sizes()[0]) / 2
        for dpi in (72, 144, 300):
            with self.subTest(dpi=dpi):
                figure.set_dpi(dpi)
                figure.canvas.draw()
                x, y = ax.transData.transform((1, 1))
                image = np.asarray(figure.canvas.buffer_rgba()).astype(int)
                row = image[image.shape[0] - int(y), int(x) : int(x) + dpi // 2, :3]
                tinted = np.nonzero(np.abs(row - ground).max(axis=1) > TINTED)[0]
                reach = (tinted.max() + 1) * 72 / dpi
                self.assertAlmostEqual(reach, marker + HIGHLIGHT_HALO_WIDTH, delta=1.5)

    def test_highlighted_bar_without_a_value_draws(self):
        records = [dict(r, emphasis="highlight") for r in BAR1[:2]] + [dict(BAR1[2])]
        records[0]["y"] = None
        config.set_theme(THEME.HATCH)
        for orientation in ("vertical", "horizontal"):
            with self.subTest(orientation=orientation):
                BarChart(records, orientation=orientation).canvas.draw()

    def test_whole_gantt_highlight_judges_the_task_colors(self):
        tasks = [
            {"task": "Build", "start": date(2024, 1, 1), "end": date(2024, 1, 9)},
            {"task": "Ship", "start": date(2024, 1, 10), "end": date(2024, 1, 10)},
        ]
        for theme in (THEME.DARK, THEME.HATCH):
            with self.subTest(theme=theme):
                config.set_theme(theme)
                ax = GanttChart(tasks, emphasis="highlight").axes[0]
                milestone = next(line for line in ax.lines if line.get_marker() == "D")
                self.assertTrue(_has_halo(ax.patches[0]))
                self.assertTrue(_has_halo(milestone))

    def test_raincloud_box_halo_stays_under_the_cloud_and_the_rain(self):
        rows = [{"label": c, "value": float(v)} for c in "AB" for v in range(8)]
        ax = RaincloudPlot(rows, emphasis=["highlight", None]).axes[0]
        halos = [a for a in ax.artists if isinstance(a, MarkHalo)]
        self.assertTrue(halos)
        lowest = min(c.get_zorder() for c in ax.collections)
        self.assertLess(max(h.get_zorder() for h in halos), lowest)

    def test_halo_paints_around_the_mark_and_not_over_it(self):
        def pixels(role):
            figure = BoxPlot(
                [{"label": c, "value": float(v)} for c in "AB" for v in range(5)],
                emphasis=[None, role],
                figsize=(4, 3),
            )
            figure.canvas.draw()
            box = figure.axes[0].patches[1].get_window_extent()
            image = np.asarray(figure.canvas.buffer_rgba()).astype(int)
            row = image.shape[0] - int(box.y0 + 0.25 * box.height)
            return image[row, int(box.x0) - 4], image[row, int(box.x0) + 6]

        (around, inside), (plain_around, plain_inside) = pixels("highlight"), pixels(
            None
        )
        self.assertGreater(np.abs(around - plain_around).max(), TINTED)
        np.testing.assert_allclose(inside, plain_inside, atol=3)


class TestLegendAndCycle(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_background_excluded_from_legend(self):
        figure = LineChart(
            [LINE1, LINE2],
            subtitle=["ctx", "main"],
            emphasis=["background", None],
            show_legend=True,
        )
        legend = figure.axes[0].get_legend()
        labels = [t.get_text() for t in legend.get_texts()]
        self.assertEqual(labels, ["main"])

    def test_background_skips_color_cycle_slot(self):
        """The remaining series get the same colors as if drawn alone."""
        emphasized = LineChart(
            [LINE1, LINE2, LINE3], emphasis=["background", None, None]
        )
        plain = LineChart([LINE2, LINE3])
        emph_colors = [l.get_color() for l in data_lines(emphasized.axes[0])][1:]
        plain_colors = [l.get_color() for l in data_lines(plain.axes[0])]
        self.assertEqual(emph_colors, plain_colors)


class TestBoxEmphasis(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    @staticmethod
    def _box_data():
        return [
            {"label": lab, "value": float(v + off)}
            for lab, off in [("A", 0), ("B", 2), ("C", 4)]
            for v in [1, 2, 3, 4, 5]
        ]

    def test_per_label_box_emphasis(self):
        figure = BoxPlot(self._box_data(), emphasis=["background", None, "highlight"])
        ax = figure.axes[0]
        boxes = [p for p in ax.patches if hasattr(p, "get_path")]
        self.assertEqual(len(boxes), 3)
        self.assertEqual(boxes[0].get_alpha(), config["muted_alpha"])
        # background box whiskers mute with the box (whiskers 0,1 belong to box A)
        whisker = ax.lines[0]
        self.assertEqual(
            matplotlib.colors.to_hex(whisker.get_color()).upper(),
            config["muted_color"],
        )

    def test_box_emphasis_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            BoxPlot(self._box_data(), emphasis=["background", None])

    def test_box_single_value_applies_to_all(self):
        figure = BoxPlot(self._box_data(), emphasis="background")
        boxes = [p for p in figure.axes[0].patches if hasattr(p, "get_path")]
        for box in boxes:
            self.assertEqual(box.get_alpha(), config["muted_alpha"])


class TestParallelEmphasis(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    @staticmethod
    def _rows(scale=1.0, n=4):
        return [{"a": float(i * scale), "b": float((n - i) * scale)} for i in range(n)]

    def test_per_row_emphasis(self):
        rows = self._rows()
        figure = ParallelCoords(
            rows,
            dimensions=["a", "b"],
            emphasis=["highlight"] + ["background"] * (len(rows) - 1),
        )
        ax = figure.axes[0]
        # data rows draw first; axis/tick furniture lines come after
        row_lines = ax.lines[: len(rows)]
        hi, bg = row_lines[0], row_lines[1]
        self.assertEqual(bg.get_color(), config["muted_color"])
        self.assertAlmostEqual(hi.get_linewidth(), bg.get_linewidth() / 0.75)
        # highlight stays below the parallel axis furniture (zorder 2)
        self.assertLess(hi.get_zorder(), 2)
        self.assertGreater(hi.get_zorder(), bg.get_zorder())

    def test_shared_normalization_across_panel_layers(self):
        """Two composed parallel figures share per-dimension ranges."""
        f1 = ParallelCoords(self._rows(scale=1.0), dimensions=["a", "b"])
        f2 = ParallelCoords(self._rows(scale=10.0), dimensions=["a", "b"])
        panel = Panel([f1, f2])
        ax = panel.axes[0]
        rows = ax.lines[:8]
        # under shared ranges the small-scale rows compress toward the bottom
        small_max = max(max(l.get_ydata()) for l in rows[:4])
        large_max = max(max(l.get_ydata()) for l in rows[4:])
        self.assertLess(small_max, 0.2)
        self.assertAlmostEqual(large_max, 1.0)
        # axis furniture draws once, with the combined range labels
        texts = [t.get_text() for t in ax.texts]
        self.assertIn("30", [t.replace(".0", "") for t in texts])

    def test_single_layer_normalization_unchanged(self):
        """A single parallel figure keeps today's own-range normalization."""
        figure = ParallelCoords(self._rows(), dimensions=["a", "b"])
        rows = figure.axes[0].lines[:4]
        ymax = max(max(l.get_ydata()) for l in rows)
        self.assertAlmostEqual(ymax, 1.0)


def collection_with(ax, value, axis=1):
    """The marker collection holding a point whose `axis` coordinate is `value`."""
    for collection in ax.collections:
        offsets = collection.get_offsets()
        if len(offsets) and any(abs(p[axis] - value) < 1e-9 for p in offsets):
            return collection
    raise AssertionError(f"no collection holds {value}")


class TestMarkerRecordEmphasis(unittest.TestCase):
    """Scatter and swarm records carry their own `emphasis` key."""

    def tearDown(self):
        plt.close("all")

    @staticmethod
    def _swarm_data(role_at=None, role=None):
        rows = [{"label": "A", "value": float(v)} for v in range(6)]
        if role_at is not None:
            rows[role_at]["emphasis"] = role
        return rows

    def assert_muted(self, collection):
        self.assertEqual(collection.get_alpha(), config["muted_alpha"])
        self.assertEqual(
            to_hex(collection.get_facecolors()[0]), to_hex(config["muted_color"])
        )

    def assert_not_muted(self, collection):
        self.assertNotEqual(
            to_hex(collection.get_facecolors()[0]), to_hex(config["muted_color"])
        )

    def test_scatter_background_record(self):
        data = [dict(p) for p in SCAT1]
        data[2]["emphasis"] = "background"
        ax = ScatterChart(data).axes[0]
        self.assert_muted(collection_with(ax, 2.0))
        sibling = collection_with(ax, 3.0)
        self.assert_not_muted(sibling)
        self.assertEqual(len(sibling.get_offsets()), len(SCAT1) - 1)

    def test_scatter_highlight_record_with_hue(self):
        data = [dict(p, group="ab"[p["x"] % 2]) for p in SCAT1]
        data[4]["emphasis"] = "highlight"
        ax = ScatterChart(data, hue="group").axes[0]
        highlighted, sibling = collection_with(ax, 4.0), collection_with(ax, 2.0)
        self.assertEqual(len(highlighted.get_offsets()), 1)
        self.assertGreater(highlighted.get_zorder(), sibling.get_zorder())
        # the highlight keeps its hue color
        np.testing.assert_allclose(
            highlighted.get_facecolors()[0], sibling.get_facecolors()[0]
        )
        labels = ax.get_legend_handles_labels()[1]
        self.assertEqual(sorted(labels), ["a", "b"])

    def test_swarm_highlight_record(self):
        ax = SwarmPlot(self._swarm_data(3, "highlight")).axes[0]
        highlighted, sibling = collection_with(ax, 3.0), collection_with(ax, 1.0)
        self.assertIsNot(highlighted, sibling)
        self.assertEqual(len(highlighted.get_offsets()), 1)
        self.assertGreater(highlighted.get_linewidths()[0], sibling.get_linewidths()[0])
        self.assert_not_muted(sibling)

    def test_swarm_background_record(self):
        ax = SwarmPlot(self._swarm_data(0, "background")).axes[0]
        self.assert_muted(collection_with(ax, 0.0))
        self.assert_not_muted(collection_with(ax, 5.0))

    def test_panel_role_overrides_record_roles(self):
        swarm = SwarmPlot(self._swarm_data(3, "highlight"))
        data = [dict(p) for p in SCAT1]
        data[2]["emphasis"] = "highlight"
        scatter = ScatterChart(data)
        for figure, value in ((swarm, 3.0), (scatter, 2.0)):
            panel = Panel([{"figure": figure, "emphasis": "background"}])
            self.assert_muted(collection_with(panel.axes[0], value))

    def test_record_role_beats_the_chart_role(self):
        data = [dict(p) for p in SCAT1]
        data[2]["emphasis"] = "highlight"
        ax = ScatterChart(data, emphasis="background").axes[0]
        self.assert_not_muted(collection_with(ax, 2.0))
        self.assert_muted(collection_with(ax, 3.0))

    def test_highlighted_point_in_a_muted_series_prints_its_value(self):
        data = [dict(p) for p in SCAT1]
        data[3]["emphasis"] = "highlight"
        ax = ScatterChart(data, emphasis="background", show_values=True).axes[0]
        self.assertEqual([t.get_text() for t in ax.texts], ["3"])

    def test_raincloud_legend_keeps_a_group_with_an_unmuted_point(self):
        rows = [{"label": label, "value": float(v)} for label in "AB" for v in range(5)]
        rows[7]["emphasis"] = "highlight"
        figure = RaincloudPlot(rows, emphasis=[None, "background"], show_legend=True)
        legend = figure.axes[0].get_legend()
        self.assertEqual([t.get_text() for t in legend.get_texts()], ["A", "B"])

    def test_invalid_record_role_raises(self):
        data = [dict(p) for p in SCAT1]
        data[1]["emphasis"] = "bold"
        with self.assertRaises(ValueError):
            ScatterChart(data)
        with self.assertRaises(ValueError):
            SwarmPlot(self._swarm_data(1, "bold"))


class TestHistogramEmphasis(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_stacked_hist_honors_per_layer_colors(self):
        """Per-series explicit hist colors are honored in the stacked draw."""
        figure = Histogram(
            [HIST1, HIST2],
            style=[{"plot_hist_color": "#112233"}, {"plot_hist_color": "#445566"}],
            num_bins=5,
        )
        ax = figure.axes[0]
        colors = [
            matplotlib.colors.to_hex(c.patches[0].get_facecolor())
            for c in ax.containers
        ]
        self.assertEqual(colors, ["#112233", "#445566"])

    def test_emphasis_switches_stack_to_overlay(self):
        """A muted background makes no sense inside a stack: draw individually."""
        stacked = Histogram([HIST1, HIST2], num_bins=5)
        emphasized = Histogram(
            [HIST1, HIST2], num_bins=5, emphasis=["background", None]
        )
        # stacked bars sit on top of each other; individual draws both start at 0
        stack_bottom = stacked.axes[0].containers[1].patches[2].get_y()
        emph_bottom = emphasized.axes[0].containers[1].patches[2].get_y()
        self.assertGreater(stack_bottom, 0)
        self.assertEqual(emph_bottom, 0)
        bg_patch = emphasized.axes[0].containers[0].patches[0]
        self.assertEqual(bg_patch.get_alpha(), config["muted_alpha"])


class TestPanelEmphasis(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_panel_per_figure_emphasis(self):
        f1 = LineChart(LINE1, subtitle="ctx")
        f2 = LineChart(LINE2, subtitle="main")
        panel = Panel(
            [{"figure": f1, "emphasis": "background"}, {"figure": f2}],
            show_legend=True,
        )
        bg, fg = data_lines(panel.axes[0])
        self.assertEqual(bg.get_color(), config["muted_color"])
        labels = [t.get_text() for t in panel.axes[0].get_legend().get_texts()]
        self.assertEqual(labels, ["main"])

    def test_nested_panel_keeps_emphasis(self):
        f1 = LineChart(LINE1, subtitle="ctx")
        f2 = LineChart(LINE2, subtitle="main")
        inner = Panel([{"figure": f1, "emphasis": "background"}, {"figure": f2}])
        f3 = LineChart(LINE3, subtitle="extra")
        outer = Panel([inner, f3], show_legend=True)
        bg = data_lines(outer.axes[0])[0]
        self.assertEqual(bg.get_color(), config["muted_color"])
        labels = [t.get_text() for t in outer.axes[0].get_legend().get_texts()]
        self.assertEqual(labels, ["main", "extra"])


if __name__ == "__main__":
    unittest.main()
