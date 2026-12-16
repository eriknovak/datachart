"""Tiny markers drop their theme edge; a highlight edge always stays."""

import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from datachart.charts import (
    DumbbellChart,
    ForestChart,
    NetworkChart,
    RadialChart,
    ScatterChart,
    SwarmPlot,
)
from datachart.config import config
from datachart.constants import EMPHASIS, RADIAL_TYPE, THEME
from datachart.utils._internal.layers import (
    HOLLOW_MARKER_EDGE_WIDTH,
    MARKER_EDGE_MAX_SHARE,
    RAINCLOUD_RAIN_SIZE,
    _marker_edge_widths,
)
from matplotlib.colors import to_rgba

POINTS = [{"x": i, "y": i} for i in range(4)]
GROUPS = [{"label": "a", "value": float(i)} for i in range(4)]
SPOKES = [{"label": str(i), "y": i + 1} for i in range(4)]
EDGE = config["plot_scatter_edge_width"]
# the largest area whose diameter is too small for the default stroke
TINY = (EDGE / MARKER_EDGE_MAX_SHARE) ** 2 * 0.9


def _points(ax):
    return [c for c in ax.collections if len(c.get_offsets())]


class TestMarkerEdgeWidths(unittest.TestCase):
    def tearDown(self):
        plt.close("all")
        config.reset()

    def test_helper_scalar_and_per_marker(self):
        self.assertEqual(_marker_edge_widths(0.5, 36), 0.5)
        self.assertEqual(_marker_edge_widths(0.5, TINY), 0.0)
        self.assertIsNone(_marker_edge_widths(None, 36))
        np.testing.assert_array_equal(
            _marker_edge_widths(0.5, np.array([36.0, TINY])), [0.5, 0.0]
        )

    def test_default_sizes_keep_their_edge(self):
        for fig in (ScatterChart(POINTS), SwarmPlot(GROUPS)):
            widths = _points(fig.axes[0])[0].get_linewidths()
            self.assertTrue(all(w > 0 for w in widths))

    def test_tiny_scatter_drops_its_edge(self):
        fig = ScatterChart(POINTS, style={"plot_scatter_size": TINY})
        self.assertEqual(list(_points(fig.axes[0])[0].get_linewidths()), [0.0])

    def test_bubble_sizes_drop_the_edge_per_point(self):
        data = [dict(p, size=p["x"]) for p in POINTS]
        fig = ScatterChart(data, size="size", size_range=(TINY, 400))
        collection = _points(fig.axes[0])[0]
        widths = dict(
            zip(collection.get_offsets()[:, 0].tolist(), collection.get_linewidths())
        )
        self.assertEqual(widths[0.0], 0.0)
        self.assertEqual(widths[3.0], EDGE)

    def test_tiny_swarm_drops_its_edge(self):
        fig = SwarmPlot(GROUPS, style={"plot_swarm_size": TINY})
        self.assertEqual(list(_points(fig.axes[0])[0].get_linewidths()), [0.0])

    def test_tiny_radial_drops_its_edge(self):
        fig = RadialChart(
            SPOKES, mark=RADIAL_TYPE.SCATTER, style={"plot_scatter_size": TINY}
        )
        self.assertEqual(list(_points(fig.axes[0])[0].get_linewidths()), [0.0])

    def test_highlight_keeps_its_edge(self):
        fig = ScatterChart(
            POINTS, emphasis=EMPHASIS.HIGHLIGHT, style={"plot_scatter_size": TINY}
        )
        self.assertGreater(_points(fig.axes[0])[0].get_linewidths()[0], 0)

    def test_network_nodes_drop_the_edge_per_node(self):
        fig = NetworkChart(
            {
                "nodes": [{"id": "a", "size": 1}, {"id": "b", "size": 100}],
                "edges": [{"source": "a", "target": "b"}],
            },
            style={"plot_network_node_size_min": TINY},
        )
        nodes = [c for c in fig.axes[0].collections if c.get_gid() == "nodes"][0]
        small, large = nodes.get_linewidths()
        self.assertEqual(small, 0.0)
        self.assertEqual(large, config["plot_network_node_edge_width"])


def _pair(role) -> dict:
    """One chart per marker front: a mark with `role` beside a highlighted one."""

    roles = {"a": role, "b": EMPHASIS.HIGHLIGHT}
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


def _outlined(ax) -> list:
    """The axes' filled marker collections outlined in the theme's text color."""

    edge = to_rgba(config["font_general_color"])[:3]
    return [
        c
        for c in _points(ax)
        if len(c.get_facecolors())
        and len(c.get_edgecolors())
        and np.allclose(c.get_edgecolors()[0][:3], edge)
        and c.get_linewidths()[0] > 0
    ]


class TestHighlightOutline(unittest.TestCase):
    """A highlighted marker is outlined unless every other mark is muted."""

    def tearDown(self):
        plt.close("all")
        config.reset()

    def test_no_outline_beside_muted_marks(self):
        for name, figure in _pair(EMPHASIS.BACKGROUND).items():
            with self.subTest(front=name):
                self.assertEqual(_outlined(figure.axes[0]), [])

    def test_outline_beside_unset_marks(self):
        for name, figure in _pair(None).items():
            with self.subTest(front=name):
                self.assertTrue(_outlined(figure.axes[0]))

    def test_outline_shows_in_a_theme_that_draws_marks_edgeless(self):
        config.set_theme(THEME.MATERIAL)
        for name, figure in _pair(None).items():
            with self.subTest(front=name):
                self.assertTrue(_outlined(figure.axes[0]))

    def test_unfilled_marker_takes_a_wider_stroke(self):
        figure = ScatterChart(
            [POINTS, POINTS],
            emphasis=[None, EMPHASIS.HIGHLIGHT],
            style={"plot_scatter_marker": "x"},
        )
        plain, highlighted = _points(figure.axes[0])
        self.assertGreater(highlighted.get_linewidths()[0], plain.get_linewidths()[0])


class TestUnfilledMarkers(unittest.TestCase):
    """An unfilled marker is all stroke: it draws in the series color."""

    def tearDown(self):
        plt.close("all")
        config.reset()

    def _assert_stroked(self, collection, color):
        widths = collection.get_linewidths()
        self.assertTrue(all(w >= HOLLOW_MARKER_EDGE_WIDTH for w in widths))
        np.testing.assert_allclose(
            collection.get_edgecolors()[0][:3], to_rgba(color)[:3]
        )

    def test_swarm_x_marker_at_rain_size_is_stroked(self):
        fig = SwarmPlot(
            GROUPS,
            style={
                "plot_swarm_marker": "x",
                "plot_swarm_size": RAINCLOUD_RAIN_SIZE,
                "plot_swarm_color": "#ff0000",
            },
        )
        self._assert_stroked(_points(fig.axes[0])[0], "#ff0000")

    def test_swarm_x_marker_takes_the_cycle_color(self):
        filled = _points(SwarmPlot(GROUPS).axes[0])[0].get_facecolors()[0]
        fig = SwarmPlot(GROUPS, style={"plot_swarm_marker": "x"})
        self._assert_stroked(_points(fig.axes[0])[0], filled)

    def test_scatter_plus_marker_is_stroked(self):
        fig = ScatterChart(
            POINTS,
            style={
                "plot_scatter_marker": "+",
                "plot_scatter_size": TINY,
                "plot_scatter_color": "#00ff00",
            },
        )
        self._assert_stroked(_points(fig.axes[0])[0], "#00ff00")

    def test_filled_marker_keeps_its_theme_edge_color(self):
        fig = SwarmPlot(GROUPS, style={"plot_swarm_edge_color": "#0000ff"})
        np.testing.assert_allclose(
            _points(fig.axes[0])[0].get_edgecolors()[0][:3], to_rgba("#0000ff")[:3]
        )


if __name__ == "__main__":
    unittest.main()
