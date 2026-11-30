"""Tests for the basemap chart: features, geometry, draw order, composition,
and the geographic aspect every chart takes."""

import io
import json
import math
import os
import tempfile
import unittest
import warnings
from datetime import date
from unittest import mock

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import PathPatch

from datachart.charts import (
    BarChart,
    BasemapChart,
    BoxPlot,
    ContourChart,
    DumbbellChart,
    ForestChart,
    Histogram,
    HexbinChart,
    ImageChart,
    LineChart,
    ParallelCoords,
    RidgelinePlot,
    ScatterChart,
    SwarmPlot,
    ViolinPlot,
)
from datachart.config import config
from datachart.constants import (
    ASPECT_RATIO,
    BASEMAP_FEATURE,
    BASEMAP_RESOLUTION,
    DRAW_POSITION,
    THEME,
)
from datachart.utils import Grid, Panel
from datachart.utils._internal import basemap
from datachart.utils._internal.basemap import (
    load_basemap,
    load_country_codes,
    load_outlines,
)
from datachart.utils._internal.layers import DRAW_ZORDER
from datachart.utils._internal.validate import BASEMAP_RESOLUTIONS

# a square island with a square lake, and a line across it
ISLAND = {
    "lon": [0, 4, 4, 0, np.nan, 1, 1, 2, 2],
    "lat": [0, 0, 4, 4, np.nan, 1, 2, 2, 1],
    "feature": "land",
}
ROAD = {"lon": [0, 4], "lat": [2, 2], "feature": "coastline"}


def points():
    return [{"x": 20.0, "y": 38.0}, {"x": 30.0, "y": 40.0}]


def lines(figure):
    return [c for c in figure.axes[0].collections if isinstance(c, LineCollection)]


def fills(figure):
    return [p for p in figure.axes[0].patches if isinstance(p, PathPatch)]


def countries(figure):
    (collection,) = [
        c for c in figure.axes[0].collections if isinstance(c, PatchCollection)
    ]
    return collection


def pixel(figure, x, y):
    """The RGB color drawn at data point (x, y), from 0 to 1."""

    figure.canvas.draw()
    pixels = np.asarray(figure.canvas.buffer_rgba())
    px, py = figure.axes[0].transData.transform((x, y))
    return pixels[int(pixels.shape[0] - py), int(px), :3] / 255


EU = (
    "AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX "
    "MLT NLD POL PRT ROU SVK SVN ESP SWE"
).split()


class TestNaturalEarthData(unittest.TestCase):
    def test_every_feature_loads_as_lon_lat_rows(self):
        for feature in ("coastline", "land", "borders", "lakes"):
            outlines = load_basemap(feature)
            self.assertEqual(outlines.ndim, 2)
            self.assertEqual(outlines.shape[1], 2)
            finite = outlines[np.isfinite(outlines).all(axis=1)]
            self.assertTrue((np.abs(finite[:, 0]) <= 180).all())
            self.assertTrue((np.abs(finite[:, 1]) <= 90).all())
            # several outlines, separated by NaN rows
            self.assertGreater(np.isnan(outlines[:, 0]).sum(), 1)


# a GeoJSON coastline of two lines, standing in for a Natural Earth download
COAST_JSON = json.dumps(
    {
        "type": "FeatureCollection",
        "features": [
            {"geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}},
            {
                "geometry": {
                    "type": "MultiLineString",
                    "coordinates": [[[2, 2], [3, 3]], [[4, 4], [5, 5]]],
                }
            },
        ],
    }
).encode()


class TestCountries(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_codes_label_every_ring(self):
        codes = load_country_codes()
        rows = load_basemap("countries")
        rings = np.isnan(rows[:, 0]).sum() + 1
        self.assertEqual(len(codes), rings)
        self.assertIn("SVN", codes)
        # Natural Earth's ISO code is -99 for France; the admin code is not
        self.assertIn("FRA", codes)

    def test_countries_fill_in_the_land_color(self):
        collection = countries(BasemapChart("countries"))
        land = matplotlib.colors.to_rgba(config["plot_basemap_land_color"])
        faces = collection.get_facecolors()
        self.assertEqual(len(faces), len(set(load_country_codes())))
        np.testing.assert_allclose(faces, np.tile(land, (len(faces), 1)))

    def test_highlight_colors_the_listed_countries(self):
        figure = BasemapChart(
            [BASEMAP_FEATURE.COUNTRIES, BASEMAP_FEATURE.BORDERS],
            highlight=["svn", "AUT"],
            xmin=5,
            xmax=25,
            ymin=40,
            ymax=52,
        )
        highlight = matplotlib.colors.to_rgb(config["plot_basemap_highlight_color"])
        land = matplotlib.colors.to_rgb(config["plot_basemap_land_color"])
        # Ljubljana and Vienna against Zagreb and Munich
        for lon, lat, color in (
            (14.5, 46.05, highlight),
            (16.2, 48.1, highlight),
            (16.0, 45.6, land),
            (11.6, 48.1, land),
        ):
            np.testing.assert_allclose(pixel(figure, lon, lat), color, atol=0.03)

    def test_highlight_edge_is_off_by_default(self):
        figure = BasemapChart("countries", highlight=["SVN"])
        collections = [
            c for c in figure.axes[0].collections if isinstance(c, PatchCollection)
        ]
        self.assertEqual(len(collections), 1)

    def test_highlight_edge_outlines_the_picked_countries_on_top(self):
        with self.assertWarnsRegex(UserWarning, "MLT"):
            figure = BasemapChart(
                [BASEMAP_FEATURE.COUNTRIES, BASEMAP_FEATURE.BORDERS],
                highlight=["SVN", "AUT", "MLT"],
                style={
                    "plot_basemap_highlight_edge_color": "#000000",
                    "plot_basemap_highlight_edge_width": 1.5,
                },
            )
        ax = figure.axes[0]
        fills_, edges = [c for c in ax.collections if isinstance(c, PatchCollection)]
        # Malta is not drawn at 1:110m, so two outlines
        self.assertEqual(len(edges.get_paths()), 2)
        self.assertEqual(len(edges.get_facecolors()), 0)
        np.testing.assert_allclose(edges.get_edgecolors()[0], (0, 0, 0, 1))
        self.assertEqual(edges.get_linewidths()[0], 1.5)
        # drawn after the borders, so the grey lines never cross it
        self.assertGreater(
            ax.collections.index(edges),
            ax.collections.index(lines(figure)[0]),
        )

    def test_an_enclave_is_not_cancelled_by_its_host(self):
        figure = BasemapChart(
            "countries", highlight="LSO", xmin=24, xmax=32, ymin=-32, ymax=-26
        )
        highlight = matplotlib.colors.to_rgb(config["plot_basemap_highlight_color"])
        land = matplotlib.colors.to_rgb(config["plot_basemap_land_color"])
        np.testing.assert_allclose(pixel(figure, 28.3, -29.5), highlight, atol=0.03)
        np.testing.assert_allclose(pixel(figure, 25.5, -28.0), land, atol=0.03)

    def test_a_code_missing_at_the_scale_warns(self):
        with self.assertWarnsRegex(UserWarning, "MLT"):
            BasemapChart("countries", highlight=EU)

    def test_known_codes_do_not_warn(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            BasemapChart("countries", highlight=["SVN", "FRA"])

    def test_highlight_needs_the_countries_feature(self):
        with self.assertRaisesRegex(ValueError, "countries"):
            BasemapChart(highlight=["SVN"])

    def test_malformed_code_raises(self):
        for bad in (["Slovenia"], [5], ["SV"]):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "highlight"):
                    BasemapChart("countries", highlight=bad)

    def test_geometry_takes_no_countries(self):
        with self.assertRaisesRegex(ValueError, "countries"):
            BasemapChart(
                geometry={"lon": [0, 1, 1], "lat": [0, 0, 1], "feature": "countries"}
            )

    def test_highlight_with_geometry_raises(self):
        with self.assertRaisesRegex(ValueError, "highlight"):
            BasemapChart(geometry=ROAD, highlight=["SVN"])


class TestDownloadedResolutions(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        env = mock.patch.dict(os.environ, {"DATACHART_CACHE_DIR": self.folder.name})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self.folder.cleanup)
        load_outlines.cache_clear()
        self.addCleanup(load_outlines.cache_clear)

    def tearDown(self):
        plt.close("all")

    def urlopen(self, **kwargs):
        return mock.patch.object(basemap.urllib.request, "urlopen", **kwargs)

    def coast(self):
        # a fresh body per call, so one mock serves several downloads
        return self.urlopen(side_effect=lambda *a, **k: io.BytesIO(COAST_JSON))

    def test_every_resolution_downloads_once_into_the_cache(self):
        for resolution in BASEMAP_RESOLUTIONS:
            with self.subTest(resolution=resolution):
                with self.coast() as urlopen:
                    rows = load_basemap("coastline", resolution)
                self.assertIn(f"ne_{resolution}_coastline", urlopen.call_args[0][0])
                self.assertEqual(np.isnan(rows[:, 0]).sum(), 2)

                load_outlines.cache_clear()
                with self.urlopen(side_effect=AssertionError("network")):
                    cached = load_basemap("coastline", resolution)
                np.testing.assert_array_equal(cached, rows)
        self.assertEqual(len(os.listdir(self.folder.name)), 3)

    def test_download_waits_long_enough_for_the_largest_layer(self):
        with self.coast() as urlopen:
            load_basemap("coastline")
        self.assertEqual(urlopen.call_args[1]["timeout"], 300)

    def test_rivers_draw_as_lines_at_every_scale(self):
        for resolution in BASEMAP_RESOLUTIONS:
            with self.subTest(resolution=resolution):
                with self.coast() as urlopen:
                    figure = BasemapChart(BASEMAP_FEATURE.RIVERS, resolution=resolution)
                self.assertIn(
                    f"ne_{resolution}_rivers_lake_centerlines",
                    urlopen.call_args[0][0],
                )
                (rivers,) = lines(figure)
                np.testing.assert_allclose(
                    rivers.get_colors()[0],
                    matplotlib.colors.to_rgba(config["plot_basemap_river_color"]),
                )
                self.assertAlmostEqual(
                    rivers.get_linewidths()[0], config["plot_basemap_river_width"]
                )
                self.assertEqual(len(fills(figure)), 0)

    def test_roads_draw_as_lines_at_the_finest_scale(self):
        with self.coast() as urlopen:
            figure = BasemapChart(
                BASEMAP_FEATURE.ROADS, resolution=BASEMAP_RESOLUTION.HIGH
            )
        self.assertIn("ne_10m_roads", urlopen.call_args[0][0])
        (roads,) = lines(figure)
        np.testing.assert_allclose(
            roads.get_colors()[0],
            matplotlib.colors.to_rgba(config["plot_basemap_road_color"]),
        )
        self.assertAlmostEqual(
            roads.get_linewidths()[0], config["plot_basemap_road_width"]
        )

    def test_roads_at_a_scale_without_them_raise_before_downloading(self):
        for resolution in (BASEMAP_RESOLUTION.LOW, BASEMAP_RESOLUTION.MEDIUM):
            with self.subTest(resolution=resolution):
                with self.urlopen(side_effect=AssertionError("network")):
                    with self.assertRaisesRegex(ValueError, "roads.*'10m'"):
                        BasemapChart(
                            [BASEMAP_FEATURE.LAND, BASEMAP_FEATURE.ROADS],
                            resolution=resolution,
                        )

    def test_lines_stack_over_the_fills_and_under_the_coast(self):
        with self.coast():
            figure = BasemapChart(
                [
                    BASEMAP_FEATURE.COASTLINE,
                    BASEMAP_FEATURE.ROADS,
                    BASEMAP_FEATURE.BORDERS,
                    BASEMAP_FEATURE.RIVERS,
                ],
                resolution=BASEMAP_RESOLUTION.HIGH,
            )
        colors = [
            matplotlib.colors.to_hex(c.get_colors()[0]).upper() for c in lines(figure)
        ]
        expected = [
            matplotlib.colors.to_hex(config[f"plot_basemap_{key}_color"]).upper()
            for key in ("river", "road", "border", "coastline")
        ]
        self.assertEqual(colors, expected)

    def test_prewarm_fetches_every_feature_the_scale_carries(self):
        with self.coast() as urlopen:
            medium = basemap.prewarm(BASEMAP_RESOLUTION.MEDIUM)
        self.assertNotIn(BASEMAP_FEATURE.ROADS, medium)
        self.assertIn(BASEMAP_FEATURE.RIVERS, medium)
        self.assertEqual(urlopen.call_count, len(medium))
        with self.coast():
            high = basemap.prewarm(BASEMAP_RESOLUTION.HIGH)
        self.assertIn(BASEMAP_FEATURE.ROADS, high)
        self.assertEqual(len(os.listdir(self.folder.name)), len(medium) + len(high))

    def test_front_takes_the_resolution(self):
        with self.urlopen(return_value=io.BytesIO(COAST_JSON)) as urlopen:
            figure = BasemapChart("coastline", resolution=BASEMAP_RESOLUTION.HIGH)
        self.assertIn("ne_10m_coastline", urlopen.call_args[0][0])
        self.assertEqual(figure.axes[0].get_xlim(), (0.0, 5.0))

    def test_failed_download_raises_one_error(self):
        with self.urlopen(side_effect=OSError("offline")):
            with self.assertRaisesRegex(RuntimeError, "offline"):
                BasemapChart("coastline", resolution=BASEMAP_RESOLUTION.MEDIUM)
        self.assertEqual(os.listdir(self.folder.name), [])

    def test_downloaded_countries_keep_their_codes(self):
        collection = {
            "type": "FeatureCollection",
            "features": [
                {
                    "properties": {"ADM0_A3": code},
                    "geometry": {"type": "Polygon", "coordinates": [ring]},
                }
                for code, ring in (
                    ("AAA", [[0, 0], [1, 0], [1, 1], [0, 0]]),
                    ("BBB", [[2, 0], [3, 0], [3, 1], [2, 0]]),
                )
            ],
        }
        body = io.BytesIO(json.dumps(collection).encode())
        with self.urlopen(return_value=body) as urlopen:
            codes = load_country_codes(BASEMAP_RESOLUTION.MEDIUM)
        self.assertIn("ne_50m_admin_0_countries", urlopen.call_args[0][0])
        self.assertEqual(list(codes), ["AAA", "BBB"])

    def test_unknown_resolution_raises(self):
        with self.assertRaisesRegex(ValueError, "resolution"):
            BasemapChart(resolution="1m")

    def test_resolution_with_geometry_raises(self):
        with self.assertRaisesRegex(ValueError, "resolution"):
            BasemapChart(geometry=ROAD, resolution=BASEMAP_RESOLUTION.MEDIUM)


class TestBasemapFeatures(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_default_draws_coastline_and_land(self):
        figure = BasemapChart()
        self.assertEqual(len(lines(figure)), 1)
        self.assertEqual(len(fills(figure)), 1)

    def test_default_view_is_the_world(self):
        ax = BasemapChart().axes[0]
        self.assertAlmostEqual(ax.get_xlim()[0], -180, delta=1)
        self.assertAlmostEqual(ax.get_xlim()[1], 180, delta=1)
        self.assertGreaterEqual(ax.get_ylim()[0], -90)
        self.assertLessEqual(ax.get_ylim()[1], 90)

    def test_borders_and_lakes(self):
        figure = BasemapChart(
            [BASEMAP_FEATURE.BORDERS, BASEMAP_FEATURE.LAKES, BASEMAP_FEATURE.LAND]
        )
        self.assertEqual(len(lines(figure)), 1)
        self.assertEqual(len(fills(figure)), 2)

    def test_single_feature_string(self):
        figure = BasemapChart("coastline")
        self.assertEqual(len(lines(figure)), 1)
        self.assertEqual(len(fills(figure)), 0)

    def test_theme_styles(self):
        figure = BasemapChart([BASEMAP_FEATURE.COASTLINE, BASEMAP_FEATURE.LAND])
        (coast,) = lines(figure)
        (land,) = fills(figure)
        np.testing.assert_allclose(
            coast.get_colors()[0],
            matplotlib.colors.to_rgba(config["plot_basemap_coastline_color"]),
        )
        self.assertAlmostEqual(
            coast.get_linewidths()[0], config["plot_basemap_coastline_width"]
        )
        np.testing.assert_allclose(
            land.get_facecolor(),
            matplotlib.colors.to_rgba(config["plot_basemap_land_color"]),
        )

    def test_lakes_take_the_axes_ground_by_default(self):
        (lakes,) = fills(BasemapChart(BASEMAP_FEATURE.LAKES))
        np.testing.assert_allclose(
            lakes.get_facecolor(), matplotlib.colors.to_rgba("#FFFFFF")
        )

    def test_style_override(self):
        figure = BasemapChart(
            "coastline", style={"plot_basemap_coastline_color": "#FF0000"}
        )
        np.testing.assert_allclose(lines(figure)[0].get_colors()[0], (1, 0, 0, 1))

    def test_dark_theme_keeps_the_land_dark(self):
        config.set_theme(THEME.DARK)
        try:
            land = matplotlib.colors.to_rgb(config["plot_basemap_land_color"])
            self.assertLess(sum(land) / 3, 0.5)
        finally:
            config.set_theme(THEME.DEFAULT)

    def test_unknown_feature_raises(self):
        with self.assertRaisesRegex(ValueError, "glaciers"):
            BasemapChart("glaciers")

    def test_empty_features_raise(self):
        with self.assertRaisesRegex(ValueError, "feature"):
            BasemapChart([])


class TestBasemapGeometry(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_caller_geometry_replaces_natural_earth(self):
        figure = BasemapChart(geometry=[ISLAND, ROAD])
        self.assertEqual(len(fills(figure)), 1)
        self.assertEqual(len(lines(figure)), 1)
        ax = figure.axes[0]
        self.assertEqual(ax.get_xlim(), (0.0, 4.0))
        self.assertEqual(ax.get_ylim(), (0.0, 4.0))

    def test_single_geometry_dict(self):
        figure = BasemapChart(geometry=ROAD)
        self.assertEqual(len(lines(figure)), 1)

    def test_feature_defaults_to_coastline(self):
        figure = BasemapChart(geometry={"lon": [0, 1], "lat": [0, 1]})
        self.assertEqual(len(lines(figure)), 1)

    def test_hole_is_left_unfilled(self):
        figure = BasemapChart(geometry=ISLAND)
        figure.canvas.draw()
        pixels = np.asarray(figure.canvas.buffer_rgba())
        ax = figure.axes[0]

        def color(x, y):
            px, py = ax.transData.transform((x, y))
            return pixels[int(pixels.shape[0] - py), int(px), :3]

        land = matplotlib.colors.to_rgb(config["plot_basemap_land_color"])
        np.testing.assert_allclose(color(3.3, 3.3) / 255, land, atol=0.02)
        np.testing.assert_allclose(color(1.3, 1.7) / 255, (1, 1, 1), atol=0.02)

    def test_features_and_geometry_together_raise(self):
        with self.assertRaisesRegex(ValueError, "geometry"):
            BasemapChart("land", geometry=ROAD)

    def test_malformed_geometry_raises(self):
        for bad in (
            {"lon": [0, 1]},
            {"lon": [0, 1], "lat": [0]},
            {"lon": ["a", "b"], "lat": [0, 1]},
            {"lon": [0, 1], "lat": [0, 1], "feature": "glaciers"},
            [ROAD, "coast"],
            {"lon": [], "lat": []},
            {"lon": [0, 1, 2], "lat": [np.nan] * 3},
            {"lon": [0, 1], "lat": [0, 1], "feature": "land"},
        ):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "geometry"):
                    BasemapChart(geometry=bad)


class TestBasemapComposition(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_below_by_default(self):
        (coast,) = lines(BasemapChart("coastline"))
        self.assertEqual(coast.get_zorder(), DRAW_ZORDER["below"])

    def test_above(self):
        figure = BasemapChart("coastline", position=DRAW_POSITION.ABOVE)
        self.assertEqual(lines(figure)[0].get_zorder(), DRAW_ZORDER["above"])

    def test_invalid_position_raises(self):
        with self.assertRaisesRegex(ValueError, "position"):
            BasemapChart(position="middle")

    def test_under_marks_whatever_the_panel_order(self):
        for order in (0, 1):
            figures = [BasemapChart(), ScatterChart(points())]
            figure = Panel(figures if order == 0 else figures[::-1])
            ax = figure.axes[0]
            land = [p for p in ax.patches if isinstance(p, PathPatch)][0]
            marks = [c for c in ax.collections if not isinstance(c, LineCollection)]
            self.assertLess(land.get_zorder(), marks[0].get_zorder())

    def test_composed_leaves_the_limits_to_the_data(self):
        alone = ScatterChart(points()).axes[0]
        composed = Panel([BasemapChart(), ScatterChart(points())]).axes[0]
        self.assertEqual(composed.get_xlim(), alone.get_xlim())
        self.assertEqual(composed.get_ylim(), alone.get_ylim())

    def test_takes_no_cycle_color(self):
        alone = ScatterChart(points()).axes[0].collections[0].get_facecolor()
        composed = Panel([BasemapChart(), ScatterChart(points())]).axes[0]
        marks = [c for c in composed.collections if not isinstance(c, LineCollection)]
        np.testing.assert_allclose(marks[0].get_facecolor(), alone)

    def test_no_legend_entry(self):
        figure = Panel(
            [BasemapChart(), ScatterChart(points(), subtitle="Stations")],
            show_legend=True,
        )
        texts = [t.get_text() for t in figure.axes[0].get_legend().get_texts()]
        self.assertEqual(texts, ["Stations"])

    def test_twin_axes_leave_the_basemap_on_the_primary(self):
        line = LineChart([{"x": 20, "y": 1000}, {"x": 30, "y": 3000}])
        figure = Panel([BasemapChart(), ScatterChart(points()), line])
        self.assertTrue(lines(figure) or fills(figure))

    def test_in_a_grid_under_a_hexbin(self):
        rng = np.random.default_rng(0)
        hexbin = HexbinChart(
            {
                "x": rng.uniform(20, 40, 200).tolist(),
                "y": rng.uniform(34, 42, 200).tolist(),
            }
        )
        cell = Panel([BasemapChart(), hexbin])
        figure = Grid([[cell, ScatterChart(points())]])
        self.assertTrue(any(isinstance(p, PathPatch) for p in figure.axes[0].patches))


class TestComposedWithGeographicCharts(unittest.TestCase):
    """The basemap under each chart whose x and y are longitude and latitude."""

    def setUp(self):
        rng = np.random.default_rng(3)
        self.lon = np.concatenate([rng.normal(23, 1.6, 400), rng.normal(37, 0.9, 400)])
        self.lat = np.concatenate(
            [rng.normal(37.5, 1, 400), rng.normal(37.6, 0.6, 400)]
        )
        self.land = matplotlib.colors.to_rgb(config["plot_basemap_land_color"])

    def tearDown(self):
        plt.close("all")

    def hexbin(self, **kwargs):
        return HexbinChart(
            {"x": self.lon.tolist(), "y": self.lat.tolist()}, grid_size=25, **kwargs
        )

    def test_hexbin_with_mincnt_and_alpha_shows_the_land_between_cells(self):
        figure = Panel(
            [
                BasemapChart(),
                self.hexbin(min_count=1, style={"plot_hexbin_alpha": 0.75}),
            ],
            xmin=19,
            xmax=45,
            ymin=34,
            ymax=42,
        )
        # central Anatolia: inside the hexbin's extent, with no events
        np.testing.assert_allclose(pixel(figure, 31, 39.5), self.land, atol=0.03)

    def test_hexbin_empty_cells_cover_the_land_without_mincnt(self):
        figure = Panel([BasemapChart(), self.hexbin()], xmin=19, xmax=45)
        self.assertGreater(np.abs(pixel(figure, 31, 39.5) - self.land).max(), 0.03)

    def test_hexbin_keeps_its_colorbar_and_limits(self):
        alone = self.hexbin(min_count=1)
        composed = Panel([BasemapChart(), self.hexbin(min_count=1)])
        self.assertEqual(len(composed.axes), len(alone.axes))
        self.assertEqual(composed.axes[0].get_xlim(), alone.axes[0].get_xlim())

    def test_contour_lines_and_filled(self):
        xs = np.linspace(19, 45, 30)
        ys = np.linspace(34, 42, 15)
        z = np.exp(-((xs[None, :] - 30) ** 2 / 20 + (ys[:, None] - 38) ** 2 / 4))
        data = {"x": xs.tolist(), "y": ys.tolist(), "z": z.tolist()}
        for fill in (False, True):
            with self.subTest(fill=fill):
                figure = Panel([BasemapChart(), ContourChart(data, fill=fill)])
                ax = figure.axes[0]
                (land,) = [p for p in ax.patches if isinstance(p, PathPatch)]
                marks = [c for c in ax.collections if not isinstance(c, LineCollection)]
                self.assertTrue(marks)
                self.assertLess(land.get_zorder(), min(c.get_zorder() for c in marks))

    def test_line_track_and_its_legend(self):
        track = LineChart(
            [{"x": x, "y": 35 + 0.2 * (x - 20)} for x in range(20, 45, 2)],
            subtitle="track",
        )
        figure = Panel([BasemapChart(), track], show_legend=True)
        texts = [t.get_text() for t in figure.axes[0].get_legend().get_texts()]
        self.assertEqual(texts, ["track"])

    def test_image_and_basemap_share_the_lower_rung(self):
        relief = ImageChart({"image": np.ones((4, 4)), "extent": (19, 45, 34, 42)})
        figure = Panel([relief, BasemapChart("coastline"), ScatterChart(points())])
        ax = figure.axes[0]
        self.assertEqual(ax.get_images()[0].get_zorder(), DRAW_ZORDER["below"])
        self.assertEqual(lines(figure)[0].get_zorder(), DRAW_ZORDER["below"])

    def test_grid_of_geographic_panels(self):
        figure = Grid(
            [
                [
                    Panel([BasemapChart(), ScatterChart(points())]),
                    Panel(
                        [BasemapChart(), self.hexbin(min_count=1)],
                        aspect_ratio=ASPECT_RATIO.GEOGRAPHIC,
                    ),
                ]
            ]
        )
        self.assertGreaterEqual(len(figure.axes), 2)


class TestRefusedBesideNonGeographicCharts(unittest.TestCase):
    """A chart with categories or dates on an axis has no longitude to map."""

    def tearDown(self):
        plt.close("all")

    def test_categorical_date_and_horizontal_panels_raise(self):
        values = [{"label": "a", "value": v} for v in (1.0, 2.0, 3.0)]
        figures = {
            "bar": BarChart([{"label": "A", "y": 3}, {"label": "B", "y": 5}]),
            "box": BoxPlot(values),
            "violin": ViolinPlot(values),
            "swarm": SwarmPlot(values),
            "ridgeline": RidgelinePlot(values),
            "dumbbell": DumbbellChart([{"label": "A", "start": 1, "end": 3}]),
            "forest": ForestChart([{"label": "A", "estimate": 2, "low": 1, "high": 3}]),
            "dates": LineChart([{"x": date(2023, 1, d), "y": d} for d in range(1, 10)]),
            "parallel": ParallelCoords([{"a": 1, "b": 2}, {"a": 2, "b": 1}]),
        }
        for name, figure in figures.items():
            with self.subTest(chart=name):
                with self.assertRaisesRegex(ValueError, "longitude"):
                    Panel([BasemapChart(), figure])

    def test_numeric_charts_still_compose(self):
        for figure in (
            ScatterChart(points()),
            Histogram([{"x": v} for v in (36.0, 37.0, 37.5, 38.0)]),
        ):
            Panel([BasemapChart(), figure])


class TestGeographicAspect(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_chart_takes_the_cosine_of_the_mid_latitude(self):
        figure = ScatterChart(
            points(), aspect_ratio=ASPECT_RATIO.GEOGRAPHIC, ymin=30, ymax=50
        )
        ax = figure.axes[0]
        self.assertAlmostEqual(ax.get_aspect(), 1 / math.cos(math.radians(40)))

    def test_panel_setting(self):
        figure = Panel(
            [BasemapChart(), ScatterChart(points())],
            aspect_ratio=ASPECT_RATIO.GEOGRAPHIC,
            ymin=0,
            ymax=60,
        )
        ax = figure.axes[0]
        self.assertAlmostEqual(ax.get_aspect(), 1 / math.cos(math.radians(30)))

    def test_default_stays_auto(self):
        self.assertEqual(ScatterChart(points()).axes[0].get_aspect(), "auto")

    def test_outside_the_latitudes_raises(self):
        data = [{"x": 0, "y": 0}, {"x": 1, "y": 500}]
        with self.assertRaisesRegex(ValueError, "geographic"):
            ScatterChart(data, aspect_ratio=ASPECT_RATIO.GEOGRAPHIC)


if __name__ == "__main__":
    unittest.main()
