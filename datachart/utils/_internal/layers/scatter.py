"""The scatter layer."""

from dataclasses import replace
from typing import Optional
import numpy as np
from matplotlib.colorizer import Colorizer, ColorizingArtist
from matplotlib.colors import to_rgba
from matplotlib.patches import BoxStyle, FancyArrowPatch
from ..colors import create_color_cycle, get_colormap, numeric_hue_colormap
from ..validate import is_missing, validate_error_distances, validate_size_values
from ..config_helpers import (
    get_attr_value,
    get_colorbar_setting,
    get_dline_style,
    get_scatter_style,
    get_scatter_error_style,
    get_regression_style,
    get_plot_text_style,
    get_plot_text_box_style,
)
from ....constants import AXIS_SCALE, REGRESSION_MODE, SCATTER_PARETO_FRONT
from ....config import config
from .base import (
    EMPHASIS_BACKGROUND,
    EMPHASIS_HIGHLIGHT,
    EMPHASIS_Z_OFFSET,
    Layer,
    MARKER_ROLE_ORDER,
    MarkerCycleMixin,
    NO_LEGEND,
    OverprintMixin,
    POINT_LABEL_PAD,
    PointLabelMixin,
    TEXT_LINE_HEIGHT,
    UnclippedMarksMixin,
    _draw_scatter_marks,
    _drawn_error_axis,
    _keyed_records,
    _oriented,
    _point_resolver,
    _present_range,
    _reference_color,
    _text_size,
    _validated_record_roles,
    get_chart_data,
)
from .grid import CENTRED_NORMS, _draw_colorbar, colormap_scaling

DEFAULT_CI_LEVEL = 0.95


DEFAULT_SIZE_RANGE = (20, 200)


# the corners a correlation readout may sit in, in axes fractions with the
# text alignment each pins, in order of preference
CORRELATION_CORNERS = (
    ((0.05, 0.95), "left", "top"),
    ((0.95, 0.95), "right", "top"),
    ((0.05, 0.05), "left", "bottom"),
    ((0.95, 0.05), "right", "bottom"),
)


# the widest correlation value, for reserving a readout's box before drawing
CORRELATION_BOX_TEXT = "r = -0.000"


# the gap between stacked correlation readouts, in font sizes
CORRELATION_ROW_GAP = 0.3


# the fewest points a hue group needs for its own fit
MIN_GROUP_FIT_POINTS = 2


# the fewest points a confidence band needs: its t has n - 2 degrees of freedom
MIN_CI_POINTS = 3


# an error bar sits this far under the markers it belongs to (ADR 0057)
ERROR_BAR_Z_STEP = 0.1


# the Pareto front's legend entry, and how far it sits under the markers: past
# the muted ones and the error bars
PARETO_LABEL = "Pareto front"
PARETO_Z_STEP = 2 * ERROR_BAR_Z_STEP - EMPHASIS_Z_OFFSET[EMPHASIS_BACKGROUND]


# a line's samples keep point labels off it as markers this many line widths wide
LINE_OBSTACLE_WIDTHS = 2


# the samples on each step that keep point labels off the front
PARETO_STEP_SAMPLES = 40


# the directions in which a lower value is better, per axis
LOWER_X_BETTER = (SCATTER_PARETO_FRONT.MIN_X_MAX_Y, SCATTER_PARETO_FRONT.MIN_X_MIN_Y)
LOWER_Y_BETTER = (SCATTER_PARETO_FRONT.MIN_X_MIN_Y, SCATTER_PARETO_FRONT.MAX_X_MIN_Y)


# the bar's cap, as a flat bracket at its far end; the width is in points
ERROR_CAP_STYLE = "-[,widthB={width},lengthB=0"


# a numeric hue holding one value spans this fraction of it each side, or
# this much around zero, as matplotlib widens a colorbar's single value
HUE_SPAN_PAD = 0.1


# the error columns a scatter point may carry, and the axis each is drawn
# along once a transposed panel has swapped the two
ERROR_KEYS = ("xerr", "yerr")


def _bubble_areas(
    sizes: np.ndarray, size_range: tuple, extent: Optional[tuple] = None
) -> np.ndarray:
    """The marker area of each size value: proportional to it, floored.

    The maximum of `extent` (default: the values' own) draws at the top of
    `size_range`, and an area below its bottom draws at the bottom. A
    constant extent draws every value at the middle of the range.
    """

    floor, top = size_range
    lo, hi = extent if extent is not None else (np.nanmin(sizes), np.nanmax(sizes))
    # a constant column, all zeros included, never divides by its maximum
    if hi == lo:
        return np.full_like(sizes, (floor + top) / 2)
    return np.maximum(sizes / hi * top, floor)


def _axis_numbers(ax, transpose: bool, x) -> np.ndarray:
    """The drawn x data in axis units, so fits run on numbers when x is temporal."""

    axis = ax.yaxis if transpose else ax.xaxis
    return np.asarray(axis.convert_units(x), dtype=float)


def _pareto_steps(x: np.ndarray, y: np.ndarray, direction: str) -> tuple:
    """The step line through the Pareto front of finite points, in x order.

    A point is on the front when no other is at least as good on both axes
    and strictly better on one. Between two front points the line keeps to
    the side the front dominates, so the area behind it is what it beats.
    """

    # costs: lower is better on both
    lower_x = direction in LOWER_X_BETTER
    cost_x = x if lower_x else -x
    cost_y = y if direction in LOWER_Y_BETTER else -y

    # from the best x on, a point is on the front when it improves y
    front, best = [], np.inf
    for index in np.lexsort((cost_y, cost_x)):
        if cost_y[index] < best:
            front.append(index)
            best = cost_y[index]
    if not lower_x:
        front.reverse()

    # a lower-is-better x holds its y until the next point; the other drops first
    steps_x, steps_y = np.repeat(x[front], 2), np.repeat(y[front], 2)
    if lower_x:
        return steps_x[1:], steps_y[:-1]
    return steps_x[:-1], steps_y[1:]


def _sampled(vertices: np.ndarray, at: np.ndarray, scale: Optional[str]) -> np.ndarray:
    """One coordinate of a polyline at the vertex positions `at`, even on `scale`."""

    log = scale == AXIS_SCALE.LOG
    values = np.interp(
        at, np.arange(len(vertices)), np.log10(vertices) if log else vertices
    )
    return np.power(10.0, values) if log else values


def _point_colors(color, points):
    """The colors of the picked points: one row each of a per-point array.

    A single color, a name or an RGB(A) tuple, stands for every point.
    """

    return color[points] if np.ndim(color) == 2 else color


def _masked_errors(errors: dict, points) -> dict:
    """The error distances of the picked points, per axis, in their order.

    `points` is a boolean mask or an index array.
    """

    return {
        axis: None if distances is None else distances[:, points]
        for axis, distances in errors.items()
    }


class ScatterLayer(
    UnclippedMarksMixin, PointLabelMixin, MarkerCycleMixin, OverprintMixin, Layer
):
    kind = "scatter"
    record_roles_beat_layer = True

    def size_values(self) -> Optional[np.ndarray]:
        """One size per drawn point, NaN where a record has none; None without sizes."""

        records = _keyed_records(self.chart, "x")
        if not any("size" in record for record in records):
            return None
        sizes = [record.get("size") for record in records]
        return np.array([np.nan if s is None else s for s in sizes], dtype=float)

    def _resolve_style(self):
        self.scatter_style = get_scatter_style(self.style)
        self.error_style = get_scatter_error_style(self.style)
        # a point carrying the key gets its bar unless the front says otherwise
        self.show_errors = {
            axis: self.settings.get(f"show_{axis}") is not False for axis in ERROR_KEYS
        }
        self.record_roles = _validated_record_roles(
            _keyed_records(self.chart, "x"), self.kind
        )
        self._resolve_value_labels()
        self._init_point_labels()
        # an explicit `show_values` outranks point labels found under the
        # default key; the theme default yields to them
        self.show_values_explicit = self.settings.get("show_values") is not None
        self.size_range = self.settings.get("size_range") or DEFAULT_SIZE_RANGE
        size_data = self.size_values()
        if size_data is not None:
            validate_size_values(size_data, self.subtitle or "scatter chart")
        self.show_regression = self.settings.get("show_regression")
        self.show_ci = self.settings.get("show_ci")
        self.ci_level = self.settings.get("ci_level") or DEFAULT_CI_LEVEL
        self.show_correlation = self.settings.get("show_correlation")
        self.regression_mode = (
            self.settings.get("regression_mode") or REGRESSION_MODE.DEFAULT
        )
        self.pareto_front = self.settings.get("pareto_front")
        self.pareto_style = {"color": _reference_color(), **get_dline_style({})}
        self.default_size = config["plot_scatter_size"]
        # a highlight edge contrasts in the theme's own text color
        self.highlight_edge_color = config.get("font_general_color") or "#000000"
        # a front may restyle the line; a color it pins beats the group's
        regression_style = self.settings.get("regression_style") or {}
        self.regression_style = get_regression_style(regression_style)
        self.regression_color_pinned = (
            regression_style.get("plot_regression_color") is not None
        )
        self.regression_ci_alpha = config["plot_regression_ci_alpha"]
        # the correlation box wears the plot_text_* family (ADR 0018)
        self.correlation_font = get_plot_text_style({})
        self.correlation_bbox = get_plot_text_box_style({})
        # the readouts drawn per axes, top first, as (group name or None, text)
        self._correlation_rows = {}

        hue_data = get_chart_data("hue", self.chart)
        self.hue_colors = None
        self.hue_cmap = None
        self.hue_centred = False
        self.hue_values = None
        self.hue_edge_color = None
        if hue_data is not None:
            self._resolve_numeric_hue(self._raw_hues())
        if hue_data is not None and self.hue_cmap is None:
            unique_hues = np.unique(hue_data)
            cycle = create_color_cycle(
                config["color_general_multiple"], len(unique_hues), "hue levels"
            )
            self.hue_colors = [cycle[i]["color"] for i in range(len(unique_hues))]
        self.show_colorbar = self.settings.get("show_colorbar")
        self.colorbar = get_colorbar_setting(self.chart.get("colorbar"))
        # the bar draws whatever the theme's value etching
        self.colorbar_edge = (
            self.colorbar["location"]
            if self.show_colorbar and self.hue_cmap is not None
            else None
        )

    def _raw_hues(self) -> list:
        """One hue per drawn point as the records give it, None where absent.

        The records keep a bool a bool, which a numpy column would turn into
        a number.
        """

        return [record.get("hue") for record in _keyed_records(self.chart, "x")]

    def _resolve_numeric_hue(self, hue_data: list) -> None:
        """The colormap and values of a numeric hue; a categorical hue keeps None.

        A centred norm draws in the theme's diverging colormap, as on the
        heatmap (ADR 0056). Numeric points draw a thin outline, so the pale
        end of the scale stays visible on the page.
        """

        cmap = numeric_hue_colormap(hue_data, "color_scatter_hue_continuous", config)
        if cmap is None:
            return
        # a bad two-slope bound raises here, whichever layer owns the scale
        colormap_scaling(self.chart)
        self.hue_centred = self.chart.get("norm") in CENTRED_NORMS
        diverging = config.get("plot_heatmap_cmap_diverging")
        if self.hue_centred and diverging is not None:
            cmap = get_colormap(diverging)
        self.hue_cmap = cmap
        self.hue_values = np.array(
            [np.nan if is_missing(value) else float(value) for value in hue_data]
        )
        self.hue_edge_color = get_attr_value(
            "plot_scatter_hue_edge_color", self.style, config
        )

    def numeric_hue_values(self) -> Optional[np.ndarray]:
        """The numeric hue of each point, NaN where missing; None without one."""

        return None if self.hue_cmap is None else self.hue_values

    def hue_scale_over(self, values: np.ndarray) -> Optional[ColorizingArtist]:
        """The layer's colormap and norm, spanning `values`; None without one.

        The panel pools the values of every scatter in it, so one color
        means one value across series. The scale spans them all unless `vmin`
        or `vmax` pins an end: an emphasis role mutes a point, it never
        rescales the colors of the rest.
        """

        if self.hue_cmap is None:
            return None
        scaling = colormap_scaling(self.chart)
        # an artist, so its colorbar draws at the points' opacity
        scale = ColorizingArtist(Colorizer(self.hue_cmap, scaling["norm"]))
        scale.set_alpha(self.scatter_style.get("alpha"))
        if not self.hue_centred:
            scale.set_clim(scaling["vmin"], scaling["vmax"])
        scale.set_array(np.ma.masked_invalid(values))
        scale.autoscale_None()
        # one value sits mid-scale, where the colorbar's own widening puts it
        norm = scale.norm
        if norm.vmin == norm.vmax:
            pad = HUE_SPAN_PAD * abs(norm.vmin) or HUE_SPAN_PAD
            scale.set_clim(norm.vmin - pad, norm.vmax + pad)
        return scale

    def _hue_point_colors(self, scale: ColorizingArtist) -> np.ndarray:
        """The RGBA color of each point on the numeric hue `scale`.

        A point missing its hue, or holding one the norm cannot map (zero
        under a log norm), draws in the muted color.
        """

        rgba = scale.to_rgba(self.hue_values)
        unmapped = np.ma.getmaskarray(scale.norm(self.hue_values))
        rgba[np.isnan(self.hue_values) | unmapped] = to_rgba(self.muted_color)
        return rgba

    def y_range(self):
        return _present_range(get_chart_data("y", self.chart))

    def x_values(self):
        return get_chart_data("x", self.chart)

    def value_data(self):
        return get_chart_data("y", self.chart)

    def pareto_front_points(self, z_order: Optional[float]) -> Optional[tuple]:
        """The front's direction, the drawn points and their z-order, or None."""

        x, y = self.x_values(), self.value_data()
        if self.pareto_front is None or x is None or y is None:
            return None
        sizes = self.size_values()
        # a point missing its size draws nothing, so it is on no front
        drawn = slice(None) if sizes is None else ~np.isnan(sizes)
        if z_order is None:
            z_order = self.scatter_style.get("zorder", 0)
        return self.pareto_front, x[drawn], y[drawn], z_order

    def _draw_pareto_front(self, ax, ctx) -> None:
        """One step line through the front of every series that shares it."""

        # the finite points of every series, in axis units
        xs, ys, z_orders = zip(*ctx.pareto_points)
        x = np.concatenate([_axis_numbers(ax, ctx.transpose, x) for x in xs])
        y = np.concatenate([np.asarray(y, dtype=float) for y in ys])
        present = np.isfinite(x) & np.isfinite(y)
        x, y = _pareto_steps(x[present], y[present], self.pareto_front)
        # a lone front point has no line to draw or to key
        if len(x) < 2:
            return

        # the line, under every marker
        plot, _, _ = _oriented(ax, ctx.transpose)
        plot(
            x,
            y,
            label=PARETO_LABEL,
            zorder=min(z_orders) - PARETO_Z_STEP,
            **self.pareto_style,
        )

        # samples along the steps keep point labels off them
        at = np.linspace(0, len(x) - 1, (len(x) - 1) * PARETO_STEP_SAMPLES + 1)
        x = _sampled(x, at, ctx.category_scale)
        y = _sampled(y, at, ctx.value_scale)
        self._record_line(ax, ctx, x, y, self.pareto_style)

    def _sizes(self, size_data, extent: Optional[tuple] = None):
        if size_data is not None:
            return _bubble_areas(size_data, self.size_range, extent)
        return self.scatter_style.get("s", self.default_size)

    def _mark_legend_size(self, collection, size_data):
        if size_data is not None:
            collection.datachart_legend_size = self.scatter_style.get(
                "s", self.default_size
            )

    def _point_column(self, key: str, n: int) -> Optional[list]:
        """One raw value per drawn point (None where the key is absent), or None.

        The records keyed by `x` are the drawn points; a column that names a
        different number of them names none of them.
        """

        values = [record.get(key) for record in _keyed_records(self.chart, "x")]
        if len(values) != n or all(value is None for value in values):
            return None
        return values

    def _point_labels(self, x_data) -> Optional[np.ndarray]:
        """One label per drawn point (None where the key is absent), or None."""

        labels = self._point_column("annotation", len(x_data))
        if labels is None:
            return None
        return np.array([None if l is None else str(l) for l in labels], dtype=object)

    def _error_distances(self, axis: str, n: int) -> Optional[np.ndarray]:
        """The `(2, n)` low/high distances of `axis`, NaN where a point has none."""

        if not self.show_errors[axis]:
            return None
        values = self._point_column(axis, n)
        if values is None:
            return None
        pairs = validate_error_distances(values, axis)
        return np.array(
            [(np.nan, np.nan) if pair is None else pair for pair in pairs], dtype=float
        ).T

    def _draw_errors(self, ax, ctx, x, y, sizes, errors: dict, style: dict) -> None:
        """One bar per point per side, each running from its marker's edge outward.

        A translucent marker shows whatever is drawn under it, so the bar
        stops at the marker rather than crossing it; the gap is the marker's
        radius in points, which the patch resolves at draw time and so keeps
        whatever the axes do afterwards. The bar wears the color the markers
        took, so a hue group's bars match it and a muted role's bars dim with
        it (ADR 0057).
        """

        color = self.error_style.get("ecolor") or style.get("c")
        capsize = self.error_style.get("capsize") or 0
        arrowstyle = ERROR_CAP_STYLE.format(width=2 * capsize) if capsize else "-"
        radii = np.broadcast_to(
            np.sqrt(np.asarray(sizes, dtype=float)) / 2, np.shape(x)
        )
        px, py = (y, x) if ctx.transpose else (x, y)
        px = np.asarray(ax.xaxis.convert_units(px), dtype=float)
        py = np.asarray(ax.yaxis.convert_units(py), dtype=float)
        ends = []
        for axis, distances in errors.items():
            if distances is None:
                continue
            step = (
                (1.0, 0.0)
                if _drawn_error_axis(axis, ctx.transpose) == "xerr"
                else (0.0, 1.0)
            )
            for index in np.flatnonzero(~np.isnan(distances[0])):
                point = np.array([px[index], py[index]])
                point_color = _point_colors(color, index)
                for reach in (-distances[0][index], distances[1][index]):
                    if reach == 0:
                        continue
                    end = point + reach * np.array(step)
                    ends.append(end)
                    ax.add_patch(
                        FancyArrowPatch(
                            point,
                            end,
                            arrowstyle=arrowstyle,
                            mutation_scale=1,
                            shrinkA=radii[index],
                            shrinkB=0,
                            color=point_color,
                            linewidth=self.error_style.get("elinewidth"),
                            alpha=style.get("alpha"),
                            zorder=style.get("zorder", 0) - ERROR_BAR_Z_STEP,
                        )
                    )
        # a patch draws where it is put; the axes learn the reach from the ends
        if ends:
            ax.update_datalim(ends)

    def _mark_labels(self, ax, ctx, x_data, y_data, roles) -> tuple:
        """The (labels, font, pad) each point carries: its value, or its point label.

        A muted point prints no value; a fully muted series keeps its point labels.
        """

        labels = self._point_labels(x_data)
        muted = roles == EMPHASIS_BACKGROUND
        if (
            self.show_values
            and (labels is None or self.show_values_explicit)
            and not muted.all()
        ):
            values = self._value_texts(ax, y_data, ctx.transpose)
            return (
                np.where(muted, None, values),
                self.value_font,
                self.value_padding,
            )
        return labels, self.label_font, POINT_LABEL_PAD

    def _record_line(self, ax, ctx, x, y, style: dict) -> None:
        """Keep point labels off a line, its samples standing as small markers."""

        diameter = LINE_OBSTACLE_WIDTHS * (style.get("linewidth") or 1.0)
        self._record_points(ax, ctx, x, y, diameter**2, None)

    def _draw_regression(self, ax, ctx, x, y, color):
        from scipy import stats as scipy_stats

        if len(x) == 0 or len(np.unique(x)) <= 1:
            return

        plot, fill, _ = _oriented(ax, ctx.transpose)

        # a log axis fits and samples its data as log10 values
        x_log = ctx.category_scale == AXIS_SCALE.LOG
        y_log = ctx.value_scale == AXIS_SCALE.LOG
        x = np.log10(x) if x_log else x
        y = np.log10(y) if y_log else y
        slope, intercept, _, _, _ = scipy_stats.linregress(x, y)
        x_fit = np.linspace(x.min(), x.max(), 100)
        y_fit = slope * x_fit + intercept
        x_line = np.power(10.0, x_fit) if x_log else x_fit
        y_line = np.power(10.0, y_fit) if y_log else y_fit

        reg_style = dict(self.regression_style)
        if color is not None and not self.regression_color_pinned:
            reg_style["color"] = color
        self._stroke_halo(reg_style)
        plot(x_line, y_line, **reg_style)
        self._record_line(ax, ctx, x_line, y_line, reg_style)

        if self.show_ci and len(x) >= MIN_CI_POINTS:
            n = len(x)
            t_val = scipy_stats.t.ppf((1 + self.ci_level) / 2, n - 2)
            y_pred = slope * x + intercept
            residuals = y - y_pred
            s_err = np.sqrt(np.sum(residuals**2) / (n - 2))
            x_mean = np.mean(x)
            ss_x = np.sum((x - x_mean) ** 2)
            se_line = s_err * np.sqrt(1 / n + (x_fit - x_mean) ** 2 / ss_x)
            ci = t_val * se_line
            lower, upper = y_fit - ci, y_fit + ci
            if y_log:
                lower, upper = np.power(10.0, lower), np.power(10.0, upper)
            band = fill(
                x_line,
                lower,
                upper,
                alpha=self.regression_ci_alpha,
                color=color,
            )
            self._overprint(ctx, [band])

    def _draw_correlation(self, ax, x, y, color, name=None):
        """Print the Pearson r in the first corner, under any readout there.

        A named readout leads with its hue group, e.g. `A: r = 0.912`. The
        stack moves to its final corner once the limits are final
        (`label_obstacles`).
        """

        from ...stats import pearson

        r = pearson(x, y)
        font = dict(self.correlation_font)
        if color is not None:
            font["color"] = color
        # the corner placement pins the alignment; only the look is styleable
        corner, font["ha"], font["va"] = CORRELATION_CORNERS[0]
        if self.correlation_bbox is not None:
            font["bbox"] = dict(self.correlation_bbox)
        rows = self._correlation_rows.setdefault(id(ax), [])
        text = f"r = {r:.3f}" if name is None else f"{name}: r = {r:.3f}"
        readout = ax.annotate(
            text,
            xy=corner,
            xycoords="axes fraction",
            xytext=(0, -len(rows) * self._correlation_row_step()),
            textcoords="offset points",
            **font,
        )
        rows.append((name, readout))

    def _correlation_pad(self) -> float:
        """The readout box's padding, in font sizes; 0 without a box."""

        if self.correlation_bbox is None:
            return 0.0
        boxstyle = self.correlation_bbox.get("boxstyle") or "square"
        # a style object carries its own pad; a name parses to one
        if isinstance(boxstyle, str):
            boxstyle = BoxStyle(boxstyle)
        return boxstyle.pad

    def _correlation_row_step(self) -> float:
        """The distance between two stacked readouts' tops, in points."""

        pad = self._correlation_pad()
        line = TEXT_LINE_HEIGHT + 2 * pad + CORRELATION_ROW_GAP
        return line * self.correlation_font["fontsize"]

    def label_obstacles(self, ax) -> list:
        """Settle the correlation readouts of `ax` in a corner; return their box.

        The panel calls this once the limits are final, before it places the
        point labels. The stack moves to the corner whose box covers the
        fewest of the layer's markers, the first corner on ties, and keeps
        its order top to bottom. The box is estimated for the widest value
        each readout can print, so it stays the same whatever the
        correlations are.
        """

        rows = self._correlation_rows.pop(id(ax), [])
        if not rows:
            return []
        px_per_pt = ax.figure.dpi / 72.0
        fontsize = self.correlation_font["fontsize"]
        step = self._correlation_row_step()
        width = max(
            _text_size(
                fontsize,
                (
                    CORRELATION_BOX_TEXT
                    if name is None
                    else f"{name}: {CORRELATION_BOX_TEXT}"
                ),
            )[0]
            for name, _ in rows
        )
        height = _text_size(fontsize, CORRELATION_BOX_TEXT)[1]
        height += (len(rows) - 1) * step
        w, h = width * px_per_pt, height * px_per_pt
        pad = self._correlation_pad() * fontsize * px_per_pt

        # the box each corner would fill, in display space
        boxes = []
        for corner, ha, va in CORRELATION_CORNERS:
            cx, cy = ax.transAxes.transform(corner)
            x0 = cx - pad if ha == "left" else cx - w - pad
            y0 = cy - h - pad if va == "top" else cy - pad
            boxes.append((x0, y0, x0 + w + 2 * pad, y0 + h + 2 * pad))

        # the corner touching the fewest markers; min keeps the first on ties
        centers, radii = self._mark_discs(ax)
        covered = [
            np.count_nonzero(
                (centers[:, 0] >= x0 - radii)
                & (centers[:, 0] <= x1 + radii)
                & (centers[:, 1] >= y0 - radii)
                & (centers[:, 1] <= y1 + radii)
            )
            for x0, y0, x1, y1 in boxes
        ]
        best = covered.index(min(covered))
        corner, ha, va = CORRELATION_CORNERS[best]

        # move the stack there; a bottom stack grows upward in the same order
        for row, (_, readout) in enumerate(rows):
            offset = -row if va == "top" else len(rows) - 1 - row
            readout.xy = corner
            readout.xyann = (0, offset * step)
            readout.set_horizontalalignment(ha)
            readout.set_verticalalignment(va)
        return [boxes[best]]

    def _mark_discs(self, ax) -> tuple:
        """The display-space centers `(n, 2)` and radii `(n,)` of the markers in `ax`."""

        px_per_pt = ax.figure.dpi / 72.0
        centers, radii = [np.empty((0, 2))], [np.empty(0)]
        for collection in getattr(self, "_marks", {}).get(id(ax), ()):
            offsets = collection.get_offset_transform().transform(
                collection.get_offsets()
            )
            # marker sizes are areas in points squared
            sizes = np.broadcast_to(collection.get_sizes(), len(offsets))
            centers.append(offsets)
            radii.append(np.sqrt(sizes) / 2 * px_per_pt)
        return np.vstack(centers), np.concatenate(radii)

    def target_extent(self, ax, point) -> Optional[float]:
        """The radius of the marker `point` sits on; a connector stops in it."""

        return self.mark_radius(ax, point)

    def draw(self, ax, ctx):
        x_data = get_chart_data("x", self.chart)
        y_data = get_chart_data("y", self.chart)
        size_data = self.size_values()
        hue_data = get_chart_data("hue", self.chart)

        if x_data is None or y_data is None:
            return
        # a redraw into this axes stacks its readouts afresh
        self._correlation_rows.pop(id(ax), None)
        roles = np.array(
            self._marker_roles([ctx.emphasis] * len(x_data), ctx), dtype=object
        )
        labels, font, pad = self._mark_labels(ax, ctx, x_data, y_data, roles)

        scatter_style = dict(self.scatter_style)
        if ctx.z_order is not None:
            scatter_style["zorder"] = ctx.z_order
        self._apply_cycle_marker(scatter_style, ctx)
        scatter_style.pop("s", None)

        _, _, scatter = _oriented(ax, ctx.transpose)

        # a point missing its size draws nothing: no marker, bar or label
        drawn = np.ones(len(x_data), dtype=bool)
        if size_data is not None:
            drawn = ~np.isnan(size_data)

        # one unit per hue group, or the whole series; each keeps one legend entry
        # the panel pools one numeric hue scale, on either y-axis
        if self.hue_cmap is not None:
            units = [(drawn, self._hue_point_colors(ctx.hue_scale), self.label(ctx))]
        elif hue_data is not None:
            units = [
                (drawn & (hue_data == hue_val), self.hue_colors[i], str(hue_val))
                for i, hue_val in enumerate(np.unique(hue_data))
            ]
        else:
            series_color = scatter_style.get("c")
            if series_color is None:
                series_color = ctx.color
            units = [(drawn, series_color, self.label(ctx))]
        errors = {axis: self._error_distances(axis, len(x_data)) for axis in ERROR_KEYS}
        for mask, color, label in units:
            if not mask.any():
                continue
            sizes = self._sizes(
                size_data[mask] if size_data is not None else None, ctx.size_extent
            )
            self._draw_unit(
                ax,
                ctx,
                scatter,
                scatter_style,
                x_data[mask],
                y_data[mask],
                sizes,
                roles[mask],
                color=_point_colors(color, mask),
                label=label,
                size_data=size_data,
                labels=labels[mask] if labels is not None else None,
                font=font,
                pad=pad,
                errors=_masked_errors(errors, mask),
                is_series=self.hue_cmap is not None or hue_data is None,
            )
        if ctx.pareto_points is not None:
            self._draw_pareto_front(ax, ctx)
        if ctx.hue_colorbar and self.show_colorbar:
            centre = getattr(ctx.hue_scale.norm, "vcenter", None)
            _draw_colorbar(ax, ctx.hue_scale, self.colorbar, ctx.aspect_locked, centre)

        if not (self.show_regression or self.show_correlation):
            return
        x_fit = _axis_numbers(ax, ctx.transpose, x_data)
        y_fit = np.asarray(y_data, dtype=float)
        # a point missing a coordinate or its size stays out of the fit
        present = drawn & np.isfinite(x_fit) & np.isfinite(y_fit)
        if not present.any():
            raise ValueError(
                f"The scatter chart `{self.label(ctx)}` has no drawn point with "
                "finite `x` and `y` values to fit."
            )
        x_fit, y_fit = x_fit[present], y_fit[present]
        # a numeric hue holds no groups: it fits one line over every point
        if (
            self.hue_colors is not None
            and self.regression_mode == REGRESSION_MODE.GROUP
        ):
            self._draw_group_fits(
                ax, ctx, x_fit, y_fit, hue_data, hue_data[present], roles[present]
            )
            return
        if hue_data is not None:
            if self.show_correlation:
                self._draw_correlation(ax, x_fit, y_fit, color=None)
            if self.show_regression:
                self._draw_regression(ax, ctx, x_fit, y_fit, color=None)
            return
        color = (
            self.muted_color if ctx.emphasis == EMPHASIS_BACKGROUND else series_color
        )
        if self.show_regression:
            self._draw_regression(ax, ctx, x_fit, y_fit, color=color)
        if self.show_correlation:
            self._draw_correlation(ax, x_data[present], y_fit, color=color)

    def _draw_group_fits(self, ax, ctx, x, y, hue_data, hues, roles) -> None:
        """One regression line and correlation readout per hue group.

        Each wears its group's color, or the muted color when every point of
        the group is muted, and the readouts stack in the legend's order.
        `hues` and `roles` name the group and emphasis role of each fitted
        point; `hue_data` holds every point's, so the colors match the
        markers. A group with too few points draws no fit, and one whose `x`
        or `y` holds a single value prints no correlation.
        """

        for value, color in zip(np.unique(hue_data), self.hue_colors):
            group = hues == value
            if np.count_nonzero(group) < MIN_GROUP_FIT_POINTS:
                continue
            if (roles[group] == EMPHASIS_BACKGROUND).all():
                color = self.muted_color
            if self.show_regression:
                self._draw_regression(ax, ctx, x[group], y[group], color)
            # a constant column has no correlation to report
            spread = len(np.unique(x[group])) > 1 and len(np.unique(y[group])) > 1
            if self.show_correlation and spread:
                self._draw_correlation(ax, x[group], y[group], color, str(value))

    def _draw_unit(
        self,
        ax,
        ctx,
        scatter,
        base_style,
        x,
        y,
        sizes,
        roles,
        *,
        color,
        label,
        size_data,
        labels,
        font,
        pad,
        errors,
        is_series,
    ) -> None:
        """Draw one hue group or series: one collection per emphasis role.

        Each collection draws its bubbles largest first; the one ordering
        applies to every per-point read. The first unmuted collection
        carries the legend entry; a series muted as a whole keys its muted
        collection, when the panel passed it a label (ADR 0104).
        """

        legend_label = label
        # a hue group's name keys its group, never a muted series
        muted_label = (
            label
            if is_series and self.may_key_role(EMPHASIS_BACKGROUND, ctx)
            else NO_LEGEND
        )
        for role in MARKER_ROLE_ORDER:
            picked = np.flatnonzero(roles == role)
            if not len(picked):
                continue
            # the largest bubbles draw first, so none hides a smaller one
            if np.ndim(sizes):
                picked = picked[np.argsort(-sizes[picked], kind="stable")]
            style = dict(base_style)
            style["c"] = (
                self.muted_color
                if role == EMPHASIS_BACKGROUND
                else _point_colors(color, picked)
            )
            self._apply_emphasis(style, role, width_key="linewidths", color_key=None)
            if role == EMPHASIS_HIGHLIGHT:
                style["edgecolors"] = self.highlight_edge_color
            elif role is None and self.hue_cmap is not None:
                style["edgecolors"] = self.hue_edge_color
            role_sizes = sizes[picked] if np.ndim(sizes) else sizes
            role_errors = _masked_errors(errors, picked)
            self._draw_errors(
                ax, ctx, x[picked], y[picked], role_sizes, role_errors, style
            )
            collection = _draw_scatter_marks(
                scatter,
                x[picked],
                y[picked],
                role_sizes,
                style,
                legend_label if role != EMPHASIS_BACKGROUND else muted_label,
                role == EMPHASIS_HIGHLIGHT,
            )
            if role != EMPHASIS_BACKGROUND:
                legend_label = NO_LEGEND
            self._overprint(ctx, [collection])
            self.register_marks(ax, collection)
            self._mark_legend_size(collection, size_data)
            if self.hue_cmap is not None:
                collection.datachart_legend_face = self.muted_color
            self.register_hover(
                collection,
                _point_resolver(
                    label, x[picked], y[picked], ctx.transpose, role_errors
                ),
            )
            self._record_points(
                ax,
                replace(ctx, emphasis=role),
                x[picked],
                y[picked],
                role_sizes,
                labels[picked] if labels is not None else None,
                font,
                pad,
            )
