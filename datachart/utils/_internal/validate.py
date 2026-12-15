"""Validation of user-facing values.

Each function raises ``ValueError`` when a value is not one the charts accept,
or ``TypeError`` when it has the wrong type, so the fronts fail early with one
message instead of deep inside matplotlib. `caller_stacklevel` does the same for
warnings: it points them at the user's line.
"""

import math
import os
import sys
from collections import defaultdict
from datetime import date, datetime
from numbers import Integral, Real

from typing import List, Optional, Tuple

import matplotlib as mpl
import matplotlib.dates as mdates
from matplotlib.figure import Figure
import numpy as np
from PIL import Image

from ...constants import (
    ARROW_STYLE,
    BANDWIDTH,
    BAR_MODE,
    BASEMAP_FEATURE,
    BASEMAP_RESOLUTION,
    DATE_FORMAT,
    DUMBBELL_SORT_KEY,
    DUMBBELL_VALUE,
    EMPHASIS,
    HISTOGRAM_BINS,
    LEGEND_LOCATION,
    OVERPRINT,
    TITLE_ALIGN,
    GANTT_ARROW_ENTRY,
    GANTT_SORT_KEY,
    GANTT_VALUE,
    NETWORK_LAYOUT,
    COLOR_NORM,
    AXIS_SCALE,
    VIOLIN_INNER,
)

# the package's own files, which a warning skips to name the caller's line
PACKAGE_ROOT = (
    os.path.dirname(os.path.abspath(sys.modules[__name__.partition(".")[0]].__file__))
    + os.sep
)
# matplotlib's files, which a warning raised at draw time also skips
MATPLOTLIB_ROOT = os.path.dirname(os.path.abspath(mpl.__file__)) + os.sep
# the kinds of axis a data column asks for (ADR 0037)
AXIS_TEMPORAL = "temporal"
AXIS_NUMERIC = "numeric"
AXIS_CATEGORICAL = "categorical"
# in draw order, bottom up: a lake sits on the land and a line on both
BASEMAP_FEATURES = (
    BASEMAP_FEATURE.LAND,
    BASEMAP_FEATURE.COUNTRIES,
    BASEMAP_FEATURE.LAKES,
    BASEMAP_FEATURE.RIVERS,
    BASEMAP_FEATURE.ROADS,
    BASEMAP_FEATURE.BORDERS,
    BASEMAP_FEATURE.COASTLINE,
)
BASEMAP_FILLED = (
    BASEMAP_FEATURE.LAND,
    BASEMAP_FEATURE.COUNTRIES,
    BASEMAP_FEATURE.LAKES,
)
BASEMAP_RESOLUTIONS = BASEMAP_RESOLUTION.members()
# the scales Natural Earth publishes a feature at; unlisted means every one
BASEMAP_FEATURE_RESOLUTIONS = {BASEMAP_FEATURE.ROADS: (BASEMAP_RESOLUTION.HIGH,)}
# PIL modes an array keeps as is: grey levels read through the colormap
IMAGE_ARRAY_MODES = ("L", "I", "F", "RGB", "RGBA")


def caller_stacklevel(skip: Tuple[str, ...] = (PACKAGE_ROOT,)) -> int:
    """The `warnings.warn` stacklevel of the first frame outside `skip`.

    Called from the function that warns, so the warning names the user's
    line instead of an internal one. `skip` holds the path prefixes of the
    files to walk past: the package's by default, matplotlib's too at draw
    time.
    """

    frame, level = sys._getframe(1), 1
    while frame is not None and frame.f_code.co_filename.startswith(skip):
        frame, level = frame.f_back, level + 1
    return level


def is_number(value) -> bool:
    """Whether `value` is a real number; bools are not, numpy scalars are."""

    # numpy integers are not Python ints, so an (int, float) check drops them
    return isinstance(value, Real) and not isinstance(value, bool)


def validate_bandwidth(bandwidth) -> None:
    """Raise unless `bandwidth` is None, a rule name, or a finite number > 0.

    A rule name is checked against `BANDWIDTH` where the value is read.
    """

    if not (
        bandwidth is None
        or isinstance(bandwidth, str)
        or (is_number(bandwidth) and math.isfinite(bandwidth) and bandwidth > 0)
    ):
        raise ValueError(
            f"Invalid `bandwidth` value {bandwidth!r}. "
            f"Must be None, one of {BANDWIDTH.members()}, or a finite number "
            "greater than 0."
        )


def validate_num_bins(num_bins) -> None:
    """Raise unless `num_bins` is None, a rule name, or an integer >= 1.

    A rule name is checked against `HISTOGRAM_BINS` where the value is read.
    """

    if not (
        num_bins is None
        or isinstance(num_bins, str)
        or (is_integer(num_bins) and num_bins >= 1)
    ):
        members = tuple(m for m in HISTOGRAM_BINS.members() if isinstance(m, str))
        raise ValueError(
            f"Invalid `num_bins` value {num_bins!r}. "
            f"Must be None, one of {members}, or a positive integer."
        )


# the per-figure options a composition front reads from a chart dict
PANEL_CHART_KEYS = ("figure", "y_axis", "z_order", "legend_label", "emphasis")
GRID_CHART_KEYS = ("figure", "layout_spec")
PANEL_Y_AXES = ("left", "right", "auto")
# a grid cell's position and size, in grid rows and columns
LAYOUT_SPEC_KEYS = ("row", "col", "rowspan", "colspan")


def is_integer(value) -> bool:
    """Whether `value` is an integer; bools are not, numpy integers are."""

    return isinstance(value, Integral) and not isinstance(value, bool)


def validate_chart_dict(chart: dict, index: int, allowed: tuple) -> None:
    """Raise unless a composition chart dict holds a figure and known keys."""

    if "figure" not in chart:
        raise ValueError(f"Chart at index {index} is missing 'figure' key")
    unknown = [key for key in chart if key not in allowed]
    if unknown:
        raise ValueError(
            f"Invalid key {unknown[0]!r} in `charts[{index}]`. "
            f"Must be one of {allowed}."
        )
    if not isinstance(chart["figure"], Figure):
        raise ValueError(
            f"Invalid `charts[{index}]['figure']` value {chart['figure']!r}. "
            "Must be a figure created by a datachart chart function."
        )


def validate_panel_options(chart: dict, index: int) -> None:
    """Raise for a Panel chart dict's unknown key, `y_axis`, or `z_order`."""

    validate_chart_dict(chart, index, PANEL_CHART_KEYS)
    y_axis = chart.get("y_axis")
    if y_axis is not None and y_axis not in PANEL_Y_AXES:
        raise ValueError(
            f"Invalid `charts[{index}]['y_axis']` value {y_axis!r}. "
            f"Must be one of {PANEL_Y_AXES} or None."
        )
    z_order = chart.get("z_order")
    if z_order is not None and not is_integer(z_order):
        raise ValueError(
            f"Invalid `charts[{index}]['z_order']` value {z_order!r}. "
            "Must be an integer or None."
        )


def validate_layout_specs(specs: list) -> None:
    """Raise for a Grid layout spec out of range, or two cells that overlap."""

    for index, spec in enumerate(specs):
        where = f"charts[{index}]['layout_spec']"
        if not isinstance(spec, dict):
            raise ValueError(
                f"Invalid `{where}` value {spec!r}. Must be a dict with the "
                f"keys {LAYOUT_SPEC_KEYS}."
            )
        unknown = [key for key in spec if key not in LAYOUT_SPEC_KEYS]
        if unknown:
            raise ValueError(
                f"Invalid key {unknown[0]!r} in `{where}`. "
                f"Must be one of {LAYOUT_SPEC_KEYS}."
            )
        missing = [key for key in LAYOUT_SPEC_KEYS if key not in spec]
        if missing:
            raise ValueError(f"{where} missing required keys: {missing}")
        for key in LAYOUT_SPEC_KEYS:
            # a position may be 0, a span must cover at least one cell
            least = 1 if key.endswith("span") else 0
            if not is_integer(spec[key]) or spec[key] < least:
                raise ValueError(
                    f"Invalid `{where}['{key}']` value {spec[key]!r}. "
                    f"Must be an integer >= {least}."
                )
    cells = {}
    for index, spec in enumerate(specs):
        for row in range(spec["row"], spec["row"] + spec["rowspan"]):
            for col in range(spec["col"], spec["col"] + spec["colspan"]):
                other = cells.setdefault((row, col), index)
                if other != index:
                    raise ValueError(
                        f"`charts[{other}]` and `charts[{index}]` overlap in "
                        f"the grid at row {row}, column {col}; each grid cell "
                        "holds one chart."
                    )


def validate_max_cols(max_cols) -> None:
    """Raise unless `max_cols` is None or a positive integer."""

    if max_cols is not None and (not is_integer(max_cols) or max_cols < 1):
        raise ValueError(
            f"Invalid `max_cols` value {max_cols!r}. "
            "Must be None or an integer >= 1."
        )


def validate_legend_location(legend) -> None:
    """Raise unless a legend setting's `location` is a `LEGEND_LOCATION`."""

    LEGEND_LOCATION.check((legend or {}).get("location"), "legend['location']")


def validate_single_dataset(n_datasets: int, name: str) -> None:
    """Raise when several datasets of a non-overlaying chart share one axes."""

    if n_datasets > 1:
        raise ValueError(
            f"Multiple {name} datasets require `subplots=True`. "
            f"{name.capitalize()}s do not support overlaying multiple "
            "datasets on a single axis."
        )


def validate_overlap(overlap) -> float:
    """Validate a ridgeline row overlap: a number in `[0, 1]` (ADR 0047)."""

    if (
        not isinstance(overlap, Real)
        or isinstance(overlap, bool)
        or not 0 <= overlap <= 1
    ):
        raise ValueError(f"Invalid `overlap` value {overlap!r}. Must be in [0, 1].")
    return float(overlap)


def validate_ridgeline_inner(inner) -> None:
    """Raise for the box, the one violin inner mark a ridge has no room for."""

    if inner == VIOLIN_INNER.BOX:
        raise ValueError(
            f"RidgelinePlot does not draw `inner` {inner!r}: a ridge has no "
            f"room for a box. Pass {VIOLIN_INNER.QUARTILES!r}, "
            f"{VIOLIN_INNER.MEDIAN!r}, or {VIOLIN_INNER.NO_INNER!r}."
        )


def validate_ridge_marks(fill: bool, show_outline: bool) -> None:
    """Raise when a ridgeline would draw neither the fill nor the outline."""

    if not fill and not show_outline:
        raise ValueError(
            "`fill` and `show_outline` cannot both be False: no ridge would be drawn."
        )


def validate_span_bounds(span: dict, lo: str, hi: str) -> None:
    """Raise unless a reference band sets at least one of its two bounds."""

    if not isinstance(span, dict) or (span.get(lo) is None and span.get(hi) is None):
        raise ValueError(
            f"A reference band needs at least one bound: set `{lo}`, `{hi}`, or both."
        )


def validate_bracket_ends(bracket: dict) -> None:
    """Raise unless a pairwise bracket names both of the categories it spans."""

    if (
        not isinstance(bracket, dict)
        or bracket.get("from") is None
        or bracket.get("to") is None
    ):
        raise ValueError(
            "A bracket needs both of its endpoints: set `from` and `to` to the "
            "categories it spans."
        )


def validate_bracket_endpoint(endpoint, positions: dict) -> float:
    """A bracket endpoint as a category-axis position: a number is one already."""

    if isinstance(endpoint, Real) and not isinstance(endpoint, bool):
        return float(endpoint)
    if endpoint in positions:
        return float(positions[endpoint])
    raise ValueError(
        f"Unknown bracket endpoint {endpoint!r}. The chart's categories are "
        f"{list(positions)}."
    )


def validate_annotation(annotation, show_values) -> None:
    """Raise when a scatter chart asks for annotations and value labels at once."""

    if annotation is not None and show_values:
        raise ValueError(
            "`annotation` and `show_values` cannot be combined: a point carries "
            "either its annotation or its value."
        )


def validate_error_distances(
    values: list, key: str, labels: Optional[List[str]] = None
) -> List[Optional[tuple]]:
    """The `(low, high)` distances of each point's error, None where a point has none.

    A distance is a non-negative finite number; one number reaches the same
    distance both ways, a `[low, high]` pair reaches `low` below and `high`
    above (ADR 0057). `labels` names the records in the message; without
    it a point goes by its index.
    """

    distances = []
    for index, value in enumerate(values):
        if is_missing(value):
            distances.append(None)
            continue
        is_pair = isinstance(value, (list, tuple, np.ndarray))
        pair = tuple(value) if is_pair else (value, value)
        if len(pair) != 2 or not all(_is_distance(side) for side in pair):
            where = f"point {index}" if labels is None else f"record {labels[index]!r}"
            raise ValueError(
                f"Invalid `{key}` value {value!r} for {where}. Must be a "
                "non-negative number, or a `[low, high]` pair of them, measured "
                "as distances from the point."
            )
        distances.append((float(pair[0]), float(pair[1])))
    return distances


def validate_size_values(values, chart_name: str) -> None:
    """Raise on the first negative bubble size, naming the chart and the value.

    A missing size is skipped: its point draws no marker.
    """

    for index, value in enumerate(values):
        if is_missing(value) or value >= 0:
            continue
        raise ValueError(
            f"Invalid `size` value {value} for point {index} in {chart_name!r}. "
            "Must be a non-negative number, as a bubble's area is proportional "
            "to it."
        )


def validate_value_step(step):
    """Validate a value-label step: None or a positive whole number."""

    if step is None:
        return None
    if isinstance(step, bool) or not isinstance(step, int) or step < 1:
        raise ValueError(
            f"Invalid `value_step` value {step!r}. Must be None or a positive integer."
        )
    return step


def validate_contour_levels(levels) -> List[float]:
    """Validate an explicit contour level list; returns it sorted and deduplicated."""

    values = list(levels) if np.iterable(levels) else []
    if not values or not all(
        isinstance(v, Real) and not isinstance(v, bool) and math.isfinite(v)
        for v in values
    ):
        raise ValueError(
            f"Invalid contour `levels` list {levels!r}. "
            "Must be a list holding at least one finite number."
        )
    return sorted({float(v) for v in values})


def validate_filled_levels(levels) -> None:
    """Raise unless explicit filled-contour levels hold at least two values."""

    if isinstance(levels, list) and len(levels) < 2:
        raise ValueError(
            f"Invalid contour `levels` {levels!r} for a filled contour. "
            "Bands need at least two distinct levels; add a level or pass a count."
        )


def validate_line_curve(curve) -> float:
    """Validate a bump line curve: None (straight) or a number in [0, 1]."""

    if curve is None:
        return 0.0
    if not _is_number(curve) or not 0 <= curve <= 1:
        raise ValueError(
            f"Invalid `line_curve` value {curve!r}. Must be None or a number in [0, 1]."
        )
    return float(curve)


def validate_given_ranks(ranks) -> None:
    """Raise unless every present rank is a positive whole number; NaN is a gap."""

    for rank in ranks:
        if _is_number(rank) and math.isnan(rank):
            continue
        if not _is_number(rank) or not math.isfinite(rank) or rank < 1 or rank % 1:
            raise ValueError(
                f"`rank_by` GIVEN reads `y` as the rank, which must be a positive "
                f"integer; got {rank!r}."
            )


def validate_shared_x(columns) -> None:
    """Raise unless every `x` column holds the same values in the same order."""

    if not columns or columns[0] is None:
        raise ValueError("A stacked area chart requires the `x` and `y` columns.")
    first = list(columns[0])
    for i, column in enumerate(columns[1:], start=1):
        if column is None or list(column) != first:
            raise ValueError(
                "Every stacked area series must share the same `x` values in the "
                f"same order; series {i} differs from series 0."
            )


def validate_axis_kinds(kinds, column: str = "`x`") -> Optional[str]:
    """The one axis kind the layers' `column` asks for; a temporal/numeric mix raises.

    Kinds are the `AXIS_*` values, or None for a layer without x. Time wins
    over category positions, which sit on their own index.
    """

    present = {kind for kind in kinds if kind is not None}
    if {AXIS_TEMPORAL, AXIS_NUMERIC} <= present:
        raise ValueError(
            f"Cannot mix temporal and numeric {column} values on one axis. "
            "Every chart sharing an axis must give datetimes or numbers, not both."
        )
    for kind in (AXIS_TEMPORAL, AXIS_NUMERIC, AXIS_CATEGORICAL):
        if kind in present:
            return kind
    return None


def validate_log_values(parameter: str, role: str, scale, values, hint=None) -> None:
    """Reject a value a `log` scale cannot show: zero or below.

    `parameter` is the scale setting as the user spells it, `role` the axis it
    addresses ("value", "category", "secondary value"). NaN and missing values
    are skipped; every other scale accepts any value.
    """

    if scale != AXIS_SCALE.LOG or values is None:
        return
    values = np.asarray(values, dtype=float).ravel()
    offending = values[np.isfinite(values) & (values <= 0)]
    if offending.size == 0:
        return
    message = (
        f"`{parameter}` 'log' cannot show the value {offending[0]:g} on the "
        f"{role} axis: a log scale needs values above zero. Use 'symlog' or "
        "'asinh' for data at or below zero."
    )
    raise ValueError(f"{message} {hint}" if hint else message)


def validate_two_slope_bounds(vcenter, vmin, vmax) -> None:
    """Reject bounds a `twoslope` norm cannot run two slopes between.

    The centre has to sit strictly inside the range, or matplotlib raises
    without naming the setting the user typed.
    """

    if (vmin is None or vmin < vcenter) and (vmax is None or vmax > vcenter):
        return
    raise ValueError(
        f"`norm` '{COLOR_NORM.TWOSLOPE}' needs `vcenter` strictly between "
        f"`vmin` and `vmax`, but got vmin={vmin}, vcenter={vcenter}, "
        f"vmax={vmax}. Move `vcenter` into the range, or drop the bound that "
        f"excludes it. Use '{COLOR_NORM.CENTERED}' for one symmetric range."
    )


def is_date_format(value: str) -> bool:
    """Whether a format string is a `strftime` pattern; `{x}` and `%.1f` format numbers."""

    return "%" in value and "{" not in value and "%." not in value


def validate_date_format(value, parameter: str, axis: str) -> None:
    """Raise unless `value` is a `strftime` pattern, or leaves the format to the chart."""

    if value is None or value == DATE_FORMAT.AUTO:
        return
    if not isinstance(value, str) or not is_date_format(value):
        raise ValueError(
            f"`{parameter}` {value!r} is a value format, but the {axis} axis holds "
            "dates. Pass a DATE_FORMAT member or a `strftime` pattern."
        )


def validate_ticks_format(value, axis: str, dated: bool) -> None:
    """Raise unless a tick format can label the axis it is set on.

    A dated axis takes a `strftime` pattern; any other axis a value format,
    i.e. a `{x}`, `{}`, or `%` string that formats a number.
    """

    if value is None or value == DATE_FORMAT.AUTO:
        return
    name = f"`{axis}ticks_format`"
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a format string, got {value!r}.")
    if dated:
        validate_date_format(value, f"{axis}ticks_format", axis)
        return
    try:
        if "{x" in value:
            value.format(x=1.0)
        elif "{" in value:
            value.format(1.0)
        else:
            value % (1.0,)
    except (ValueError, TypeError, KeyError, IndexError) as error:
        raise ValueError(
            f"{name} {value!r} cannot format a number ({error}). On a numeric "
            "axis pass a VALUE_FORMAT member or a `{x:.1f}`, `{:.1f}`, or "
            "`%.1f` style string; DATE_FORMAT patterns apply to datetime axes."
        ) from None


def validate_emphasis(value, context: str = "emphasis"):
    """Validate an emphasis role set in the data; None means no emphasis."""

    if not EMPHASIS.accepts(value):
        raise ValueError(
            f"Invalid {context} value {value!r}. "
            f"Must be one of {EMPHASIS.members()}."
        )
    return value


def validate_sort_by(sort, sort_by, subtitles: list) -> None:
    """Raise unless `sort_by` names one of the series subtitles under a `sort`."""

    if sort_by is None:
        return
    if sort is None:
        raise ValueError("`sort_by` names the series to sort by; pass `sort` as well.")
    if sort_by not in subtitles:
        raise ValueError(
            f"`sort_by` {sort_by!r} names no series; the series subtitles "
            f"are {subtitles!r}."
        )


# the value each rule reads against: a count of records or a threshold
EMPHASIS_RULE_COUNTS = ("top", "bottom")
EMPHASIS_RULE_THRESHOLDS = ("above", "below", "between")
# how a group or series rule summarises its values into one (ADR 0045)
EMPHASIS_RULE_SUMMARIES = ("mean", "median", "min", "max", "sum")


def validate_emphasis_rule(rule, by: Optional[str] = None):
    """Validate an emphasis rule; None means no rule (ADR 0042, ADR 0045).

    A rule is a one-key dict: `above`/`below` a number (strict), `between`
    a `(lo, hi)` pair (inclusive), `top`/`bottom` a positive integer. On
    group and series fronts it may also carry a `by` summary.

    Args:
        rule: The rule to validate.
        by: The front's default summary; None when the front reads one value
            per unit and so rejects a `by` key.

    Returns:
        The `(key, value, by)` triple of the rule, or None.
    """

    if rule is None:
        return None
    if not isinstance(rule, dict):
        raise ValueError(
            f"Invalid `emphasis_rule` value {rule!r}. Must be a one-key dict: "
            f"one of {EMPHASIS_RULE_THRESHOLDS + EMPHASIS_RULE_COUNTS} to a value."
        )
    if "by" in rule:
        if by is None:
            raise ValueError(
                "`emphasis_rule` `by` summarises a group or series; this chart "
                "reads one value per record or cell, so it takes no `by`."
            )
        if rule["by"] not in EMPHASIS_RULE_SUMMARIES:
            raise ValueError(
                f"Invalid `emphasis_rule` `by` value {rule['by']!r}. "
                f"Must be one of {EMPHASIS_RULE_SUMMARIES}."
            )
        by = rule["by"]
        rule = {key: value for key, value in rule.items() if key != "by"}
    if len(rule) != 1:
        raise ValueError(
            f"`emphasis_rule` takes exactly one key, got {sorted(rule)!r}. "
            "Tag the records' `emphasis` directly to combine conditions."
        )
    ((key, value),) = rule.items()
    if key in EMPHASIS_RULE_COUNTS:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(
                f"`emphasis_rule` `{key}` must be a positive integer, got {value!r}."
            )
    elif key == "between":
        bounds = value if isinstance(value, (tuple, list)) else ()
        if len(bounds) != 2 or not all(_is_number(bound) for bound in bounds):
            raise ValueError(
                f"`emphasis_rule` `between` takes a `(lo, hi)` pair of numbers, "
                f"got {value!r}."
            )
        if bounds[0] > bounds[1]:
            raise ValueError(
                f"`emphasis_rule` `between` bounds are reversed: lo {bounds[0]!r} "
                f"is above hi {bounds[1]!r}."
            )
    elif key in EMPHASIS_RULE_THRESHOLDS:
        if not _is_number(value):
            raise ValueError(
                f"`emphasis_rule` `{key}` must be a number, got {value!r}."
            )
    else:
        raise ValueError(
            f"Unknown `emphasis_rule` key `{key}`. "
            f"Must be one of {EMPHASIS_RULE_THRESHOLDS + EMPHASIS_RULE_COUNTS}."
        )
    return key, value, by


def _is_number(value) -> bool:
    return isinstance(value, Real) and not isinstance(value, bool)


def _is_distance(value) -> bool:
    return _is_number(value) and math.isfinite(value) and value >= 0


SANKEY_LINK_COLORS = ("source", "target", "grey")


def validate_sankey_links(links) -> None:
    """Raise unless `links` is a non-empty list of positive, non-self links."""

    if not isinstance(links, list) or not links:
        raise ValueError("A Sankey chart requires a non-empty `links` list.")
    for i, record in enumerate(links):
        if not isinstance(record, dict) or not all(
            key in record for key in ("source", "target", "value")
        ):
            raise ValueError(
                f"Sankey link {i} must be a dict with `source`, `target`, and `value`."
            )
        value = record["value"]
        if isinstance(value, bool) or not isinstance(value, Real) or not value > 0:
            raise ValueError(f"Sankey link {i} must have a `value` greater than 0.")
        if record["source"] == record["target"]:
            raise ValueError(
                f"Sankey link {i} joins {record['source']!r} to itself; "
                "self-links are not drawn."
            )


def validate_sankey_link_color(value):
    """Validate the `plot_sankey_link_color` mode; None means "source"."""

    if value is None:
        return "source"
    if value not in SANKEY_LINK_COLORS:
        raise ValueError(
            f"Invalid `plot_sankey_link_color` value {value!r}. "
            f"Must be one of {SANKEY_LINK_COLORS}."
        )
    return value


def first_seen_nodes(links) -> list:
    """The node names of source/target records in first-seen input order."""

    nodes = []
    for record in links:
        for node in (record["source"], record["target"]):
            if node not in nodes:
                nodes.append(node)
    return nodes


def infer_sankey_columns(links) -> list:
    """Columns as the longest path from any source; first-seen order within.

    Raises:
        ValueError: If the links form a cycle.
    """

    successors = defaultdict(list)
    predecessors = defaultdict(list)
    for record in links:
        successors[record["source"]].append(record["target"])
        predecessors[record["target"]].append(record["source"])
    nodes = first_seen_nodes(links)

    depth = {}

    def longest_path(node, trail):
        if node in trail:
            raise ValueError(
                "Sankey links must not form a cycle; "
                f"{node!r} flows back into itself."
            )
        if node not in depth:
            depth[node] = max(
                (longest_path(p, trail | {node}) + 1 for p in predecessors[node]),
                default=0,
            )
        return depth[node]

    for node in nodes:
        longest_path(node, frozenset())

    columns = [[] for _ in range(max(depth.values()) + 1)]
    for node in nodes:
        columns[depth[node]].append(node)
    return columns


def validate_sankey_nodes(nodes, links) -> None:
    """Raise unless `nodes` is a list of columns naming each link node once."""

    if not isinstance(nodes, list) or not all(isinstance(c, list) for c in nodes):
        raise ValueError(
            "`nodes` must be a list of columns, each a list of node names."
        )
    named = [node for column in nodes for node in column]
    if len(named) != len(set(named)):
        raise ValueError("`nodes` names a node more than once.")
    linked = set(first_seen_nodes(links))
    missing = linked - set(named)
    extra = set(named) - linked
    if missing or extra:
        raise ValueError(
            "`nodes` must name exactly the nodes in `links`; "
            f"missing {sorted(missing)}, unknown {sorted(extra)}."
        )


def _positive_number(value) -> bool:
    return _is_number(value) and value > 0


# the data list is level 1; a record nests to this depth (ADR 0032)
TREEMAP_MAX_DEPTH = 4


def treemap_record_total(record) -> float:
    """A record's value, or the sum of its descendants' for a group."""

    children = record.get("children")
    if children is None:
        return record["value"]
    return sum(treemap_record_total(child) for child in children)


def validate_treemap_records(records) -> None:
    """Raise unless `records` is a non-empty list of valid treemap records.

    A record is a dict with a `label` and either a `value` above zero or a
    `children` list of such records; records nest to `TREEMAP_MAX_DEPTH`
    levels, siblings have unique labels, and a parent carrying a `value`
    must match its children's total (ADR 0028, ADR 0032). An `emphasis`
    key on any record takes the emphasis roles.
    """

    if not isinstance(records, list) or not records:
        raise ValueError("A treemap requires a non-empty `data` list of records.")
    for i, record in enumerate(records):
        _validate_treemap_record(record, f"Treemap record {i}", depth=1)
    _validate_unique_labels(records, "Treemap records")


def _validate_unique_labels(records, name: str) -> None:
    """Siblings are keyed by label: for colors, the legend, and the reader."""

    seen = set()
    for record in records:
        if record["label"] in seen:
            raise ValueError(
                f"{name} must have unique labels; {record['label']!r} repeats."
            )
        seen.add(record["label"])


def _validate_treemap_record(record, name: str, depth: int) -> None:
    if not isinstance(record, dict) or "label" not in record:
        raise ValueError(f"{name} must be a dict with a `label`.")
    label = record["label"]
    validate_emphasis(record.get("emphasis"), f"{name} ({label!r}) `emphasis`")
    children = record.get("children")
    if children is None:
        if not _positive_number(record.get("value")):
            raise ValueError(f"{name} ({label!r}) must have a `value` greater than 0.")
        return
    if depth >= TREEMAP_MAX_DEPTH:
        raise ValueError(
            f"{name} ({label!r}) nests deeper than four levels; "
            "a record at the fourth level cannot carry `children`."
        )
    if not isinstance(children, list) or not children:
        raise ValueError(f"{name} ({label!r}) must have a non-empty `children` list.")
    for j, child in enumerate(children):
        _validate_treemap_record(child, f"{name} ({label!r}) child {j}", depth + 1)
    _validate_unique_labels(children, f"{name} ({label!r}) children")
    value = record.get("value")
    if value is not None:
        total = treemap_record_total(record)
        if not _positive_number(value) or not math.isclose(value, total, rel_tol=1e-9):
            raise ValueError(
                f"{name} ({label!r}) has `value` {value!r} but its children sum "
                f"to {total!r}; omit the value or make it the sum."
            )


# the headless connector looks; directedness owns the arrowhead (ADR 0029)
NETWORK_EDGE_STYLES = (ARROW_STYLE.CURVE, ARROW_STYLE.STRAIGHT)


def infer_network_nodes(edges) -> list:
    """Node records for the edges' endpoints in first-seen order (ADR 0029)."""

    return [{"id": node_id} for node_id in first_seen_nodes(edges)]


def validate_network_records(nodes, edges, layout) -> None:
    """Raise unless the network's nodes, edges, and layout are well formed.

    A node is a dict with a unique `id`; `size`, when given, is above zero,
    `emphasis` takes the emphasis roles, and under `NETWORK_LAYOUT.FIXED`
    every node carries `x` and `y`. An edge is a dict with a `source` and a
    `target` naming known nodes, never the same one, and a `weight` above
    zero when given. `nodes` is the explicit list or the inferred one; it is
    never `None` here (ADR 0029).
    """

    if not isinstance(edges, list):
        raise ValueError("A network chart requires an `edges` list of records.")
    for i, record in enumerate(edges):
        name = f"Network edge {i}"
        if not isinstance(record, dict) or not all(
            key in record for key in ("source", "target")
        ):
            raise ValueError(f"{name} must be a dict with `source` and `target`.")
        weight = record.get("weight")
        if weight is not None and not _positive_number(weight):
            raise ValueError(f"{name} must have a `weight` greater than 0.")
        if record["source"] == record["target"]:
            raise ValueError(
                f"{name} joins {record['source']!r} to itself; "
                "self-loops are not drawn."
            )

    if not isinstance(nodes, list):
        raise ValueError("A network chart's `nodes` must be a list of records.")
    if not nodes:
        raise ValueError("A network chart requires at least one node.")

    ids = set()
    for i, record in enumerate(nodes):
        name = f"Network node {i}"
        if not isinstance(record, dict) or "id" not in record:
            raise ValueError(f"{name} must be a dict with an `id`.")
        node_id = record["id"]
        if node_id in ids:
            raise ValueError(
                f"Network nodes must have unique ids; {node_id!r} repeats."
            )
        ids.add(node_id)
        size = record.get("size")
        if size is not None and not _positive_number(size):
            raise ValueError(f"{name} ({node_id!r}) must have a `size` greater than 0.")
        validate_emphasis(record.get("emphasis"), f"{name} ({node_id!r}) `emphasis`")
        if layout == NETWORK_LAYOUT.FIXED:
            for key in ("x", "y"):
                if not isinstance(record.get(key), Real):
                    raise ValueError(
                        f"{name} ({node_id!r}) lacks `{key}`; the fixed layout "
                        "needs `x` and `y` on every node."
                    )
                if not 0 <= record[key] <= 1:
                    raise ValueError(
                        f"{name} ({node_id!r}) has `{key}` {record[key]!r}; the "
                        "fixed layout needs `x` and `y` between 0 and 1."
                    )

    for i, record in enumerate(edges):
        for key in ("source", "target"):
            if record[key] not in ids:
                raise ValueError(
                    f"Network edge {i} names an unknown node {record[key]!r} "
                    f"as its `{key}`."
                )


def validate_network_edge_style(value):
    """Validate the `plot_network_edge_style` look; None means the curve."""

    if value is None:
        return ARROW_STYLE.CURVE
    if value in (ARROW_STYLE.ARROW, ARROW_STYLE.CURVE_ARROW, ARROW_STYLE.TOUCHING):
        raise ValueError(
            f"`plot_network_edge_style` does not take {value!r}: a network edge "
            f"is headless, pass `directed=True` for arrowheads. Must be one of "
            f"{NETWORK_EDGE_STYLES}."
        )
    if value not in NETWORK_EDGE_STYLES:
        raise ValueError(
            f"Invalid `plot_network_edge_style` value {value!r}. "
            f"Must be one of {NETWORK_EDGE_STYLES}."
        )
    return value


# the temporal types a calendar date may be (ADR 0037); strings never parse
CALENDAR_DATE_TYPES = "`date`, `datetime`, `numpy.datetime64`, or pandas `Timestamp`"


def validate_calendar_dates(dates) -> List[date]:
    """The calendar dates as `date` objects; a value that is not temporal raises."""

    normalized = []
    for value in dates:
        if isinstance(value, np.datetime64):
            value = value.astype("datetime64[us]").item()
        if isinstance(value, datetime):
            value = value.date()
        if not isinstance(value, date):
            raise ValueError(
                f"Invalid calendar date {value!r}. Dates must be "
                f"{CALENDAR_DATE_TYPES} objects; date strings are never parsed."
            )
        normalized.append(value)
    return normalized


def validate_unique_dates(dates: List[date]) -> None:
    """Raise when a calendar date appears twice, naming the first duplicate."""

    seen = set()
    for value in dates:
        if value in seen:
            raise ValueError(
                f"Duplicate calendar date {value.isoformat()}. Every date holds "
                "one value; aggregate the duplicates before charting."
            )
        seen.add(value)


def validate_calendar_year(year, years) -> None:
    """Raise unless `year` is None or one of the years the dates span."""

    if year is None:
        return
    if isinstance(year, bool) or not isinstance(year, int):
        raise ValueError(f"Invalid `year` value {year!r}. Must be an integer or None.")
    if year not in years:
        raise ValueError(
            f"No dates in year {year}; the data spans {min(years)}-{max(years)}."
        )


def validate_gantt_arrow_entry(value):
    """Validate the dependency arrow entry style; None enters from the top."""

    if value is None:
        return GANTT_ARROW_ENTRY.DEFAULT
    return GANTT_ARROW_ENTRY.check(value, "plot_gantt_dependency_entry")


def validate_figure_text(name: str, value) -> Optional[str]:
    """A figure text line as given, with an empty string read as no line.

    Args:
        name: The parameter's name, for the message.
        value: The line given, or None.

    Returns:
        The line, or None for None and for an empty string.

    Raises:
        TypeError: If the value is not a string.

    """

    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(
            f"`{name}` must be a string, got {type(value).__name__}: {value!r}"
        )
    return value or None


def validate_overprint(value):
    """Validate the overprint mode style; None draws fills one over another."""

    return OVERPRINT.check(value, "plot_overprint")


def validate_corner_radius(value, key: str) -> float:
    """Validate a corner radius in points; None reads as 0, square corners."""

    if value is None:
        return 0.0
    if not is_number(value) or not math.isfinite(value) or value < 0:
        raise ValueError(
            f"`{key}` must be a number of points >= 0 or None, got {value!r}."
        )
    return float(value)


def validate_title_alignment(value):
    """Validate the title alignment style; None aligns titles left."""

    if value is None:
        return TITLE_ALIGN.DEFAULT
    return TITLE_ALIGN.check(value, "font_title_alignment")


def _validate_value_kind(show_values, value_kind, default: str):
    """`show_values` and the value label kind of a range front.

    An unset kind is `default`.
    """

    return show_values, default if value_kind is None else value_kind


def _validate_sort_key(sort, sort_by, default: str) -> str:
    """The key `sort` orders a range front's rows by; None means `default`."""

    if sort_by is None:
        return default
    if sort is None:
        raise ValueError("`sort_by` names the key to sort by; pass `sort` as well.")
    return sort_by


def validate_gantt_value_kind(show_values, value_kind) -> tuple:
    """`show_values` and the gantt value label kind; None means `DEFAULT`."""

    return _validate_value_kind(show_values, value_kind, GANTT_VALUE.DEFAULT)


def validate_gantt_sort_by(sort, sort_by) -> str:
    """The gantt sort key; None means by start."""

    return _validate_sort_key(sort, sort_by, GANTT_SORT_KEY.DEFAULT)


def validate_dumbbell_value_kind(show_values, value_kind) -> tuple:
    """`show_values` and the dumbbell value label kind; None means `DEFAULT`."""

    return _validate_value_kind(show_values, value_kind, DUMBBELL_VALUE.DEFAULT)


def validate_dumbbell_sort_by(sort, sort_by) -> str:
    """The dumbbell sort key; None means by start."""

    return _validate_sort_key(sort, sort_by, DUMBBELL_SORT_KEY.DEFAULT)


def is_missing(value) -> bool:
    """Whether a value is missing: None, NaN, an infinity, or a NaT date."""

    if value is None:
        return True
    if isinstance(value, (float, np.floating)):
        return not math.isfinite(value)
    return isinstance(value, np.datetime64) and np.isnat(value)


def _labelled_records(records, front: str, shape: str, noun: str):
    """Each record with its label, once the shared checks pass.

    Raises unless `records` is a non-empty list of dicts, each naming a
    unique string `label`; `front` and `shape` name the chart and its record
    in the messages, and `noun` what one record stands for.
    """

    if not isinstance(records, list) or not records:
        raise ValueError(
            f"{front} `data` must be a non-empty list of records "
            f"`{shape}`, or a list of such lists."
        )
    labels = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict) or not isinstance(record.get("label"), str):
            kind = front.removesuffix("Chart")
            raise ValueError(
                f"{kind} record {index} must be a dict with a string `label`; "
                f"got {record!r}."
            )
        label = record["label"]
        if label in labels:
            raise ValueError(
                f"Duplicate label {label!r}. Every record names one {noun}; "
                "give each record a unique label."
            )
        labels.add(label)
        validate_emphasis(record.get("emphasis"), f"record {label!r} `emphasis`")
        yield label, record


def validate_dumbbell_records(records) -> None:
    """Raise unless `records` is a non-empty list of `{label, start, end}` records.

    Each record names a unique string `label` and finite numeric endpoints;
    an endpoint's error is a distance, or absent.
    """

    shape = "{label, start, end}"
    for label, record in _labelled_records(records, "DumbbellChart", shape, "category"):
        for key in ("start", "end"):
            value = record.get(key)
            if not _is_number(value) or not math.isfinite(value):
                raise ValueError(
                    f"Invalid `{key}` value {value!r} for record {label!r}. "
                    "Must be a finite number."
                )
        for key in ("start_err", "end_err"):
            validate_error_distances([record.get(key)], key, [label])


# the bounds of a forest record, in the order they must hold
FOREST_BOUNDS = ("low", "estimate", "high")


def validate_forest_records(records) -> None:
    """Raise unless `records` is a non-empty list of forest records (ADR 0092).

    Each record names a unique string `label`. A record with an estimate
    carries finite numeric bounds with `low <= estimate <= high`; a missing
    estimate keeps its row, and its bounds are not read. `group` and `text`
    are strings when given.
    """

    shape = "{label, estimate, low, high}"
    for label, record in _labelled_records(records, "ForestChart", shape, "row"):
        for key in ("group", "text"):
            value = record.get(key)
            if value is not None and not isinstance(value, str):
                raise ValueError(
                    f"Invalid `{key}` value {value!r} for record {label!r}. "
                    "Must be a string or None."
                )
        if is_missing(record.get("estimate")):
            continue
        for key in FOREST_BOUNDS:
            value = record.get(key)
            if not _is_number(value) or not math.isfinite(value):
                raise ValueError(
                    f"Invalid `{key}` value {value!r} for record {label!r}. "
                    "Must be a finite number when the record has an estimate."
                )
        for lower, upper in zip(FOREST_BOUNDS, FOREST_BOUNDS[1:]):
            if record[lower] > record[upper]:
                raise ValueError(
                    f"Record {label!r} has `{lower}` {record[lower]!r} above "
                    f"`{upper}` {record[upper]!r}. Must hold low <= estimate <= high."
                )


def validate_forest_group_style(group_style, groups) -> None:
    """Raise unless `group_style` maps group names the records use to styles."""

    if group_style is None:
        return
    if not isinstance(group_style, dict):
        raise ValueError(
            f"Invalid `group_style` value {group_style!r}. Must be a dict from "
            "group name to a forest style dict."
        )
    for group, style in group_style.items():
        if group not in groups:
            raise ValueError(
                f"`group_style` names group {group!r}, which no record has. "
                f"The groups are {sorted(g for g in groups if g is not None)}."
            )
        if not isinstance(style, dict):
            raise ValueError(
                f"Invalid `group_style` value {style!r} for group {group!r}. "
                "Must be a forest style dict."
            )


def validate_marker_pair(value) -> Optional[tuple]:
    """Validate a `(start, end)` marker pair; None keeps the theme's markers."""

    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(
            f"Invalid `marker` value {value!r}. Must be a `(start, end)` pair "
            "of `LINE_MARKER` values, or None."
        )
    return tuple(value)


def _task_time(record: dict, key: str, index: int) -> float:
    """A task's `start` or `end` as a date number; a non-temporal value raises."""

    value = record.get(key)
    # a datetime is a date; pandas Timestamps are datetimes
    if not isinstance(value, (date, np.datetime64)):
        raise ValueError(
            f"Invalid `{key}` value {value!r} in task record {index}. Must be "
            f"{CALENDAR_DATE_TYPES} objects; date strings are never parsed."
        )
    return float(mdates.date2num(value))


def validate_gantt_tasks(records) -> None:
    """Raise unless `records` is a list of well-formed, consistent task records.

    Each record names a unique `task`, a temporal `start` and `end` with the
    end never before the start, an optional `progress` in [0, 1], and a
    `depends_on` list naming only tasks of the same chart.
    """

    if not isinstance(records, list) or not records:
        raise ValueError(
            "GanttChart `data` must be a non-empty list of task records "
            "`{task, start, end}`, or a list of such lists."
        )
    names = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict) or not isinstance(record.get("task"), str):
            raise ValueError(
                f"Task record {index} must be a dict with a string `task` name; "
                f"got {record!r}."
            )
        name = record["task"]
        if name in names:
            raise ValueError(
                f"Duplicate task name {name!r}. Every task names one row; "
                "give each task a unique name."
            )
        names.add(name)
        start = _task_time(record, "start", index)
        end = _task_time(record, "end", index)
        if end < start:
            raise ValueError(
                f"Task {name!r} ends before it starts: `end` {record['end']!r} "
                f"is before `start` {record['start']!r}."
            )
        progress = record.get("progress")
        if progress is not None and (
            not _is_number(progress) or not 0 <= progress <= 1
        ):
            raise ValueError(
                f"Invalid `progress` value {progress!r} for task {name!r}. "
                "Must be a number in [0, 1] or None."
            )
        validate_emphasis(record.get("emphasis"), f"task {name!r} `emphasis`")
    for record in records:
        depends_on = record.get("depends_on")
        if depends_on is None:
            continue
        if not isinstance(depends_on, list):
            raise ValueError(
                f"`depends_on` of task {record['task']!r} must be a list of task "
                f"names; got {depends_on!r}."
            )
        for dependency in depends_on:
            if dependency not in names:
                raise ValueError(
                    f"Task {record['task']!r} depends on unknown task "
                    f"{dependency!r}. `depends_on` names tasks of the same chart."
                )


def validate_gantt_groups(records, sort_by, show_group_headers=False) -> None:
    """Raise when rows cluster by group but no task carries a `group`."""

    if any(record.get("group") is not None for record in records):
        return
    if sort_by == GANTT_SORT_KEY.GROUP:
        raise ValueError(
            '`sort_by="group"` clusters the rows by task group, but no task '
            "carries a `group` key."
        )
    if show_group_headers:
        raise ValueError(
            "`show_group_headers` draws a header per task group, but no task "
            "carries a `group` key."
        )


def validate_image_extent(extent) -> tuple:
    """The extent as four floats; raise unless it spans a real rectangle."""

    if extent is None:
        raise ValueError(
            "An image requires an `extent`: the `(xmin, xmax, ymin, ymax)` "
            "rectangle its pixels fill, in data coordinates."
        )
    if (
        isinstance(extent, str)
        or not hasattr(extent, "__len__")
        or len(extent) != 4
        or not all(is_number(v) for v in extent)
    ):
        raise ValueError(
            f"Invalid image `extent` {extent!r}. Must be four numbers "
            "`(xmin, xmax, ymin, ymax)`."
        )
    extent = tuple(float(v) for v in extent)
    if not all(math.isfinite(v) for v in extent):
        raise ValueError(
            f"Invalid image `extent` {extent!r}. Every bound must be finite."
        )
    if extent[0] == extent[1]:
        raise ValueError(
            f"Invalid image `extent` {extent!r}: `xmin` equals `xmax`, so the "
            "image has no width."
        )
    if extent[2] == extent[3]:
        raise ValueError(
            f"Invalid image `extent` {extent!r}: `ymin` equals `ymax`, so the "
            "image has no height."
        )
    return extent


def validate_image(image) -> np.ndarray:
    """The picture as an array: a 2-D field or RGB(A) pixels, first row on top.

    A path is opened with PIL; a PIL image in a palette or other packed mode
    is converted to RGBA so its colors survive.
    """

    if isinstance(image, (str, os.PathLike)):
        try:
            with Image.open(image) as opened:
                opened.load()
                image = opened.copy()
        except (OSError, ValueError) as error:
            raise ValueError(f"Cannot read the image {image!r}: {error}") from error
    if isinstance(image, Image.Image) and image.mode not in IMAGE_ARRAY_MODES:
        image = image.convert("RGBA")
    try:
        array = np.asarray(image)
    except ValueError:
        array = None
    if (
        array is None
        or array.dtype.kind not in "biuf"
        or not (array.ndim == 2 or (array.ndim == 3 and array.shape[2] in (3, 4)))
        or 0 in array.shape
    ):
        raise ValueError(
            "An image must be a path, a PIL image, an RGB(A) array of shape "
            "(rows, columns, 3 or 4), or a 2-D array; "
            f"got {type(image).__name__}"
            + (f" of shape {array.shape}." if array is not None else ".")
        )
    return array


def validate_basemap_source(
    features, geometry, resolution=None, highlight=None
) -> None:
    """Raise when caller outlines come with a setting of the Natural Earth set."""

    if geometry is None:
        return
    for name, value in (
        ("data", features),
        ("resolution", resolution),
        ("highlight", highlight),
    ):
        if value is not None:
            raise ValueError(
                f"Pass either basemap `{name}` or `geometry`: the geometry "
                "replaces the Natural Earth outlines."
            )


def validate_basemap_highlight(highlight, features) -> tuple:
    """The highlighted country codes, upper case; empty when none are."""

    if highlight is None:
        return ()
    if BASEMAP_FEATURE.COUNTRIES not in features:
        raise ValueError(
            "`highlight` picks countries out, so `data` must include "
            f"{BASEMAP_FEATURE.COUNTRIES!r}."
        )
    codes = (highlight,) if isinstance(highlight, str) else tuple(highlight)
    malformed = [
        c for c in codes if not (isinstance(c, str) and len(c) == 3 and c.isalpha())
    ]
    if malformed:
        raise ValueError(
            f"Invalid basemap `highlight` codes {malformed!r}. Each must be a "
            "three-letter country code, such as 'SVN' or 'FRA'."
        )
    return tuple(c.upper() for c in codes)


def validate_basemap_availability(features, resolution) -> None:
    """Raise when Natural Earth publishes a feature at another scale only."""

    for feature in features:
        scales = BASEMAP_FEATURE_RESOLUTIONS.get(feature, BASEMAP_RESOLUTIONS)
        if resolution not in scales:
            raise ValueError(
                f"The basemap feature {feature!r} is not published at "
                f"1:{resolution}; Natural Earth has it at {scales} only. "
                f"Pass `resolution` as one of them."
            )


def validate_basemap_company(non_numeric_kinds, horizontal) -> None:
    """Raise when a basemap shares a panel with a chart that has no longitude.

    Args:
        non_numeric_kinds: The kinds of the panel's data layers whose x is
            categorical, a date, or its own axes.
        horizontal: Whether the panel is horizontal, x and y swapped.
    """

    if horizontal or non_numeric_kinds:
        culprit = (
            "a horizontal chart"
            if horizontal
            else f"a {non_numeric_kinds[0]!r} chart whose x is not a number"
        )
        raise ValueError(
            "A basemap draws longitude on x and latitude on y, so every chart "
            f"it shares a panel with must too; this panel holds {culprit}. "
            "Compose the two side by side with `Grid` instead."
        )


def validate_basemap_features(features) -> tuple:
    """The features as a tuple of names; None means coastline and land."""

    if features is None:
        return BASEMAP_FEATURE.DEFAULT
    if isinstance(features, str):
        features = (features,)
    features = tuple(features)
    if not features:
        raise ValueError(
            "Invalid basemap `data` features []. "
            f"Must be one or more of {BASEMAP_FEATURE.members()}."
        )
    return features


def validate_basemap_geometry(geometry) -> list:
    """The caller's outlines as `(feature, (n, 2) float array)` pairs.

    Each outline set is a `{"lon", "lat", "feature"}` dict, `NaN` separating
    one outline from the next; one dict or a list of them.
    """

    entries = [geometry] if isinstance(geometry, dict) else geometry
    if not isinstance(entries, (list, tuple)) or not entries:
        raise ValueError(
            "Invalid basemap `geometry`: must be a `{lon, lat, feature}` dict "
            f"or a non-empty list of them; got {type(geometry).__name__}."
        )
    outlines = []
    for i, entry in enumerate(entries):
        where = f"basemap `geometry` entry {i}"
        if not isinstance(entry, dict) or "lon" not in entry or "lat" not in entry:
            raise ValueError(f"Invalid {where}: must be a dict with `lon` and `lat`.")
        feature = entry.get("feature") or BASEMAP_FEATURE.COASTLINE
        if feature == BASEMAP_FEATURE.COUNTRIES:
            raise ValueError(
                f"Invalid {where}: {feature!r} needs Natural Earth's country "
                "codes; draw your own areas as 'land'."
            )
        if not BASEMAP_FEATURE.accepts(feature):
            raise ValueError(
                f"Invalid {where}: `feature` {feature!r} must be one of "
                f"{BASEMAP_FEATURE.members()}."
            )
        try:
            lon = np.asarray(entry["lon"], dtype=float)
            lat = np.asarray(entry["lat"], dtype=float)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"Invalid {where}: `lon` and `lat` must be numbers."
            ) from error
        if lon.ndim != 1 or lon.shape != lat.shape:
            raise ValueError(
                f"Invalid {where}: `lon` and `lat` must be flat sequences of "
                "the same length."
            )
        rows = np.column_stack([lon, lat])
        # a filled outline needs a ring: three points between two NaN breaks
        finite = np.isfinite(rows).all(axis=1)
        runs = np.diff(np.flatnonzero(np.concatenate([[1], ~finite, [1]]))) - 1
        needed = 3 if feature in BASEMAP_FILLED else 1
        if not (runs >= needed).any():
            raise ValueError(
                f"Invalid {where}: a {feature!r} outline needs at least "
                f"{needed} point{'s' if needed > 1 else ''} with a finite `lon` "
                "and `lat`."
            )
        outlines.append((feature, rows))
    return outlines


def validate_geographic_latitudes(ylim) -> float:
    """The mid latitude of a geographic axes; raise past the poles."""

    lo, hi = sorted(ylim)
    if lo < -90 or hi > 90:
        raise ValueError(
            f'`aspect_ratio="geographic"` reads the y-axis as latitude, but it '
            f"runs from {lo:g} to {hi:g}, outside -90 to 90. Plot latitude on "
            "y, or set `ymin` and `ymax` within it."
        )
    return (lo + hi) / 2


def validate_stack_group_mode(bar_mode: str) -> None:
    """Raise when bars with a stack group meet a bar mode that has no slots."""

    if bar_mode != BAR_MODE.GROUP:
        raise ValueError(
            f"`stack_group` does not combine with `bar_mode={str(bar_mode)!r}`: it "
            "stacks series inside grouped bars. Use bar_mode='group', or leave "
            "`stack_group` unset."
        )
