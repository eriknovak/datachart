"""Tests for per-figure legend settings and outside placements (ADR 0034)."""

import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from datachart.charts import BarChart, LineChart, Treemap
from datachart.config import config
from datachart.constants import LEGEND_LOCATION, THEME
from datachart.utils import Grid, Panel
from datachart.utils._internal.config_helpers import get_legend_style

LINES = [
    [{"x": 0, "y": 1}, {"x": 1, "y": 2}],
    [{"x": 0, "y": 2}, {"x": 1, "y": 1}],
]
BARS = [{"label": "A", "y": 3}, {"label": "B", "y": 5}]
RECORDS = {"data": [{"label": "A", "value": 3}, {"label": "B", "value": 5}]}


def legend_of(figure):
    """The one legend on a figure's topmost axes."""
    legends = [ax.get_legend() for ax in figure.axes if ax.get_legend()]
    assert len(legends) == 1, legends
    return legends[0]


class TestLegendStyle(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_theme_supplies_ncols_and_no_title(self):
        """The theme names the column count; no theme titles the legend."""
        style = get_legend_style()
        self.assertNotIn("title", style)
        self.assertEqual(style["ncols"], 1)
        self.assertEqual(style["loc"], "best")

    def test_no_predefined_theme_titles_the_legend(self):
        """A legend carries no title unless the caller names one."""
        for name in THEME.members():
            with self.subTest(theme=name):
                config.set_theme(name)
                figure = LineChart(data=LINES, subtitle=["a", "b"], show_legend=True)
                self.assertEqual(legend_of(figure).get_title().get_text(), "")
                plt.close(figure)
        config.set_theme(THEME.DEFAULT)
        figure = LineChart(
            data=LINES,
            subtitle=["a", "b"],
            show_legend=True,
            legend={"title": "Series"},
        )
        self.assertEqual(legend_of(figure).get_title().get_text(), "Series")

    def test_setting_overrides_theme_field_by_field(self):
        """A non-None setting field wins; a None field falls back to the theme."""
        config.update({"plot_legend_title": "Series", "plot_legend_ncols": 3})
        style = get_legend_style({"title": None, "ncols": 2, "location": None})
        self.assertEqual(style["title"], "Series")
        self.assertEqual(style["ncols"], 2)
        self.assertEqual(style["loc"], "best")
        self.assertEqual(style["alignment"], "left")

    def test_outside_location_expands_to_loc_and_anchor(self):
        """An outside member becomes a matplotlib loc plus an anchor, from either source."""
        style = get_legend_style({"location": LEGEND_LOCATION.OUTSIDE_RIGHT})
        self.assertEqual(style["loc"], "upper left")
        self.assertEqual(style["bbox_to_anchor"], (1.0, 1.0))

        config.update({"plot_legend_location": LEGEND_LOCATION.OUTSIDE_BOTTOM})
        style = get_legend_style()
        self.assertEqual(style["loc"], "upper center")
        self.assertEqual(style["bbox_to_anchor"], (0.5, 0.0))

    def test_inside_location_carries_no_anchor(self):
        """In-axes members pass straight through with no anchor."""
        style = get_legend_style({"location": LEGEND_LOCATION.UPPER_RIGHT})
        self.assertEqual(style["loc"], "upper right")
        self.assertNotIn("bbox_to_anchor", style)


class TestLegendSetting(unittest.TestCase):
    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def test_setting_overrides_title_columns_and_location(self):
        figure = LineChart(
            LINES,
            subtitle=["a", "b"],
            show_legend=True,
            legend={"title": "Series", "ncols": 2, "location": "upper right"},
        )
        legend = legend_of(figure)
        self.assertEqual(legend.get_title().get_text(), "Series")
        self.assertEqual(legend._ncols, 2)
        self.assertEqual(legend._loc, 1)

    def test_empty_title_draws_no_title(self):
        figure = LineChart(
            LINES, subtitle=["a", "b"], show_legend=True, legend={"title": ""}
        )
        self.assertFalse(legend_of(figure).get_title().get_visible())

    def test_outside_location_sits_beside_the_axes(self):
        """An outside legend lands fully outside the axes, unclipped by the figure."""
        figure = LineChart(
            LINES,
            subtitle=["a", "b"],
            show_legend=True,
            legend={"location": LEGEND_LOCATION.OUTSIDE_RIGHT},
        )
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        ax = figure.axes[0]
        box = legend_of(figure).get_window_extent(renderer)
        self.assertGreaterEqual(box.x0, ax.bbox.x1)
        self.assertLessEqual(box.x1, figure.bbox.x1)

    def test_outside_legend_clears_the_axis_furniture(self):
        """An outside legend sits past the tick labels and axis label, not over them."""
        for location, side in [
            (LEGEND_LOCATION.OUTSIDE_BOTTOM, "bottom"),
            (LEGEND_LOCATION.OUTSIDE_LEFT, "left"),
        ]:
            with self.subTest(side=side):
                figure = LineChart(
                    LINES,
                    subtitle=["a", "b"],
                    xlabel="x axis",
                    ylabel="y axis",
                    show_legend=True,
                    legend={"location": location},
                )
                figure.canvas.draw()
                renderer = figure.canvas.get_renderer()
                ax = figure.axes[0]
                legend = legend_of(figure)
                legend.set_in_layout(False)
                furniture = ax.get_tightbbox(renderer)
                box = legend.get_window_extent(renderer)
                if side == "bottom":
                    self.assertLessEqual(box.y1, furniture.y0)
                    self.assertGreaterEqual(box.y0, figure.bbox.y0)
                else:
                    self.assertLessEqual(box.x1, furniture.x0)
                    self.assertGreaterEqual(box.x0, figure.bbox.x0)

    def test_outside_top_legend_sits_under_a_grid_cell_title(self):
        """In a grid cell the reading order is title, legend, then axes."""
        source = LineChart(
            LINES,
            subtitle=["a", "b"],
            title="Cell title",
            show_legend=True,
            legend={"location": LEGEND_LOCATION.OUTSIDE_TOP},
        )
        # a twin-axis panel titles its host and draws the legend on its twin
        panel = Panel(
            [
                {"figure": BarChart(BARS, subtitle="bars"), "y_axis": "left"},
                {"figure": LineChart(LINES[0], subtitle="line"), "y_axis": "right"},
            ],
            title="Panel title",
            show_legend=True,
            legend={"location": LEGEND_LOCATION.OUTSIDE_TOP},
        )
        cases = {
            "one": Grid([[source, None]]),
            "stacked": Grid([[source], [source]]),
            "panel": Grid([[panel, source]]),
        }
        for name, figure in cases.items():
            with self.subTest(case=name):
                figure.canvas.draw()
                renderer = figure.canvas.get_renderer()
                for ax in figure.axes:
                    if not ax.title.get_text():
                        continue
                    siblings = ax._twinned_axes.get_siblings(ax)
                    (legend,) = [a.get_legend() for a in siblings if a.get_legend()]
                    title = ax.title.get_window_extent(renderer)
                    box = legend.get_window_extent(renderer)
                    self.assertGreaterEqual(box.y0, ax.bbox.y1)
                    self.assertGreaterEqual(title.y0, box.y1)
                    self.assertLessEqual(title.y1, figure.bbox.y1)

    def test_outside_top_legend_sits_under_a_standalone_title(self):
        figure = LineChart(
            LINES,
            subtitle=["a", "b"],
            title="Figure title",
            show_legend=True,
            legend={"location": LEGEND_LOCATION.OUTSIDE_TOP},
        )
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        box = legend_of(figure).get_window_extent(renderer)
        title = figure._suptitle.get_window_extent(renderer)
        self.assertGreaterEqual(box.y0, figure.axes[0].bbox.y1)
        self.assertGreaterEqual(title.y0, box.y1)

    def test_bare_panel_location_wins_over_the_pin(self):
        """A treemap keeps its outside pin unless the caller names a location."""
        pinned = Treemap(RECORDS, show_legend=True)
        self.assertEqual(legend_of(pinned)._loc, 2)
        self.assertEqual(
            tuple(legend_of(pinned).get_bbox_to_anchor().bounds[:2]),
            tuple(pinned.axes[0].bbox.bounds[:2] + pinned.axes[0].bbox.size),
        )
        placed = Treemap(RECORDS, show_legend=True, legend={"location": "lower left"})
        self.assertEqual(legend_of(placed)._loc, 3)

    def test_panel_front_takes_the_setting(self):
        figure = Panel(
            [BarChart(BARS, subtitle="bars"), LineChart(LINES[0], subtitle="line")],
            show_legend=True,
            legend={"title": "Mixed", "ncols": 2},
        )
        legend = legend_of(figure)
        self.assertEqual(legend.get_title().get_text(), "Mixed")
        self.assertEqual(legend._ncols, 2)

    def test_grid_cell_keeps_its_figure_setting(self):
        source = LineChart(
            LINES, subtitle=["a", "b"], show_legend=True, legend={"title": "Cell"}
        )
        figure = Grid([[source, None]])
        self.assertEqual(legend_of(figure).get_title().get_text(), "Cell")

    def test_subplots_keep_suppressing_the_legend(self):
        with self.assertWarns(UserWarning):
            figure = LineChart(
                LINES, subplots=True, show_legend=True, legend={"title": "x"}
            )
        self.assertTrue(all(ax.get_legend() is None for ax in figure.axes))


if __name__ == "__main__":
    unittest.main()


class TestReferenceEntriesBesideCustomHandles(unittest.TestCase):
    """Labelled references join a chart's own legend handles (issue #173)."""

    def tearDown(self):
        plt.close("all")

    def labels(self, figure):
        return [t.get_text() for t in legend_of(figure).get_texts()]

    def test_gantt_keeps_groups_and_adds_references(self):
        from datetime import date

        from datachart.charts import GanttChart

        figure = GanttChart(
            data=[
                {
                    "task": "a",
                    "start": date(2024, 1, 1),
                    "end": date(2024, 1, 5),
                    "group": "G1",
                },
                {
                    "task": "b",
                    "start": date(2024, 1, 3),
                    "end": date(2024, 1, 9),
                    "group": "G2",
                },
            ],
            vlines={"x": date(2024, 1, 4), "label": "today"},
            vspans={
                "xmin": date(2024, 1, 2),
                "xmax": date(2024, 1, 3),
                "label": "freeze",
            },
            show_legend=True,
        )
        labels = self.labels(figure)
        self.assertEqual(labels[:2], ["G1", "G2"])
        self.assertIn("today", labels)
        self.assertIn("freeze", labels)

    def test_forest_lists_the_labelled_references_only(self):
        from datachart.charts import ForestChart

        figure = ForestChart(
            data=[
                {"label": "a", "estimate": 1, "low": 0, "high": 2, "group": "G1"},
                {"label": "b", "estimate": 2, "low": 1, "high": 3, "group": "G2"},
            ],
            vspans={"xmin": -1, "xmax": 1, "label": "margin"},
            vlines={"x": 0},
            show_legend=True,
        )
        # the header rows name the groups, so they take no entries
        self.assertEqual(self.labels(figure), ["margin"])

    def test_raincloud_adds_references(self):
        from datachart.charts import RaincloudPlot

        data = [{"label": g, "value": float(v)} for g in "AB" for v in range(6)]
        figure = RaincloudPlot(
            data=data,
            hlines={"y": 2, "label": "target"},
            hspans={"ymin": 1, "ymax": 3, "label": "range"},
            show_legend=True,
        )
        labels = self.labels(figure)
        self.assertEqual(labels[:2], ["A", "B"])
        self.assertIn("target", labels)
        self.assertIn("range", labels)

    def test_hexbin_takes_legend_settings(self):
        from datachart.charts import HexbinChart

        figure = HexbinChart(
            data={"x": [0, 1, 2, 3], "y": [1, 0, 2, 3]},
            hlines={"y": 1.5, "label": "cut"},
            show_legend=True,
            legend={"title": "Refs"},
        )
        legend = legend_of(figure)
        self.assertEqual([t.get_text() for t in legend.get_texts()], ["cut"])
        self.assertEqual(legend.get_title().get_text(), "Refs")

    def test_composed_entries_keep_their_axis_suffix(self):
        from datachart.charts import RaincloudPlot

        data = [{"label": g, "value": float(v)} for g in "AB" for v in range(6)]
        rain = RaincloudPlot(data=data, show_legend=True)
        line = LineChart(data=LINES[0], subtitle="L")
        figure = Panel(
            [{"figure": rain}, {"figure": line, "y_axis": "right"}], show_legend=True
        )
        labels = self.labels(figure)
        self.assertEqual(labels[:2], ["A", "B"])
        self.assertIn("L (R)", labels)


SCATTERS = [[{"x": i, "y": k * i} for i in range(6)] for k in (1, 2, 3)]


def legend_labels(figure):
    return [t.get_text() for t in legend_of(figure).get_texts()]


def handle_color(handle):
    """The color a legend handle draws in, as an RGB hex string."""
    colors = (
        handle.get_facecolor()
        if hasattr(handle, "get_facecolor")
        else handle.get_color()
    )
    color = colors[0] if len(getattr(colors, "shape", ())) == 2 else colors
    return matplotlib.colors.to_hex(color)


class TestShowMuted(unittest.TestCase):
    """Muted series opt into the legend, drawn muted and listed last (ADR 0104)."""

    def tearDown(self):
        config.set_theme(THEME.DEFAULT)
        plt.close("all")

    def scatter(self, **kwargs):
        from datachart.charts import ScatterChart

        return ScatterChart(
            SCATTERS,
            subtitle=["slow A", "fast", "slow B"],
            emphasis=["background", "highlight", "background"],
            show_legend=True,
            **kwargs,
        )

    def test_muted_series_stay_out_by_default(self):
        self.assertEqual(legend_labels(self.scatter()), ["fast"])

    def test_show_muted_lists_muted_series_last(self):
        figure = self.scatter(legend={"show_muted": True})
        self.assertEqual(legend_labels(figure), ["fast", "slow A", "slow B"])

    def test_muted_entry_draws_in_the_muted_color(self):
        legend = legend_of(self.scatter(legend={"show_muted": True}))
        muted = matplotlib.colors.to_hex(config["muted_color"])
        handles = legend.legend_handles
        self.assertNotEqual(handle_color(handles[0]), muted)
        self.assertEqual([handle_color(h) for h in handles[1:]], [muted, muted])

    def test_theme_attribute_turns_the_entries_on(self):
        config.update({"plot_legend_show_muted": True})
        self.assertEqual(legend_labels(self.scatter()), ["fast", "slow A", "slow B"])

    def test_setting_beats_the_theme_attribute(self):
        config.update({"plot_legend_show_muted": True})
        figure = self.scatter(legend={"show_muted": False})
        self.assertEqual(legend_labels(figure), ["fast"])

    def test_panel_outer_setting_decides(self):
        context = LineChart(LINES[0], subtitle="context")
        main = LineChart(LINES[1], subtitle="main", legend={"show_muted": False})
        figure = Panel(
            [{"figure": context, "emphasis": "background"}, {"figure": main}],
            show_legend=True,
            legend={"show_muted": True},
        )
        self.assertEqual(legend_labels(figure), ["main", "context"])

    def test_per_record_emphasis_adds_no_entry(self):
        bars = [dict(record) for record in BARS]
        bars[0]["emphasis"] = "background"
        figure = BarChart(
            bars, subtitle="sales", show_legend=True, legend={"show_muted": True}
        )
        self.assertEqual(legend_labels(figure), ["sales"])

    def test_group_fronts_key_a_muted_series(self):
        from datachart.charts import DumbbellChart, ForestChart, SwarmPlot

        swarm = [{"label": g, "value": float(v)} for g in "AB" for v in range(4)]
        dumbbell = [{"label": g, "start": 1.0, "end": 3.0} for g in "AB"]
        forest = [{"label": g, "estimate": 0.0, "low": -1.0, "high": 1.0} for g in "AB"]
        for front, data in [
            (SwarmPlot, swarm),
            (DumbbellChart, dumbbell),
            (ForestChart, forest),
        ]:
            with self.subTest(front=front.__name__):
                figure = front(
                    [data, data],
                    subtitle=["ctx", "main"],
                    emphasis=["background", None],
                    show_legend=True,
                    legend={"show_muted": True},
                )
                labels = legend_labels(figure)
                self.assertEqual(labels[-1], "ctx", labels)
                self.assertNotIn("ctx", labels[:-1])

    def test_panel_keys_a_muted_box_or_violin(self):
        from datachart.charts import BoxPlot, SwarmPlot, ViolinPlot

        data = [{"label": g, "value": float(v)} for g in "AB" for v in range(6)]
        for front in (BoxPlot, ViolinPlot):
            with self.subTest(front=front.__name__):
                figure = Panel(
                    [
                        {
                            "figure": front(data, subtitle="ctx"),
                            "emphasis": "background",
                        },
                        {"figure": SwarmPlot(data, subtitle="main")},
                    ],
                    show_legend=True,
                    legend={"show_muted": True},
                )
                self.assertEqual(legend_labels(figure), ["main", "ctx"])

    def test_partly_muted_series_stays_out_with_the_key_off(self):
        from datachart.charts import ScatterChart

        context = [{"x": i, "y": i, "size": 1.0} for i in range(4)]
        # the only unmuted record draws nothing, so every drawn point is muted
        context[0].update(emphasis="highlight", size=None)
        main = [{"x": i, "y": 2 * i, "size": 1.0} for i in range(4)]
        figure = ScatterChart(
            [context, main],
            subtitle=["ctx", "main"],
            emphasis=["background", None],
            size="size",
            show_legend=True,
        )
        self.assertEqual(legend_labels(figure), ["main"])

    def muted_line(self, **kwargs):
        return LineChart(
            LINES,
            subtitle=["context", "main"],
            emphasis=["background", None],
            show_legend=True,
            **kwargs,
        )

    def test_grid_value_decides_for_every_cell(self):
        figure = Grid([[self.muted_line(), None]], legend={"show_muted": True})
        self.assertEqual(legend_labels(figure), ["main", "context"])

    def test_grid_without_the_key_keeps_the_cell_setting(self):
        source = self.muted_line(legend={"show_muted": True})
        figure = Grid([[source, None]])
        self.assertEqual(legend_labels(figure), ["main", "context"])

    def test_grid_legend_lists_muted_entries_last(self):
        first = LineChart(LINES[0], subtitle="context")
        second = LineChart(LINES[1], subtitle="main")
        muted = Panel([{"figure": first, "emphasis": "background"}])
        figure = Grid([[muted, second]], show_legend=True, legend={"show_muted": True})
        self.assertEqual(legend_labels(figure), ["main", "context"])

    def test_grid_keys_a_label_in_colour_when_any_cell_does(self):
        cells = [
            LineChart(
                LINES,
                subtitle=["a", "b"],
                emphasis=roles,
                legend={"show_muted": True},
            )
            for roles in (["highlight", "background"], ["background", "highlight"])
        ]
        figure = Grid([cells], show_legend=True)
        muted = matplotlib.colors.to_hex(config["muted_color"])
        legend = legend_of(figure)
        self.assertEqual(legend_labels(figure), ["a", "b"])
        self.assertNotIn(muted, [handle_color(h) for h in legend.legend_handles])
