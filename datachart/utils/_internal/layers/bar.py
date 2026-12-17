"""Bar family layers: bar, gantt, histogram, and KDE."""

from collections import defaultdict
from dataclasses import replace
from datetime import date
import math
from typing import Callable, List, Optional
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.collections import LineCollection
from matplotlib.container import BarContainer
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import FancyArrowPatch, Patch
from matplotlib.textpath import text_to_path
from matplotlib.transforms import Bbox, ScaledTranslation
from ..colors import create_color_cycle
from ..validate import (
    AXIS_TEMPORAL,
    validate_gantt_arrow_entry,
    validate_gantt_sort_by,
    validate_sort_by,
)
from ..config_helpers import (
    get_bar_style,
    get_corner_radius,
    get_hline_style,
    get_lollipop_style,
    get_gantt_style,
    get_hist_style,
    get_kde_style,
    get_vline_style,
)
from ...stats import kde1d
from ....constants import (
    COLORBAR_LOCATION,
    FONT_WEIGHT,
    GANTT_ARROW_ENTRY,
    GANTT_SORT_KEY,
    GANTT_VALUE,
    HISTOGRAM_TYPE,
    ORIENTATION,
    AXIS_SCALE,
    SORT,
    VALUE_FORMAT,
)
from ....config import config
from .base import (
    BarSlotMixin,
    BinnedMarksMixin,
    COLORBAR_FRACTION,
    DEFAULT_NUM_BINS,
    DEFAULT_ORIENTATION,
    EMPHASIS_BACKGROUND,
    EMPHASIS_Z_OFFSET,
    HighlightCue,
    HIGHLIGHT_WIDTH_SCALE,
    HistSlot,
    Layer,
    LengthFromZeroMixin,
    MARKER_ROLE_ORDER,
    NO_LEGEND,
    OverprintMixin,
    RoundedBar,
    TEXT_ANNOTATION_ZORDER,
    UnclippedMarksMixin,
    ValueLabel,
    _add_value_label,
    _apply_cycle_hatch,
    _bar_records,
    _category_positions,
    _error_reach,
    _fill_role,
    _format_value,
    _interval_texts,
    _is_bar_record,
    _legend_mark,
    _point_resolver,
    _present_range,
    _reference_color,
    _px_to_points,
    _record_emphasis,
    _scalar,
    _span_text,
    _text_width,
    _vertex_coordinate,
    _yerr_distances,
    axis_kind,
    get_chart_data,
    get_chart_observations,
    resolve_bins,
    resolve_value_kind,
)
from .ticks import _auto_format, _column_tz, date_labels, to_date_numbers


def _axis_formatter(ax: plt.Axes, which: str) -> Callable:
    """The formatter the axis uses for its own coordinates."""

    return getattr(ax, f"format_{which}data")


# the clear space between neighbouring pyramid band labels, in points
BAND_LABEL_GAP = 1.0


# matplotlib sizes a line of text by the ascent and descent of these glyphs
LINE_HEIGHT_GLYPHS = "lp"


class _BandLabels(mticker.Formatter):
    """A pyramid's band labels on every k-th band, counted from the first.

    k is the smallest step at which neighbouring labels clear each other by
    a gap. It is measured at draw, from the tick font's line height and the
    axis length in points, so a figure that fits every label shows them all.
    """

    def __init__(self, labels: dict, rotation: float):
        self.labels = labels
        self.rotation = rotation

    def __call__(self, x, pos=None):
        return self.labels.get(round(x), "")

    def format_ticks(self, values):
        step = self._step()
        return [self(x) if round(x) % step == 0 else "" for x in values]

    def _step(self) -> int:
        """The smallest band step whose labels clear each other."""

        # the length one band takes along the axis, in points
        axis = self.axis
        lo, hi = sorted(axis.get_view_interval())
        if not hi > lo or not self.labels:
            return 1
        band = _px_to_points(axis.axes, axis.axes.bbox.height) / (hi - lo)

        # each label's reach along the axis at the tick font, rotated as drawn
        font = axis.get_major_ticks(1)[0].label1.get_fontproperties()
        _, height, _ = text_to_path.get_text_width_height_descent(
            LINE_HEIGHT_GLYPHS, font, ismath=False
        )
        widest = max(_text_width(label, font) for label in self.labels.values())
        angle = math.radians(self.rotation)
        reach = height * abs(math.cos(angle)) + widest * abs(math.sin(angle))

        return max(1, math.ceil((reach + BAND_LABEL_GAP) / band))


class BarLayer(LengthFromZeroMixin, BarSlotMixin, OverprintMixin, Layer):
    kind = "bar"
    color_style = "bar_style"
    labels_past_mark = True
    on_category_axis = True

    def _resolve_style(self):
        orientation = self.settings.get("orientation") or DEFAULT_ORIENTATION
        self.is_horizontal = orientation == ORIENTATION.HORIZONTAL
        self.is_pyramid = bool(self.settings.get("pyramid"))
        # a pyramid's band labels by category position, named at draw
        self.band_labels = None
        self.bar_style = get_bar_style(self.style, self.is_horizontal)
        self.corner_radius = get_corner_radius(self.style, "plot_bar_corner_radius")
        self.errors = _yerr_distances(self.chart, self.settings)
        self.record_roles = _record_emphasis(self.chart)
        self._resolve_value_labels()

    @property
    def stack_group(self) -> Optional[str]:
        return self.chart.get("stack_group")

    def labels(self) -> Optional[np.ndarray]:
        return get_chart_data("label", self.chart)

    def y_values(self) -> Optional[np.ndarray]:
        return get_chart_data("y", self.chart)

    def bracket_values(self) -> Optional[dict]:
        labels, values = self.labels(), self.y_values()
        if labels is None or values is None:
            return None
        # a bar is one value at its label, where a group is many
        return {label: [value] for label, value in zip(labels, values)}

    def error_reach(self) -> Optional[tuple]:
        return _error_reach(self.y_values(), self.axis_errors)

    def value_data(self):
        return self.y_values()

    def y_range(self):
        return _present_range(self.y_values())

    @property
    def axis_errors(self) -> Optional[np.ndarray]:
        """The errors below and above each value, along the value axis."""

        # a pyramid's left side draws leftwards, so its high reaches left
        if self.errors is not None and self.chart.get("is_left_side"):
            return self.errors[::-1]
        return self.errors

    @property
    def bar_width(self) -> float:
        """The layer's resolved `plot_bar_width`, as a fraction of the category width."""
        key = "height" if self.is_horizontal else "width"
        return self.bar_style.get(key, config["plot_bar_width"])

    def _name_bands(self, category_index: dict) -> dict:
        """Each category position's tick text; dates print through the y format."""

        names = list(category_index.keys())
        if axis_kind(names) == AXIS_TEMPORAL:
            names = date_labels(names, self.settings.get("yticks_format"))
        return dict(zip(category_index.values(), names))

    def apply_row_ticks(self, ax, rotation: float) -> bool:
        """Tick every pyramid band and label as many as clear each other.

        Bands the chart labels itself through `yticks` or `yticklabels` are
        left to the panel and the user's ticks.
        """

        user_ticks = (
            self.chart.get(key) is not None for key in ("yticks", "yticklabels")
        )
        if not self.is_pyramid or not self.band_labels or any(user_ticks):
            return False
        ax.yaxis.set_major_locator(mticker.FixedLocator(list(self.band_labels)))
        ax.yaxis.set_major_formatter(_BandLabels(self.band_labels, rotation))
        ax.tick_params(axis="y", labelrotation=rotation)
        return True

    def draw(self, ax, ctx):
        y = self.y_values()
        labels = self.labels()
        if y is None or labels is None:
            return

        errors = self.errors
        # each bar sits at its label's place on the panel's category axis
        x = _category_positions(labels, ctx.category_index)
        if self.is_pyramid:
            self.band_labels = self._name_bands(ctx.category_index)

        bar_style = self._merge_color("color", ctx.color, self.bar_style)
        if ctx.z_order is not None:
            bar_style["zorder"] = ctx.z_order
        if ctx.alpha is not None:
            bar_style["alpha"] = ctx.alpha
        _apply_cycle_hatch(bar_style, ctx)
        cue = self._apply_fill_emphasis(bar_style, ctx.emphasis, ctx)

        slot = ctx.bar_slot
        x_offset = 0.0
        if slot is not None:
            bar_style["height" if self.is_horizontal else "width"] = slot.width
            x_offset = slot.offset
            if slot.bottom is not None:
                bar_style["left" if self.is_horizontal else "bottom"] = slot.bottom
            if not slot.show_yerr:
                errors = None

        drawn_errors = None if errors is None else self.axis_errors
        error_range = {("xerr" if self.is_horizontal else "yerr"): drawn_errors}

        draw_func = ax.barh if self.is_horizontal else ax.bar
        bars = draw_func(
            x + x_offset,
            y,
            label=self.label(ctx),
            **error_range,
            **bar_style,
        )
        if self.corner_radius:
            # inside a stack only the outer segment rounds
            outer = slot.outer if slot is not None else None
            for i, bar in enumerate(bars.patches):
                if outer is None or outer[i]:
                    RoundedBar.adopt(bar, self.corner_radius, self.is_horizontal)
        self._etch(bars.patches)
        self._draw_cue(bars.patches, cue)
        self._overprint(ctx, bars.patches)
        roles = self._record_roles(ctx.emphasis, len(bars))
        self._apply_patch_emphasis(bars.patches, roles, ctx)
        self._name_legend_patch(bars, roles)
        # each bar reports its category position (the axis names it) and its
        # own value, never the stack total; a pyramid side draws negative
        # values, so they read as passed, like the labels
        values = np.abs(y) if self.is_pyramid else y
        self.register_hover(
            bars,
            _point_resolver(
                self.label(ctx),
                x,
                values,
                self.is_horizontal,
                intervals=_interval_texts(values, errors),
            ),
        )

        if self.show_values and ctx.emphasis != EMPHASIS_BACKGROUND:
            # pyramid sides draw as signed data but display positive
            # magnitudes (ADR 0017); a muted bar prints no value
            magnitude = abs if self.is_pyramid else (lambda v: v)
            self._label_bars(
                ax,
                bars,
                labels=[
                    (
                        ""
                        if role == EMPHASIS_BACKGROUND
                        else _format_value(self.value_format, magnitude(v))
                    )
                    for v, role in zip(y, roles)
                ],
                stacked=slot is not None and slot.bottom is not None,
            )


# the matplotlib setting each lollipop style key falls back to when unset
LOLLIPOP_STYLE_DEFAULTS = {
    "stem_width": "lines.linewidth",
    "dot_size": "lines.markersize",
    "dot_edge_width": "lines.markeredgewidth",
}


# the zero line sits just under the lowest stem a lollipop draws
LOLLIPOP_ZERO_LINE_Z_GAP = 0.01


# a lollipop's dot sits just above its stem, and its error bar above the dot
LOLLIPOP_DOT_Z_OFFSET = 0.1


LOLLIPOP_ERROR_Z_OFFSET = 0.11


# an unset error color draws black, as matplotlib draws a bar's error bars
LOLLIPOP_DEFAULT_ERROR_COLOR = "#000000"


# grouped stems sit this share of a bar slot's offset from the category
# centre, so each category's stems read as one group (ADR 0097)
LOLLIPOP_GROUP_SQUEEZE = 0.5


# stems stacked end to end hide where each segment starts (ADR 0097)
LOLLIPOP_STACK_ERROR = (
    "`bar_mode='stack'` does not combine with `bar_mark='lollipop'`: stacked "
    "stems cannot be read. Use bar_mode='group' or 'overlay', or bar_mark='bar'."
)


LOLLIPOP_STACK_GROUP_ERROR = (
    "`stack_group` does not combine with `bar_mark='lollipop'`: stacked stems "
    "cannot be read. Leave `stack_group` unset, or use bar_mark='bar'."
)


def _flatten(color, alpha: float, ground) -> tuple:
    """`color` at `alpha` laid over `ground`, as one opaque color."""

    rgb, base = to_rgb(color), to_rgb(ground)
    return tuple(alpha * c + (1 - alpha) * b for c, b in zip(rgb, base))


class LollipopStems(LineCollection):
    """A lollipop series' stems, carrying its dot so the legend draws both.

    `dot_face` is the dot's fill (None fills it with the stem color),
    `dot_size` its diameter and `dot_edge_width` its edge, in points.
    """

    dot_face = None
    dot_size = 0.0
    dot_edge_width = 0.0


class LollipopLayer(UnclippedMarksMixin, BarLayer):
    """A bar series drawn as lollipops: a stem from zero and a dot at each value.

    It keeps the bar capabilities (category slots, sort, emphasis rules) and
    changes only the drawing. Stem and dot draw opaque, the series color laid
    over the axes background, so the dot shows no darker rim where they meet.
    """

    # a thin stem along a category grid line would vanish into it
    category_gridless = True

    def _resolve_style(self):
        super()._resolve_style()
        # an unset key takes matplotlib's line default, as a None marker size does
        style = get_lollipop_style(self.style)
        self.lollipop_style = {
            key: style.get(key, plt.rcParams[default])
            for key, default in LOLLIPOP_STYLE_DEFAULTS.items()
        }
        # the zero line is a reference line across the value axis (ADR 0093)
        get_line_style = get_vline_style if self.is_horizontal else get_hline_style
        self.zero_line_style = get_line_style({})
        self.zero_line_style.setdefault("color", _reference_color())

    def takes_hatch(self) -> bool:
        # a stem and a dot have no area to hatch
        return False

    def _footprint(self, ax, positions: np.ndarray, width: float) -> None:
        """Claim the data limits a bar in the same slot would, so both frame alike."""

        ends = np.concatenate([positions - width / 2, positions + width / 2])
        points = np.column_stack([ends, np.zeros_like(ends)])
        ax.update_datalim(points[:, ::-1] if self.is_horizontal else points)

    def _mark_color(self, ctx, role: Optional[str]) -> tuple:
        """The opaque color of a mark with the emphasis `role`."""

        if role == EMPHASIS_BACKGROUND:
            return _flatten(self.muted_color, self.muted_alpha, self.ground)
        color = ctx.color or self.bar_style.get("color") or "C0"
        alpha = ctx.alpha if ctx.alpha is not None else self.bar_style.get("alpha", 1)
        return _flatten(color, alpha, self.ground)

    def _label_dots(self, ax, ends: np.ndarray, values: np.ndarray, errors) -> None:
        """Print each value past its dot and error bar, on the side its stem points to.

        The anchor is the dot's edge or the error bar's end, whichever reaches
        farther on screen; side and anchor are read at draw time, once the
        limits fixed the value axis direction and the layout fixed the scale.
        """

        style = self.lollipop_style
        radius = (style["dot_size"] + style["dot_edge_width"]) / 2
        along = 0 if self.is_horizontal else 1
        for i, (point, value) in enumerate(zip(ends, values)):
            # the error bar runs on past the value, away from zero in data
            reach = np.array(point, dtype=float)
            if errors is not None and np.isfinite(errors[0][i]):
                reach[along] += -errors[0][i] if value < 0 else errors[1][i]
            base = np.array(point, dtype=float)
            base[along] = 0
            label = _add_value_label(
                ax,
                ValueLabel(
                    _format_value(self.value_format, value),
                    base,
                    point,
                    reach,
                    horizontal=self.is_horizontal,
                    padding=self.value_padding,
                    radius=radius,
                    zorder=TEXT_ANNOTATION_ZORDER,
                    **self.value_font,
                ),
            )
            # a dot or error bar end cropped by a user limit takes its label
            self.register_limit_mark(label, *point)
            self.register_limit_mark(label, *reach)

    def draw(self, ax, ctx):
        y = self.y_values()
        labels = self.labels()
        if y is None or labels is None:
            return

        # each stem sits at its label's place, inside the panel's bar slot,
        # and frames the axes as the bar in that slot would
        x = _category_positions(labels, ctx.category_index)
        slot = ctx.bar_slot
        # a composed panel may stack what the bar front rejects
        if slot is not None and slot.bottom is not None:
            raise ValueError(LOLLIPOP_STACK_ERROR)
        offset = 0.0 if slot is None else slot.offset
        width = self.bar_width if slot is None or slot.width is None else slot.width
        self._footprint(ax, x + offset, width)
        positions = x + offset * LOLLIPOP_GROUP_SQUEEZE

        # error bars ride on the dots, which then draw hollow (ADR 0097)
        errors = self.errors
        if slot is not None and not slot.show_yerr:
            errors = None
        face = self.ground if errors is not None else None
        intervals = _interval_texts(y, errors)

        # a layer role covers every mark; else each record keeps its own
        roles = self._record_roles(ctx.emphasis, len(y))
        if ctx.emphasis is not None:
            roles = [ctx.emphasis] * len(y)
        z_base = ctx.z_order if ctx.z_order is not None else self.bar_style["zorder"]

        # draw the stems and dots of each role; z keeps muted ones lowest
        self.zero_line_zorder = math.inf
        legend_label = self.label(ctx)
        all_muted = all(r == EMPHASIS_BACKGROUND for r in roles)
        for role in MARKER_ROLE_ORDER:
            index = np.array(
                [i for i, r in enumerate(roles) if r == role and np.isfinite(y[i])],
                dtype=int,
            )
            if not index.size:
                continue
            z = z_base + (EMPHASIS_Z_OFFSET[role] if role is not None else 0)
            self.zero_line_zorder = min(
                self.zero_line_zorder, z - LOLLIPOP_ZERO_LINE_Z_GAP
            )
            # the series' first unmuted stems stand for it in the legend; a
            # series muted record by record keeps its entry, as bars do
            named = legend_label is not None and (
                role != EMPHASIS_BACKGROUND or all_muted
            )
            dots = self._draw_lollipops(
                ax,
                np.column_stack([positions[index], y[index]]),
                None if errors is None else errors[:, index],
                color=self._mark_color(ctx, role),
                face=face,
                z=z,
                label=legend_label if named else NO_LEGEND,
                # a muted lollipop prints no value, as a muted bar does
                show_values=self.show_values and role != EMPHASIS_BACKGROUND,
                width_scale=HIGHLIGHT_WIDTH_SCALE if ctx.has_cue(role) else 1,
            )
            if named:
                legend_label = None
            self.register_hover(
                dots,
                _point_resolver(
                    self.label(ctx),
                    x[index],
                    y[index],
                    self.is_horizontal,
                    intervals=intervals and [intervals[i] for i in index],
                ),
            )

    def _draw_lollipops(
        self,
        ax,
        ends,
        errors,
        color,
        face,
        z: float,
        label,
        show_values: bool,
        width_scale: float,
    ):
        """Draw one stem, dot and optional error bar per (position, value) in `ends`.

        Returns the dots, which stand for the marks on hover.
        """

        # the stems rise from zero, so the value axis ends there, as bars do
        style = dict(self.lollipop_style)
        for key in ("stem_width", "dot_edge_width"):
            style[key] *= width_scale
        values = ends[:, 1].copy()
        starts = np.column_stack([ends[:, 0], np.zeros(len(ends))])
        segments = np.stack([starts, ends], axis=1)
        if self.is_horizontal:
            segments, ends = segments[:, :, ::-1], ends[:, ::-1]
        stems = LollipopStems(
            segments,
            colors=[color],
            linewidths=style["stem_width"],
            capstyle="butt",
            zorder=z,
            label=label,
        )
        stems.dot_face = face
        stems.dot_size = style["dot_size"]
        stems.dot_edge_width = style["dot_edge_width"]
        getattr(stems.sticky_edges, "x" if self.is_horizontal else "y").append(0)
        ax.add_collection(stems)

        # the dots, hollow under error bars, which draw above them
        dots = ax.scatter(
            ends[:, 0],
            ends[:, 1],
            s=style["dot_size"] ** 2,
            color=[face or color],
            edgecolors=[color],
            linewidths=style["dot_edge_width"],
            zorder=z + LOLLIPOP_DOT_Z_OFFSET,
            label=NO_LEGEND,
        )
        self.register_marks(ax, dots)
        if errors is not None:
            ax.errorbar(
                *ends.T,
                **{("xerr" if self.is_horizontal else "yerr"): errors},
                fmt="none",
                ecolor=self.bar_style.get("ecolor") or LOLLIPOP_DEFAULT_ERROR_COLOR,
                zorder=z + LOLLIPOP_ERROR_Z_OFFSET,
                label=NO_LEGEND,
            )

        # the values print past the dots
        if show_values:
            self._label_dots(ax, ends, values, errors)
        return dots


# the gantt value labels print whole days and whole percents by default
GANTT_DURATION_FORMAT = "{x:.0f}d"


GANTT_PROGRESS_FORMAT = VALUE_FORMAT.PERCENT_INT


# the dependency arrow head, in points, and the elbow it bends through
GANTT_ARROW_SCALE = 8


GANTT_ARROW_CONNECTION = "angle,angleA=0,angleB=90,rad=0"


GANTT_ARROW_FROM_LEFT = "angle,angleA=90,angleB=0,rad=0"


# a milestone prints its date as the day and month unless a format is set
GANTT_MILESTONE_FORMAT = "%d %b"


GANTT_MILESTONE_Z_OFFSET = 0.2


# the today label sits this many points off the foot of its line
GANTT_TODAY_LABEL_OFFSET = 3


# the progress bar darkens the task color by this much toward black
GANTT_PROGRESS_DARKEN = 0.35


# the progress bar sits just above its task bar
GANTT_PROGRESS_Z_OFFSET = 0.1


def _darken(color, amount: float) -> str:
    """The color moved `amount` (0–1) of the way to black."""

    return to_hex(tuple(c * (1 - amount) for c in to_rgb(color)))


def gantt_tasks(chart: dict) -> list:
    """The chart's task records, in drawing order."""

    data = chart.get("data")
    if not isinstance(data, list):
        return []
    return [record for record in data if isinstance(record, dict)]


def gantt_durations(tasks: list) -> np.ndarray:
    """Each task's duration in days, from its temporal `start` and `end`."""

    if not tasks:
        return np.array([], dtype=float)
    starts = to_date_numbers([task["start"] for task in tasks])
    ends = to_date_numbers([task["end"] for task in tasks])
    return ends - starts


def _gantt_cluster(tasks: list, index: int):
    """The row cluster of a task: its group, or the task alone without one."""

    group = tasks[index].get("group")
    return ("task", index) if group is None else group


def sort_gantt_charts(charts: List[dict], settings: dict) -> List[dict]:
    """The charts with their task rows in `sort` order by `sort_by` (ADR 0049).

    By start, every row orders by its start; by group, rows cluster by group,
    groups ordered by their earliest start and tasks within a group by start.
    A task without a group forms its own cluster. Ties keep input order.
    """

    sort = settings.get("sort")
    sort_by = validate_gantt_sort_by(sort, settings.get("sort_by"))
    if sort is None:
        return charts

    sign = -1 if sort == SORT.DESCENDING else 1
    sorted_charts = []
    for chart in charts:
        tasks = gantt_tasks(chart)
        if not tasks:
            sorted_charts.append(chart)
            continue
        starts = to_date_numbers([task["start"] for task in tasks])
        if sort_by == GANTT_SORT_KEY.GROUP:
            earliest = {}
            for index in range(len(tasks)):
                key = _gantt_cluster(tasks, index)
                earliest[key] = min(earliest.get(key, starts[index]), starts[index])
            order = sorted(
                range(len(tasks)),
                key=lambda i: (
                    sign * earliest[_gantt_cluster(tasks, i)],
                    sign * starts[i],
                ),
            )
            # a group's rows stay contiguous even when two groups start together
            clusters = {}
            for i in order:
                clusters.setdefault(_gantt_cluster(tasks, i), []).append(i)
            order = [i for cluster in clusters.values() for i in cluster]
        else:
            order = sorted(range(len(tasks)), key=lambda i: sign * starts[i])
        sorted_charts.append(
            {
                **chart,
                "data": [tasks[i] for i in order],
                # colors follow the input order, so a sort never recolors
                "group_order": gantt_groups(tasks),
            }
        )
    return sorted_charts


def gantt_groups(tasks: list) -> list:
    """The task groups in first-seen order; ungrouped tasks name none."""

    groups = []
    for task in tasks:
        if task.get("group") is not None and task["group"] not in groups:
            groups.append(task["group"])
    return groups


class GanttLayer(BarLayer):
    """One range bar per task over a temporal value axis (ADR 0049).

    Draws on the bar layer's geometry: `barh` with each bar's left edge at
    the task start and its width the duration, through the panel's slotting.
    """

    # tasks colour by group from their own cycle, so a bar colour is no series colour
    color_style = None

    kind = "gantt"
    # task rows place themselves by task, off the category axis
    on_category_axis = False

    def length_signs(self, stacked: bool = False) -> tuple:
        # a task bar spans its dates, so a value axis off zero cuts no length
        return (False, False)

    def _resolve_style(self):
        self.is_horizontal = True
        self.is_pyramid = False
        self.errors = None
        self.gantt_style = get_gantt_style(self.style)
        bar_keys = ("color", "alpha", "hatch", "linewidth", "edgecolor", "zorder")
        self.bar_style = {k: v for k, v in self.gantt_style.items() if k in bar_keys}
        self.arrow_entry = validate_gantt_arrow_entry(
            self.gantt_style.get("dependency_entry")
        )
        self.show_headers = bool(self.settings.get("show_group_headers"))
        tasks = gantt_tasks(self.chart)
        if self.show_headers:
            # a header stands over its whole group, so the group's rows cluster
            clusters = {}
            for index in range(len(tasks)):
                clusters.setdefault(_gantt_cluster(tasks, index), []).append(index)
            tasks = [tasks[i] for cluster in clusters.values() for i in cluster]
        self.tasks = tasks
        times = [t["start"] for t in tasks] + [t["end"] for t in tasks]
        self.x_tz = _column_tz(times)
        self.starts = (
            to_date_numbers([t["start"] for t in tasks])
            if tasks
            else np.array([], dtype=float)
        )
        self.durations = gantt_durations(tasks)
        self.milestones = self.durations == 0
        # the front validated the task records, their roles included
        self.record_roles = [t.get("emphasis") for t in tasks]
        # the front validated the kind and filled its default
        self.value_mode = resolve_value_kind(self.settings)
        self._resolve_value_labels()
        self.show_values = self.value_mode is not None
        if self.settings.get("value_format") is None:
            self.value_format = (
                GANTT_PROGRESS_FORMAT
                if self.value_mode == GANTT_VALUE.PROGRESS
                else GANTT_DURATION_FORMAT
            )
        self.milestone_format = self.settings.get("xticks_format")
        if _auto_format(self.milestone_format):
            self.milestone_format = GANTT_MILESTONE_FORMAT
        self.show_dependencies = bool(self.settings.get("show_dependencies"))
        # the bars of the last draw stand for their groups in the legend
        self._task_patches = []
        # the progress bar inside each task bar of the last draw
        self._progress_patches = {}

        # the legend lists the groups in row order; one color and hatch per
        # group in input order, so sorting the rows never recolors a group
        self.groups = gantt_groups(tasks)
        groups = self.chart.get("group_order") or self.groups
        cycle = (
            create_color_cycle(config["color_general_multiple"], len(groups), "groups")
            if groups
            else None
        )
        hatches = config.get("plot_hatch_cycle") or []
        self.group_colors = {g: cycle[i]["color"] for i, g in enumerate(groups)}
        self.group_hatches = {
            g: hatches[i % len(hatches)] or None
            for i, g in enumerate(groups)
            if hatches
        }
        self._layout_rows()

        self.today = None
        self.today_label = None
        if self.settings.get("show_today"):
            today = self.settings.get("today") or date.today()
            self.today = float(to_date_numbers([today])[0])
            self.today_label = self.settings.get("today_label")
            line_style = get_vline_style(
                {
                    "plot_vline_color": self.gantt_style.get("today_color"),
                    "plot_vline_style": self.gantt_style.get("today_style"),
                    "plot_vline_width": self.gantt_style.get("today_width"),
                    "plot_vline_alpha": self.gantt_style.get("today_alpha"),
                }
            )
            self.vlines = [({"x": today}, line_style)] + self.vlines

    def _layout_rows(self) -> None:
        """Place the task rows, and under headers each group's header row.

        A header row sits over its group's tasks and a gap of
        `plot_gantt_group_gap` rows opens before every header but the first.
        """

        self.rows = np.arange(len(self.tasks), dtype=float)
        self.header_rows = []
        self.tick_rows = list(self.rows)
        self.tick_labels = [t["task"] for t in self.tasks]
        if not self.show_headers:
            return
        gap = self.gantt_style.get("group_gap", 0.0)
        position = 0.0
        ticks, labels, current = [], [], object()
        for index, task in enumerate(self.tasks):
            group = task.get("group")
            if group is not None and group != current:
                if index > 0:
                    position += gap
                self.header_rows.append((group, position))
                ticks.append(position)
                labels.append(str(group))
                position += 1
            current = group
            self.rows[index] = position
            ticks.append(position)
            labels.append(task["task"])
            position += 1
        self.tick_rows, self.tick_labels = ticks, labels

    def apply_row_ticks(self, ax, rotation: float) -> bool:
        """Label the task rows; group header labels print bold."""

        ax.set_yticks(self.tick_rows, self.tick_labels)
        ax.yaxis.set_major_locator(mticker.FixedLocator(self.tick_rows))
        ax.set_yticklabels(self.tick_labels, rotation=rotation)
        headers = {position for _, position in self.header_rows}
        for position, label in zip(self.tick_rows, ax.get_yticklabels()):
            if position in headers:
                label.set_fontweight(FONT_WEIGHT.BOLD)
        return True

    def labels(self) -> Optional[np.ndarray]:
        if not self.tasks:
            return None
        return np.array([t["task"] for t in self.tasks], dtype=object)

    def y_values(self) -> Optional[np.ndarray]:
        return self.durations if self.tasks else None

    def value_data(self):
        # time is never on a log scale; durations are derived
        return None

    def value_kind(self) -> Optional[str]:
        return AXIS_TEMPORAL if self.tasks else None

    def y_range(self):
        if not self.tasks:
            return None
        return (
            float(np.min(self.starts)),
            float(np.max(self.starts + self.durations)),
        )

    @property
    def bar_width(self) -> float:
        return self.gantt_style.get("height", config["plot_gantt_bar_height"])

    def task_color(self, task: dict, ctx_color: Optional[str]) -> Optional[str]:
        """The task's fill: an explicit bar color, its group's, or the layer's."""

        if "color" in self.bar_style:
            return self.bar_style["color"]
        return self.group_colors.get(task.get("group"), ctx_color)

    def legend_handles(self):
        """One key per task group; a group whose every task is muted stays out."""

        if not self.groups:
            return None
        handles = []
        for group in self.groups:
            members = [i for i, t in enumerate(self.tasks) if t.get("group") == group]
            if all(self.record_roles[i] == EMPHASIS_BACKGROUND for i in members):
                continue
            # an unmuted bar of the group, so the key shows its hatch and etch
            bars = [i for i in members if not self.milestones[i]]
            patch = _legend_mark(
                [self._task_patches[i] for i in bars],
                [self.record_roles[i] for i in bars],
            )
            handle = Patch(facecolor=self.task_color({"group": group}, None))
            if patch is not None:
                handle.update_from(patch)
            handle.set_label(str(group))
            handles.append(handle)
        return handles

    def draw(self, ax, ctx):
        if not self.tasks:
            return

        bar_style = dict(self.bar_style)
        bar_style.pop("color", None)
        if ctx.z_order is not None:
            bar_style["zorder"] = ctx.z_order
        if ctx.alpha is not None:
            bar_style["alpha"] = ctx.alpha
        if not self.groups:
            _apply_cycle_hatch(bar_style, ctx)
        colors = [self.task_color(task, ctx.color) for task in self.tasks]
        cue = self._apply_fill_emphasis(bar_style, ctx.emphasis, ctx, faces=colors)
        if "color" in bar_style:
            colors = [bar_style.pop("color")] * len(self.tasks)

        rows = self.rows
        slot = ctx.bar_slot
        height = self.bar_width
        if slot is not None:
            rows = rows + slot.offset
            height = slot.width if slot.width is not None else height

        bars = ax.barh(
            rows,
            self.durations,
            left=self.starts,
            height=height,
            color=colors,
            label=NO_LEGEND if self.groups else self.label(ctx),
            **bar_style,
        )
        for patch, task, milestone in zip(bars.patches, self.tasks, self.milestones):
            hatch = self.group_hatches.get(task.get("group"))
            if hatch and "hatch" not in bar_style:
                patch.set_hatch(hatch)
            # a milestone is a marker, not a bar; a bar's start pins the axis
            # to it, which would cut a marker at the schedule's end in half
            patch.set_visible(not milestone)
            if milestone:
                patch.sticky_edges.x.clear()
        roles = self._record_roles(ctx.emphasis, len(bars))
        self._task_patches = bars.patches
        self._progress_patches = {}
        # the progress bars inset by the edge their task ends up with
        self._apply_patch_emphasis(bars.patches, roles, ctx)
        self._draw_progress(ax, rows, height, colors, bar_style, roles, ctx)
        self._draw_summaries(ax, bar_style, ctx)
        self._draw_milestones(ax, rows, colors, bar_style, roles, ctx, cue)
        self._etch(bars.patches)
        self._draw_cue(bars.patches, cue)
        self._name_legend_patch(bars, roles)
        self.register_hover(bars, self._task_resolver(self.label(ctx)))

        # date ticks come from the locator, so the rotation applies to the axis
        rotation = self.chart.get("xtickrotate")
        if rotation:
            ax.xaxis.set_tick_params(labelrotation=rotation)

        if self.show_dependencies:
            self._draw_dependencies(ax, rows, height, ctx)
        if self.today_label:
            self._draw_today_label(ax)

        if self.show_values and ctx.emphasis != EMPHASIS_BACKGROUND:
            self._label_bars(
                ax,
                bars,
                labels=[
                    (
                        ""
                        if role == EMPHASIS_BACKGROUND or milestone
                        else self._value_text(i)
                    )
                    for i, (role, milestone) in enumerate(zip(roles, self.milestones))
                ],
                stacked=False,
            )

    def _draw_progress(self, ax, rows, height, colors, bar_style, roles, ctx):
        """The inner bars over each task's done fraction."""

        indices = [
            i
            for i, t in enumerate(self.tasks)
            if t.get("progress") is not None and not self.milestones[i]
        ]
        if not indices:
            return
        style = self.gantt_style
        fraction = np.array([self.tasks[i]["progress"] for i in indices], dtype=float)
        progress_color = style.get("progress_color")
        bars = ax.barh(
            rows[indices],
            self.durations[indices] * fraction,
            left=self.starts[indices],
            height=height
            * style.get("progress_height", config["plot_gantt_progress_height"]),
            color=[
                progress_color or _darken(colors[i], GANTT_PROGRESS_DARKEN)
                for i in indices
            ],
            alpha=style.get("progress_alpha"),
            linewidth=0,
            zorder=bar_style.get("zorder", 0) + GANTT_PROGRESS_Z_OFFSET,
            label=NO_LEGEND,
        )
        for patch, i in zip(bars.patches, indices):
            self._progress_patches[self._task_patches[i]] = patch
            self._inset_progress(self._task_patches[i])
        self._etch(bars.patches)
        # the task bar carries the highlight outline, not the bar inside it
        self._apply_patch_emphasis(
            bars.patches, [roles[i] for i in indices], replace(ctx, highlight_cue=False)
        )

    def _inset_progress(self, task) -> None:
        """Start and end a task's progress bar flush with the task's visible border.

        The border is stroked half inside the task's outline.
        """

        patch, ax = self._progress_patches[task], task.axes
        inset = task.get_linewidth() / 2 / 72
        shift = lambda dx: ScaledTranslation(dx, 0, ax.figure.dpi_scale_trans)
        patch.set_transform(ax.transData + shift(inset))
        patch.set_clip_path(task.get_path(), task.get_transform() + shift(-inset))

    def swap_outline(self, artist, color, width) -> None:
        """The base swap; a task's progress bar follows its new edge."""

        super().swap_outline(artist, color, width)
        if artist in self._progress_patches:
            self._inset_progress(artist)

    def _draw_summaries(self, ax, bar_style, ctx) -> None:
        """A bar over each group header, from the group's first start to its last end."""

        style = self.gantt_style
        for group, position in self.header_rows:
            members = [i for i, t in enumerate(self.tasks) if t.get("group") == group]
            start = float(np.min(self.starts[members]))
            end = float(np.max(self.starts[members] + self.durations[members]))
            muted = ctx.emphasis == EMPHASIS_BACKGROUND or all(
                self.record_roles[i] == EMPHASIS_BACKGROUND for i in members
            )
            color = style.get("summary_color") or self.task_color(
                {"group": group}, None
            )
            ax.barh(
                position,
                end - start,
                left=start,
                height=style.get("summary_height"),
                color=self.muted_color if muted else color,
                alpha=self.muted_alpha if muted else None,
                linewidth=0,
                zorder=bar_style.get("zorder", 0),
                label=NO_LEGEND,
            )

    def _draw_milestones(
        self, ax, rows, colors, bar_style, roles, ctx, layer_cue: Optional[HighlightCue]
    ) -> None:
        """A marker at each milestone; under value labels, its date beside it.

        `layer_cue` is the cue of a highlight of the whole schedule.
        """

        style = self.gantt_style
        size = style.get("milestone_size")
        for i in np.flatnonzero(self.milestones):
            muted = roles[i] == EMPHASIS_BACKGROUND
            anchor = (self.starts[i], rows[i])
            edge = dict(bar_style, color=colors[i])
            cue = layer_cue
            if ctx.has_cue(roles[i]):
                cue = self._apply_fill_emphasis(edge, roles[i], ctx)
            (marker,) = ax.plot(
                [self.starts[i]],
                [rows[i]],
                linestyle="none",
                marker=style.get("milestone_marker"),
                markersize=size,
                color=self.muted_color if muted else colors[i],
                markeredgecolor=edge.get("edgecolor"),
                markeredgewidth=edge.get("linewidth"),
                alpha=self.muted_alpha if muted else None,
                zorder=bar_style.get("zorder", 0) + GANTT_MILESTONE_Z_OFFSET,
                label=NO_LEGEND,
                # a milestone on the view's edge shows whole, over the spine
                clip_on=False,
            )
            self._draw_cue([marker], cue)
            self.register_limit_mark(marker, *anchor)
            if self.show_values and not muted:
                label = ax.annotate(
                    date_labels([self.tasks[i]["start"]], self.milestone_format)[0],
                    anchor,
                    xytext=(size / 2 + self.value_padding, 0),
                    textcoords="offset points",
                    ha="left",
                    va="center",
                    zorder=TEXT_ANNOTATION_ZORDER,
                    **self.value_font,
                )
                self.register_limit_mark(label, *anchor)

    def _draw_dependencies(self, ax, rows, height, ctx) -> None:
        """An elbow arrow from each dependency's end to the dependent's start.

        Entering from the top, the arrow runs along the dependency's row and
        turns onto the dependent bar; from the left, it drops from the
        dependency's end and turns into the dependent bar's start.
        """

        style = self.gantt_style
        color = style.get("dependency_color")
        if ctx.emphasis == EMPHASIS_BACKGROUND:
            color = self.muted_color
        # a milestone's marker, not its row centre, is where an arrow stops
        clearance = style.get("milestone_size", 0) / 2
        position = {task["task"]: i for i, task in enumerate(self.tasks)}
        for j, task in enumerate(self.tasks):
            for name in task.get("depends_on") or []:
                i = position[name]
                # with no room before the dependent's start, it enters from the top
                from_left = (
                    self.arrow_entry == GANTT_ARROW_ENTRY.LEFT
                    and self.starts[j] > self.starts[i] + self.durations[i]
                )
                # the facing edge of a bar, toward the other task's row
                toward = height / 2 if rows[j] > rows[i] else -height / 2
                start_edge = 0.0 if self.milestones[i] or not from_left else toward
                end_edge = 0.0 if self.milestones[j] or from_left else -toward
                ax.add_patch(
                    FancyArrowPatch(
                        (self.starts[i] + self.durations[i], rows[i] + start_edge),
                        (self.starts[j], rows[j] + end_edge),
                        arrowstyle=style.get("dependency_style"),
                        connectionstyle=(
                            GANTT_ARROW_FROM_LEFT
                            if from_left
                            else GANTT_ARROW_CONNECTION
                        ),
                        mutation_scale=GANTT_ARROW_SCALE,
                        color=color,
                        linewidth=style.get("dependency_width"),
                        shrinkA=clearance if self.milestones[i] else 0,
                        shrinkB=clearance if self.milestones[j] else 0,
                        zorder=style.get("dependency_zorder"),
                    )
                )

    def _draw_today_label(self, ax) -> None:
        """The today line's label, at the foot of the line."""

        ax.annotate(
            self.today_label,
            (self.today, 0),
            xycoords=ax.get_xaxis_transform(),
            xytext=(GANTT_TODAY_LABEL_OFFSET, GANTT_TODAY_LABEL_OFFSET),
            textcoords="offset points",
            ha="left",
            va="bottom",
            zorder=TEXT_ANNOTATION_ZORDER,
            **{**self.value_font, "color": self.gantt_style.get("today_color")},
        )

    def _value_text(self, index: int) -> str:
        """The bar's value label: its duration in days or its progress."""

        if self.value_mode == GANTT_VALUE.PROGRESS:
            progress = self.tasks[index].get("progress")
            return (
                "" if progress is None else _format_value(self.value_format, progress)
            )
        return _format_value(self.value_format, float(self.durations[index]))

    def _task_resolver(self, label) -> Callable[[int], dict]:
        """The hover datum of a task bar: its name, span, duration and progress."""

        def resolve(index: int) -> dict:
            task = self.tasks[index]
            datum = {
                "label": label,
                "task": task["task"],
                "start": task["start"],
                "end": task["end"],
                "duration": f"{self.durations[index]:g} days",
            }
            if task.get("progress") is not None:
                datum["progress"] = f"{task['progress']:.0%}"
            return datum

        return resolve


class HistogramLayer(LengthFromZeroMixin, BinnedMarksMixin, OverprintMixin, Layer):
    kind = "histogram"
    color_style = "hist_style"
    has_room_for_halo = False
    labels_past_mark = True

    def _resolve_style(self):
        self.hist_style = get_hist_style(self.style)
        self.orientation = self.settings.get("orientation") or DEFAULT_ORIENTATION
        self.is_horizontal = self.orientation == ORIENTATION.HORIZONTAL
        self.show_density = self.settings.get("show_density")
        self.show_cumulative = self.settings.get("show_cumulative")
        self.num_bins = self.settings.get("num_bins") or DEFAULT_NUM_BINS
        # step's outline is the series mark: it follows the cycle color and
        # the theme line width unless the chart style pins them (ADR 0014)
        self.step_edge_color_auto = "plot_hist_edge_color" not in self.style
        self.step_edge_width_auto = "plot_hist_edge_width" not in self.style
        self.step_edge_width = config["plot_line_width"]
        self._resolve_value_labels()

    def x_values(self) -> Optional[np.ndarray]:
        return get_chart_observations("x", self.chart)

    def y_range(self):
        x = self.x_values()
        if x is None or len(x) == 0:
            return None
        # the view decides the scale: densities and cumulative shares are not counts
        heights, edges = np.histogram(
            x, bins=resolve_bins(x, self.num_bins), density=self.show_density
        )
        if self.show_cumulative:
            heights = np.cumsum(
                heights * np.diff(edges) if self.show_density else heights
            )
        return (float(np.min(heights)), float(np.max(heights)))

    def length_signs(self, stacked: bool = False) -> tuple:
        # an outline of cumulative counts reads as a curve, by position; a
        # stack of outlines draws filled, from zero (ADR 0014)
        is_step = self.hist_style.get("histtype") == HISTOGRAM_TYPE.STEP
        if self.show_cumulative and is_step and not stacked:
            return (False, False)
        return super().length_signs(stacked)

    def draw(self, ax, ctx):
        x = self.x_values()
        if x is None:
            return

        hist_style = self._merge_color("color", ctx.color, self.hist_style)
        is_step = hist_style.get("histtype") == HISTOGRAM_TYPE.STEP
        if is_step:
            if ctx.hist_slot is not None:
                # a stack needs area: step stacks as its filled equivalent (ADR 0014)
                hist_style["histtype"] = HISTOGRAM_TYPE.STEP_FILLED
            else:
                if self.step_edge_color_auto:
                    # dropping the theme edge lets `color` drive the outline
                    hist_style.pop("edgecolor", None)
                if self.step_edge_width_auto:
                    hist_style["linewidth"] = self.step_edge_width
        if ctx.z_order is not None:
            hist_style["zorder"] = ctx.z_order
        if ctx.alpha is not None:
            hist_style["alpha"] = ctx.alpha
        _apply_cycle_hatch(hist_style, ctx)
        # an unstacked step draws a line, which widens; a fill takes the outline
        if hist_style.get("histtype") == HISTOGRAM_TYPE.STEP:
            self._apply_emphasis(hist_style, ctx.emphasis, ctx)
        else:
            self._apply_fill_emphasis(hist_style, ctx.emphasis, ctx)

        if ctx.hist_slot is not None:
            # weighted bin centers reproduce the precomputed stack heights
            # exactly; density/cumulative are already encoded in them
            slot = ctx.hist_slot
            counts, edges, bars = ax.hist(
                (slot.bins[:-1] + slot.bins[1:]) / 2,
                bins=slot.bins,
                weights=slot.heights,
                bottom=slot.bottom,
                label=self.label(ctx),
                orientation=self.orientation,
                **hist_style,
            )
        else:
            bins = ctx.bins if ctx.bins is not None else resolve_bins(x, self.num_bins)
            counts, edges, bars = ax.hist(
                x,
                bins=bins,
                label=self.label(ctx),
                density=self.show_density,
                cumulative=self.show_cumulative,
                orientation=self.orientation,
                **hist_style,
            )
            if is_step:
                self._trim_step_outline(bars[0], ctx)
        self._etch(bars.patches if isinstance(bars, BarContainer) else bars)
        # a step outline is a line, never overprinted
        if not is_step:
            self._overprint(
                ctx, bars.patches if isinstance(bars, BarContainer) else bars
            )
        self._register_bins(ax, ctx, bars, edges, counts)
        if self.show_values and ctx.emphasis != EMPHASIS_BACKGROUND:
            self._label_bins(ax, bars, edges, counts, ctx.hist_slot is not None)

    def _trim_step_outline(self, outline, ctx) -> None:
        """Cut the outline's drops to zero that no bin reports (ADR 0014).

        `ax.hist(histtype="step")` draws one open polygon from zero, over the
        bins, and back down to zero. A cumulative total never falls back, so
        its closing drop goes (issue #198); on a log value axis, which has no
        zero, every remaining vertex at zero becomes NaN, and the renderer
        breaks the outline there rather than spiking to the axis floor
        (issue #199).
        """

        value_axis = 0 if self.is_horizontal else 1
        vertices = np.array(outline.get_xy(), dtype=float)
        if self.show_cumulative:
            vertices = vertices[:-1]
        if ctx.value_scale == AXIS_SCALE.LOG:
            vertices[vertices[:, value_axis] == 0, value_axis] = np.nan
        outline.set_xy(vertices)

    def _label_bins(self, ax, bars, edges, counts, stacked: bool) -> None:
        """Print each bin's height at its top; an empty bin stays bare."""

        texts = [_format_value(self.value_format, c) if c else "" for c in counts]
        if isinstance(bars, BarContainer):
            self._label_bars(ax, bars, stacked, labels=texts)
            return
        # a step outline has no bars to label: the bin tops are annotated directly
        centres = (edges[:-1] + edges[1:]) / 2
        for centre, height, text in zip(centres, counts, texts):
            if text:
                base, end = (0, centre), (height, centre)
                if not self.is_horizontal:
                    base, end = base[::-1], end[::-1]
                _add_value_label(
                    ax,
                    ValueLabel(
                        text,
                        base,
                        end,
                        end,
                        horizontal=self.is_horizontal,
                        padding=self.value_padding,
                        annotation_clip=True,
                        zorder=TEXT_ANNOTATION_ZORDER,
                        **self.value_font,
                    ),
                )

    def _register_bins(self, ax, ctx, bars, edges, counts) -> None:
        """Each bin reports its range on the value axis and its own height."""

        label = self.label(ctx)
        value_axis = "y" if self.is_horizontal else "x"

        def datum(i: int) -> dict:
            span = _span_text(edges[i], edges[i + 1], _axis_formatter(ax, value_axis))
            count = _scalar(counts[i])
            # matplotlib bins into floats; a plain count reads as a whole number
            if not self.show_density and float(count).is_integer():
                count = int(count)
            if self.is_horizontal:
                return {"label": label, "x": count, "y": span}
            return {"label": label, "x": span, "y": count}

        if isinstance(bars, BarContainer):
            self.register_hover(bars, datum)
            return
        # a step outline is one polygon; a picked vertex names its bin
        (outline,) = bars
        axis = 1 if self.is_horizontal else 0

        def resolve(index):
            coordinate = _vertex_coordinate(outline.get_xy(), index, axis)
            i = int(np.searchsorted(edges, coordinate, side="right")) - 1
            return datum(min(max(i, 0), len(counts) - 1))

        self.register_hover(outline, resolve)


class KdeLayer(OverprintMixin, Layer):
    """A density curve of one chart's `x` values, with a soft fill beneath.

    The scatter matrix draws one per hue group on its diagonal (ADR 0051);
    `kde_xlim` pins the evaluation grid to the column's shared limits.
    """

    overlayable = False

    kind = "kde"

    def _resolve_style(self):
        self.kde_style = get_kde_style(self.style)
        self.xlim = self.settings.get("kde_xlim")

    def x_values(self) -> Optional[np.ndarray]:
        return get_chart_observations("x", self.chart)

    def curve(self) -> Optional[tuple]:
        """The (x, density) samples; None when the values have no spread."""

        # the estimate is fixed once built; the range and the draw share it
        if not hasattr(self, "_curve"):
            x = self.x_values()
            self._curve = None
            if x is not None and len(x) > 1 and np.ptp(x) > 0:
                curve = kde1d(x, xlim=self.xlim)
                self._curve = (np.array(curve["x"]), np.array(curve["y"]))
        return self._curve

    def y_range(self):
        curve = self.curve()
        return None if curve is None else (0.0, float(np.max(curve[1])))

    def draw(self, ax, ctx):
        curve = self.curve()
        if curve is None:
            return
        x, y = curve
        color = self.muted_color if ctx.emphasis == EMPHASIS_BACKGROUND else ctx.color
        line_style = {"color": color, "linewidth": self.kde_style["linewidth"]}
        if ctx.z_order is not None:
            line_style["zorder"] = ctx.z_order
        self._stroke_halo(line_style)
        (line,) = ax.plot(x, y, label=self.label(ctx), **line_style)
        if self.kde_style["alpha"]:
            band = ax.fill_between(
                x,
                0,
                y,
                color=color,
                alpha=self.kde_style["alpha"],
                linewidth=0,
                zorder=line.get_zorder() - 0.1,
            )
            self._overprint(ctx, [band])
        # a density starts at zero: the autoscale margin stops there
        line.sticky_edges.y.append(0)
        self.register_hover(line, _point_resolver(self.label(ctx), x, y, ctx.transpose))


COLORBAR_DIVIDER_PAD = 0.1


class _LockedBarLocator:
    """Places a bar beside the axes' drawn box, in display space.

    Display space stays valid while a tight-bbox save swaps the figure box,
    which an inch-based divider does not (#192).
    """

    def __init__(self, ax: plt.Axes, location: str):
        self._ax, self._location = ax, location

    def __call__(self, cax: plt.Axes, renderer) -> Bbox:
        ax, location = self._ax, self._location
        ax.apply_aspect()
        box = ax.get_position(original=False).transformed(ax.figure.transSubfigure)
        pad = COLORBAR_DIVIDER_PAD * ax.figure.dpi
        # a left or bottom bar crosses the chart's tick labels: pad past them
        if location == COLORBAR_LOCATION.LEFT:
            ticks = ax.yaxis.get_tightbbox(renderer)
            pad += max(box.x0 - ticks.x0, 0.0) if ticks else 0.0
        elif location == COLORBAR_LOCATION.BOTTOM:
            ticks = ax.xaxis.get_tightbbox(renderer)
            pad += max(box.y0 - ticks.y0, 0.0) if ticks else 0.0
        x0, y0, width, height = box.bounds
        if location in (COLORBAR_LOCATION.LEFT, COLORBAR_LOCATION.RIGHT):
            size = width * COLORBAR_FRACTION
            x0 = x0 - pad - size if location == COLORBAR_LOCATION.LEFT else box.x1 + pad
            bar = Bbox.from_bounds(x0, y0, size, height)
        else:
            size = height * COLORBAR_FRACTION
            y0 = (
                y0 - pad - size
                if location == COLORBAR_LOCATION.BOTTOM
                else box.y1 + pad
            )
            bar = Bbox.from_bounds(x0, y0, width, size)
        return bar.transformed(ax.figure.transSubfigure.inverted())


def _bar_record_values(charts: List[dict], magnitude: bool) -> list:
    """`(label, value)` per drawn record of each chart; magnitudes when asked."""

    columns = []
    for chart in charts:
        if not isinstance(chart.get("data"), list):
            raise ValueError(
                "`sort` and `emphasis_rule` read bar records; pass `data` as a "
                "list of `{label, y}` dicts, not columns."
            )
        columns.append(
            [
                (
                    record.get("label"),
                    abs(record["y"]) if magnitude else record["y"],
                )
                for record in _bar_records(chart)
            ]
        )
    return columns


def sort_bar_charts(charts: List[dict], settings: dict) -> List[dict]:
    """The charts with their records in category order (ADR 0042).

    One order serves every chart: categories sort by their total across the
    charts, or by the value in the one chart `sort_by` names by subtitle;
    categories that chart lacks sort last. Ties keep input order. A pyramid's
    negated left side sorts by magnitude.
    """

    sort, sort_by = settings.get("sort"), settings.get("sort_by")
    magnitude = bool(settings.get("pyramid"))
    validate_sort_by(sort, sort_by, [chart.get("subtitle") for chart in charts])
    if sort is None:
        return charts

    columns = _bar_record_values(charts, magnitude)
    keyed = [
        column
        for chart, column in zip(charts, columns)
        if sort_by is None or chart.get("subtitle") == sort_by
    ]
    totals = defaultdict(float)
    for column in keyed:
        for label, value in column:
            totals[label] += value
    categories = []
    for column in columns:
        for label, _ in column:
            if label not in categories:
                categories.append(label)
    sign = -1 if sort == SORT.DESCENDING else 1
    ordered = sorted(
        categories, key=lambda c: (c not in totals, sign * totals.get(c, 0))
    )
    rank = {label: i for i, label in enumerate(ordered)}

    sorted_charts = []
    for chart in charts:
        data = sorted(
            chart["data"],
            key=lambda r: rank.get(
                r.get("label") if isinstance(r, dict) else None, len(rank)
            ),
        )
        # the category index follows the sort past this chart's gaps (ADR 0079)
        sorted_charts.append({**chart, "data": data, "category_order": ordered})
    return sorted_charts


def bar_units(charts: List[dict], settings: dict, by) -> tuple:
    """One unit per drawn bar record, reading its own `y` (ADR 0042).

    A pyramid's negated left side reads as magnitudes.
    """

    columns = _bar_record_values(charts, bool(settings.get("pyramid")))
    filled, units = [], []
    for chart, column in zip(charts, columns):
        data = [
            {"emphasis": None, **r} if _is_bar_record(r, "y") else r
            for r in chart["data"]
        ]
        records = [r for r in data if _is_bar_record(r, "y")]
        units += [
            (value, _fill_role(record, "emphasis"))
            for record, (_, value) in zip(records, column)
        ]
        filled.append({**chart, "data": data})
    return filled, units


def gantt_units(charts: List[dict], settings: dict, by) -> tuple:
    """One unit per task record, reading its duration in days (ADR 0049)."""

    filled, units = [], []
    for chart in charts:
        data = [
            {"emphasis": None, **r} if isinstance(r, dict) else r for r in chart["data"]
        ]
        tasks = gantt_tasks({"data": data})
        units += [
            (days, _fill_role(task, "emphasis"))
            for task, days in zip(tasks, gantt_durations(tasks))
        ]
        filled.append({**chart, "data": data})
    return filled, units


def _hist_stack_slots(hist_layers: List[HistogramLayer], bins: np.ndarray) -> dict:
    """Per-layer stacked heights and bottoms on shared bin edges.

    Mirrors matplotlib's stacked-hist math: density normalizes the whole
    stack's area to 1, cumulative accumulates after the density transform.
    """

    first = hist_layers[0]
    density = bool(first.show_density)
    cumulative = bool(first.show_cumulative)
    counts = [
        np.histogram(layer.x_values(), bins=bins)[0].astype(float)
        for layer in hist_layers
    ]
    db = np.diff(bins)
    total = sum(c.sum() for c in counts)

    slots, bottom = {}, np.zeros(len(db))
    for layer, heights in zip(hist_layers, counts):
        if density and total > 0:
            heights = heights / db / total
        if cumulative:
            heights = np.cumsum(heights * db) if density else np.cumsum(heights)
        slots[id(layer)] = HistSlot(bins=bins, heights=heights, bottom=bottom)
        bottom = bottom + heights
    return slots
