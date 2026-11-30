"""Tests for reference bands (ADR 0036): `vspans` / `hspans` on the reference-line seam."""

import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.collections import PolyCollection
from matplotlib.artist import Artist

from datachart import typings
from datachart.charts import (
    BarChart,
    BoxPlot,
    ForestChart,
    ContourChart,
    HexbinChart,
    Histogram,
    LineChart,
    PyramidChart,
    RadialChart,
    RaincloudPlot,
    ScatterChart,
    StackedAreaChart,
    SwarmPlot,
    ViolinPlot,
)
from datachart.config import config
from datachart import themes
from datachart.utils import Grid, Panel
from datachart.utils._internal.config_helpers import get_hspan_style, get_vspan_style

LINE = [{"x": i, "y": i * 2} for i in range(6)]
BAR = [{"label": c, "y": v} for c, v in zip("ABCD", [3, 5, 4, 6])]
WIND = [{"label": d, "y": v} for d, v in zip(["N", "E", "S", "W"], [3, 5, 4, 6])]
SPAN_KEYS = ("color", "alpha", "hatch", "edge_color", "edge_width", "zorder")
PREDEFINED_THEMES = {
    name: getattr(themes, name) for name in themes.__all__ if name.endswith("_THEME")
}


def hatch_color(patch):
    """The resolved hatch color; matplotlib < 3.10 has no public accessor."""

    getter = getattr(patch, "get_hatchcolor", None)
    return getter() if getter else patch._hatch_color


def band_patches(ax):
    """The band patches of an axes: spans ride the blended axis transforms."""

    spans = (
        ax.get_xaxis_transform(which="grid"),
        ax.get_yaxis_transform(which="grid"),
    )

    def is_band(patch):
        transform = Artist.get_transform(patch)
        # a twin figure's band spans the host frame but is measured on the twin
        return transform in spans or ax.transAxes in (
            getattr(transform, "_x", None),
            getattr(transform, "_y", None),
        )

    return [p for p in ax.patches if is_band(p)]


class TestTypingsAndThemes(unittest.TestCase):
    def test_typings_exported(self):
        for name in (
            "VSpanSettingAttrs",
            "HSpanSettingAttrs",
            "VSpanStyleAttrs",
            "HSpanStyleAttrs",
        ):
            self.assertTrue(hasattr(typings, name))
        self.assertEqual(
            set(typings.VSpanSettingAttrs.__annotations__),
            {"xmin", "xmax", "style", "label"},
        )
        self.assertEqual(
            set(typings.HSpanSettingAttrs.__annotations__),
            {"ymin", "ymax", "style", "label"},
        )

    def test_theme_keys_in_every_theme(self):
        for theme_name, theme in PREDEFINED_THEMES.items():
            for side in ("vspan", "hspan"):
                for key in SPAN_KEYS:
                    self.assertIn(f"plot_{side}_{key}", theme, theme_name)

    def test_base_defaults(self):
        config.reset()
        self.assertIsNone(config["plot_vspan_color"])
        self.assertEqual(config["plot_vspan_alpha"], 0.25)
        self.assertEqual(config["plot_vspan_zorder"], 1.75)
        self.assertEqual(config["plot_hspan_zorder"], 1.75)


class TestStyleResolvers(unittest.TestCase):
    def tearDown(self):
        config.reset()

    def test_defaults(self):
        style = get_vspan_style({})
        self.assertNotIn("facecolor", style)
        self.assertEqual(style["alpha"], 0.25)
        self.assertEqual(style["zorder"], 1.75)
        self.assertNotIn("hatch", style)
        self.assertNotIn("edgecolor", style)

    def test_overrides(self):
        style = get_hspan_style(
            {
                "plot_hspan_color": "#FF0000",
                "plot_hspan_hatch": "//",
                "plot_hspan_edge_color": "#000000",
                "plot_hspan_edge_width": 2,
                "plot_hspan_zorder": 5,
            }
        )
        self.assertEqual(style["facecolor"], "#FF0000")
        self.assertEqual(style["hatch"], "//")
        self.assertEqual(style["edgecolor"], "#000000")
        self.assertEqual(style["linewidth"], 2)
        self.assertEqual(style["zorder"], 5)


class TestBounds(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_neither_bound_raises(self):
        with pytest.raises(ValueError, match="xmin"):
            LineChart(data=LINE, vspans={"label": "x"})
        with pytest.raises(ValueError, match="ymin"):
            LineChart(data=LINE, hspans={})

    def test_open_upper_bound_runs_to_axis_limit(self):
        figure = LineChart(data=LINE, vspans={"xmin": 2})
        ax = figure.axes[0]
        (band,) = band_patches(ax)
        self.assertEqual(band.get_x(), 2)
        self.assertAlmostEqual(band.get_x() + band.get_width(), ax.get_xlim()[1])

    def test_open_lower_bound_runs_to_axis_limit(self):
        figure = LineChart(data=LINE, hspans={"ymax": 4})
        ax = figure.axes[0]
        (band,) = band_patches(ax)
        self.assertAlmostEqual(band.get_y(), ax.get_ylim()[0])
        self.assertAlmostEqual(band.get_y() + band.get_height(), 4)

    def test_closed_band(self):
        figure = LineChart(data=LINE, vspans={"xmin": 1, "xmax": 3})
        (band,) = band_patches(figure.axes[0])
        self.assertEqual((band.get_x(), band.get_width()), (1, 2))

    def test_list_of_bands(self):
        figure = LineChart(
            data=LINE,
            vspans=[{"xmin": 1, "xmax": 2}, {"xmin": 3, "xmax": 4}],
            hspans={"ymin": 2, "ymax": 4},
        )
        self.assertEqual(len(band_patches(figure.axes[0])), 3)


class TestStacking(unittest.TestCase):
    def tearDown(self):
        config.reset()
        plt.close("all")

    def test_default_zorder_between_grid_and_marks(self):
        figure = LineChart(data=LINE, vspans={"xmin": 1, "xmax": 3}, show_grid="both")
        ax = figure.axes[0]
        (band,) = band_patches(ax)
        self.assertEqual(band.get_zorder(), 1.75)
        self.assertLess(ax.xaxis.get_zorder(), band.get_zorder())
        self.assertLess(band.get_zorder(), ax.lines[0].get_zorder())

    def test_reference_line_above_marks_and_bands(self):
        figure = LineChart(
            data=LINE,
            vspans={"xmin": 1, "xmax": 3},
            hlines={"y": 2, "label": "ref"},
        )
        ax = figure.axes[0]
        (band,) = band_patches(ax)
        (line,) = [c for c in ax.collections if c.get_label() == "ref"]
        self.assertGreater(line.get_zorder(), ax.lines[0].get_zorder())
        self.assertGreater(line.get_zorder(), band.get_zorder())
        # annotations stay on top of reference lines
        self.assertLess(line.get_zorder(), 5)

    def test_reference_line_above_standalone_marks(self):
        figure = ScatterChart(data=LINE, vlines={"x": 2, "label": "ref"})
        ax = figure.axes[0]
        (line,) = [c for c in ax.collections if c.get_label() == "ref"]
        points = [c for c in ax.collections if c is not line]
        self.assertGreater(line.get_zorder(), max(p.get_zorder() for p in points))

    def test_theme_zorder_moves_band(self):
        config.update({"plot_hspan_zorder": 10})
        figure = LineChart(
            data=LINE, hspans={"ymin": 1, "ymax": 3}, hlines={"y": 2, "label": "ref"}
        )
        ax = figure.axes[0]
        (band,) = band_patches(ax)
        self.assertEqual(band.get_zorder(), 10)
        (line,) = [c for c in ax.collections if c.get_label() == "ref"]
        self.assertLess(line.get_zorder(), band.get_zorder())

    def test_default_color_is_muted_grey(self):
        figure = LineChart(data=LINE, vspans={"xmin": 1, "xmax": 3})
        (band,) = band_patches(figure.axes[0])
        self.assertEqual(
            band.get_facecolor(),
            matplotlib.colors.to_rgba(config["muted_color"], 0.25),
        )

    def test_hatch_draws_in_edge_color(self):
        figure = LineChart(
            data=LINE,
            vspans={
                "xmin": 1,
                "xmax": 3,
                "style": {"plot_vspan_hatch": "//", "plot_vspan_edge_color": "#123456"},
            },
        )
        (band,) = band_patches(figure.axes[0])
        self.assertEqual(band.get_hatch(), "//")
        self.assertEqual(hatch_color(band), matplotlib.colors.to_rgba("#123456", 0.25))

    def test_hatch_without_edge_draws_in_fill_color(self):
        figure = LineChart(
            data=LINE,
            vspans={"xmin": 1, "xmax": 3, "style": {"plot_vspan_hatch": "//"}},
        )
        (band,) = band_patches(figure.axes[0])
        self.assertEqual(hatch_color(band), band.get_facecolor())


class TestLegend(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_label_adds_one_entry(self):
        figure = LineChart(
            data=LINE, vspans={"xmin": 1, "xmax": 3, "label": "band"}, show_legend=True
        )
        legend = figure.axes[0].get_legend()
        self.assertEqual([t.get_text() for t in legend.get_texts()], ["band"])

    def test_no_label_adds_no_entry(self):
        figure = LineChart(
            data=LINE,
            subtitle="series",
            vspans={"xmin": 1, "xmax": 3},
            show_legend=True,
        )
        legend = figure.axes[0].get_legend()
        self.assertEqual([t.get_text() for t in legend.get_texts()], ["series"])


class TestFronts(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_every_reference_line_front_accepts_bands(self):
        span = {"vspans": {"xmin": 0, "xmax": 1}, "hspans": {"ymin": 0, "ymax": 1}}
        rng = np.random.RandomState(0)
        sample = [{"x": float(v)} for v in rng.randn(30)]
        boxes = [{"label": c, "value": float(v)} for c, v in zip("AABB", rng.randn(4))]
        scat = [{"x": i, "y": i} for i in range(5)]
        grid = {
            "x": [0, 1, 2],
            "y": [0, 1, 2],
            "z": [[0, 1, 2], [1, 2, 3], [2, 3, 4]],
        }
        pyramid = [[{"label": c, "y": v} for c, v in zip("AB", [1, 2])]] * 2
        calls = [
            (LineChart, LINE),
            (BarChart, BAR),
            (Histogram, sample),
            (ScatterChart, scat),
            (BoxPlot, boxes),
            (SwarmPlot, boxes),
            (ViolinPlot, boxes),
            (RaincloudPlot, boxes),
            (HexbinChart, {"x": [0, 1, 2, 3], "y": [1, 0, 2, 3]}),
            (PyramidChart, pyramid),
            (StackedAreaChart, [LINE, LINE]),
            (ContourChart, grid),
            (ForestChart, [{"label": "A", "estimate": 0.5, "low": 0, "high": 1}]),
        ]
        for front, data in calls:
            figure = front(data=data, **span)
            ax = figure.axes[0]
            self.assertGreaterEqual(len(band_patches(ax)), 2, front.__name__)

    def test_shared_band_draws_once_per_panel(self):
        figure = LineChart(
            data=[LINE, LINE],
            vspans={"xmin": 1, "xmax": 2, "label": "band"},
            show_legend=True,
        )
        ax = figure.axes[0]
        self.assertEqual(len(band_patches(ax)), 1)
        self.assertEqual(
            [t.get_text() for t in ax.get_legend().get_texts()].count("band"), 1
        )

    def test_subplots_take_per_chart_bands(self):
        figure = LineChart(
            data=[LINE, LINE],
            subplots=True,
            vspans=[{"xmin": 1, "xmax": 2}, None],
        )
        self.assertEqual(len(band_patches(figure.axes[0])), 1)
        self.assertEqual(len(band_patches(figure.axes[1])), 0)


class TestRadial(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_reference_lines_still_raise(self):
        with pytest.raises(ValueError, match="vlines"):
            RadialChart(data=WIND, vlines={"x": 1})
        with pytest.raises(ValueError, match="hlines"):
            RadialChart(data=WIND, hlines={"y": 1})

    def test_wedge_spans_theta_over_full_radius(self):
        figure = RadialChart(data=WIND, vspans={"xmin": 0, "xmax": 90})
        ax = figure.axes[0]
        (wedge,) = [c for c in ax.collections if isinstance(c, PolyCollection)]
        verts = wedge.get_paths()[0].vertices
        theta, r = verts[:, 0], verts[:, 1]
        self.assertAlmostEqual(theta.min(), 0)
        self.assertAlmostEqual(theta.max(), np.pi / 2)
        rmin, rmax = ax.get_ylim()
        self.assertAlmostEqual(r.min(), rmin)
        self.assertAlmostEqual(r.max(), rmax)

    def test_annulus_spans_full_circle_between_radii(self):
        figure = RadialChart(data=WIND, hspans={"ymin": 2, "ymax": 4})
        ax = figure.axes[0]
        (ring,) = [c for c in ax.collections if isinstance(c, PolyCollection)]
        verts = ring.get_paths()[0].vertices
        theta, r = verts[:, 0], verts[:, 1]
        self.assertAlmostEqual(theta.min(), 0)
        self.assertAlmostEqual(theta.max(), 2 * np.pi)
        self.assertAlmostEqual(r.min(), 2)
        self.assertAlmostEqual(r.max(), 4)

    def test_radial_half_open_bounds(self):
        figure = RadialChart(data=WIND, vspans={"xmin": 270}, hspans={"ymax": 2})
        ax = figure.axes[0]
        wedge, ring = [c for c in ax.collections if isinstance(c, PolyCollection)]
        self.assertAlmostEqual(wedge.get_paths()[0].vertices[:, 0].max(), 2 * np.pi)
        self.assertAlmostEqual(
            ring.get_paths()[0].vertices[:, 1].min(), ax.get_ylim()[0]
        )

    def test_radial_label_in_legend(self):
        figure = RadialChart(
            data=WIND,
            vspans={"xmin": 0, "xmax": 90, "label": "wedge"},
            show_legend=True,
        )
        legend = figure.axes[0].get_legend()
        self.assertIn("wedge", [t.get_text() for t in legend.get_texts()])


class TestComposition(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_panel_keeps_bands(self):
        banded = LineChart(data=LINE, vspans={"xmin": 1, "xmax": 3, "label": "band"})
        other = BarChart(data=BAR, hspans={"ymin": 1, "ymax": 2})
        figure = Panel([banded, other], show_legend=True)
        ax = figure.axes[0]
        bands = band_patches(ax)
        self.assertEqual(len(bands), 2)
        self.assertIn("band", [p.get_label() for p in bands])

    def test_grid_keeps_bands(self):
        banded = LineChart(data=LINE, vspans={"xmin": 1, "xmax": 3})
        figure = Grid([banded, LineChart(data=LINE)])
        counts = [len(band_patches(ax)) for ax in figure.axes]
        self.assertEqual(counts, [1, 0])

    def test_radial_in_grid_keeps_wedge(self):
        wedge = RadialChart(data=WIND, vspans={"xmin": 0, "xmax": 90})
        figure = Grid([wedge, LineChart(data=LINE)])
        polar_ax = [ax for ax in figure.axes if ax.name == "polar"][0]
        self.assertEqual(
            len([c for c in polar_ax.collections if isinstance(c, PolyCollection)]), 1
        )


class TestRightAxisReferences(unittest.TestCase):
    """A right-axis figure's references read the right axis (issue #176)."""

    def tearDown(self):
        plt.close("all")

    def _panel(self):
        left = LineChart(data=LINE)
        right = LineChart(
            data=[{"x": i, "y": 100 + i * 50} for i in range(6)],
            hlines={"y": 200, "label": "target"},
            hspans={"ymin": 150, "ymax": 250, "label": "band"},
        )
        fig = Panel(
            [{"figure": left, "y_axis": "left"}, {"figure": right, "y_axis": "right"}]
        )
        fig.canvas.draw()
        return fig

    def test_hline_draws_on_right_axis(self):
        fig = self._panel()
        ax_right = fig.axes[1]
        segments = [c for c in ax_right.collections if c.get_label() == "target"]
        self.assertEqual(len(segments), 1)
        y0, y1 = segments[0].get_segments()[0][:, 1]
        self.assertEqual((y0, y1), (200, 200))

    def test_hspan_sits_at_right_axis_height(self):
        fig = self._panel()
        ax, ax_right = fig.axes[0], fig.axes[1]
        (band,) = [p for p in ax.patches if p.get_label() == "band"]
        extents = band.get_window_extent()
        lo = ax_right.transData.transform((0, 150))[1]
        hi = ax_right.transData.transform((0, 250))[1]
        self.assertAlmostEqual(extents.y0, lo, places=3)
        self.assertAlmostEqual(extents.y1, hi, places=3)
