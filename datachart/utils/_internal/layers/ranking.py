"""Ranking layers: the critical difference diagram (ADR 0103)."""

import math
import warnings
from typing import Callable, List, NamedTuple, Optional, Tuple, Union

import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.text import Text
from matplotlib.textpath import text_to_path

from ..config_helpers import get_critical_difference_style, get_text_style
from ....config import config
from ....constants import FIG_SIZE
from ..figures import _wrapped
from ..validate import MATPLOTLIB_ROOT, PACKAGE_ROOT, caller_stacklevel
from .base import DrawContext, Layer, _defer_fit

# ================================================
# Critical Difference Layout
# ================================================

CD_AXIS_TITLE = "average rank (1 = best)"
POINTS_PER_INCH = 72
# the vertical layout is in points, so the diagram reads alike at any size
CD_TICK_LABEL_GAP = 2
CD_AXIS_TITLE_GAP = 5
CD_DISTANCE_GAP = 10
CD_DISTANCE_CAP = 3
CD_FIRST_LANE = 9
CD_LANE_GAP = 5
CD_NAME_GAP = 10
# the name rows, in multiples of the name size
CD_ROW_STEP = 1.5
# the elbow reaches this far past the axis ends; the name sits past it
CD_ELBOW_REACH = 14
CD_NAME_PAD = 4
# the least space between two whole-rank labels
CD_TICK_LABEL_ROOM = 4
# the rank axis keeps at least this share of the width beside the names
CD_MIN_AXIS_SHARE = 0.3
# the narrowest rank axis, in points, at the default figure width
CD_MIN_AXIS_POINTS = CD_MIN_AXIS_SHARE * FIG_SIZE.DEFAULT[0] * POINTS_PER_INCH
# names shrink to fit beside that axis, down to this size in points
CD_NAME_MIN_SIZE = 7
# the points names may spill in all, which the margins around the axes hold
CD_NAME_SPILL = 6
# the figure texts a default figure leaves height for, when they are given
CD_FIGURE_TEXTS = ("title", "description", "caption")
CD_FIGURE_TEXT_STEP = 1.6
# the points a default figure keeps above and below the diagram, in all
CD_FIGURE_MARGIN = 8


def pack_lanes(
    groups: List[List[str]],
    span: Callable[[List[str]], Tuple[float, float]],
    gap: float,
) -> Tuple[List[Tuple[List[str], int]], int]:
    """Place each group in the first lane where it overlaps nothing.

    Args:
        groups: The groups, in the order they are placed.
        span: The (low, high) extent of a group along the axis.
        gap: The least clearance between two groups in one lane.

    Returns:
        The (group, lane) pairs and the number of lanes.
    """

    lanes, placed = [], []
    for group in groups:
        low, high = span(group)
        for n, lane in enumerate(lanes):
            if all(low > b + gap or high < a - gap for a, b in lane):
                lane.append((low, high))
                placed.append((group, n))
                break
        else:
            lanes.append([(low, high)])
            placed.append((group, len(lanes) - 1))
    return placed, len(lanes)


def _points(size: Union[int, float, str]) -> float:
    """A font size in points; a named size (e.g. "small") resolves to its own."""

    return FontProperties(size=size).get_size_in_points()


class CDLayout(NamedTuple):
    """The vertical layout of a critical difference diagram, in points.

    The rank axis sits at 0; ticks and titles rise above it, the tie group
    lanes and the name rows hang below.
    """

    placed: List[Tuple[List[str], int]]
    lane_y: List[float]
    row_y: List[float]
    tick_label_y: float
    title_y: float
    distance_y: Optional[float]
    top: float
    bottom: float


def cd_layout(result: dict, style: dict) -> CDLayout:
    """The vertical layout of a critical difference result, in points.

    Args:
        result: The `critical_difference` result.
        style: The resolved critical difference style.

    Returns:
        Where every lane, name row and title sits.
    """

    # the tie group lanes under the axis; bars sharing a lane keep a member
    # dot of space even on the narrowest axis, so they never read as one group
    ranks = result["ranks"]
    k = len(ranks)
    clearance = (style["dot_size"] + style["dot_edge_width"]) / CD_MIN_AXIS_POINTS
    placed, n_lanes = pack_lanes(
        result["groups"],
        lambda group: (ranks[group[0]], ranks[group[-1]]),
        clearance * (k - 1),
    )
    lane_step = max(style["dot_size"], style["group_width"]) + CD_LANE_GAP
    lane_y = [-CD_FIRST_LANE - lane_step * n for n in range(n_lanes)]

    # the name rows below the last lane: the better half left, the rest right
    name_size = _points(style["name_size"])
    first_row = (lane_y[-1] if lane_y else 0) - CD_NAME_GAP - name_size / 2
    row_step = CD_ROW_STEP * name_size
    half = math.ceil(k / 2)
    row_y = [first_row - row_step * (n if n < half else k - 1 - n) for n in range(k)]
    bottom = first_row - row_step * (half - 1) - name_size

    # the tick labels, the axis title and the critical distance bar above
    tick_size = _points(style["tick_size"])
    title_size = _points(style["title_size"])
    tick_label_y = style["tick_length"] + CD_TICK_LABEL_GAP
    title_y = tick_label_y + 1.2 * tick_size + CD_AXIS_TITLE_GAP
    top = title_y + 1.3 * title_size
    distance_y = None
    if result["critical_distance"] is not None:
        distance_y = top + CD_DISTANCE_GAP
        top = distance_y + CD_DISTANCE_CAP + 2 + 1.3 * tick_size
    return CDLayout(
        placed, lane_y, row_y, tick_label_y, title_y, distance_y, top, bottom
    )


def _shows_ranks(settings: dict) -> bool:
    """Whether the names carry their average ranks: part of the diagram, unless refused."""

    show_values = settings.get("show_values")
    if show_values is None:
        show_values = config.get("chart_default_show_values")
    return show_values is None or bool(show_values)


def _name_labels(ranks: dict, show_ranks: bool) -> List[str]:
    """Each model's printed name, its average rank on the side facing the axis."""

    if not show_ranks:
        return [str(model) for model in ranks]
    half = math.ceil(len(ranks) / 2)
    return [
        f"{model}  {rank:.2f}" if n < half else f"{rank:.2f}  {model}"
        for n, (model, rank) in enumerate(ranks.items())
    ]


def _name_font(style: dict) -> dict:
    return {
        **get_text_style("general"),
        "fontsize": style["name_size"],
        "color": style["name_color"],
    }


def fit_names(
    measure: Callable[[float], List[float]], size: float, width: float, point: float
) -> Tuple[float, Tuple[float, float], float]:
    """Shrink the names until both sides leave the rank axis its share.

    Args:
        measure: The width of every name at a font size, in rank order.
        size: The font size to start from, in points.
        width: The width of the axes, in the unit `measure` returns.
        point: One point in that unit.

    Returns:
        The font size, the widest name of the left and the right side, and
        how far the names still overrun their room at the smallest size.
    """

    def sides(size: float) -> Tuple[float, float]:
        widths = measure(size)
        half = math.ceil(len(widths) / 2)
        return max(widths[:half]), max(widths[half:])

    room = (1 - CD_MIN_AXIS_SHARE) * width
    room -= 2 * (CD_ELBOW_REACH + CD_NAME_PAD) * point
    smallest = min(size, CD_NAME_MIN_SIZE)
    widest = sides(size)
    # glyph widths round to whole pixels, so one step can fall short
    while sum(widest) > room and size > smallest:
        size = max(0.98 * size * room / sum(widest), smallest)
        widest = sides(size)
    return size, widest, sum(widest) - room


def _line_count(key: str, text: str, width: float) -> int:
    """The lines a figure text takes; only the description wraps to the width."""

    if key == "description":
        artist = Text(text=text, **get_text_style(key))
        text = _wrapped(text, width, artist, text_to_path)
    return text.count("\n") + 1


def cd_figure_height(result: dict, chart_style: dict, settings: dict) -> float:
    """The default figure height for a critical difference result, in inches.

    The diagram at its own size, with the names as small as the default width
    makes them, plus the lines of the figure texts in `settings`.
    """

    # the name size the default width leaves, measured unhinted in points
    style = get_critical_difference_style(chart_style)
    labels = _name_labels(result["ranks"], _shows_ranks(settings))
    font = _name_font(style)

    def measure(size: float) -> List[float]:
        prop = FontProperties(
            family=font["family"],
            style=font["style"],
            weight=font["fontweight"],
            size=size,
        )
        return [
            text_to_path.get_text_width_height_descent(label, prop, False)[0]
            for label in labels
        ]

    width = FIG_SIZE.DEFAULT[0] * POINTS_PER_INCH
    size, _, _ = fit_names(measure, _points(style["name_size"]), width, 1)

    # the diagram and the figure texts around it
    layout = cd_layout(result, {**style, "name_size": size})
    texts = sum(
        CD_FIGURE_TEXT_STEP
        * _points(get_text_style(key)["fontsize"])
        * _line_count(key, settings[key], width - CD_FIGURE_MARGIN)
        for key in CD_FIGURE_TEXTS
        if settings.get(key)
    )
    points = layout.top - layout.bottom + texts + CD_FIGURE_MARGIN
    return points / POINTS_PER_INCH


# ================================================
# Critical Difference Layer
# ================================================


class CriticalDifferenceLayer(Layer):
    """One critical difference diagram from a `critical_difference` result (ADR 0103).

    The layer owns its axes, as the Sankey layer does: the axis is off and
    the layer fixes its own limits, so the panel applies no furniture,
    scales, or limits. It only draws; the result was computed at build.
    Its limits make room for every text, so none counts in the layout engine.
    """

    overlayable = False
    takes_color = False

    kind = "criticaldifference"
    bare = True

    def __init__(self, chart: dict, settings: dict):
        self.result = chart["result"]
        super().__init__(chart, settings)

    def _resolve_style(self) -> None:
        self.cd_style = get_critical_difference_style(self.style)
        general = get_text_style("general")
        self.name_font = _name_font(self.cd_style)
        self.tick_font = {
            **general,
            "fontsize": self.cd_style["tick_size"],
            "color": self.cd_style["axis_color"],
        }
        self.title_font = get_text_style("xlabel")
        self.show_ranks = _shows_ranks(self.settings)
        self.layout = cd_layout(self.result, self.cd_style)

    def _name_texts(self, ax: plt.Axes) -> list:
        """The name of every model, placed by the fit."""

        ranks = self.result["ranks"]
        half = math.ceil(len(ranks) / 2)
        labels = _name_labels(ranks, self.show_ranks)
        return [
            ax.text(
                0,
                0,
                label,
                ha="right" if n < half else "left",
                va="center",
                zorder=4,
                in_layout=False,
                **self.name_font,
            )
            for n, label in enumerate(labels)
        ]

    def _fit(
        self,
        ax: plt.Axes,
        texts: list,
        elbows: list,
        tick_labels: list,
        renderer,
    ) -> bool:
        """Fit the diagram to the axes: the limits, the names and the tick labels.

        Names too wide to leave the axis its share shrink. Returns whether
        they are cut off even at the smallest size.
        """

        k = len(self.result["ranks"])
        half = math.ceil(k / 2)
        box = ax.get_window_extent(renderer)
        width = box.width
        pixels_per_point = ax.figure.dpi / POINTS_PER_INCH
        reach = (CD_ELBOW_REACH + CD_NAME_PAD) * pixels_per_point

        def measure(size: float) -> List[float]:
            for text in texts:
                text.set_fontsize(size)
            return [t.get_window_extent(renderer).width for t in texts]

        size, sides, overrun = fit_names(
            measure, _points(self.cd_style["name_size"]), width, pixels_per_point
        )

        # names still too wide spill past both edges, never over the axis
        left, right = ((side + reach) / width for side in sides)
        share = max(1 - left - right, CD_MIN_AXIS_SHARE)
        left *= (1 - share) / (left + right)
        span = (k - 1) / share

        # a critical distance longer than the rank axis takes room on the right
        distance = self.result["critical_distance"]
        if distance is not None:
            cap = self.cd_style["distance_width"] / 2 * pixels_per_point / width
            span = max(span, distance / (1 - left - cap))
            share = (k - 1) / span
        xmin = 1 - left * span
        ax.set_xlim(xmin, xmin + span)

        # the rows follow the fitted name size; one unit is one point, so a
        # taller axes leaves space below the diagram instead of stretching it
        layout = cd_layout(self.result, {**self.cd_style, "name_size": size})
        height = max(box.height / pixels_per_point, layout.top - layout.bottom)
        ax.set_ylim(layout.top - height, layout.top)

        # the elbow ends a fixed reach past the axis ends, the name past it
        per_point = span / width * pixels_per_point
        elbow, pad = CD_ELBOW_REACH * per_point, CD_NAME_PAD * per_point
        ranks = self.result["ranks"].values()
        for n, (text, line, rank) in enumerate(zip(texts, elbows, ranks)):
            end, y = 1 - elbow if n < half else k + elbow, layout.row_y[n]
            line.set_data([rank, rank, end], [0, y, y])
            text.set_position((end - pad if n < half else end + pad, y))

        # every step-th whole rank keeps its label, so no two labels touch
        # hidden labels measure as empty, so the last fit's are shown first
        for label in tick_labels:
            label.set_visible(True)
        room = width * share / (k - 1)
        widest = max(t.get_window_extent(renderer).width for t in tick_labels)
        step = max(
            1, math.ceil((widest + CD_TICK_LABEL_ROOM * pixels_per_point) / room)
        )
        for n, label in enumerate(tick_labels):
            label.set_visible(n % step == 0)
        return overrun > CD_NAME_SPILL * pixels_per_point

    def draw(self, ax: plt.Axes, ctx: DrawContext) -> None:
        style = self.cd_style
        layout = self.layout
        ranks = self.result["ranks"]
        k = len(ranks)
        ax.set_ylim(layout.bottom, layout.top)

        # the elbow line from each rank down to its name, placed with the names
        texts = self._name_texts(ax)
        elbows = [
            ax.plot(
                [rank, rank, rank],
                [0, y, y],
                color=style["line_color"],
                linewidth=style["line_width"],
                solid_joinstyle="miter",
                zorder=1,
            )[0]
            for rank, y in zip(ranks.values(), layout.row_y)
        ]
        for elbow, (model, rank) in zip(elbows, ranks.items()):
            datum = {"label": model, "average rank": round(rank, 2)}
            self.register_hover(elbow, lambda _, datum=datum: datum)

        # the rank axis: whole-rank ticks with labels, half-rank ticks between
        ax.plot(
            [1, k],
            [0, 0],
            color=style["axis_color"],
            linewidth=style["axis_width"],
            solid_capstyle="butt",
            zorder=2,
        )
        tick_labels = []
        for step in range(2 * (k - 1) + 1):
            tick = 1 + step / 2
            whole = step % 2 == 0
            length = style["tick_length"] * (1 if whole else 0.5)
            ax.plot(
                [tick, tick],
                [0, length],
                color=style["axis_color"],
                linewidth=style["axis_width"],
                zorder=2,
            )
            if whole:
                tick_labels.append(
                    ax.text(
                        tick,
                        layout.tick_label_y,
                        str(int(tick)),
                        ha="center",
                        va="bottom",
                        in_layout=False,
                        **self.tick_font,
                    )
                )
        ax.text(
            (1 + k) / 2,
            layout.title_y,
            CD_AXIS_TITLE,
            ha="center",
            va="bottom",
            in_layout=False,
            **self.title_font,
        )

        # fit now and at every draw, since the dpi and the layout both move the
        # names; limits the last fit did not set are the user's zoom, kept
        marks = (ax, texts, elbows, tick_labels)
        self._fit(*marks, ax.figure.canvas.get_renderer())
        fitted, warned = (ax.get_xlim(), ax.get_ylim()), False

        def refit(renderer) -> None:
            nonlocal fitted, warned
            _defer_fit(ax, refit)
            if (ax.get_xlim(), ax.get_ylim()) != fitted:
                return
            cut_off = self._fit(*marks, renderer)
            fitted = (ax.get_xlim(), ax.get_ylim())
            if cut_off and not warned:
                warned = True
                warnings.warn(
                    "Critical difference diagram names are cut off: they do not "
                    "fit beside the rank axis even at their smallest size. A "
                    "larger `figsize` fits them.",
                    stacklevel=caller_stacklevel((PACKAGE_ROOT, MATPLOTLIB_ROOT)),
                )

        _defer_fit(ax, refit)

        # each tie group: a flat-ended bar from best to worst, a dot per member
        for group, lane in layout.placed:
            y = layout.lane_y[lane]
            ax.plot(
                [ranks[group[0]], ranks[group[-1]]],
                [y, y],
                color=style["group_color"],
                linewidth=style["group_width"],
                solid_capstyle="butt",
                zorder=3,
            )
            ax.plot(
                [ranks[m] for m in group],
                [y] * len(group),
                linestyle="none",
                marker="o",
                markersize=style["dot_size"],
                markerfacecolor=style["group_color"],
                markeredgecolor=style["dot_edge_color"],
                markeredgewidth=style["dot_edge_width"],
                zorder=3,
            )

        # the critical distance above the axis, from rank 1 (Nemenyi only)
        distance = self.result["critical_distance"]
        y = layout.distance_y
        if distance is not None and y is not None:
            ends = (1, 1 + distance)
            line = {
                "color": style["distance_color"],
                "linewidth": style["distance_width"],
                "zorder": 2,
            }
            ax.plot(ends, [y, y], solid_capstyle="butt", **line)
            for x in ends:
                ax.plot([x, x], [y - CD_DISTANCE_CAP, y + CD_DISTANCE_CAP], **line)
            ax.text(
                1 + distance / 2,
                y + CD_DISTANCE_CAP + 2,
                f"CD = {distance:.2f}",
                ha="center",
                va="bottom",
                in_layout=False,
                **{**self.tick_font, "color": style["distance_color"]},
            )
        ax.axis("off")
