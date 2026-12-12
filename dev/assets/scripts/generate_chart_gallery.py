"""Generates docs/assets/imgs/gallery-*.png — one figure per chart type for
the gallery cards of the charts index, one per composition utility for the
cards of the utilities index, and one per styling guide for the cards of the
styling index — and docs/assets/imgs/home-*.png, the same figures for the
homepage marquees, each in a different predefined theme.

Each figure is a small but realistic chart, with several series, a legend
where the chart has one, and the axes labelled, so a reader can tell from the
card alone what the chart is for.

Run from the repo root: python docs/assets/scripts/generate_chart_gallery.py
"""

import pathlib
import sys
from datetime import date, timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from datachart.config import config
from datachart.constants import BASEMAP_FEATURE, COLORS, THEME
from datachart.utils import Annotate, Grid, Panel
from datachart.utils._internal.colors import get_colormap
from generate_example_themes import THEMES, tile
from datachart.charts import (
    BarChart,
    BoxPlot,
    BumpChart,
    CalendarHeatmap,
    ContourChart,
    CriticalDifferenceDiagram,
    DumbbellChart,
    ForestChart,
    GanttChart,
    Heatmap,
    HexbinChart,
    Histogram,
    ImageChart,
    BasemapChart,
    LineChart,
    NetworkChart,
    ParallelCoords,
    PyramidChart,
    RadialChart,
    RaincloudPlot,
    RidgelinePlot,
    SankeyChart,
    ScatterChart,
    ScatterMatrix,
    StackedAreaChart,
    SwarmPlot,
    Treemap,
    ViolinPlot,
)

OUT = pathlib.Path(__file__).resolve().parents[1] / "imgs"
FIGSIZE = (4.8, 3.2)
DPI = 150
# the grid card is drawn this many times larger and saved at that much less
# dpi: each cell gets a whole card's room, so text keeps its 10.5 pt floor
GRID_SCALE = 1.5

rng = np.random.default_rng(11)
YEARS = list(range(2016, 2025))
GROUPS = {
    "Control": rng.normal(50, 8, 60),
    "Low dose": rng.normal(55, 9, 60),
    "High dose": rng.normal(63, 11, 60),
}
GROUP_DATA = [
    {"label": name, "value": round(float(v), 1)}
    for name, values in GROUPS.items()
    for v in values
]


def _series(x, ys):
    return [[{"x": i, "y": v} for i, v in zip(x, y)] for y in ys]


def line():
    return LineChart(
        data=_series(
            YEARS,
            [
                [12, 15, 14, 19, 23, 21, 26, 30, 29],
                [8, 9, 13, 12, 15, 18, 17, 21, 24],
                [5, 6, 6, 8, 9, 12, 14, 13, 17],
            ],
        ),
        subtitle=["Web", "Mobile", "API"],
        show_legend=True,
        xlabel="Year",
        ylabel="Signups (k)",
        figsize=FIGSIZE,
    )


def stackedarea():
    return StackedAreaChart(
        data=_series(
            YEARS,
            [
                [30, 31, 29, 27, 24, 22, 20, 18, 16],
                [10, 12, 15, 19, 24, 28, 31, 35, 38],
                [2, 3, 4, 6, 8, 10, 13, 15, 18],
            ],
        ),
        subtitle=["Desktop", "Mobile", "Tablet"],
        show_legend=True,
        xlabel="Year",
        ylabel="Visits (M)",
        figsize=FIGSIZE,
    )


def bump():
    seasons = list(range(2020, 2025))
    return BumpChart(
        data=_series(
            seasons,
            [
                [71, 64, 80, 78, 69],
                [68, 75, 77, 81, 84],
                [59, 70, 62, 66, 72],
                [63, 61, 58, 70, 66],
            ],
        ),
        subtitle=["Ljubljana", "Maribor", "Celje", "Koper"],
        xlabel="Season",
        ylabel="Rank",
        figsize=FIGSIZE,
    )


def bar():
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    return BarChart(
        data=[
            [{"label": q, "y": y} for q, y in zip(quarters, ys)]
            for ys in ([12, 19, 15, 22], [9, 14, 18, 16], [7, 11, 13, 20])
        ],
        subtitle=["North", "South", "West"],
        show_legend=True,
        xlabel="Quarter",
        ylabel="Revenue (M€)",
        figsize=FIGSIZE,
    )


def pyramid():
    ages = ["0-9", "10-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70+"]
    return PyramidChart(
        data=[
            [{"label": a, "y": v} for a, v in zip(ages, ys)]
            for ys in ([9, 10, 12, 14, 13, 12, 9, 7], [8, 9, 11, 13, 13, 12, 10, 10])
        ],
        subtitle=["Men", "Women"],
        show_legend=True,
        xlabel="Population (%)",
        figsize=FIGSIZE,
    )


def radial():
    metrics = ["Speed", "Range", "Comfort", "Safety", "Price", "Space"]
    return RadialChart(
        data=[
            [{"label": m, "y": v} for m, v in zip(metrics, ys)]
            for ys in ([8, 6, 7, 9, 4, 6], [5, 9, 8, 7, 8, 9])
        ],
        mark="line",
        show_area=True,
        subtitle=["Sport", "Family"],
        show_legend=True,
        legend={"location": "outside right"},
        figsize=FIGSIZE,
    )


def calendarheatmap():
    days = [date(2024, 1, 1) + timedelta(days=i) for i in range(105)]
    weekday_load = np.array([6, 7, 7, 6, 5, 1, 1])
    values = [int(rng.poisson(weekday_load[d.weekday()])) for d in days]
    return CalendarHeatmap(
        data={"date": days, "value": values}, subtitle="Commits", figsize=FIGSIZE
    )


def gantt():
    d = date(2024, 1, 1)
    return GanttChart(
        data=[
            {
                "task": "Research",
                "start": d,
                "end": d + timedelta(14),
                "group": "Plan",
                "progress": 1.0,
            },
            {
                "task": "Design",
                "start": d + timedelta(10),
                "end": d + timedelta(28),
                "group": "Plan",
                "progress": 0.8,
            },
            {
                "task": "Build",
                "start": d + timedelta(28),
                "end": d + timedelta(63),
                "group": "Make",
                "progress": 0.4,
                "depends_on": ["Design"],
            },
            {
                "task": "Test",
                "start": d + timedelta(56),
                "end": d + timedelta(77),
                "group": "Make",
                "depends_on": ["Build"],
            },
            {
                "task": "Release",
                "start": d + timedelta(77),
                "end": d + timedelta(77),
                "group": "Make",
            },
        ],
        show_dependencies=True,
        figsize=FIGSIZE,
    )


def dumbbell():
    return DumbbellChart(
        data=[
            {"label": "Norway", "start": 79.8, "end": 83.2},
            {"label": "Chile", "start": 77.1, "end": 81.2},
            {"label": "Brazil", "start": 70.2, "end": 75.9},
            {"label": "India", "start": 62.5, "end": 70.9},
            {"label": "Nigeria", "start": 46.3, "end": 54.7},
        ],
        start_name="2000",
        end_name="2019",
        show_legend=True,
        xlabel="Life expectancy (years)",
        figsize=FIGSIZE,
    )


def forest():
    return ForestChart(
        data=[
            {
                "label": "SSJ500k",
                "estimate": -1.2,
                "low": -3.4,
                "high": 0.9,
                "group": "Entities",
            },
            {
                "label": "Janes-Tag",
                "estimate": -3.8,
                "low": -6.9,
                "high": -0.6,
                "group": "Entities",
            },
            {
                "label": "SloREL",
                "estimate": -6.1,
                "low": -9.8,
                "high": -2.5,
                "group": "Relations",
            },
            {
                "label": "Wiki-RE",
                "estimate": -2.2,
                "low": -5.0,
                "high": 0.4,
                "group": "Relations",
            },
            {
                "label": "SloEvents",
                "estimate": 1.5,
                "low": -0.9,
                "high": 4.2,
                "group": "Events",
            },
        ],
        vspans={"xmin": -5, "xmax": 5, "label": "Margin (±5)"},
        vlines={"x": 0, "style": {"plot_vline_color": "#404040"}},
        show_legend=True,
        xlabel="Difference (F1 points)",
        figsize=FIGSIZE,
    )


def histogram():
    return Histogram(
        data=[
            [{"x": round(float(v), 1)} for v in rng.normal(68, 10, 400)],
            [{"x": round(float(v), 1)} for v in rng.normal(76, 8, 400)],
        ],
        subtitle=["Before", "After"],
        show_legend=True,
        num_bins=24,
        xlabel="Score",
        ylabel="Students",
        figsize=FIGSIZE,
    )


def box():
    return BoxPlot(data=GROUP_DATA, xlabel="Group", ylabel="Response", figsize=FIGSIZE)


def violin():
    return ViolinPlot(
        data=GROUP_DATA, xlabel="Group", ylabel="Response", figsize=FIGSIZE
    )


def swarm():
    return SwarmPlot(
        data=GROUP_DATA, xlabel="Group", ylabel="Response", figsize=FIGSIZE
    )


def raincloud():
    return RaincloudPlot(
        data=GROUP_DATA, xlabel="Group", ylabel="Response", figsize=FIGSIZE
    )


def ridgeline():
    months = ["Jan", "Mar", "May", "Jul", "Sep", "Nov"]
    means = [2, 6, 13, 21, 15, 6]
    return RidgelinePlot(
        data=[
            {"label": m, "value": round(float(v), 1)}
            for m, mu in zip(months, means)
            for v in rng.normal(mu, 3.5, 80)
        ],
        xlabel="Temperature (°C)",
        figsize=FIGSIZE,
    )


def scatter():
    engine = rng.uniform(1, 5, 60)
    mpg = 48 - 6 * engine + rng.normal(0, 3, 60)
    return ScatterChart(
        data=[
            {
                "x": round(float(x), 2),
                "y": round(float(y), 1),
                "hue": "SUV" if x > 3 else "Sedan",
            }
            for x, y in zip(engine, mpg)
        ],
        show_regression=True,
        show_legend=True,
        xlabel="Engine (L)",
        ylabel="Efficiency (mpg)",
        figsize=FIGSIZE,
    )


def heatmap():
    features = ["Age", "Income", "Spend", "Visits", "Tenure"]
    corr = np.corrcoef(rng.normal(size=(5, 200)) + np.arange(5)[:, None] * 0.0)
    corr = np.round((corr + rng.uniform(-0.3, 0.9, (5, 5))).clip(-1, 1), 2)
    corr = np.triu(corr) + np.triu(corr, 1).T
    np.fill_diagonal(corr, 1.0)
    return Heatmap(
        data={"x": features, "y": features, "z": corr.tolist()},
        show_values=True,
        figsize=FIGSIZE,
    )


def contour():
    x = y = np.linspace(-3, 3, 60)
    xx, yy = np.meshgrid(x, y)
    z = np.exp(-((xx - 1) ** 2 + yy**2)) + 0.7 * np.exp(
        -((xx + 1.2) ** 2 + (yy - 0.8) ** 2) / 1.5
    )
    return ContourChart(
        data={"x": x.tolist(), "y": y.tolist(), "z": z.tolist()},
        fill=True,
        xlabel="x",
        ylabel="y",
        figsize=FIGSIZE,
    )


def hexbin():
    a = rng.multivariate_normal([0, 0], [[1, 0.6], [0.6, 1]], 2500)
    b = rng.multivariate_normal([2.5, -1.5], [[0.4, 0], [0, 0.4]], 800)
    xy = np.vstack([a, b])
    return HexbinChart(
        data={"x": xy[:, 0].tolist(), "y": xy[:, 1].tolist()},
        grid_size=22,
        xlabel="x",
        ylabel="y",
        figsize=FIGSIZE,
    )


def parallelcoords():
    classes = ["Compact", "Sedan", "SUV", "Sport"]
    base = {
        "Compact": (22, 430, 5, 6.2),
        "Sedan": (34, 520, 5, 7.1),
        "SUV": (47, 470, 7, 9.4),
        "Sport": (65, 590, 4, 4.8),
    }
    return ParallelCoords(
        data=[
            {
                "Price": round(p + rng.normal(0, 3), 1),
                "Range": round(r + rng.normal(0, 25)),
                "Seats": s,
                "0-100": round(a + rng.normal(0, 0.4), 1),
                "Class": c,
            }
            for c in classes
            for _ in range(4)
            for p, r, s, a in [base[c]]
        ],
        dimensions=["Price", "Range", "Seats", "0-100"],
        hue="Class",
        figsize=FIGSIZE,
    )


def network():
    nodes = {
        "core": "Platform",
        "auth": "Platform",
        "db": "Platform",
        "web": "Clients",
        "ios": "Clients",
        "android": "Clients",
        "billing": "Services",
        "mail": "Services",
        "search": "Services",
    }
    edges = [
        ("web", "core", 5),
        ("ios", "core", 3),
        ("android", "core", 3),
        ("core", "auth", 4),
        ("core", "db", 6),
        ("auth", "db", 2),
        ("core", "billing", 2),
        ("billing", "mail", 1),
        ("core", "search", 3),
        ("search", "db", 2),
        ("web", "search", 1),
    ]
    return NetworkChart(
        data={
            "nodes": [{"id": n, "group": g} for n, g in nodes.items()],
            "edges": [{"source": s, "target": t, "weight": w} for s, t, w in edges],
        },
        show_legend=True,
        seed=4,
        figsize=FIGSIZE,
    )


def image():
    # a smooth relief of two hills and a valley, with stations on it
    y, x = np.mgrid[0:6:120j, 0:9:180j]
    relief = np.exp(-((x - 2.5) ** 2 + (y - 4) ** 2) / 3) + 0.8 * np.exp(
        -((x - 6.5) ** 2 + (y - 2) ** 2) / 2
    )
    stations = rng.uniform((0.5, 0.5), (8.5, 5.5), (14, 2))
    return Panel(
        [
            ImageChart(
                {"image": relief[::-1], "extent": (0, 9, 0, 6)},
                style={"plot_image_cmap": "terrain", "plot_image_alpha": 0.8},
                # skip the colormap's sea blues, so the valley reads as land
                vmin=-0.35,
                vmax=1.1,
            ),
            ScatterChart(
                [{"x": float(sx), "y": float(sy)} for sx, sy in stations],
                style={"plot_scatter_color": "#1d3557"},
            ),
        ],
        xlabel="Easting (km)",
        ylabel_left="Northing (km)",
        figsize=FIGSIZE,
    )


def basemap():
    # epicentre-like clusters along two arcs, over the Aegean and Anatolia
    # its own stream, so the charts after it keep their draws
    local = np.random.default_rng(263)
    arc = local.uniform(0, 1, 60)
    lon = np.concatenate([22 + 6 * arc[:30], 36 + 3 * arc[30:]])
    lat = np.concatenate([35.2 + 0.4 * np.sin(6 * arc[:30]), 37 + 1.2 * arc[30:]])
    lon += local.normal(0, 0.3, 60)
    lat += local.normal(0, 0.2, 60)
    return Panel(
        [
            BasemapChart([BASEMAP_FEATURE.LAND, BASEMAP_FEATURE.BORDERS]),
            ScatterChart(
                [{"x": float(x), "y": float(y)} for x, y in zip(lon, lat)],
                style={"plot_scatter_color": "#b2182b", "plot_scatter_alpha": 0.7},
            ),
        ],
        xlabel="Longitude (°E)",
        ylabel_left="Latitude (°N)",
        xmin=19,
        xmax=45,
        ymin=33,
        ymax=42,
        figsize=FIGSIZE,
    )


def scattermatrix():
    n = 40
    species = [["setosa", "virginica"][i % 2] for i in range(n)]
    shift = np.array([0 if s == "setosa" else 1.5 for s in species])
    return ScatterMatrix(
        data={
            "length": (rng.normal(5, 0.4, n) + shift).round(1).tolist(),
            "width": (rng.normal(3.4, 0.3, n) - shift / 3).round(1).tolist(),
            "petal": (rng.normal(1.5, 0.3, n) + 2.5 * shift).round(1).tolist(),
            "species": species,
        },
        hue="species",
        figsize=(4.8, 4.2),
    )


def sankey():
    return SankeyChart(
        data={
            "links": [
                {"source": "Ads", "target": "Visited", "value": 420},
                {"source": "Search", "target": "Visited", "value": 380},
                {"source": "Referral", "target": "Visited", "value": 200},
                {"source": "Visited", "target": "Signed up", "value": 310},
                {"source": "Visited", "target": "Bounced", "value": 690},
                {"source": "Signed up", "target": "Paid", "value": 95},
                {"source": "Signed up", "target": "Free tier", "value": 215},
            ]
        },
        figsize=FIGSIZE,
    )


def treemap():
    return Treemap(
        data={
            "data": [
                {
                    "label": "Asia",
                    "children": [
                        {"label": "India", "value": 1429},
                        {"label": "China", "value": 1426},
                        {"label": "Indonesia", "value": 278},
                        {"label": "Pakistan", "value": 240},
                    ],
                },
                {
                    "label": "Africa",
                    "children": [
                        {"label": "Nigeria", "value": 224},
                        {"label": "Ethiopia", "value": 127},
                        {"label": "Other", "value": 1109},
                    ],
                },
                {"label": "Europe", "value": 742},
                {
                    "label": "Americas",
                    "children": [
                        {"label": "USA", "value": 340},
                        {"label": "Brazil", "value": 216},
                        {"label": "Other", "value": 484},
                    ],
                },
            ]
        },
        show_values=True,
        figsize=FIGSIZE,
    )


def panel():
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    revenue = BarChart(
        data=[{"label": q, "y": y} for q, y in zip(quarters, [12, 19, 15, 22])],
        subtitle="Revenue (M€)",
    )
    margin = LineChart(
        data=[{"x": q, "y": y} for q, y in zip(quarters, [18, 24, 21, 27])],
        subtitle="Margin (%)",
    )
    return Panel(
        [revenue, {"figure": margin, "y_axis": "right"}],
        xlabel="Quarter",
        ylabel_left="Revenue (M€)",
        ylabel_right="Margin (%)",
        show_legend=True,
        figsize=FIGSIZE,
    )


def grid():
    return Grid(
        [[line(), bar()], [scatter(), box()]],
        figsize=(FIGSIZE[0] * GRID_SCALE, FIGSIZE[1] * 1.15 * GRID_SCALE),
    )


def annotate():
    years = list(range(2016, 2025))
    values = [12, 15, 14, 19, 23, 21, 26, 30, 29]
    figure = LineChart(
        data=_series(years, [values]),
        xlabel="Year",
        ylabel="Signups (k)",
        figsize=FIGSIZE,
    )
    return Annotate(
        figure,
        [
            {"text": "Record year", "x": 2020.4, "y": 31.5, "target": (2023, 30)},
            {"text": "Pricing change", "x": 2017.2, "y": 25, "target": (2019, 19)},
        ],
    )


UTILITIES = (panel, grid, annotate)


def _sheet(names, columns):
    """The README bar chart under each named theme, tiled `columns` wide."""

    tiles = [tile(name) for name in names]
    width, height = tiles[0].size
    rows = -(-len(tiles) // columns)
    sheet = Image.new("RGB", (width * columns, height * rows), "white")
    for i, image in enumerate(tiles):
        sheet.paste(image, ((i % columns) * width, (i // columns) * height))
    return sheet


def themes():
    return _sheet(("DEFAULT", "INK", "MATERIAL", "SKETCH"), columns=2)


def themegallery():
    return _sheet(THEMES, columns=3)


def highlighting():
    walks = np.random.default_rng(3).standard_normal((6, 60)).cumsum(axis=1)
    return LineChart(
        data=_series(range(60), walks.tolist()),
        subtitle=[f"run {i}" for i in range(6)],
        emphasis=[
            "background",
            "background",
            "background",
            None,
            "highlight",
            "background",
        ],
        show_legend=True,
        xlabel="Step",
        ylabel="Value",
        figsize=FIGSIZE,
    )


def figuretext():
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    precipitation = [69, 70, 88, 99, 109, 144, 115, 137, 147, 147, 130, 107]
    return BarChart(
        [{"label": m, "y": v} for m, v in zip(months, precipitation)],
        title="Autumn is the wettest season in Ljubljana",
        description="Total precipitation per month (mm)",
        caption="Source: ARSO, climate normals 1991–2020",
        figsize=FIGSIZE,
    )


def criticaldifference():
    scores = {
        "Transformer": [91, 84, 88, 79, 93, 86, 90, 82, 87, 85, 92, 83],
        "Ensemble": [90, 85, 89, 77, 92, 88, 89, 83, 86, 84, 93, 82],
        "Boosting": [89, 83, 87, 78, 91, 85, 91, 81, 88, 82, 90, 84],
        "Forest": [87, 82, 86, 76, 90, 84, 88, 80, 85, 83, 89, 81],
        "LSTM": [86, 80, 85, 74, 89, 87, 86, 79, 84, 81, 88, 80],
        "Bagging": [84, 81, 83, 75, 87, 82, 87, 78, 83, 80, 86, 78],
        "SVM": [83, 79, 84, 73, 88, 81, 84, 77, 82, 79, 85, 79],
        "Linear": [80, 78, 79, 72, 86, 77, 81, 74, 79, 78, 82, 76],
        "Nearest": [78, 76, 80, 70, 84, 78, 80, 75, 76, 77, 81, 74],
        "Bayes": [75, 77, 76, 71, 83, 74, 78, 72, 77, 73, 79, 75],
    }
    return CriticalDifferenceDiagram(
        data=[
            {"label": model, "dataset": f"task {n}", "value": accuracy}
            for model, accuracies in scores.items()
            for n, accuracy in enumerate(accuracies)
        ],
        title="Average rank on twelve tasks",
        test="nemenyi",
        figsize=FIGSIZE,
    )


def colormaps():
    names = [
        "Blues",
        "Viridis",
        "Plasma",
        "Spectral",
        "RdBu",
        "Sunset2",
        "Set2",
        "OkabeIto",
    ]
    gradient = np.vstack([np.linspace(0, 1, 256)] * 2)
    figure, axes = plt.subplots(nrows=len(names), figsize=FIGSIZE)
    figure.subplots_adjust(left=0.22, right=0.98, top=0.98, bottom=0.02, hspace=0.35)
    for ax, name in zip(axes, names):
        ax.imshow(gradient, aspect="auto", cmap=get_colormap(getattr(COLORS, name)))
        ax.text(
            -0.02,
            0.5,
            name,
            va="center",
            ha="right",
            fontsize=9,
            transform=ax.transAxes,
        )
        ax.set_axis_off()
    return figure


STYLING = (themes, themegallery, highlighting, figuretext, colormaps)

CHARTS = (
    line,
    stackedarea,
    bump,
    bar,
    pyramid,
    radial,
    calendarheatmap,
    gantt,
    dumbbell,
    forest,
    criticaldifference,
    histogram,
    box,
    violin,
    swarm,
    raincloud,
    ridgeline,
    scatter,
    heatmap,
    contour,
    hexbin,
    parallelcoords,
    network,
    scattermatrix,
    image,
    basemap,
    sankey,
    treemap,
)


# the homepage marquees in template order, so neighbouring tiles differ in theme
HOME = (
    line,
    bar,
    scatter,
    sankey,
    heatmap,
    bump,
    violin,
    treemap,
    gantt,
    contour,
    pyramid,
    ridgeline,
    network,
    stackedarea,
    histogram,
    dumbbell,
    hexbin,
    radial,
    raincloud,
    parallelcoords,
    box,
    swarm,
    scattermatrix,
    image,
    basemap,
    calendarheatmap,
    panel,
    grid,
    highlighting,
    annotate,
    forest,
    criticaldifference,
)
# split by the lead colour, which fills the single-series charts; the
# hand-drawn SKETCH and QUILL read poorly at marquee size
HOME_LIGHT = ("DEFAULT", "MATERIAL", "HATCH", "MINIMAL")
HOME_DARK = (
    "INK",
    "HARBOR",
    "MUTED",
    "CONTRAST",
    "DARK",
    "GREYSCALE",
    "MUTEDHATCH",
    "SLATEHATCH",
)


def _home_theme(i):
    """Every third marquee tile takes a dark theme, the others a light one."""
    if i % 3 == 2:
        return HOME_DARK[(i // 3) % len(HOME_DARK)]
    return HOME_LIGHT[(i - i // 3) % len(HOME_LIGHT)]


def _save(figure, path, dpi=DPI):
    if isinstance(figure, Image.Image):
        figure.save(path)
    else:
        figure.savefig(
            path, dpi=dpi, bbox_inches="tight", facecolor=figure.get_facecolor()
        )
    plt.close("all")
    print(path.name)


def _dpi(chart):
    return DPI / GRID_SCALE if chart is grid else DPI


def main():
    for chart in CHARTS + UTILITIES + STYLING:
        config.set_theme(THEME.DEFAULT)
        _save(chart(), OUT / f"gallery-{chart.__name__}.png", _dpi(chart))
    for i, chart in enumerate(HOME):
        config.set_theme(getattr(THEME, _home_theme(i)))
        _save(chart(), OUT / f"home-{chart.__name__}.png", _dpi(chart))
    config.set_theme(THEME.DEFAULT)


if __name__ == "__main__":
    main()
