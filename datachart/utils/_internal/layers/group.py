"""Grouped-distribution layers: box, swarm, dumbbell, forest, violin, ridgeline."""

import re
import warnings
from collections import defaultdict
from typing import Callable, List, Optional
import numpy as np
from matplotlib import cbook, rcParams
import matplotlib.ticker as mticker
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import to_rgba
from matplotlib.mlab import GaussianKDE
from matplotlib.patches import Patch
from matplotlib.font_manager import FontProperties
from matplotlib.text import Annotation
from matplotlib.transforms import (
    Affine2D,
    ScaledTranslation,
    blended_transform_factory,
    offset_copy,
)
from ..colors import create_color_cycle, get_discrete_colors
from ..validate import (
    is_missing,
    validate_dumbbell_sort_by,
    validate_error_distances,
    validate_marker_pair,
    validate_overlap,
    validate_ridge_marks,
)
from ..config_helpers import (
    resolve_font_family,
    get_dumbbell_error_style,
    get_dumbbell_style,
    get_forest_style,
    get_box_style,
    get_box_outlier_style,
    get_box_median_style,
    get_box_whisker_style,
    get_box_cap_style,
    get_swarm_style,
    get_violin_style,
    get_violin_inner_style,
    get_ridgeline_style,
)
from ...stats import kde1d
from ....constants import (
    COLORS,
    DUMBBELL_SORT_KEY,
    FONT_WEIGHT,
    DUMBBELL_VALUE,
    ORIENTATION,
    RIDGELINE_SCALE,
    AXIS_SCALE,
    SORT,
    SWARM_MODE,
    VIOLIN_INNER,
)
from ....config import config
from .base import (
    CategoryGroupMixin,
    DEFAULT_ORIENTATION,
    DrawContext,
    EMPHASIS_BACKGROUND,
    EMPHASIS_HIGHLIGHT,
    EMPHASIS_Z_OFFSET,
    HIGHLIGHT_WIDTH_SCALE,
    Layer,
    MARKER_ROLE_ORDER,
    MUTED_WIDTH_SCALE,
    NO_LEGEND,
    OverprintMixin,
    POINT_LABEL_SPOTS,
    POINT_LABEL_SPOTS_VERTICAL,
    PackedMarksMixin,
    PointLabelMixin,
    TEXT_ANNOTATION_ZORDER,
    UnclippedMarksMixin,
    _defer_fit,
    _points_to_px,
    _px_to_points,
    _aligned_roles,
    _annotate_value,
    _draw_error_bars,
    _highlight_marker_width,
    _highlight_outline_width,
    _legend_mark,
    _error_columns,
    _error_reach,
    _fill_role,
    _format_value,
    _keep_role,
    _lighten,
    _point_resolver,
    _present_range,
    _rule_summary,
    _text_width,
    _validated_record_roles,
    resolve_value_kind,
    theme_default,
)
from .ticks import _widen_to_ticks

DEFAULT_SWARM_MODE = SWARM_MODE.SWARM


DEFAULT_SWARM_JITTER = 0.4


# swarm offsets stay inside the category cell, clear of its neighbors
SWARM_MAX_OFFSET = 0.4


# a raincloud's extremes sit past their points along the value axis, clear of
# the box whiskers beside the rain (ADR 0033)
POINT_LABEL_SPOTS_HORIZONTAL = POINT_LABEL_SPOTS[:2]


def grouped_records(chart: dict) -> dict:
    """A group chart's drawn records keyed by label, in first-seen label order.

    Records without a value are left out, NaN like None.
    """

    grouped = {}
    data = chart.get("data", [])
    if isinstance(data, list):
        for d in data:
            if d.get("label") is not None and not is_missing(d.get("value")):
                grouped.setdefault(d["label"], []).append(d)
    return grouped


def grouped_values(chart: dict) -> dict:
    """A group chart's values keyed by label, in first-seen label order."""

    return {
        label: [d["value"] for d in records]
        for label, records in grouped_records(chart).items()
    }


class GroupLayer(CategoryGroupMixin, Layer):
    """A layer of labeled groups placed on the panel's category index."""

    on_category_axis = True

    # box, violin and ridgeline fronts order their groups by median (ADR 0042)
    sorts_by_median = False
    sort = None
    # the first body that may key the series and the subtitle, for the legend
    legend_body = None
    legend_label = None
    # each row is one record, which carries its own role
    has_row_records = False

    def warn_without_records(self, name: str) -> None:
        """Warn that the layer was given no records.

        Records whose values are all missing draw nothing, silently.
        """

        if not self.chart.get("data"):
            warnings.warn(f"No data points found for {name}.")

    def _resolve_style(self):
        if self.sorts_by_median:
            self.sort = self.settings.get("sort")
        self.orientation = self.settings.get("orientation") or DEFAULT_ORIENTATION
        self.is_horizontal = self.orientation == ORIENTATION.HORIZONTAL
        # a raincloud colors its groups from the multiple palette (ADR 0021);
        # the cycle is built once so sibling layers of one chart agree
        self.color_by_group = bool(self.settings.get("color_by_group"))
        self.group_colors = (
            create_color_cycle(
                config["color_general_multiple"], max(len(self.labels()), 1), "groups"
            )
            if self.color_by_group
            else None
        )
        if self.color_by_group:
            # a raincloud keeps the colors and legend of a muted group whose
            # rain holds an unmuted point, as its swarm draws it
            self._take_record_roles()

    def _take_record_roles(self) -> None:
        """Let the records' own roles outrank the group roles, in drawing order."""

        self.record_roles_beat_layer = True
        self.record_roles = _validated_record_roles(
            [d for group in grouped_records(self.chart).values() for d in group],
            self.kind,
        )

    def group_color(self, index: int, ctx_color: Optional[str]) -> Optional[str]:
        """The color of the group at `index`: its own palette slot, or the layer's."""

        if self.group_colors is None:
            return ctx_color
        return self.group_colors[index]["color"]

    def group_legend_handles(self, roles: list) -> Optional[list]:
        """One patch per group when coloring by group; background groups stay out."""

        if self.group_colors is None:
            return None
        records = grouped_records(self.chart)
        return [
            Patch(facecolor=self.group_colors[i]["color"], label=str(label))
            for i, (label, role) in enumerate(zip(self.labels(), roles))
            if role != EMPHASIS_BACKGROUND
            or any(
                r.get("emphasis") not in (None, EMPHASIS_BACKGROUND)
                for r in records[label]
            )
        ]

    def keep_legend_body(self, bodies: list, roles: list, ctx: DrawContext) -> None:
        """Remember the body that may key the subtitle in the legend.

        An unmuted body, or the first of a series muted as a whole whose
        panel passed it a label (ADR 0104).
        """

        # a group-colored layer keys its groups instead
        self.legend_label = None if self.color_by_group else self.label(ctx)
        self.legend_body = _legend_mark(bodies, roles)
        if self.legend_body is None and bodies and self.may_key_role(roles[0], ctx):
            self.legend_body = bodies[0]

    def body_legend_handles(self) -> Optional[list]:
        """One key named by the subtitle, drawn like the body it stands for."""

        body = self.legend_body
        if self.legend_label is None or body is None:
            return None
        if isinstance(body, Patch):
            handle = Patch()
            handle.update_from(body)
        else:
            handle = Patch(
                facecolor=body.get_facecolor()[0],
                edgecolor=body.get_edgecolor()[0],
                linewidth=body.get_linewidth()[0],
                hatch=body.get_hatch(),
            )
            handle.set_path_effects(body.get_path_effects())
        handle.set_label(str(self.legend_label))
        return [handle]

    def muted_series_handles(self) -> Optional[list]:
        """The key of a series muted as a whole; the legend lists it last."""

        handles = self.body_legend_handles()
        for handle in handles or ():
            handle.datachart_muted = True
        return handles

    def grouped_values(self) -> dict:
        """The layer's values keyed by label: input order, or by median."""

        grouped = grouped_values(self.chart)
        if self.sort is None:
            return grouped
        sign = -1 if self.sort == SORT.DESCENDING else 1
        # a stable sort: ties keep input order
        order = sorted(grouped, key=lambda label: sign * np.median(grouped[label]))
        return {label: grouped[label] for label in order}

    def label_roles(self, panel_role: Optional[str] = None) -> dict:
        """Label -> emphasis role; a role list aligns with the input order."""

        labels = list(grouped_values(self.chart))
        return dict(zip(labels, self._group_roles(labels, panel_role)))

    def labels(self) -> list:
        return list(self.grouped_values().keys())

    def bracket_values(self) -> dict:
        return self.grouped_values()

    def value_data(self):
        return [v for vals in self.grouped_values().values() for v in vals]

    def y_range(self):
        return _present_range(self.value_data())

    def summary_datum(self, label, position, values) -> dict:
        """A group's hover datum: its category position on the drawn axis, then the five-number summary."""

        values = np.asarray(values, dtype=float)
        q1, median, q3 = np.percentile(values, [25, 50, 75])
        return {
            "label": label,
            "y" if self.is_horizontal else "x": position,
            "median": float(median),
            "q1": float(q1),
            "q3": float(q3),
            "min": float(values.min()),
            "max": float(values.max()),
        }

    def _label_median(self, ax, position: float, values) -> None:
        """Print a group's median beside its median line."""

        median = float(np.percentile(np.asarray(values, dtype=float), 50))
        _annotate_value(
            ax,
            position,
            median,
            _format_value(self.value_format, median),
            self.is_horizontal,
            self.value_padding,
            self.value_font,
        )

    def _group_roles(self, labels: list, panel_role: Optional[str] = None) -> list:
        """One emphasis role per label; the panel's role, or a single value, applies to all."""

        roles = panel_role if panel_role is not None else self.emphasis
        if roles is None:
            return [None] * len(labels)
        if isinstance(roles, str):
            return [roles] * len(labels)
        if len(roles) != len(labels):
            raise ValueError(
                f"`emphasis` length ({len(roles)}) must match the number of "
                f"{self.kind} labels ({len(labels)})."
            )
        return list(roles)

    def _row_roles(self, panel_role: Optional[str] = None) -> list:
        """Each row's role, one record a row: the panel's or chart's, else its own."""

        return [
            chart_role or record_role
            for chart_role, record_role in zip(
                self._group_roles(self.labels(), panel_role), self.record_roles
            )
        ]

    def mark_roles(self):
        if self.has_row_records:
            return set(self._row_roles())
        return set(self.label_roles().values())


class BoxLayer(GroupLayer):
    kind = "box"
    sorts_by_median = True

    def _resolve_style(self):
        super()._resolve_style()
        self.show_outliers = self.settings.get("show_outliers")
        self.show_notch = self.settings.get("show_notch")
        self.offset = self.settings.get("offset") or 0.0
        self.width = self.settings.get("width")
        self.zorder = self.settings.get("zorder")
        # a raincloud keeps one half of the box: -1 the low side, +1 the high
        self.side = self.settings.get("side") or 0
        self.box_style = get_box_style(self.style)
        self.outlier_style = get_box_outlier_style(self.style)
        self.median_style = get_box_median_style(self.style)
        self.whisker_style = get_box_whisker_style(self.style)
        self.cap_style = get_box_cap_style(self.style)
        # the values the box summarises: missing ones are never drawn (ADR 0082)
        self.counts = (
            {label: [len(v)] for label, v in grouped_values(self.chart).items()}
            if self.settings.get("show_count")
            else {}
        )
        self._resolve_value_labels()
        if self.settings.get("outline"):
            self._apply_outline()

    def _apply_outline(self) -> None:
        """A raincloud box strokes its edges in the font color (ADR 0021)."""

        stroke = config.get("font_general_color") or "#000000"
        overrides = [
            (self.box_style, "edgecolor", "plot_box_edgecolor", stroke),
            (self.outlier_style, "marker", "plot_box_outlier_marker", "o"),
            (
                self.outlier_style,
                "markersize",
                "plot_box_outlier_size",
                RAINCLOUD_OUTLIER_SIZE,
            ),
            (self.outlier_style, "markerfacecolor", "plot_box_outlier_color", "none"),
            (
                self.outlier_style,
                "markeredgecolor",
                "plot_box_outlier_edge_color",
                stroke,
            ),
            (self.median_style, "color", "plot_box_median_color", stroke),
            (self.whisker_style, "color", "plot_box_whisker_color", stroke),
            (self.cap_style, "color", "plot_box_cap_color", stroke),
        ]
        # an explicit chart style still wins over the outline defaults
        for style, key, style_key, value in overrides:
            if style_key not in self.style:
                style[key] = value

    def draw(self, ax, ctx):
        grouped = self.grouped_values()
        labels = list(grouped.keys())
        values = [grouped[lbl] for lbl in labels]

        if len(values) == 0:
            self.warn_without_records("box plot")
            return

        positions = [ctx.category_index[lbl] + self.offset for lbl in labels]

        box_style = dict(self.box_style)
        if box_style.get("facecolor") is None:
            box_style["facecolor"] = ctx.color

        boxprops = {k: v for k, v in box_style.items() if v is not None}
        flierprops = {k: v for k, v in self.outlier_style.items() if v is not None}
        medianprops = {k: v for k, v in self.median_style.items() if v is not None}
        whiskerprops = {k: v for k, v in self.whisker_style.items() if v is not None}
        capprops = {k: v for k, v in self.cap_style.items() if v is not None}

        bp = ax.boxplot(
            values,
            positions=positions,
            widths=self.width,
            zorder=self.zorder,
            orientation=self.orientation,
            patch_artist=True,
            showfliers=self.show_outliers if self.show_outliers is not None else True,
            notch=self.show_notch if self.show_notch is not None else False,
            boxprops=boxprops if boxprops else None,
            flierprops=flierprops if flierprops else None,
            medianprops=medianprops if medianprops else None,
            whiskerprops=whiskerprops if whiskerprops else None,
            capprops=capprops if capprops else None,
        )

        alpha = box_style.get("alpha", 1.0)
        for i, patch in enumerate(bp["boxes"]):
            if box_style.get("facecolor"):
                patch.set_facecolor(box_style["facecolor"])
            if self.color_by_group and self.box_style.get("facecolor") is None:
                patch.set_facecolor(self.group_color(i, ctx.color))
            if alpha is not None:
                patch.set_alpha(alpha)

        self._etch(bp["boxes"])
        if self.side:
            self._clip_to_side(bp, positions)
        label_roles = self.label_roles(ctx.emphasis)
        roles = [label_roles[lbl] for lbl in labels]
        self._apply_box_emphasis(bp, roles, ctx)
        self.keep_legend_body(bp["boxes"], roles, ctx)
        if self.show_values:
            # the median is the number a reader takes from a box (ADR 0033)
            for position, vals, role in zip(positions, values, roles):
                if role != EMPHASIS_BACKGROUND:
                    self._label_median(ax, position, vals)
        label = self.label(ctx)
        self.register_patch_hover(
            [
                (box, self.summary_datum(label, ctx.category_index[lbl], vals))
                for box, lbl, vals in zip(bp["boxes"], labels, values)
            ]
        )

    def legend_handles(self):
        return self.body_legend_handles()

    def category_counts(self) -> dict:
        return self.counts

    def _clip_to_side(self, bp: dict, positions: list) -> None:
        """Keep the box, median, and caps on one side of each box center."""

        axis = 1 if self.is_horizontal else 0
        clip = np.minimum if self.side < 0 else np.maximum
        for i, center in enumerate(positions):
            verts = bp["boxes"][i].get_path().vertices
            verts[:, axis] = clip(verts[:, axis], center)
            for line in [bp["medians"][i]] + bp["caps"][2 * i : 2 * i + 2]:
                data = np.asarray(line.get_xdata() if axis == 0 else line.get_ydata())
                (line.set_xdata if axis == 0 else line.set_ydata)(clip(data, center))

    def _apply_box_emphasis(self, bp: dict, roles: list, ctx) -> None:
        """Apply per-label roles; whiskers, caps, medians, and outliers follow the box."""

        for i, role in enumerate(roles):
            if role is None:
                continue
            box = bp["boxes"][i]
            median = bp["medians"][i]
            strokes = bp["whiskers"][2 * i : 2 * i + 2] + bp["caps"][2 * i : 2 * i + 2]
            fliers = bp["fliers"][i : i + 1]
            if role == EMPHASIS_BACKGROUND:
                box.set_facecolor(self.muted_color)
                box.set_edgecolor(self.muted_color)
                box.set_alpha(self.muted_alpha)
                box.set_linewidth(box.get_linewidth() * MUTED_WIDTH_SCALE)
                for line in strokes + [median]:
                    line.set_color(self.muted_color)
                    line.set_linewidth(line.get_linewidth() * MUTED_WIDTH_SCALE)
                for flier in fliers:
                    flier.set_markerfacecolor(self.muted_color)
                    flier.set_markeredgecolor(self.muted_color)
                    flier.set_alpha(self.muted_alpha)
            elif ctx.highlight_cue:
                # a box's edge is close to the outline's color in every theme
                self._add_halos([box])


def beeswarm_offsets(
    values_px: np.ndarray, diameter_px: float, one_sided: bool = False
) -> np.ndarray:
    """Non-overlapping offsets across the category axis, in pixels.

    Greedy placement in sorted-value order: each point takes the candidate
    offset nearest the center that keeps it a diameter away from every point
    already placed within a diameter along the value axis. One-sided packing
    only grows away from the center in the positive direction.
    """

    values_px = np.asarray(values_px, dtype=float)
    order = np.argsort(values_px, kind="stable")
    d2 = diameter_px**2
    placed_off, placed_val = [], []
    offsets = np.zeros(len(values_px))
    for i in order:
        v = values_px[i]
        if placed_val:
            offs = np.asarray(placed_off)
            vals = np.asarray(placed_val)
            near = np.abs(vals - v) < diameter_px
            offs, vals = offs[near], vals[near]
        else:
            offs = vals = np.empty(0)
        dv2 = (vals - v) ** 2
        # candidates: the center, then tangent to each neighbor on either side
        spread = np.sqrt(np.maximum(d2 - dv2, 0.0))
        cands = np.concatenate([[0.0], offs + spread, offs - spread])
        if one_sided:
            cands = cands[cands >= 0]
        cands = cands[np.argsort(np.abs(cands), kind="stable")]
        chosen = 0.0
        for c in cands:
            if np.all((c - offs) ** 2 + dv2 >= d2 * 0.999):
                chosen = c
                break
        offsets[i] = chosen
        placed_off.append(chosen)
        placed_val.append(v)
    return offsets


def strip_offsets(n: int, jitter: float) -> np.ndarray:
    """Seeded uniform jitter across the category axis, in data units."""

    return np.random.default_rng(0).uniform(-jitter / 2, jitter / 2, n)


class SwarmLayer(UnclippedMarksMixin, PointLabelMixin, PackedMarksMixin, GroupLayer):
    kind = "swarm"

    def _resolve_style(self):
        super()._resolve_style()
        self._take_record_roles()
        self._resolve_value_labels()
        self._init_point_labels()
        # a raincloud's box prints the median, so its rain labels the extremes
        self.label_median = self.settings.get("label_median", True)
        if not self.label_median:
            self.label_spots = (
                POINT_LABEL_SPOTS_HORIZONTAL
                if self.is_horizontal
                else POINT_LABEL_SPOTS_VERTICAL
            )
        self.swarm_mode = self.settings.get("swarm_mode") or DEFAULT_SWARM_MODE
        jitter = theme_default(None, self.settings, "jitter")
        self.jitter = DEFAULT_SWARM_JITTER if jitter is None else float(jitter)
        # a raincloud's rain sits off-center in a narrower cell (ADR 0021)
        self.offset = self.settings.get("offset") or 0.0
        spread = self.settings.get("spread")
        self.max_offset = SWARM_MAX_OFFSET if spread is None else float(spread)
        # a raincloud's rain packs away from the box: -1 the low side, +1 high
        self.side = self.settings.get("side") or 0
        self.swarm_style = get_swarm_style(self.style)
        self.default_size = config["plot_swarm_size"]
        # a front's point size replaces the theme's; a chart style still wins
        size = self.settings.get("size")
        if size is not None and "plot_swarm_size" not in self.style:
            self.swarm_style["s"] = size
        # collections drawn per axes, packed by the panel after limits settle
        self._pending = {}

    def diameter_px(self, ax) -> float:
        """The marker diameter in pixels, the spacing the beeswarm keeps."""

        size = self.swarm_style.get("s")
        if size is None:
            size = self.default_size
        return np.sqrt(size) / 72 * ax.figure.dpi

    def jitter_offsets(self, values: np.ndarray, side: int) -> np.ndarray:
        """Per-point jitter from the category center, in data units.

        A nonzero `side` jitters on one side only: -1 toward lower category
        positions, +1 toward higher ones.
        """

        # the jitter width scales with the cell the points may spread over
        offsets = strip_offsets(
            len(values), self.jitter * self.max_offset / SWARM_MAX_OFFSET
        )
        return offsets if not side else (np.abs(offsets) * 2) * side

    def draw(self, ax, ctx):
        grouped = self.grouped_values()
        labels = list(grouped.keys())
        if not labels:
            self.warn_without_records("swarm plot")
            return

        index = ctx.category_index
        split = self._split_by_role(labels, grouped, ctx)

        base_style = dict(self.swarm_style)
        if ctx.z_order is not None:
            base_style["zorder"] = ctx.z_order
        if base_style.get("c") is None:
            base_style["c"] = ctx.color
        if base_style.get("s") is None:
            base_style["s"] = self.default_size

        # one collection per role with a single legend entry; colored by
        # group, one collection per label and role, and the cloud's legend
        # lists the groups
        positions = list(index.values())
        lo, hi = min(positions) - 0.5, max(positions) + 0.5
        if self.color_by_group:
            batches = [
                ([lbl], role, i)
                for i, lbl in enumerate(labels)
                for role in MARKER_ROLE_ORDER
            ]
        else:
            batches = [(labels, role, None) for role in MARKER_ROLE_ORDER]
        legend_taken = self.color_by_group
        for members, role, group_index in batches:
            members = [lbl for lbl in members if (lbl, role) in split]
            if not members:
                continue
            style = dict(base_style)
            if group_index is not None and self.swarm_style.get("c") is None:
                style["c"] = self.group_color(group_index, ctx.color)
            cue = self._apply_marker_emphasis(style, role, ctx)
            label = NO_LEGEND
            if self.may_key_role(role, ctx) and not legend_taken:
                label = self.label(ctx)
                legend_taken = True
            groups = [
                (index[lbl] + self.offset, split[lbl, role][0]) for lbl in members
            ]
            centers = np.concatenate([np.full(len(v), pos) for pos, v in groups])
            values = np.concatenate([v for _, v in groups])
            x, y = (values, centers) if self.is_horizontal else (centers, values)
            sizes = style.pop("s")
            collection = self._draw_markers(ax.scatter, x, y, sizes, style, label, cue)
            self.register_marks(ax, collection)
            positions = np.concatenate(
                [np.full(len(v), index[lbl]) for lbl, (_, v) in zip(members, groups)]
            )
            self.register_hover(
                collection,
                _point_resolver(self.label(ctx), positions, values, self.is_horizontal),
            )
            # the category axis spans every group edge to edge, like a box plot
            edges = (
                collection.sticky_edges.y
                if self.is_horizontal
                else collection.sticky_edges.x
            )
            edges[:] = [lo, hi]
            texts = None
            if self.show_values and role != EMPHASIS_BACKGROUND:
                texts = np.concatenate([split[lbl, role][1] for lbl in members])
            self._pending.setdefault(id(ax), []).append((collection, groups, texts))
        interval = ax.dataLim.intervaly if self.is_horizontal else ax.dataLim.intervalx
        interval[:] = (min(interval[0], lo), max(interval[1], hi))

    def mark_roles(self):
        roles = self.label_roles()
        return {
            record.get("emphasis") or roles[label]
            for label, records in grouped_records(self.chart).items()
            for record in records
        }

    def _split_by_role(self, labels: list, grouped: dict, ctx: DrawContext) -> dict:
        """Each group's (values, value texts) keyed by (label, role).

        A point takes the panel's role, else its record's, else its group's;
        value texts come from the whole group, so a split keeps its extremes.
        """

        counts = [len(grouped[lbl]) for lbl in labels]
        unit_roles = [
            role
            for role, n in zip(self._group_roles(labels, ctx.emphasis), counts)
            for _ in range(n)
        ]
        roles = np.array(self._marker_roles(unit_roles, ctx), dtype=object)
        split, start = {}, 0
        for lbl, n in zip(labels, counts):
            values = np.asarray(grouped[lbl], dtype=float)
            texts = self._group_value_texts(values)
            own = roles[start : start + n]
            start += n
            for role in MARKER_ROLE_ORDER:
                picked = own == role
                if picked.any():
                    split[lbl, role] = (values[picked], texts[picked])
        return split

    def _group_value_texts(self, values: np.ndarray) -> np.ndarray:
        """One group's min, median, and max texts, `None` on every other point.

        The median labels the point nearest it; when that point is also the
        min or max, the extreme keeps it, so no point prints twice (ADR 0033).
        """

        labelled = np.full(len(values), None, dtype=object)
        if len(values) == 0:
            return labelled
        lowest, highest = int(np.argmin(values)), int(np.argmax(values))
        marks = [(lowest, values[lowest]), (highest, values[highest])]
        if self.label_median:
            median = float(np.median(values))
            marks.insert(0, (int(np.argmin(np.abs(values - median))), median))
        for index, value in marks:
            labelled[index] = _format_value(self.value_format, value)
        return labelled


def _beeswarm_units(
    ax, position: float, values: np.ndarray, horizontal: bool, diameter_px, one_sided
) -> np.ndarray:
    """Unsigned beeswarm offsets of `values` around `position`, in data units."""

    centers = np.full(len(values), position, dtype=float)
    points = (
        np.column_stack([values, centers])
        if horizontal
        else np.column_stack([centers, values])
    )
    px = ax.transData.transform(points)
    value_px = px[:, 0] if horizontal else px[:, 1]
    offsets_px = beeswarm_offsets(value_px, diameter_px, one_sided)
    # pixels per data unit along the category axis; unsigned, so a side
    # stays in data units on an inverted axis
    unit = ax.transData.transform([[0, 1]] if horizontal else [[1, 0]])
    origin = ax.transData.transform([[0, 0]])
    scale = abs((unit - origin)[0][1 if horizontal else 0])
    return offsets_px / scale


def pack_swarms(ax, layers: list, side: int = 0) -> None:
    """Spread the swarm points drawn into `ax`; the panel calls this once its view is final.

    Points at one category position and side pack as one cloud, whichever
    layer or emphasis role drew them, so overlaid series never cover each
    other (ADR 0020). A layer's own side wins over the panel's `side`, and
    each layer keeps its own spread. Strip layers jitter on their own.
    """

    entries = [
        (layer, *entry) for layer in layers for entry in layer._pending.pop(id(ax), [])
    ]
    offsets, clouds = {}, defaultdict(list)
    for i, (layer, _, groups, _) in enumerate(entries):
        layer_side = layer.side or side
        for j, (position, values) in enumerate(groups):
            if layer.swarm_mode == SWARM_MODE.STRIP:
                offsets[i, j] = layer.jitter_offsets(values, layer_side)
            else:
                key = (position, layer_side, layer.is_horizontal)
                clouds[key].append((i, j))

    def member(i, j) -> tuple:
        """The layer and values of group `j` in pending entry `i`."""

        layer, _, groups, _ = entries[i]
        return layer, groups[j][1]

    for (position, cloud_side, horizontal), members in clouds.items():
        values = [member(i, j)[1] for i, j in members]
        diameter = max(member(i, j)[0].diameter_px(ax) for i, j in members)
        units = _beeswarm_units(
            ax,
            position,
            np.concatenate(values),
            horizontal,
            diameter,
            bool(cloud_side),
        )
        start = 0
        for (i, j), part in zip(members, values):
            spread = member(i, j)[0].max_offset
            placed = np.clip(units[start : start + len(part)], -spread, spread)
            offsets[i, j] = placed * cloud_side if cloud_side else placed
            start += len(part)

    for i, (layer, collection, groups, texts) in enumerate(entries):
        xy = np.asarray(collection.get_offsets()).copy()
        xy[:, 1 if layer.is_horizontal else 0] += np.concatenate(
            [offsets[i, j] for j in range(len(groups))]
        )
        collection.set_offsets(xy)
        # labels read the packed positions; every point is an obstacle
        layer._pending_labels.setdefault(id(ax), []).append(
            (
                xy[:, 0],
                xy[:, 1],
                collection.get_sizes(),
                texts,
                layer.value_font,
                layer.value_padding,
            )
        )


# keeps the two inner boxes of a split violin off the shared seam
SPLIT_INNER_OFFSET = 0.05


# raincloud geometry (ADR 0021), in category-axis units around the position:
# the box is centered on the position, the cloud's seam sits past it on the
# high side, and the rain starts past it on the low side and packs outward
RAINCLOUD_BOX_WIDTH = 0.1


# the halos of the rain and the raised box stay under the cloud, at zorder 2
RAINCLOUD_HALO_ZORDER = 0.5


RAINCLOUD_CLOUD_OFFSET = 0.08


# the full violin width; the cloud draws one half of it
RAINCLOUD_CLOUD_WIDTH = 0.6


RAINCLOUD_RAIN_OFFSET = 0.08


RAINCLOUD_RAIN_SPREAD = 0.28


# the rain is denser than a standalone swarm, so its points are smaller
RAINCLOUD_RAIN_SIZE = 6


# outliers are hollow rings, small enough not to outweigh the rain
RAINCLOUD_OUTLIER_SIZE = 4


INNER_QUARTILE_WIDTH_SCALE = 5.0


def chart_records(chart: dict) -> list:
    """The chart's record dicts, in input order (dumbbell and forest charts)."""

    data = chart.get("data")
    if not isinstance(data, list):
        return []
    return [record for record in data if isinstance(record, dict)]


DUMBBELL_SORT_KEYS = {
    DUMBBELL_SORT_KEY.START: lambda record: record["start"],
    DUMBBELL_SORT_KEY.END: lambda record: record["end"],
    DUMBBELL_SORT_KEY.DELTA: lambda record: record["end"] - record["start"],
}


def sort_dumbbell_charts(charts: List[dict], settings: dict) -> List[dict]:
    """The charts with their records in `sort` order by `sort_by` (ADR 0050).

    Each chart sorts on its own; overlaid charts share the first one's rows,
    and so do subplots sharing the category axis, whose one set of tick
    labels must name every subplot's rows. Ties keep input order.
    """

    sort = settings.get("sort")
    key = DUMBBELL_SORT_KEYS[validate_dumbbell_sort_by(sort, settings.get("sort_by"))]
    if sort is None:
        return charts
    sign = -1 if sort == SORT.DESCENDING else 1
    ranked = [
        sorted(chart_records(chart), key=lambda r: sign * key(r)) for chart in charts
    ]
    return [
        {**chart, "data": records}
        for chart, records in zip(charts, shared_axis_order(ranked, settings))
    ]


def shared_axis_order(ranked: List[list], settings: dict) -> List[list]:
    """Each chart's ranked records, in the first chart's order when shared.

    Subplots sharing the category axis show one set of tick labels, so it
    must name every subplot's rows in one order (ADR 0050).
    """

    horizontal = (
        settings.get("orientation") or DEFAULT_ORIENTATION
    ) == ORIENTATION.HORIZONTAL
    if not (
        settings.get("subplots") and settings.get("sharey" if horizontal else "sharex")
    ):
        return ranked
    order = {}
    for records in ranked:
        for record in records:
            order.setdefault(record["label"], len(order))
    # a stable sort: a label the first chart lacks keeps its own rank
    return [sorted(records, key=lambda r: order[r["label"]]) for records in ranked]


# how far a composed dumbbell's start dot fades toward white from its end dot
DUMBBELL_START_LIGHTEN = 0.5


# a composed z-order puts the connectors this far under the dots
DUMBBELL_CONNECTOR_Z_BELOW = 0.5


class DumbbellLayer(UnclippedMarksMixin, GroupLayer):
    """Two dots per category joined by a connector, on the category index (ADR 0050).

    The dots draw through the scatter marks; one role batch at a time, each
    batch its connectors under a start and an end collection.
    """

    kind = "dumbbell"
    has_row_records = True
    labels_past_mark = True

    def _resolve_style(self):
        # the front validated the records, their roles included
        self.records = chart_records(self.chart)
        super()._resolve_style()
        self.starts = np.array([r["start"] for r in self.records], dtype=float)
        self.ends = np.array([r["end"] for r in self.records], dtype=float)
        # each endpoint's (low, high) distances, NaN where a record has none
        self.start_errors, self.end_errors = (
            _error_columns(
                validate_error_distances(
                    [r.get(key) for r in self.records], key, self.labels()
                )
            )
            for key in ("start_err", "end_err")
        )
        self.record_roles = [r.get("emphasis") for r in self.records]
        self.dumbbell_style = get_dumbbell_style(self.style)
        self.error_style = get_dumbbell_error_style(self.style)
        # a front's marker pair and connector style yield to the chart style
        overrides = zip(
            ("start_marker", "end_marker"),
            validate_marker_pair(self.settings.get("marker")) or (),
        )
        for key, value in overrides:
            if f"plot_dumbbell_{key}" not in self.style:
                self.dumbbell_style[key] = value
        connector_style = self.settings.get("connector_style")
        if (
            connector_style is not None
            and "plot_dumbbell_connector_style" not in self.style
        ):
            self.dumbbell_style["connector_style"] = connector_style
        accent = get_discrete_colors(COLORS.PaperAccent, 2)
        self.pair_colors = tuple(
            self.dumbbell_style.get(key) or default
            for key, default in zip(("start_color", "end_color"), accent)
        )
        # composed, only the chart's own colors outrank the cycle color
        self.own_colors = tuple(
            self.style.get(f"plot_dumbbell_{key}")
            for key in ("start_color", "end_color")
        )
        self.names = (self.settings.get("start_name"), self.settings.get("end_name"))
        # the front validated the kind and filled its default
        self.value_mode = resolve_value_kind(self.settings)
        self._resolve_value_labels()
        self.show_values = self.value_mode is not None
        self.labels_below_range = self.value_mode == DUMBBELL_VALUE.ENDPOINTS
        self.show_direction = bool(self.settings.get("show_direction"))
        self.grid_minor = int(self.dumbbell_style.get("grid_minor") or 0)

    def labels(self) -> list:
        return [record["label"] for record in self.records]

    def error_reach(self) -> Optional[tuple]:
        start_lows, start_highs = _error_reach(self.starts, self.start_errors)
        end_lows, end_highs = _error_reach(self.ends, self.end_errors)
        return np.fmin(start_lows, end_lows), np.fmax(start_highs, end_highs)

    def value_data(self):
        return list(self.starts) + list(self.ends)

    def _endpoint_colors(self, ctx: DrawContext) -> tuple:
        """The start and end colors: the pair alone, a cycle shade pair composed."""

        if ctx.sole_dumbbell or ctx.color is None:
            return self.pair_colors
        start, end = self.own_colors
        return (
            start or _lighten(ctx.color, DUMBBELL_START_LIGHTEN),
            end or ctx.color,
        )

    def _endpoint_labels(self, ctx: DrawContext) -> tuple:
        """The legend labels of the start and end dots, named after the endpoints.

        Composed, the series label prefixes each name; the end dot alone
        carries it when the endpoints have no names.
        """

        start_name, end_name = self.names
        series = None if ctx.sole_dumbbell else self.label(ctx)
        if series is not None:
            start_name = start_name and f"{series} ({start_name})"
            end_name = f"{series} ({end_name})" if end_name else series
        return tuple(NO_LEGEND if n is None else n for n in (start_name, end_name))

    def draw(self, ax, ctx):
        if not self.records:
            return
        index = ctx.category_index
        positions = np.array([index[label] for label in self.labels()], dtype=float)
        roles = self._row_roles(ctx.emphasis)
        style = self.dumbbell_style
        dot_style = {
            k: style[k]
            for k in ("alpha", "linewidths", "edgecolors", "zorder")
            if k in style
        }
        line_style = {
            "color": style.get("connector_color"),
            "linewidth": style.get("connector_width"),
            "linestyle": style.get("connector_style"),
            "zorder": style.get("connector_zorder"),
        }
        if ctx.z_order is not None:
            dot_style["zorder"] = ctx.z_order
            line_style["zorder"] = ctx.z_order - DUMBBELL_CONNECTOR_Z_BELOW
        size = style["s"]
        colors = self._endpoint_colors(ctx)
        names = self._endpoint_labels(ctx)
        distinct = self.starts != self.ends
        lo, hi = positions.min() - 0.5, positions.max() + 0.5

        legend_taken = False
        for role in (None, EMPHASIS_HIGHLIGHT, EMPHASIS_BACKGROUND):
            members = np.array([r == role for r in roles])
            if not members.any():
                continue
            named = self.may_key_role(role, ctx) and not legend_taken
            legend_taken = legend_taken or named
            self._draw_connectors(
                ax, positions, members & distinct, line_style, role, ctx
            )
            # coincident endpoints draw the end dot alone, with both error bars
            endpoints = (
                (self.starts, self.start_errors, members & distinct, "start_marker"),
                (self.ends, self.end_errors, members, "end_marker"),
            )
            for k, (values, errors, mask, marker_key) in enumerate(endpoints):
                marks = dict(dot_style, c=colors[k], marker=style.get(marker_key))
                # the two dots of a row take one cue
                cue = self._apply_marker_emphasis(marks, role, ctx, faces=colors)
                _draw_error_bars(
                    ax,
                    positions[members],
                    values[members],
                    size,
                    {"yerr": errors[:, members]},
                    marks,
                    self.error_style,
                    self.is_horizontal,
                )
                if not mask.any():
                    continue
                x, y = values[mask], positions[mask]
                if not self.is_horizontal:
                    x, y = y, x
                label = names[k] if named else NO_LEGEND
                # an unnamed or unlisted dot still hovers under its series
                hover_label = self.label(ctx) if label == NO_LEGEND else label
                collection = self._draw_markers(
                    ax.scatter,
                    x,
                    y,
                    size,
                    marks,
                    label,
                    cue,
                )
                self.register_marks(ax, collection)
                self.register_hover(
                    collection,
                    _point_resolver(
                        hover_label,
                        positions[mask],
                        values[mask],
                        self.is_horizontal,
                        {"yerr": errors[:, mask]},
                    ),
                )
                # the category axis spans every row edge to edge, like boxes
                edges = (
                    collection.sticky_edges.y
                    if self.is_horizontal
                    else collection.sticky_edges.x
                )
                edges[:] = [lo, hi]
        interval = ax.dataLim.intervaly if self.is_horizontal else ax.dataLim.intervalx
        interval[:] = (min(interval[0], lo), max(interval[1], hi))

        radius = np.sqrt(size) / 2
        if self.show_direction:
            self._draw_arrows(ax, positions, roles, radius, ctx)
        if self.show_values:
            self._label_values(ax, positions, roles, radius)

    def _arrow_offset(self, radius: float) -> float:
        """How far off the connector a direction arrow runs, in points."""

        return radius + self.dumbbell_style.get("arrow_gap", 0)

    def _draw_arrows(self, ax, positions, roles, radius: float, ctx) -> None:
        """A thin arrow beside each distinct record, from its start to its end.

        It runs above a horizontal dumbbell and right of a vertical one.
        """

        offset = self._arrow_offset(radius)
        shift = {"y": offset} if self.is_horizontal else {"x": offset}
        transform = offset_copy(ax.transData, fig=ax.figure, units="points", **shift)
        style = self.dumbbell_style
        for position, start, end, role in zip(positions, self.starts, self.ends, roles):
            if start == end:
                continue
            props = {
                "arrowstyle": style.get("arrow_style"),
                "color": style.get("arrow_color"),
                "linewidth": style.get("arrow_width"),
                "shrinkA": 0,
                "shrinkB": 0,
            }
            self._apply_emphasis(props, role, ctx)
            zorder = props.pop("zorder", 0) + style.get("connector_zorder", 0)
            tail, head = (start, position), (end, position)
            if not self.is_horizontal:
                tail, head = tail[::-1], head[::-1]
            ax.annotate(
                "",
                xy=head,
                xytext=tail,
                xycoords=transform,
                textcoords=transform,
                arrowprops=props,
                zorder=zorder,
                annotation_clip=False,
            )

    def _draw_connectors(self, ax, positions, mask, line_style, role, ctx) -> None:
        """One line per masked record from its start to its end."""

        if not mask.any():
            return
        segments = [
            (
                [(start, position), (end, position)]
                if self.is_horizontal
                else [(position, start), (position, end)]
            )
            for position, start, end in zip(
                positions[mask], self.starts[mask], self.ends[mask]
            )
        ]
        style = dict(line_style)
        self._apply_emphasis(style, role, ctx)
        ax.add_collection(LineCollection(segments, **style))

    def _label_values(self, ax, positions, roles, radius: float) -> None:
        """Print each unmuted record's endpoints past its dots, or its delta.

        An endpoint label sits away from the connector, past any error bar
        there; the delta sits at the connector midpoint, above it (or beside
        it when vertical).
        """

        pad = radius + self.value_padding
        connector_pad = (
            self.dumbbell_style.get("connector_width", 0) / 2 + self.value_padding
        )
        arrow_pad = (
            self._arrow_offset(radius)
            + self.dumbbell_style.get("arrow_width", 0)
            + self.value_padding
        )
        rows = zip(positions, self.starts, self.ends, roles)
        for index, (position, start, end, role) in enumerate(rows):
            if role == EMPHASIS_BACKGROUND:
                continue
            if self.value_mode == DUMBBELL_VALUE.DELTA:
                offset = connector_pad if start != end else pad
                if self.show_direction and start != end:
                    # the delta reads past the direction arrow, not over it
                    offset = arrow_pad
                self._annotate(ax, (start + end) / 2, position, end - start, offset, 0)
                continue
            marks = (
                [(end, 1)]
                if start == end
                else [
                    (start, np.sign(start - end)),
                    (end, np.sign(end - start)),
                ]
            )
            for value, side in marks:
                side = int(side)
                reach = self._bar_reach(index, value, side)
                if reach == value:
                    self._annotate(ax, value, position, value, pad, side)
                    continue
                label = self._annotate(
                    ax, reach, position, value, self.value_padding, side
                )
                self._keep_label_clear(ax, label, value, side, radius)

    def _bar_reach(self, index: int, value: float, side: int) -> float:
        """The farthest error bar end of a record past `value`, on one side.

        Both bars share the row's line, so either one may be in the way;
        `value` itself when none reaches past it.
        """

        distances = 0 if side < 0 else 1
        ends = (
            self.starts[index] + side * self.start_errors[distances][index],
            self.ends[index] + side * self.end_errors[distances][index],
        )
        return side * np.nanmax([side * reach for reach in (value, *ends)])

    def _keep_label_clear(self, ax, label, value, side: int, radius: float) -> None:
        """Move `label` back beside its dot when its bar end is no place for it.

        That is a bar shorter than the marker, or one ending outside the
        axes, where the label would not draw. Both need the final limits, so
        the check runs at the first draw.
        """

        along = 0 if self.is_horizontal else 1

        def fit(_):
            # the bar's end, in the view and in points from the dot
            axis = ax.xaxis if self.is_horizontal else ax.yaxis
            lo, hi = sorted(axis.get_view_interval())
            in_view = lo <= label.xy[along] <= hi
            dot = [value if k == along else label.xy[k] for k in (0, 1)]
            ends = ax.transData.transform([dot, label.xy])
            length = _px_to_points(ax, abs(ends[1][along] - ends[0][along]))
            if in_view and length > radius:
                return

            # beside the dot, as without a bar
            pad = side * (radius + self.value_padding)
            label.xy = tuple(dot)
            label.xyann = (pad, 0) if self.is_horizontal else (0, pad)

        _defer_fit(ax, fit)

    def _annotate(self, ax, value, position, number, pad, side: int) -> Annotation:
        """Print `number` at a record's `value`, `pad` points away from it.

        A `side` of -1 or +1 moves it down or up the value axis; 0 moves it
        off the connector, across the category axis.
        """

        if self.is_horizontal:
            xy = (value, position)
            if side:
                offset, ha, va = (
                    (side * pad, 0),
                    "left" if side > 0 else "right",
                    "center",
                )
            else:
                offset, ha, va = (0, pad), "center", "bottom"
        else:
            xy = (position, value)
            if side:
                offset, ha, va = (
                    (0, side * pad),
                    "center",
                    "bottom" if side > 0 else "top",
                )
            else:
                offset, ha, va = (pad, 0), "left", "center"
        return ax.annotate(
            _format_value(self.value_format, number),
            xy=xy,
            xytext=offset,
            textcoords="offset points",
            ha=ha,
            va=va,
            zorder=TEXT_ANNOTATION_ZORDER,
            **self.value_font,
        )


def forest_blocks(records: list) -> list:
    """The `(group, records)` blocks, in first-seen group order (ADR 0092).

    Records without a group form one block of their own.
    """

    blocks = {}
    for record in records:
        blocks.setdefault(record.get("group"), []).append(record)
    return list(blocks.items())


def sort_forest_charts(charts: List[dict], settings: dict) -> List[dict]:
    """The charts with each group's records in `sort` order by estimate.

    Groups keep their first-seen order, ties keep input order and a record
    without an estimate sorts last. Subplots sharing the category axis take
    the first chart's row order.
    """

    sort = settings.get("sort")
    if sort is None:
        return charts
    sign = -1 if sort == SORT.DESCENDING else 1

    def key(record):
        estimate = record.get("estimate")
        return (1, 0) if is_missing(estimate) else (0, sign * estimate)

    ranked = [
        [
            r
            for _, records in forest_blocks(chart_records(chart))
            for r in sorted(records, key=key)
        ]
        for chart in charts
    ]
    return [
        {**chart, "data": records}
        for chart, records in zip(charts, shared_axis_order(ranked, settings))
    ]


# the space between the names and the frame, and around a vertical column
FOREST_NAME_GAP = 4.0

# the space between a cell's estimate and its bracket, in points
FOREST_SUBCOLUMN_GAP = 4.0

# the space between the vertical value heading and the frame, in points
FOREST_HEADING_GAP = 8.0

# the line spacing of a two-line cell or a wrapped name
FOREST_CELL_LINE_SPACING = 1.25

# a name too wide for its column even when wrapped turns this far, in degrees
FOREST_NAME_ROTATION = 35

# a slot reaches half a category unit either side of its position
FOREST_SLOT_EDGE = 0.5

# a group bracket: gap and line width, tick length (points), overhang (slots)
FOREST_BRACKET_GAP = 5.0
FOREST_BRACKET_WIDTH = 0.8
FOREST_BRACKET_TICK = 3.0
FOREST_BRACKET_INSET = 0.35

# the rules between blocks sit over the grid and under the marks
FOREST_RULE_ZORDER = 2

# muted rows step back a quarter, so they stay above the 3.5 reference lines
FOREST_Z_OFFSET = {**EMPHASIS_Z_OFFSET, EMPHASIS_BACKGROUND: -0.25}

# an arrowhead ending a cut interval, in points per point of interval width
FOREST_ARROW_SIZE = 5.0

# the cell of a row without an estimate (ADR 0082)
FOREST_MISSING_TEXT = "n/a"

# points in an inch, the unit the figure's own scale transform takes
POINTS_PER_INCH = 72

# the minus sign matplotlib's own tick labels print
TYPOGRAPHIC_MINUS = "\u2212"

# axes attributes: the value column printed, the names fitted, the groups
# bracketed, so overlaid forests draw each once
FOREST_COLUMN_FLAG = "_forest_value_column"
FOREST_NAMES_FLAG = "_forest_names_fitted"
FOREST_BRACKETED_GROUPS = "_forest_bracketed_groups"


class BlockSlot(str):
    """A forest category slot holding no record: a header row, a gap, or the top slot.

    It reads as its text but never equals a row label, so a group may share
    its name with a row; forest charts naming the same group share its slot.
    """

    def __new__(cls, text: str, key: tuple):
        slot = super().__new__(cls, text)
        slot.key = key
        return slot

    def __eq__(self, other) -> bool:
        return isinstance(other, BlockSlot) and other.key == self.key

    def __ne__(self, other) -> bool:
        return not self == other

    def __hash__(self) -> int:
        return hash(("forest-slot",) + self.key)

    def __reduce__(self):
        return (BlockSlot, (str(self), self.key))

    @property
    def is_header(self) -> bool:
        return self.key[0] == "header"


def _points_from(ax, x: float):
    """A transform taking x in points from axes fraction `x`, y in data."""

    fig = ax.figure
    points = (
        Affine2D().scale(1 / POINTS_PER_INCH, 1 / POINTS_PER_INCH)
        + fig.dpi_scale_trans
        + ScaledTranslation(x, 0, ax.transAxes)
    )
    return blended_transform_factory(points, ax.transData)


def _two_lines(text: str) -> str:
    """The text broken at the space nearest its middle, as the cells are.

    A text already holding a line break, or no space, stays as given.
    """

    spaces = [i for i, char in enumerate(text) if char == " "]
    if "\n" in text or not spaces:
        return text
    middle = min(spaces, key=lambda i: abs(i - len(text) / 2))
    return f"{text[:middle]}\n{text[middle + 1:]}"


def _column_printed(ax) -> bool:
    """Whether a forest printed its value column on `ax` or a twin of it."""

    return any(
        twin.__dict__.get(FOREST_COLUMN_FLAG)
        for twin in ax._twinned_axes.get_siblings(ax)
    )


class ForestLayer(UnclippedMarksMixin, GroupLayer):
    """An estimate and its interval per row, on the category index (ADR 0092).

    Each row draws a line from its low to its high bound, capped at both
    ends, under a marker at its estimate. A row without an estimate keeps
    its slot and draws nothing.
    """

    kind = "forest"
    has_row_records = True

    def _resolve_style(self):
        # the front validated the records, their roles included
        self.blocks = forest_blocks(chart_records(self.chart))
        self.records = [r for _, records in self.blocks for r in records]
        self.grouped = any(group is not None for group, _ in self.blocks)
        super()._resolve_style()
        self.estimates = self._column("estimate")
        self.lows = self._column("low")
        self.highs = self._column("high")
        self.record_roles = [r.get("emphasis") for r in self.records]
        self.forest_style = self._style_over(self.style)
        # a group's own style lays over the chart's (ADR 0092)
        self.group_styles = {
            group: self._style_over({**self.style, **(own or {})})
            for group, own in (self.settings.get("group_style") or {}).items()
        }
        self._resolve_value_labels()
        self.values_title = self.settings.get("values_title")
        # the names are measured in the family the panel snapshots at build
        self.name_family = resolve_font_family()
        # a theme's own x tick rotation stands, as an explicit one does
        self.themed_rotation = config.get("axes_xticks_label_rotate") is not None
        # the width the value column takes past the frame, set when drawn
        self.column_width = 0.0

    def _style_over(self, style: dict) -> dict:
        """The forest style of `style`; the front's marker yields to the style's."""

        resolved = get_forest_style(style)
        marker = self.settings.get("marker")
        if marker is not None and "plot_forest_marker" not in style:
            resolved["marker"] = marker
        return resolved

    def mark_roles(self):
        rows = zip(self._row_roles(), np.isfinite(self.estimates))
        return {role for role, is_drawn in rows if is_drawn}

    def _column(self, key: str) -> np.ndarray:
        # a missing estimate leaves its bounds unread, so they read as NaN too
        return np.array(
            [
                np.nan if is_missing(r.get("estimate")) else r.get(key)
                for r in self.records
            ],
            dtype=float,
        )

    def labels(self) -> list:
        return [record["label"] for record in self.records]

    def category_labels(self) -> list:
        """The rows in block order: a header slot opens each named block.

        Horizontal, a block without a name opens with a gap slot after the
        first block, and with no headers at all a top slot keeps the value
        heading and the legend clear of the first row. Vertical blocks sit
        side by side, each named by a bracket under its columns, so the
        two-line cells above keep the full column width.
        """

        slots = []
        first_unnamed = self.blocks[0][0] is None if self.blocks else False
        heading = self.show_values and self.values_title is not None
        legend = self.settings.get("show_legend")
        if self.is_horizontal and first_unnamed and (heading or legend):
            slots.append(BlockSlot("", ("top",)))
        for number, (group, records) in enumerate(self.blocks):
            opener = self._block_opener(number, group)
            if opener is not None:
                slots.append(opener)
            slots.extend(record["label"] for record in records)
        return slots

    def _block_opener(self, number: int, group) -> Optional[BlockSlot]:
        """The slot opening a horizontal block: its header, else a gap.

        A vertical block opens with no slot: its bracket names it.
        """

        if self.is_horizontal and group is not None:
            return BlockSlot(str(group), ("header", group))
        if number and self.is_horizontal:
            return BlockSlot("", ("gap", number))
        return None

    def value_data(self):
        values = np.concatenate([self.lows, self.estimates, self.highs])
        return list(values[np.isfinite(values)])

    def draw(self, ax, ctx):
        if not self.records:
            return
        index = ctx.category_index
        positions = np.array([index[label] for label in self.labels()], dtype=float)
        drawn = np.isfinite(self.estimates)
        drawn_before = len(ax.collections)
        roles = self._row_roles(ctx.emphasis)
        looks = [self._row_look(r, role, ctx) for r, role in zip(self.records, roles)]
        view = self._value_view(ctx)
        # the first marks that may key the series carry the legend label
        legend_taken = False
        # one batch per role: highlights over plain rows, plain over muted
        for role in MARKER_ROLE_ORDER:
            members = np.array([r == role for r in roles]) & drawn
            if not members.any():
                continue
            self._draw_intervals(ax, positions, members, looks, *view)
            legend_taken = self._draw_estimates(
                ax, positions, members, looks, ctx, role, legend_taken
            )
        # overlaid forests share one column, printed and ruled by the first
        self.column_width = 0.0
        if self.show_values and not _column_printed(ax):
            ax.__dict__[FOREST_COLUMN_FLAG] = True
            alphas = [look["text_alpha"] for look in looks]
            if self.is_horizontal:
                self._draw_value_column_beside(ax, positions, alphas)
            else:
                self._draw_value_column_above(ax, positions, alphas)

        # the category axis spans every slot, headers and gaps, with no margin
        slots = list(index.values())
        first, last = min(slots) - FOREST_SLOT_EDGE, max(slots) + FOREST_SLOT_EDGE
        for artist in ax.collections[drawn_before:]:
            edges = (
                artist.sticky_edges.y if self.is_horizontal else artist.sticky_edges.x
            )
            edges[:] = [first, last]
        interval = ax.dataLim.intervaly if self.is_horizontal else ax.dataLim.intervalx
        interval[:] = (min(interval[0], first), max(interval[1], last))

    def _row_look(self, record: dict, role: Optional[str], ctx: DrawContext) -> dict:
        """How one row draws: its group's style under its emphasis role."""

        style = self.group_styles.get(record.get("group"), self.forest_style)
        color = style.get("color") or ctx.color or self.muted_color
        line_color = style.get("interval_color") or color
        alpha = style.get("alpha")
        # one batch draws at one z-order, so a group style does not move it
        base = self.forest_style.get("zorder", 0)
        zorder = base if ctx.z_order is None else ctx.z_order
        look = {
            "marker": style.get("marker"),
            "size": style["s"],
            "edge_color": style.get("edgecolors"),
            "edge_width": style.get("linewidths") or 0,
            "width": style.get("interval_width") or 0,
            "cap_size": style.get("cap_size") or 0,
            "text_alpha": 1.0,
            "cue": None,
        }
        if role is not None:
            zorder += FOREST_Z_OFFSET[role]
        if role == EMPHASIS_BACKGROUND:
            color = line_color = self.muted_color
            alpha = look["text_alpha"] = self.muted_alpha
            look["width"] *= MUTED_WIDTH_SCALE
            look["edge_width"] *= MUTED_WIDTH_SCALE
            if look["edge_color"] is not None:
                look["edge_color"] = to_rgba(look["edge_color"], alpha)
        elif ctx.has_cue(role):
            marker = {"marker": look["marker"], "linewidths": look["edge_width"]}
            edge = look["edge_color"]
            # the cue keys a batch of rows, so its color must be hashable
            edge = None if edge is None else to_rgba(edge)
            look["cue"] = self._highlight_cue(
                color, edge, look["edge_width"], ctx, (look["marker"],)
            )
            if not look["cue"].is_halo:
                look["edge_color"] = self.highlight_edge_color
                look["edge_width"] = _highlight_marker_width(marker)
        look.update(
            mark=to_rgba(color, alpha), line=to_rgba(line_color, alpha), zorder=zorder
        )
        return look

    def _value_view(self, ctx: DrawContext) -> tuple:
        """The value-axis limits the user set, low then high, and whether reversed.

        Each end is open where unset; reversed limits flip the drawn axis.
        """

        limits = ctx.axis_limits or {}
        axis = "x" if self.is_horizontal else "y"
        ends = [limits.get(f"{axis}min"), limits.get(f"{axis}max")]
        reversed_ = None not in ends and ends[0] > ends[1]
        if reversed_:
            ends = ends[::-1]
        return (
            -np.inf if ends[0] is None else ends[0],
            np.inf if ends[1] is None else ends[1],
            reversed_,
        )

    def _xy(self, values, positions) -> tuple:
        """The drawn (x, y) of values at category positions."""

        return (values, positions) if self.is_horizontal else (positions, values)

    def _draw_intervals(self, ax, positions, members, looks, lo, hi, reversed_):
        """A line from each member row's low to its high, capped at both ends.

        An end past a user limit ends in an arrowhead at the frame instead of
        its cap (ADR 0092).
        """

        rows = positions[members]
        row_looks = [look for look, member in zip(looks, members) if member]
        colors = np.array([look["line"] for look in row_looks])
        widths = np.array([look["width"] for look in row_looks])
        zorder = row_looks[0]["zorder"]
        lows, highs = self.lows[members], self.highs[members]
        segments = [
            list(zip(*self._xy([low, high], [row, row])))
            for low, high, row in zip(
                np.clip(lows, lo, hi), np.clip(highs, lo, hi), rows
            )
        ]
        ax.add_collection(
            LineCollection(segments, colors=colors, linewidths=widths, zorder=zorder)
        )

        # caps where the end is shown; an arrowhead pointing out where it is cut
        caps = np.array([look["cap_size"] for look in row_looks])
        cap_marker = "|" if self.is_horizontal else "_"
        arrows = ("<", ">") if self.is_horizontal else ("v", "^")
        if reversed_:
            # the low end sits at the far frame of a flipped axis
            arrows = arrows[::-1]
        for ends, cut, arrow, limit in (
            (lows, lows < lo, arrows[0], lo),
            (highs, highs > hi, arrows[1], hi),
        ):
            capped = ~cut & (caps > 0)
            if capped.any():
                drawn_caps = ax.scatter(
                    *self._xy(ends[capped], rows[capped]),
                    s=(2 * caps[capped]) ** 2,
                    marker=cap_marker,
                    linewidths=widths[capped],
                    c=colors[capped],
                    zorder=zorder,
                    label=NO_LEGEND,
                )
                self.register_marks(ax, drawn_caps)
            if cut.any():
                ax.scatter(
                    *self._xy(np.full(cut.sum(), limit), rows[cut]),
                    s=(FOREST_ARROW_SIZE * np.maximum(widths[cut], 1)) ** 2,
                    marker=arrow,
                    linewidths=0,
                    c=colors[cut],
                    zorder=zorder,
                    label=NO_LEGEND,
                    clip_on=False,
                )

    def _draw_estimates(
        self, ax, positions, members, looks, ctx, role, legend_taken: bool
    ) -> bool:
        """A marker at each member row's estimate, over its interval.

        Rows of one marker draw as one collection, which hovers as its rows.
        Returns whether a collection has taken the legend label, so the
        layer names one only.
        """

        # a batch shares one marker, edge width and cue, as one collection does
        keys = [(look["marker"], look["edge_width"], look["cue"]) for look in looks]
        for key in dict.fromkeys(k for k, m in zip(keys, members) if m):
            marker, edge_width, cue = key
            rows = np.array([m and k == key for k, m in zip(keys, members)])
            row_looks = [look for look, row in zip(looks, rows) if row]
            named = self.may_key_role(role, ctx) and not legend_taken
            legend_taken = legend_taken or named
            label = (self.label(ctx) if named else None) or NO_LEGEND
            marks = {
                "c": [look["mark"] for look in row_looks],
                "marker": marker,
                "edgecolors": [look["edge_color"] for look in row_looks],
                "linewidths": edge_width,
                "zorder": row_looks[0]["zorder"],
            }
            collection = self._draw_markers(
                ax.scatter,
                *self._xy(self.estimates[rows], positions[rows]),
                [look["size"] for look in row_looks],
                marks,
                label,
                cue,
            )
            self.register_marks(ax, collection)
            self.register_hover(collection, self._hover(np.flatnonzero(rows)))
        return legend_taken

    def _hover(self, indices) -> Callable[[int], dict]:
        """The hover resolver of the rows at `indices`: name, estimate, interval."""

        def resolve(index: int) -> dict:
            record = self.records[indices[index]]
            estimate, rest = self.cell_parts({**record, "text": None})
            return {"label": record["label"], "estimate": estimate, "interval": rest}

        return resolve

    def cell_parts(self, record: dict) -> tuple:
        """A row's value cell: its estimate and `[low, high]` bracket.

        A record's `text`, or `n/a` for a missing estimate, fills the whole
        cell instead, with no estimate part.
        """

        if record.get("text") is not None:
            return None, record["text"]
        if is_missing(record.get("estimate")):
            return None, FOREST_MISSING_TEXT
        low, high = (self._cell_number(record[k]) for k in ("low", "high"))
        return self._cell_number(record["estimate"]), f"[{low}, {high}]"

    def _cell_number(self, value) -> str:
        """A number in `value_format`, with the typographic minus of the ticks."""

        text = _format_value(self.value_format, value)
        if rcParams["axes.unicode_minus"]:
            return text.replace("-", TYPOGRAPHIC_MINUS)
        return text

    def _draw_value_column_beside(self, ax, positions, alphas) -> None:
        """Print each row's cell past the far spine, under the column heading.

        The estimates align right on one edge and the brackets left on the
        next, so the column scans as numbers; a whole-cell text starts at the
        column's left edge (ADR 0092).
        """

        font = self._cell_font()
        measure = FontProperties(family=font.get("family"), size=font["fontsize"])
        parts = [self.cell_parts(record) for record in self.records]
        estimate_width = max(
            (_text_width(est, measure) for est, _ in parts if est is not None),
            default=0.0,
        )
        gap = self.forest_style.get("value_gap") or 0
        rows = blended_transform_factory(ax.transAxes, ax.transData)
        start = offset_copy(rows, fig=ax.figure, x=gap, units="points")
        estimate_edge = offset_copy(
            rows, fig=ax.figure, x=gap + estimate_width, units="points"
        )
        bracket_start = gap + estimate_width + FOREST_SUBCOLUMN_GAP
        bracket_edge = offset_copy(rows, fig=ax.figure, x=bracket_start, units="points")
        text = dict(font, clip_on=False, zorder=TEXT_ANNOTATION_ZORDER)
        cell = dict(text, va="center")
        widths = []
        for position, (estimate, rest), alpha in zip(positions, parts, alphas):
            if estimate is None:
                ax.text(
                    1, position, rest, transform=start, ha="left", alpha=alpha, **cell
                )
                widths.append(_text_width(rest, measure))
                continue
            ax.text(
                1,
                position,
                estimate,
                transform=estimate_edge,
                ha="right",
                alpha=alpha,
                **cell,
            )
            ax.text(
                1,
                position,
                rest,
                transform=bracket_edge,
                ha="left",
                alpha=alpha,
                **cell,
            )
            widths.append(bracket_start - gap + _text_width(rest, measure))

        # the heading sits level with the top of the frame, in bold
        if self.values_title is not None:
            heading = FontProperties(
                family=font.get("family"),
                size=font["fontsize"],
                weight=FONT_WEIGHT.BOLD,
            )
            ax.text(
                1,
                1,
                self.values_title,
                transform=offset_copy(
                    ax.transAxes, fig=ax.figure, x=gap, units="points"
                ),
                ha="left",
                va="top",
                fontweight=FONT_WEIGHT.BOLD,
                **text,
            )
            widths.append(_text_width(self.values_title, heading))
        self.column_width = gap + max(widths, default=0.0)

    def _cell_font(self) -> dict:
        """The value cells' text kwargs: outside the frame, no halo and no tab."""

        keep = ("fontsize", "color", "family")
        return {k: v for k, v in self.value_font.items() if k in keep}

    def _draw_value_column_above(self, ax, positions, alphas) -> None:
        """Print each column's cell above the frame, its heading to the left.

        A cell holds the estimate over its bracket, centred on its column;
        a whole-cell text or `n/a` takes one line (ADR 0092).
        """

        font = self._cell_font()
        gap = self.forest_style.get("value_gap") or 0
        above = offset_copy(
            blended_transform_factory(ax.transData, ax.transAxes),
            fig=ax.figure,
            y=gap,
            units="points",
        )
        text = dict(
            font,
            va="bottom",
            linespacing=FOREST_CELL_LINE_SPACING,
            clip_on=False,
            zorder=TEXT_ANNOTATION_ZORDER,
        )
        for position, record, alpha in zip(positions, self.records, alphas):
            estimate, rest = self.cell_parts(record)
            body = rest if estimate is None else f"{estimate}\n{rest}"
            ax.text(
                position, 1, body, transform=above, ha="center", alpha=alpha, **text
            )
        if self.values_title is not None:
            left = offset_copy(
                ax.transAxes,
                fig=ax.figure,
                x=-FOREST_HEADING_GAP,
                y=gap,
                units="points",
            )
            ax.text(
                0,
                1,
                _two_lines(self.values_title),
                transform=left,
                ha="right",
                fontweight=FONT_WEIGHT.BOLD,
                **text,
            )

    def finish_category_axis(self, ax, index: dict) -> None:
        """Lay the row names out as a table (ADR 0092).

        Horizontal, every name sits flush left past the frame: a header in
        bold, the rows under it indented. A thin rule then separates the
        blocks across the names, the plot and the value column.
        """

        if not self.is_horizontal:
            self._style_column_ticks(ax, index)
            return
        slots = sorted(index, key=index.get)
        labels = ax.get_yticklabels()
        style = self.forest_style
        indent = (style.get("indent") or 0) if self.grouped else 0
        weight = style.get("header_weight")

        # measure the names first: a new pad resets the tick transforms
        shifts, widths = [], []
        for slot, label in zip(slots, labels):
            header = isinstance(slot, BlockSlot) and slot.is_header
            font = FontProperties(
                family=self.name_family,
                size=label.get_fontsize(),
                weight=weight if header else label.get_fontweight(),
            )
            shift = 0 if isinstance(slot, BlockSlot) else indent
            shifts.append(shift)
            widths.append(shift + (_text_width(str(slot), font) if str(slot) else 0))
        pad = max(widths, default=0) + FOREST_NAME_GAP
        ax.tick_params(axis="y", which="both", length=0, pad=pad)

        # place each name at the left edge, the rows indented
        fig = ax.figure
        for slot, label, shift in zip(slots, labels, shifts):
            label.set_horizontalalignment("left")
            if isinstance(slot, BlockSlot) and slot.is_header:
                label.set_fontweight(weight)
            if shift:
                label.set_transform(
                    label.get_transform()
                    + ScaledTranslation(shift / POINTS_PER_INCH, 0, fig.dpi_scale_trans)
                )
        self._draw_rules(ax, index, pad)

    def _style_column_ticks(self, ax, index: dict) -> None:
        """Fit the column names under a vertical forest, then bracket its groups.

        Once layout has sized the axes, a name too wide for its column wraps
        at spaces and hyphens, and rotates when even that does not fit; a
        bracket under the names then ties each group to its block.
        """

        ax.tick_params(axis="x", which="both", length=0)
        rotated = self.chart.get("xtickrotate") is not None or self.themed_rotation
        slots = sorted(index, key=index.get)
        # overlaid forests share the names: the first fits them
        first = not ax.__dict__.get(FOREST_NAMES_FLAG)
        ax.__dict__[FOREST_NAMES_FLAG] = True

        def fit(renderer) -> None:
            labels = ax.get_xticklabels()
            if first and not rotated:
                self._fit_column_names(ax, labels, slots, renderer)
            if self.grouped:
                self._draw_group_brackets(ax, index, labels, renderer)

        _defer_fit(ax, fit)

    def _fit_column_names(self, ax, labels, slots, renderer) -> None:
        """Wrap, then rotate, the names wider than their column."""

        column = ax.bbox.width / max(len(slots), 1) - _points_to_px(ax, FOREST_NAME_GAP)

        def widest() -> float:
            return max((t.get_window_extent(renderer).width for t in labels), default=0)

        if widest() <= column:
            return
        # the axis' formatter owns the texts; the labels keep their props
        wrapped = [
            "\n".join(p for p in re.split(r"(?<=-)|\s+", str(slot)) if p)
            for slot in slots
        ]
        ax.xaxis.set_ticklabels(wrapped)
        for label in labels:
            label.set_linespacing(FOREST_CELL_LINE_SPACING)
        if widest() <= column:
            return
        ax.xaxis.set_ticklabels([str(slot) for slot in slots])
        for label in labels:
            label.set_rotation(FOREST_NAME_ROTATION)
            label.set_horizontalalignment("right")
            label.set_rotation_mode("anchor")

    def _draw_group_brackets(self, ax, index, labels, renderer) -> None:
        """A bracket under each group's columns, its name in bold beneath."""

        style = self.forest_style
        lowest = min(
            (t.get_window_extent(renderer).y0 for t in labels if t.get_text()),
            default=ax.bbox.y0,
        )
        drop = _px_to_points(ax, ax.bbox.y0 - lowest) + FOREST_BRACKET_GAP
        columns = blended_transform_factory(ax.transData, ax.transAxes)
        under = offset_copy(columns, fig=ax.figure, y=-drop, units="points")
        named = offset_copy(
            columns, fig=ax.figure, y=-drop - FOREST_BRACKET_GAP, units="points"
        )
        color = labels[0].get_color() if labels else None
        line = dict(color=color, clip_on=False)
        # overlaid forests bracket each group once, whichever names it first
        bracketed = ax.__dict__.setdefault(FOREST_BRACKETED_GROUPS, set())
        for group, records in self.blocks:
            if group is None or group in bracketed:
                continue
            bracketed.add(group)
            first = index[records[0]["label"]] - FOREST_BRACKET_INSET
            last = index[records[-1]["label"]] + FOREST_BRACKET_INSET
            ax.plot(
                [first, last],
                [0, 0],
                transform=under,
                linewidth=FOREST_BRACKET_WIDTH,
                **line,
            )
            ax.plot(
                [first, last],
                [0, 0],
                transform=under,
                linestyle="none",
                marker="|",
                markersize=FOREST_BRACKET_TICK,
                markeredgewidth=FOREST_BRACKET_WIDTH,
                **line,
            )
            ax.text(
                (first + last) / 2,
                0,
                str(group),
                transform=named,
                ha="center",
                va="top",
                fontsize=labels[0].get_fontsize() if labels else None,
                fontweight=style.get("header_weight"),
                family=self.name_family,
                color=color,
                clip_on=False,
            )

    def _draw_rules(self, ax, index: dict, pad: float) -> None:
        """A thin rule over each block but the first, names to value column."""

        style = self.forest_style
        width = style.get("rule_width") or 0
        openers = [
            self._block_opener(number, group)
            for number, (group, _) in enumerate(self.blocks)
        ][1:]
        rows = [index[slot] - FOREST_SLOT_EDGE for slot in openers if slot in index]
        if not width or not rows:
            return
        rule = {
            "colors": style.get("rule_color"),
            "linewidths": width,
            "zorder": FOREST_RULE_ZORDER,
            "clip_on": False,
        }
        # three pieces anchored to their frame edges survive a re-layout
        pieces = [
            (_points_from(ax, 0), -pad, 0),
            (blended_transform_factory(ax.transAxes, ax.transData), 0, 1),
            (_points_from(ax, 1), 0, self.column_width),
        ]
        for transform, start, end in pieces:
            if end <= start:
                continue
            lines = LineCollection(
                [[(start, row), (end, row)] for row in rows],
                transform=transform,
                **rule,
            )
            lines.set_in_layout(False)
            ax.add_collection(lines, autolim=False)


def inner_line_marks(inner: str, values) -> list:
    """The `(value, linestyle)` line marks of a median or quartiles inner."""

    q1, median, q3 = np.percentile(np.asarray(values, dtype=float), [25, 50, 75])
    if inner == VIOLIN_INNER.MEDIAN:
        return [(median, "-")]
    return [(q1, ":"), (median, "--"), (q3, ":")]


class ViolinLayer(GroupLayer):
    """A per-label KDE body with inner marks drawn from the data."""

    kind = "violin"
    sorts_by_median = True

    def _resolve_style(self):
        super()._resolve_style()
        inner = VIOLIN_INNER.check(
            theme_default("violinplot", self.settings, "inner") or VIOLIN_INNER.DEFAULT,
            # the front checks a call's inner; only a theme's fails here
            "chart_default_violin_inner",
        )
        self.inner = None if inner == VIOLIN_INNER.NO_INNER else inner
        self.bandwidth = self.settings.get("bandwidth")
        self.split = self.settings.get("split")
        # a raincloud keeps one half of the body: -1 the low side, +1 the high
        self.side = self.settings.get("side") or 0
        self.offset = self.settings.get("offset") or 0.0
        self._legend_roles = []
        self.violin_style = get_violin_style(self.style)
        # a front's body width replaces the theme's; a chart style still wins
        width = self.settings.get("width")
        if width is not None and "plot_violin_width" not in self.style:
            self.violin_style["width"] = width
        self.inner_style = get_violin_inner_style(self.style)
        self._resolve_value_labels()
        # split halves take the multiple palette; a layer receives one ctx color
        self.split_colors = (
            create_color_cycle(config["color_general_multiple"], 2)
            if self.split
            else None
        )
        self.split_values = []
        self.counts = self._count_bodies() if self.settings.get("show_count") else {}

    def _count_bodies(self) -> dict:
        """Label -> the finite values per body, split halves in split order."""

        _, grouped = self._group()
        sides = self.split_values or [None]
        return {
            label: [len(grouped[label].get(side, ())) for side in sides]
            for label in grouped
        }

    def category_counts(self) -> dict:
        return self.counts

    def legend_handles(self):
        if self.color_by_group:
            return self.group_legend_handles(self._legend_roles)
        # split values are known once draw() has grouped the data
        if not self.split:
            return self.body_legend_handles()
        if not self.split_values:
            return None
        return [
            Patch(facecolor=self.split_colors[i]["color"], label=str(value))
            for i, value in enumerate(self.split_values)
        ]

    def _group(self) -> tuple:
        """Values per label (and per split value) in first-seen order."""

        data = self.chart.get("data", [])
        grouped, split_values = {}, []
        if isinstance(data, list):
            for d in data:
                lbl, val = d.get("label"), d.get("value")
                if lbl is None or is_missing(val):
                    continue
                side = d.get(self.split) if self.split else None
                if self.split and side not in split_values:
                    split_values.append(side)
                grouped.setdefault(lbl, {}).setdefault(side, []).append(val)
        if self.split and grouped and len(split_values) != 2:
            raise ValueError(
                f"`split` key {self.split!r} must take exactly two distinct "
                f"values, found {len(split_values)}."
            )
        self.split_values = split_values
        return self.labels(), grouped

    def draw(self, ax, ctx):
        labels, grouped = self._group()
        if len(labels) == 0:
            self.warn_without_records("violin plot")
            return

        body_style = dict(self.violin_style)
        width = body_style.pop("width")
        if body_style.get("facecolor") is None:
            body_style["facecolor"] = ctx.color
        label_roles = self.label_roles(ctx.emphasis)
        roles = [label_roles[label] for label in labels]
        # (split value, side): -1 draws the low half, +1 the high half, 0 both
        sides = list(zip(self.split_values, (-1, 1))) or [(None, self.side)]
        self._legend_roles = roles
        drawn_bodies, drawn_roles = [], []

        for i, label in enumerate(labels):
            position = ctx.category_index[label] + self.offset
            for j, (split_value, side) in enumerate(sides):
                values = grouped[label].get(split_value)
                if not values:
                    continue
                if len(values) < 2:
                    raise ValueError(
                        f"Violin {label!r} needs at least two values to estimate "
                        "a density."
                    )
                style = dict(body_style)
                if self.split:
                    style["facecolor"] = self.split_colors[j]["color"]
                elif self.color_by_group and self.violin_style.get("facecolor") is None:
                    style["facecolor"] = self.group_color(i, ctx.color)
                artists = [
                    self._draw_body(
                        ax, values, position, width, style, side, ctx.value_scale
                    )
                ]
                drawn_bodies.append(artists[0])
                drawn_roles.append(roles[i])
                artists += self._draw_inner(ax, values, position, width, side)
                is_flat = np.ptp(values) == 0
                self._apply_violin_emphasis(artists, roles[i], ctx, is_flat)
                if self.show_values and roles[i] != EMPHASIS_BACKGROUND:
                    # a half body carries its label at the middle of its half
                    self._label_median(ax, position + side * width / 4, values)
                # a split half stands for its split value, like its legend entry
                datum = self.summary_datum(
                    str(split_value) if self.split else self.label(ctx),
                    ctx.category_index[label],
                    values,
                )
                self.register_hover(artists[0], lambda _, datum=datum: datum)
        self.keep_legend_body(drawn_bodies, drawn_roles, ctx)

    def _draw_body(self, ax, values, position, width, style, side, scale):
        options = dict(
            positions=[position],
            widths=width,
            orientation=self.orientation,
            showextrema=False,
            showmedians=False,
            showmeans=False,
        )
        if np.ptp(values) == 0:
            body = self._flat_body(ax, values[0], position, width)
        else:
            if scale == AXIS_SCALE.LOG:
                parts = ax.violin([self._log_stats(values)], **options)
            else:
                parts = ax.violinplot([values], bw_method=self.bandwidth, **options)
            body = parts["bodies"][0]
        # above the axis gridlines (zorder 1.5), like a box patch
        body.set_zorder(2)
        facecolor = style.get("facecolor")
        if facecolor is not None:
            body.set_facecolor(facecolor)
        edgecolor = style.get("edgecolor")
        body.set_edgecolor(edgecolor if edgecolor is not None else facecolor)
        if style.get("alpha") is not None:
            body.set_alpha(style["alpha"])
        if style.get("linewidth") is not None:
            body.set_linewidth(style["linewidth"])
        if style.get("hatch"):
            body.set_hatch(style["hatch"])
        self._etch([body])
        if side:
            axis = 1 if self.is_horizontal else 0
            clip = np.minimum if side < 0 else np.maximum
            for path in body.get_paths():
                path.vertices[:, axis] = clip(path.vertices[:, axis], position)
        return body

    def _flat_body(self, ax, value, position, width) -> PolyCollection:
        """Values without spread have no density: a line across the body width."""

        ends = [(position - width / 2, value), (position + width / 2, value)]
        if self.is_horizontal:
            ends = [(v, c) for c, v in ends]
        body = PolyCollection([ends], closed=False)
        ax.add_collection(body)
        return body

    def _log_stats(self, values) -> dict:
        """The body's density estimated on log10 values, mapped back to values."""

        def kde(data, coords):
            return GaussianKDE(data, self.bandwidth).evaluate(coords)

        (stats,) = cbook.violin_stats([np.log10(values)], kde)
        for key in ("coords", "mean", "median", "min", "max", "quantiles"):
            stats[key] = np.power(10.0, stats[key])
        return stats

    def _draw_inner(self, ax, values, position, width, side) -> list:
        if self.inner is None:
            return []
        values = np.asarray(values, dtype=float)
        q1, median, q3 = np.percentile(values, [25, 50, 75])
        color = self.inner_style["color"]
        linewidth = self.inner_style["linewidth"]
        zorder = 3
        xy = (lambda c, v: (v, c)) if self.is_horizontal else (lambda c, v: (c, v))

        def line(c0, v0, c1, v1, **kwargs):
            (x0, y0), (x1, y1) = xy(c0, v0), xy(c1, v1)
            return ax.plot([x0, x1], [y0, y1], color=color, zorder=zorder, **kwargs)[0]

        if self.inner == VIOLIN_INNER.BOX:
            iqr = q3 - q1
            inside = values[(values >= q1 - 1.5 * iqr) & (values <= q3 + 1.5 * iqr)]
            lo, hi = float(inside.min()), float(inside.max())
            centre = position + side * SPLIT_INNER_OFFSET
            whisker = line(centre, lo, centre, hi, linewidth=linewidth)
            bar = line(
                centre, q1, centre, q3, linewidth=linewidth * INNER_QUARTILE_WIDTH_SCALE
            )
            x, y = xy(centre, median)
            dot = ax.plot(
                [x],
                [y],
                marker="o",
                linestyle="none",
                markersize=self.inner_style["median_size"],
                markerfacecolor=self.inner_style["median_color"],
                markeredgecolor="none",
                zorder=zorder + 1,
            )[0]
            return [whisker, bar, dot]

        # marks span the body width at their value; flat, the full width
        flat = np.ptp(values) == 0
        if not flat:
            kde = GaussianKDE(values, self.bandwidth)
            grid = np.linspace(values.min(), values.max(), 100)
            peak = float(kde.evaluate(grid).max()) or 1.0

        def span(value, linestyle):
            h = width / 2
            if not flat:
                h *= float(kde.evaluate([value])[0]) / peak
            lo_c = position if side > 0 else position - h
            hi_c = position if side < 0 else position + h
            return line(
                lo_c, value, hi_c, value, linewidth=linewidth, linestyle=linestyle
            )

        return [span(v, style) for v, style in inner_line_marks(self.inner, values)]

    def _apply_violin_emphasis(
        self, artists: list, role: Optional[str], ctx, is_flat: bool
    ) -> None:
        if role is None:
            return
        body, marks = artists[0], artists[1:]
        if role == EMPHASIS_BACKGROUND:
            body.set_facecolor(self.muted_color)
            body.set_edgecolor(self.muted_color)
            body.set_alpha(self.muted_alpha)
            body.set_linewidth(body.get_linewidth()[0] * MUTED_WIDTH_SCALE)
            for mark in marks:
                mark.set_color(self.muted_color)
                mark.set_markerfacecolor(self.muted_color)
                mark.set_alpha(self.muted_alpha)
                mark.set_linewidth(mark.get_linewidth() * MUTED_WIDTH_SCALE)
        elif ctx.highlight_cue and is_flat:
            # a flat body is a line, so it widens
            body.set_linewidth(body.get_linewidth()[0] * HIGHLIGHT_WIDTH_SCALE)
        elif ctx.highlight_cue:
            self._cue_artist(body, ctx)


# the points each ridge's density is evaluated on
RIDGE_GRIDSIZE = 200


# rows stack in z from the violin body's level, below an overlaid swarm
RIDGE_ZORDER = 2


RIDGE_ZORDER_SPAN = 0.9


class RidgelineLayer(OverprintMixin, GroupLayer):
    """Per-label density ridges stacked on the category index (ADR 0047)."""

    kind = "ridge"
    sorts_by_median = True
    has_room_for_halo = False

    def _resolve_style(self):
        super()._resolve_style()
        if self.settings.get("orientation") is None:
            self.orientation = ORIENTATION.HORIZONTAL
            self.is_horizontal = True
        self.bandwidth = self.settings.get("bandwidth")
        inner = self.settings.get("inner")
        self.inner = None if inner == VIOLIN_INNER.NO_INNER else inner
        self.ridge_scale = self.settings.get("ridge_scale") or RIDGELINE_SCALE.DEFAULT
        self.fill = theme_default("ridgelineplot", self.settings, "fill") is not False
        self.show_outline = (
            theme_default("ridgelineplot", self.settings, "show_outline") is not False
        )
        validate_ridge_marks(self.fill, self.show_outline)
        self.ridge_style = get_ridgeline_style(self.style)
        self.overlap = validate_overlap(
            theme_default("ridgelineplot", self.settings, "overlap")
        )
        self.show_values = False
        # subplots share one value range, set once every layer is built
        self.shared_range = None

    def padded_range(self, log: Optional[bool] = None) -> Optional[tuple]:
        """The union of the rows' padded density ranges; None without a density.

        On a log value axis the densities, and so their padding, live in
        log10 space; `log` defaults to the front's own value scale.
        """

        if log is None:
            log = self.settings.get("scaley") == AXIS_SCALE.LOG
        ends = []
        for values in self.grouped_values().values():
            if len(values) < 2:
                continue
            fit = np.log10(values) if log else np.asarray(values, dtype=float)
            if np.ptp(fit) == 0:
                ends.append((fit[0], fit[0]))
                continue
            curve = kde1d(fit, bandwidth=self.bandwidth, grid_size=2)
            ends.append((curve["x"][0], curve["x"][-1]))
        if not ends:
            return None
        lo, hi = min(e[0] for e in ends), max(e[1] for e in ends)
        if lo == hi:
            # rows without spread alone: a unit of room around their value
            lo, hi = lo - 0.5, hi + 0.5
        return (10.0**lo, 10.0**hi) if log else (lo, hi)

    def _grid_bounds(self, log: bool) -> tuple:
        """The shared or own padded range, widened to the ticks enclosing it;
        the value-axis limits win.

        The panel ends the value axis on a tick, and the ridges' baselines run
        the length of their grid, so the grid reaches those ticks too.
        """

        lo, hi = self.shared_range or self.padded_range(log)
        locator = mticker.LogLocator() if log else mticker.AutoLocator()
        ticks = np.asarray(locator.tick_values(lo, hi), dtype=float)
        lo, hi = _widen_to_ticks(ticks, lo, hi)
        axis = "x" if self.is_horizontal else "y"
        low, high = self.settings.get(f"{axis}min"), self.settings.get(f"{axis}max")
        return (lo if low is None else low, hi if high is None else high)

    def draw(self, ax, ctx):
        grouped = self.grouped_values()
        if not grouped:
            self.warn_without_records("ridgeline plot")
            return
        for label, values in grouped.items():
            if len(values) < 2:
                raise ValueError(
                    f"Ridge {label!r} needs at least two values to estimate a density."
                )

        roles = self.label_roles(ctx.emphasis)

        # on a log value axis the densities are estimated on log10 values
        log = ctx.value_scale == AXIS_SCALE.LOG
        lo, hi = self._grid_bounds(log)
        if log:
            grouped_fit = {k: np.log10(v) for k, v in grouped.items()}
            lo, hi = np.log10(lo), np.log10(hi)
        else:
            grouped_fit = grouped
        grid = np.linspace(lo, hi, RIDGE_GRIDSIZE)
        densities = [self._density(values, lo, hi) for values in grouped_fit.values()]
        if log:
            grid = np.power(10.0, grid)
        peak = 1 + self.overlap
        common_max = max(float(d.max()) for d in densities)
        step = RIDGE_ZORDER_SPAN / len(grouped)
        # ridges rise from their tick: toward the first row (the top, on the
        # inverted axis) when horizontal, rightward when vertical
        rise = -1 if self.is_horizontal else 1

        style = self.ridge_style
        facecolor = style.get("facecolor")
        if facecolor is None:
            facecolor = ctx.color
        edgecolor = style.get("edgecolor")
        if edgecolor is None:
            edgecolor = facecolor

        for i, (label, values) in enumerate(grouped.items()):
            density = densities[i]
            scale = (
                common_max
                if self.ridge_scale == RIDGELINE_SCALE.COMMON
                else density.max()
            )
            heights = density / (float(scale) or 1.0) * peak
            position = ctx.category_index[label]
            baseline = position
            tops = baseline + rise * heights
            flat = np.ptp(values) == 0
            # a flat row's marks rise to the line standing in for its ridge
            inner_tops = np.full_like(grid, baseline + rise * peak) if flat else tops
            # a ridge draws over the row it rises into, so overlap reads as depth
            depth = i if self.is_horizontal else len(grouped) - 1 - i
            zorder = RIDGE_ZORDER + depth * step
            artists = []
            if self.fill:
                fill_between = (
                    ax.fill_between if self.is_horizontal else ax.fill_betweenx
                )
                body = fill_between(
                    grid,
                    baseline,
                    tops,
                    facecolor=facecolor,
                    edgecolor="none",
                    linewidth=0,
                    alpha=style.get("alpha"),
                    hatch=style.get("hatch"),
                    zorder=zorder,
                )
                self._etch([body])
                # ridges overlap one another, so each body is a mark of its own
                self._overprint(ctx, [body])
                # the grid ends on ticks and the ridge runs its length, so the
                # axis ends there too, without a margin past it
                (body.sticky_edges.x if self.is_horizontal else body.sticky_edges.y)[
                    :
                ] = [grid[0], grid[-1]]
                artists.append(("fill", body))
            if flat:
                # a line at the value, the height of a full ridge, stands in
                value = values[0]
                xs, ys = [value, value], [baseline, inner_tops[0]]
                spike = ax.plot(
                    *((xs, ys) if self.is_horizontal else (ys, xs)),
                    color=edgecolor,
                    linewidth=style.get("linewidth"),
                    zorder=zorder + 2 * step / 3,
                )[0]
                artists.insert(0, ("outline", spike))
            artists += [
                ("mark", mark)
                for mark in self._draw_inner(
                    ax,
                    values,
                    grid,
                    baseline,
                    inner_tops,
                    zorder + step / 3,
                )
            ]
            if self.show_outline:
                xy = (grid, tops) if self.is_horizontal else (tops, grid)
                outline = ax.plot(
                    *xy,
                    color=edgecolor,
                    linewidth=style.get("linewidth"),
                    zorder=zorder + 2 * step / 3,
                )[0]
                (
                    outline.sticky_edges.x
                    if self.is_horizontal
                    else outline.sticky_edges.y
                )[:] = [grid[0], grid[-1]]
                artists.append(("outline", outline))
            self._apply_ridge_emphasis(artists, roles[label], ctx, flat)
            datum = self.summary_datum(self.label(ctx), position, values)
            self.register_hover(artists[0][1], lambda _, datum=datum: datum)

    def _density(self, values, lo: float, hi: float) -> np.ndarray:
        """The row's density on the shared grid; a row without spread has none."""

        if np.ptp(values) == 0:
            return np.zeros(RIDGE_GRIDSIZE)
        curve = kde1d(
            values, bandwidth=self.bandwidth, grid_size=RIDGE_GRIDSIZE, xlim=(lo, hi)
        )
        return np.array(curve["y"])

    def _draw_inner(self, ax, values, grid, baseline, tops, zorder) -> list:
        """The median or quartile marks, from the baseline up to the ridge."""

        if self.inner is None:
            return []
        lines = []
        for value, linestyle in inner_line_marks(self.inner, values):
            top = float(np.interp(value, grid, tops))
            xs, ys = [value, value], [baseline, top]
            lines.append(
                ax.plot(
                    *((xs, ys) if self.is_horizontal else (ys, xs)),
                    color=self.ridge_style["inner_color"],
                    linewidth=self.ridge_style["inner_linewidth"],
                    linestyle=linestyle,
                    zorder=zorder,
                )[0]
            )
        return lines

    def _apply_ridge_emphasis(
        self, artists: list, role: Optional[str], ctx, is_flat: bool
    ) -> None:
        if role is None:
            return
        if role == EMPHASIS_HIGHLIGHT:
            if ctx.highlight_cue:
                self._cue_ridge(artists, is_flat)
            return
        for part, artist in artists:
            artist.set_alpha(self.muted_alpha)
            if part == "fill":
                artist.set_facecolor(self.muted_color)
            else:
                artist.set_color(self.muted_color)
                artist.set_linewidth(artist.get_linewidth() * MUTED_WIDTH_SCALE)

    def _cue_ridge(self, artists: list, is_flat: bool) -> None:
        """Draw the highlight cue: an outline on a filled ridge, else wider curves."""

        curves = [artist for part, artist in artists if part == "outline"]
        # a flat row has no area to outline: its lines stand for the ridge
        if is_flat or not self.fill:
            for curve in curves:
                curve.set_linewidth(curve.get_linewidth() * HIGHLIGHT_WIDTH_SCALE)
        elif curves:
            for curve in curves:
                curve.set_color(self.highlight_edge_color)
                curve.set_linewidth(_highlight_outline_width(curve.get_linewidth()))
        else:
            self._outline_artist(dict(artists)["fill"])


def dumbbell_units(charts: List[dict], settings: dict, by) -> tuple:
    """One unit per dumbbell record, reading its delta (ADR 0050)."""

    filled, units = [], []
    for chart in charts:
        records = [{"emphasis": None, **r} for r in chart_records(chart)]
        units += [(r["end"] - r["start"], _fill_role(r, "emphasis")) for r in records]
        filled.append({**chart, "data": records})
    return filled, units


def forest_units(charts: List[dict], settings: dict, by) -> tuple:
    """One unit per forest record, reading its estimate (ADR 0092).

    A record without an estimate never matches a rule, so it draws muted.
    """

    filled, units = [], []
    for chart in charts:
        records = [{"emphasis": None, **r} for r in chart_records(chart)]
        units += [(r["estimate"], _fill_role(r, "emphasis")) for r in records]
        filled.append({**chart, "data": records})
    return filled, units


def group_units(charts: List[dict], settings: dict, by) -> tuple:
    """One unit per group label of each chart, by a summary of its values."""

    filled, units = [dict(chart) for chart in charts], []
    for chart in filled:
        grouped = grouped_values(chart)
        roles = _aligned_roles(chart, len(grouped))
        for i, values in enumerate(grouped.values()):
            fill = _keep_role if roles is None else _fill_role(roles, i)
            units.append((_rule_summary(values, by, "value"), fill))
    return filled, units


def build_raincloud_layers(chart: dict, settings: dict) -> List[Layer]:
    """The cloud, rain, and box of one raincloud dataset (ADR 0021).

    The box is centered on the category position; the cloud keeps the high
    side past it (right when vertical, above when horizontal) and the rain
    falls on the low side.
    """

    cloud = ViolinLayer(
        chart,
        {
            **settings,
            # the box prints the median and the rain the extremes (ADR 0033)
            "show_values": False,
            # the box counts the same values once
            "show_count": False,
            "inner": VIOLIN_INNER.NO_INNER,
            "split": None,
            "side": 1,
            "offset": RAINCLOUD_CLOUD_OFFSET,
            "width": RAINCLOUD_CLOUD_WIDTH,
            "color_by_group": True,
        },
    )
    rain = SwarmLayer(
        chart,
        {
            **settings,
            "label_median": False,
            "offset": -RAINCLOUD_RAIN_OFFSET,
            "spread": RAINCLOUD_RAIN_SPREAD,
            "side": -1,
            "size": RAINCLOUD_RAIN_SIZE,
            "halo_zorder": RAINCLOUD_HALO_ZORDER,
            "color_by_group": True,
        },
    )
    box = BoxLayer(
        chart,
        {
            **settings,
            "show_notch": None,
            "width": RAINCLOUD_BOX_WIDTH,
            "outline": True,
            "color_by_group": True,
            # the box reads over the rain
            "zorder": (rain.swarm_style.get("zorder") or 2) + 1,
            "halo_zorder": RAINCLOUD_HALO_ZORDER,
        },
    )
    return [cloud, rain, box]
