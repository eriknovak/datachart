"""The public composition vocabulary.

Two constructors mirror the internal drawing seam: `Panel` overlays rendered
figures into one coordinate space, `Grid` arranges them in rows and columns.
`Annotate` adds text annotations to an already rendered figure on the same
seam, so they survive both compositions.

Methods:
    Panel(charts, title, xlabel, ylabel_left, ylabel_right, figsize, show_legend, legend, ..., emphasis_rule):
        Overlays rendered chart figures on a single plot with optional dual y-axes.
    Grid(charts, title, xlabel, ylabel, max_cols, figsize, sharex, sharey, show_legend, legend, ...):
        Arranges rendered chart figures in a grid; nested rows define the layout.
    Annotate(figure, texts):
        Returns a new figure with text annotations added to a rendered figure.

"""

import copy
import math
import warnings
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Union, Any

import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

from ..config import config
from ..constants import (
    ASPECT_RATIO,
    AXIS_SCALE,
    BAR_MODE,
    DATE_FORMAT,
    FIG_SIZE,
    SHOW_GRID,
    VALUE_FORMAT,
)
from ..typings import (
    EmphasisRuleAttrs,
    GridItemSettingAttrs,
    LegendSettingAttrs,
    PanelItemSettingAttrs,
    TextSettingAttrs,
)
from .figure import (
    _grid_from_dicts,
    _figure_grid_layout_impl,
    _render_subplot_panels,
    _apply_figure_labels,
)
from ._internal.config_helpers import (
    get_grid_style as _get_grid_style,
    get_legend_panel_settings as _get_legend_panel_settings,
)
from ._internal.chart_kinds import (
    CHART_KINDS as _CHART_KINDS,
    check_domains as _check_domains,
)
from ._internal.figures import DatachartFigure, new_figure as _new_figure
from ._internal.plot_engine import FIGURE_TEXT_KEYS as _FIGURE_TEXT_KEYS
from ._internal.layers import (
    Panel as _PanelSeam,
    LayerGroup as _LayerGroup,
    StackedAreaLayer as _StackedAreaLayer,
    TextLayer as _TextLayer,
    DRAW_ZORDER as _DRAW_ZORDER,
    draw_zorder_key as _draw_zorder_key,
    emphasis_rule_roles as _emphasis_rule_roles,
    theme_default as _theme_default,
    value_axis_grid as _value_axis_grid,
    value_axis_grid_only as _value_axis_grid_only,
    _rule_summary,
)
from ._internal.validate import (
    GRID_CHART_KEYS as _GRID_CHART_KEYS,
    validate_chart_dict as _validate_chart_dict,
    validate_emphasis_rule as _validate_emphasis_rule,
    validate_figure_text as _validate_figure_text,
    validate_legend_location as _validate_legend_location,
    validate_max_cols as _validate_max_cols,
    validate_panel_options as _validate_panel_options,
)

__all__ = ["Panel", "Grid", "Annotate"]


# a panel drawn as the whole figure leaves its title and lines to the figure
_FIGURE_LINES_OFF = dict.fromkeys(("title",) + _FIGURE_TEXT_KEYS)


def _extract_groups(figure: plt.Figure, index: int) -> Tuple[_PanelSeam, list]:
    """Pull the layer groups out of a figure's metadata transport.

    Args:
        figure: A figure created by a datachart chart function.
        index: The figure's position in the `charts` argument, for error messages.

    Returns:
        The figure's panel and its overlayable layer groups.

    Raises:
        ValueError: If the figure is missing or has invalid chart metadata.
    """
    if not hasattr(figure, "_chart_metadata"):
        raise ValueError(
            "Figure is missing chart metadata. "
            "This figure was likely not created by a datachart chart function."
        )

    metadata = figure._chart_metadata
    if metadata.get("type") is None:
        raise ValueError("Figure has invalid metadata: missing 'type'")
    if metadata.get("type") == "grid":
        raise ValueError(
            f"Figure at index {index} is a Grid figure; grid figures cannot be overlaid"
        )
    # an overlay figure is no front and has no row; it always overlays
    kind = _CHART_KINDS.get(metadata["type"])
    if kind is not None and not kind.overlayable:
        raise ValueError(
            f"Figure at index {index} is a {kind.label} figure; "
            f"{kind.label} figures cannot be overlaid. Use `Grid` instead."
        )
    panel = metadata.get("panel")
    if panel is None:
        raise ValueError("Figure has invalid metadata: missing 'panel'")

    groups, skipped = [], False
    for group in panel.groups:
        supported = [l for l in group.layers if l.overlayable]
        skipped = skipped or len(supported) < len(group.layers)
        if supported:
            groups.append(
                _LayerGroup(
                    supported,
                    palette=group.palette,
                    max_colors=group.max_colors,
                    num_bins=group.num_bins,
                    y_axis=group.y_axis,
                    z_order=group.z_order,
                    legend_label=group.legend_label,
                    emphasis=group.emphasis,
                    value_scale=group.value_scale,
                    category_scale=group.category_scale,
                    value_ticks_format=group.value_ticks_format,
                )
            )
    if not groups:
        raise ValueError(
            f"Figure at index {index} has no layers that can be overlaid; "
            f"'{metadata.get('type')}' figures cannot be overlaid. "
            "Use `Grid` instead."
        )
    # only a partial skip warns; a figure that keeps nothing raised above
    if skipped:
        warnings.warn(
            f"Chart at index {index} contains layers of type "
            f"'{metadata.get('type')}' that cannot be overlaid. Skipping them..."
        )
    return panel, groups


def _source_scales(source: _PanelSeam, group: _LayerGroup) -> Dict[str, Any]:
    """The scales a source figure's panel stamps on one of its groups, by role.

    A source panel's scale keys are literal, so its own orientation maps them
    back to roles; a nested panel's explicit ``scaley_right`` reaches only the
    groups it pinned to the secondary axis (ADR 0041).
    """

    s = source.settings
    horizontal = source.horizontal
    value_key = "scalex" if horizontal else "scaley"
    return {
        "category_scale": s.get("scaley" if horizontal else "scalex"),
        "value_scale": (
            s.get("scaley_right") if group.y_axis == "right" else s.get(value_key)
        ),
    }


def _source_category_format(source: _PanelSeam) -> Optional[str]:
    """A source figure's category-axis tick format.

    A source panel's tick-format keys are literal, so its own orientation
    maps them back to roles, like `_source_scales`. A composed panel lends the
    format of its own sources, never the one its caller gave it.
    """

    key = "xticks_format" if source.value_axis == "y" else "yticks_format"
    return source.settings.get(f"source_{key}", source.settings.get(key))


def _source_value_format(source: _PanelSeam) -> Optional[str]:
    """The value-axis tick format a source figure's panel stamps on its groups.

    None for a composed panel: its groups carry the formats of its own sources.
    """

    if source.settings.get("twin_axes"):
        return None
    return source.settings.get(f"{source.value_axis}ticks_format")


def _apply_emphasis_rule(groups: List[_LayerGroup], rule) -> List[_LayerGroup]:
    """The groups with the rule's role on each layer that carries none.

    One unit per layer that plots raw values, as on a series front; a layer
    with a role of its own — its figure's or its records' — keeps it. The
    layers are copied, so the source figures keep their own roles.
    """

    rule = _validate_emphasis_rule(rule, "mean")
    if rule is None:
        return groups
    groups = [copy.copy(group) for group in groups]
    units = []
    for group in groups:
        group.layers = list(group.layers)
        for i, layer in enumerate(group.layers):
            values = layer.value_data()
            if (
                values is None
                or group.layer_role(layer) is not None
                or any(role is not None for role in layer.record_roles)
            ):
                continue
            units.append((group, i, _rule_summary(values, rule[2], "value")))
    roles = _emphasis_rule_roles(rule, [value for _, _, value in units])
    for (group, i, _), role in zip(units, roles):
        group.layers[i] = copy.copy(group.layers[i])
        group.layers[i].emphasis = role
    return groups


def Panel(
    charts: List[Union[plt.Figure, PanelItemSettingAttrs]],
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel_left: Optional[str] = None,
    ylabel_right: Optional[str] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    auto_secondary_axis: Optional[float] = None,
    xmin: Optional[float] = None,
    xmax: Optional[float] = None,
    ymin: Optional[Union[int, float]] = None,
    ymax: Optional[Union[int, float]] = None,
    ymin_right: Optional[float] = None,
    ymax_right: Optional[float] = None,
    scalex: Optional[Union[AXIS_SCALE, str]] = None,
    scaley: Optional[Union[AXIS_SCALE, str]] = None,
    scaley_right: Optional[Union[AXIS_SCALE, str]] = None,
    xticks: Optional[List[Union[int, float, datetime]]] = None,
    xticklabels: Optional[List[str]] = None,
    xtickrotate: Optional[int] = None,
    yticks: Optional[List[Union[int, float]]] = None,
    yticklabels: Optional[List[str]] = None,
    ytickrotate: Optional[int] = None,
    xticks_format: Optional[Union[VALUE_FORMAT, DATE_FORMAT, str]] = None,
    yticks_format: Optional[Union[VALUE_FORMAT, DATE_FORMAT, str]] = None,
    bar_mode: Optional[Union[BAR_MODE, str]] = None,
    aspect_ratio: Optional[Union[ASPECT_RATIO, str]] = None,
    emphasis_rule: Optional[EmphasisRuleAttrs] = None,
) -> DatachartFigure:
    """Overlay rendered chart figures in one coordinate space.

    Combines different chart types (LineChart, BarChart, ScatterChart,
    Histogram, BoxPlot, SwarmPlot) on a single plot, drawn in the order
    provided. Two value axes (primary and secondary) are supported for
    handling different scales.

    A panel has an orientation, inferred from its figures: it is horizontal
    when every bar chart and histogram in it is horizontal, vertical otherwise.
    Mixing the two orientations raises ``ValueError``. The *value axis* carries
    the quantities — y in a vertical panel, x in a horizontal one — and the
    *category axis* is the other. The parameters keep their spelling but
    address the axis by role: ``ylabel_left``/``ylabel_right``, ``ymin``/``ymax``,
    ``ymin_right``/``ymax_right`` and ``scaley``/``scaley_right`` set the
    primary/secondary value axis, ``xlabel``, ``xmin``/``xmax`` and ``scalex``
    the category axis. In a horizontal panel
    the secondary value axis sits at the top, so ``"y_axis": "left"`` means the
    bottom axis and ``"right"`` the top one, and the legend suffixes become
    ``(B)``/``(T)``. Line and scatter figures follow the panel: in a horizontal
    panel their ``x`` runs along the category axis and their ``y`` along the
    value axis, so the same ``LineChart`` overlays vertical and horizontal bars.

    Each axis keeps the scale its figures were built with: a figure drawn
    with ``scaley="log"`` stays log in the panel, on whichever value axis it
    lands. A figure that set no scale takes the one its axis resolves to. The
    panel's own ``scalex``, ``scaley`` and ``scaley_right`` override that per
    axis; where two figures on one axis each set a different scale, the first
    one wins and the panel warns (``overlay_warn_scale_conflict`` in the
    config). The two value axes scale independently, so linear bars on the
    primary axis against a log line on the secondary one is one panel.

    Each axis keeps the ticks its figures were built with. The panel's own
    tick parameters override them per setting: the ``x`` ones on the category
    axis, the ``y`` ones on the primary value axis. The secondary value axis
    keeps its figures' ticks, unless ``yticks_format`` fits only that axis.

    Dates and numbers never share a value axis: "auto" figures of dates go to
    one side and figures of numbers to the other.

    Panel figures nest: ``Panel([Panel([f1, f2]), f3])`` is equivalent to
    ``Panel([f1, f2, f3])``, to any depth. A nested panel contributes its
    figures with their per-figure options, axis scales and ``bar_mode``
    intact, while the other panel-level settings (title, labels, limits, ticks, ...)
    always come from the outermost call. Dict options on a nested panel
    override its per-figure options only when explicitly given.

    Examples:
        >>> from datachart.charts import LineChart, BarChart
        >>> from datachart.utils import Panel
        >>>
        >>> bar_fig = BarChart(data=[{"label": "A", "y": 100}, {"label": "B", "y": 200}])
        >>> line_fig = LineChart(data=[{"x": 0, "y": 5}, {"x": 1, "y": 15}])
        >>>
        >>> # Bare figures: automatic axis assignment
        >>> combined = Panel([bar_fig, line_fig], title="Sales Analysis")
        >>>
        >>> # Panels nest: add a figure to an existing panel
        >>> extended = Panel([combined, line_fig])
        >>>
        >>> # Dicts carry per-figure options
        >>> combined = Panel(
        ...     [
        ...         {"figure": bar_fig, "y_axis": "left"},
        ...         {"figure": line_fig, "y_axis": "right"},
        ...     ],
        ...     ylabel_left="Count",
        ...     ylabel_right="Average",
        ...     show_legend=True,
        ... )
        >>>
        >>> # Each value axis scales on its own: linear bars, a log line
        >>> combined = Panel(
        ...     [
        ...         {"figure": bar_fig, "y_axis": "left"},
        ...         {"figure": line_fig, "y_axis": "right"},
        ...     ],
        ...     scaley_right="log",
        ... )
        >>>
        >>> # Round ticks on a log axis, over the figures' own
        >>> combined = Panel(
        ...     [LineChart(data=[{"x": 20, "y": 5}, {"x": 900, "y": 15}])],
        ...     scalex="log",
        ...     xticks=[20, 50, 100, 200, 500, 900],
        ... )
        >>>
        >>> # Horizontal bars make a horizontal panel: the line runs along the
        >>> # categories and "right" is the top value axis
        >>> hbar_fig = BarChart(
        ...     data=[{"label": "A", "y": 100}, {"label": "B", "y": 200}],
        ...     orientation="horizontal",
        ... )
        >>> combined = Panel(
        ...     [hbar_fig, {"figure": line_fig, "y_axis": "right"}],
        ...     xlabel="Category",
        ...     ylabel_left="Count",
        ...     ylabel_right="Average",
        ... )

    Args:
        charts: The figures to overlay. Each item is either a bare matplotlib
            Figure created by a datachart chart function — including another
            Panel figure, which flattens into this one — or a dict with a
            "figure" key plus optional per-figure options:
            - "y_axis": "left", "right", or "auto" (chart figures default to
              "auto"; a nested panel's figures keep their own assignment).
              "left"/"right" name the primary/secondary value axis — the
              bottom/top axis in a horizontal panel
            - "z_order": Integer for layering control (higher values on top)
            - "legend_label": Custom legend label (overrides chart subtitle)
            - "emphasis": "background" or "highlight" role for every layer of
              this figure. Background layers are muted (theme muted color,
              lowered alpha, behind the others) and left out of the legend
              unless `legend` sets `show_muted`; highlight layers come
              to the front among the data layers, with a slightly wider
              line, a thin outline or a soft halo unless every other layer
              is muted. A nested panel's figures keep their own roles.
        title: Title for the combined chart.
        description: Quieter text under the title, for the measure and
            unit, wrapped to the width the layout gives the plot; it takes
            the title's place when there is no title.
        caption: One quiet line at the foot of the figure, for the source
            and notes.
        xlabel: Label for the category axis.
        ylabel_left: Label for the primary value axis.
        ylabel_right: Label for the secondary value axis (if using dual axes).
        figsize: Size of the figure (width, height) in inches.
        show_legend: Whether to show the legend.
        legend: The per-figure legend setting: title, location, column count,
            alignment and `show_muted`; each field falls back to the theme.
            Its `show_muted` decides for every composed figure, and lists
            muted series last. See
            [`LegendSettingAttrs`][datachart.typings.LegendSettingAttrs].
        show_grid: Which grid lines to show ("x", "y", "both", or None);
            `False` draws none. These name the matplotlib axes literally.
        auto_secondary_axis: Threshold ratio for automatic secondary axis creation.
            Default is taken from config (overlay_auto_threshold, default 3.0).
        xmin: Minimum value for the category-axis limits.
        xmax: Maximum value for the category-axis limits.
        ymin: Minimum value for the primary value-axis limits.
        ymax: Maximum value for the primary value-axis limits.
        ymin_right: Minimum value for the secondary value-axis limits.
        ymax_right: Maximum value for the secondary value-axis limits.
        scalex: The category-axis scale ("linear", "log", "symlog", "asinh").
            Default: the scale of the first figure that was built with one.
                See [`AXIS_SCALE`][datachart.constants.AXIS_SCALE].
        scaley: The primary value-axis scale. Default: the scale of the first
            figure on that axis that was built with one.
        scaley_right: The secondary value-axis scale. Default: the scale of
            the first figure on that axis that was built with one. Inert on a
            polar panel, which has no secondary axis.
        xticks: The category-axis tick positions. Default: the ticks of the
            figures. New positions drop the figures' own tick labels. Bars,
            boxes and other labelled categories place their own ticks, so
            positions are rejected there.
        xticklabels: The category-axis tick labels, one per tick. On labelled
            categories they replace the names, in the order drawn.
        xtickrotate: The rotation of the category-axis tick labels, in degrees.
        yticks: The primary value-axis tick positions. Default: the ticks of
            the figures on that axis.
        yticklabels: The primary value-axis tick labels, one per tick.
        ytickrotate: The rotation of the primary value-axis tick labels, in
            degrees.
        xticks_format: The category-axis tick format: a value format, or a
            date format on a date axis. Default: the format of the first figure
            that was built with one. See
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT] and
            [`DATE_FORMAT`][datachart.constants.DATE_FORMAT].
        yticks_format: The value-axis tick format, as `xticks_format`. It lands
            on the primary value axis, or on the secondary one when only that
            axis holds what it formats: dates or numbers. Beside dates, a `%d`
            style string is a date format; format numbers with `"{x:.1f}"`.
            Default: on each value axis, the format of the first figure on it
            that was built with one.
        bar_mode: How bar and histogram series share the axis: "group" (side-by-side
            bars; histograms overlay), "stack" (stacked), or "overlay" (overlapping).
            Default: the mode of the first figure that was built with one, then
            the config (overlay_bar_mode, default "group"). Lollipop bar
            figures take no "stack" mode, and figures built with a
            `stack_group` take only "group", where bars of one stack group
            stack across figures. See
            [`BAR_MODE`][datachart.constants.BAR_MODE].
        aspect_ratio: The aspect ratio of the axes box; `"geographic"` keeps a
            map of longitude against latitude at true proportions. Default:
            `"auto"`. See [`ASPECT_RATIO`][datachart.constants.ASPECT_RATIO].
        emphasis_rule: A rule that highlights the composed series matching it
            and mutes the rest: `{"above": v}` or `{"below": v}` (strict),
            `{"between": (lo, hi)}` (inclusive), `{"top": n}` or `{"bottom": n}`,
            read against a summary of each series' own value-axis values, chosen
            by `by`: `"mean"` (default), `"median"`, `"min"`, `"max"`, or `"sum"`.
            A figure's `"emphasis"` role or a role its records carry wins, and a
            count ranks across every composed series. See
            [`EmphasisRuleAttrs`][datachart.typings.EmphasisRuleAttrs].

    Returns:
        A matplotlib Figure containing the overlaid charts.

    Raises:
        ValueError: If charts is empty, an item is not a figure or a valid dict
            (an unknown key, a `y_axis` other than "left", "right" or "auto",
            a non-integer `z_order`), the legend location is unknown, a figure
            cannot be overlaid (missing metadata, Grid figure), the figures
            mix horizontal and vertical orientations, the panel stacks a
            lollipop bar figure, a figure built with a `stack_group` meets the
            "stack" or "overlay" bar mode, `xticks` is given where the
            figures have labelled categories, or a `y_axis` puts dates and
            numbers on one value axis.
        TypeError: If `description` or `caption` is not a string.
    """
    _check_domains(locals(), {"scaley_right": AXIS_SCALE})
    description = _validate_figure_text("description", description)
    caption = _validate_figure_text("caption", caption)
    _validate_legend_location(legend)
    items = []
    for i, item in enumerate(charts):
        if isinstance(item, plt.Figure):
            items.append({"figure": item})
        elif isinstance(item, dict):
            _validate_panel_options(item, i)
            _check_domains(item, {})
            items.append(item)
        else:
            raise ValueError(f"Item at index {i} is not a matplotlib Figure or a dict")

    if not items:
        raise ValueError("At least one chart is required")

    if auto_secondary_axis is None:
        auto_secondary_axis = config.get("overlay_auto_threshold", 3.0)
    theme_grid = show_grid is None
    show_grid = _theme_default(None, {"show_grid": show_grid}, "show_grid")
    if figsize is None:
        figsize = FIG_SIZE.DEFAULT

    # collect the layer groups from every source figure, tagged with prefs
    groups = []
    for i, chart_config in enumerate(items):
        source, extracted = _extract_groups(chart_config["figure"], i)
        for group in extracted:
            # None leaves the group's own pref (from a nested panel) in place
            groups.append(
                group.with_prefs(
                    y_axis=chart_config.get("y_axis", None),
                    z_order=chart_config.get("z_order", None),
                    legend_label=chart_config.get("legend_label", None),
                    emphasis=chart_config.get("emphasis", None),
                    value_ticks_format=_source_value_format(source),
                    **_source_scales(source, group),
                )
            )

    groups = _apply_emphasis_rule(groups, emphasis_rule)

    sources = [item["figure"]._chart_metadata["panel"] for item in items]
    source_settings = [source.settings for source in sources]
    # the first source figure that set a bar mode of its own lends it to this
    # panel, which lends it on in turn; the caller's own `bar_mode` wins
    source_bar_mode = next(
        (s.get("source_bar_mode") for s in source_settings if s.get("source_bar_mode")),
        None,
    )
    chosen_bar_mode = bar_mode or source_bar_mode
    bar_mode = chosen_bar_mode or config.get("overlay_bar_mode", "group")

    # the panel takes literal x/y keys; the orientation (raises on a mix) maps
    # them, and the projection (also raising on a mix) picks the axes kind
    probe = _PanelSeam(groups)
    projection = probe.projection
    if xticks is not None and probe.category_index(probe.layers):
        raise ValueError(
            "`xticks` sets positions on the category axis, but the figures' "
            "categories place those ticks. Use `xticklabels` to rename them."
        )
    if theme_grid and any(l.grid_on_value_axis for l in probe.layers):
        show_grid = _value_axis_grid(show_grid, probe.horizontal)
    if theme_grid and any(l.category_gridless for l in probe.layers):
        show_grid = _value_axis_grid_only(show_grid, probe.horizontal)
    if probe.horizontal:
        xlabel, ylabel_left = ylabel_left, xlabel
        xmin, xmax, ymin, ymax = ymin, ymax, xmin, xmax
        scalex, scaley = scaley, scalex
        xticks, yticks = yticks, xticks
        xticklabels, yticklabels = yticklabels, xticklabels
        xtickrotate, ytickrotate = ytickrotate, xtickrotate
        xticks_format, yticks_format = yticks_format, xticks_format

    # panel-level settings are resolved against the config here, at build time
    panel_settings = {
        "furniture": _PanelSeam.snapshot_furniture(),
        "twin_axes": True,
        "auto_threshold": auto_secondary_axis,
        "warn_scale_groups": config.get("overlay_warn_scale_groups", True),
        "warn_thin_bars": config.get("overlay_warn_thin_bars", True),
        "warn_scale_conflict": config.get("overlay_warn_scale_conflict", True),
        "bar_mode": bar_mode,
        # never the config floor: that is not a mode anyone chose
        "source_bar_mode": chosen_bar_mode,
        "bar_ticks": "group",
        "bar_width": config.get("plot_bar_width", 0.8),
        "bar_overlay_alpha": config.get("overlay_bar_alpha", 0.7),
        "hist_overlay_alpha": config.get("overlay_hist_alpha", 0.6),
        "zorder_defaults": {
            "bar": config.get("overlay_default_zorder_bar", 1),
            "line": config.get("overlay_default_zorder_line", 2),
            "scatter": config.get("overlay_default_zorder_scatter", 2),
            "histogram": config.get("overlay_default_zorder_hist", 1),
            # a filled surface is background, contour lines draw with lines
            "surface": 1,
            "contour": 2,
            # an image or basemap takes its position's rung, whatever the order
            **{_draw_zorder_key(p): z for p, z in _DRAW_ZORDER.items()},
        },
        "show_grid": show_grid,
        # the caller's own value, unresolved: a polar panel draws only the
        # set it names (ADR 0015)
        "show_grid_explicit": not theme_grid,
        "grid_style": _get_grid_style({}),
        "hatch_cycle": config.get("plot_hatch_cycle"),
        "linestyle_cycle": config.get("plot_linestyle_cycle"),
        "marker_cycle": config.get("plot_marker_cycle"),
        "show_legend": show_legend,
        "legend_mode": "combined",
        **_get_legend_panel_settings(legend),
        "title": title,
        "description": description,
        "caption": caption,
        "xlabel": xlabel,
        "ylabel": ylabel_left,
        "ylabel_right": ylabel_right,
        "label_styles": _PanelSeam.snapshot_label_styles(),
        "xmin": xmin,
        "xmax": xmax,
        "ymin": ymin,
        "ymax": ymax,
        "ymin_right": ymin_right,
        "ymax_right": ymax_right,
        "scalex": scalex,
        "scaley": scaley,
        "scaley_right": scaley_right,
        "xticks": xticks,
        "xticklabels": xticklabels,
        "xtickrotate": xtickrotate,
        "yticks": yticks,
        "yticklabels": yticklabels,
        "ytickrotate": ytickrotate,
        "aspect_ratio": aspect_ratio,
    }

    # the x-axis hugs the data only when every source figure hugs it too
    panel_settings["tighten_xlim"] = all(s.get("tighten_xlim") for s in source_settings)
    # the category axis takes its first source's tick format, kept apart from the
    # caller's own so nesting lends on only the former; a value axis reads its
    # figures' formats from their groups
    panel_settings["xticks_format"] = xticks_format
    panel_settings["yticks_format"] = yticks_format
    key = "xticks_format" if probe.value_axis == "y" else "yticks_format"
    source_formats = (_source_category_format(source) for source in sources)
    source_format = next((f for f in source_formats if f is not None), None)
    panel_settings[f"source_{key}"] = source_format
    if panel_settings[key] is None:
        panel_settings[key] = source_format
    # the first stacked source figure's baseline wins, like bar_mode (ADR 0025)
    panel_settings["baseline"] = next(
        (
            s.get("baseline")
            for s, item in zip(source_settings, items)
            if any(
                isinstance(l, _StackedAreaLayer)
                for l in item["figure"]._chart_metadata["panel"].layers
            )
        ),
        None,
    )

    if projection == "polar":
        # the merged panel keeps the first source figure's radial furniture
        for key in (
            "start_angle",
            "direction",
            "inner_radius",
            "show_border",
            "show_values",
            "show_tip_labels",
            "value_format",
            "tip_value_style",
        ):
            panel_settings[key] = source_settings[0].get(key)

    panel = _PanelSeam(groups, panel_settings)

    fig = _new_figure(figsize=figsize)
    ax = fig.subplots(
        subplot_kw={"projection": "polar"} if projection == "polar" else None
    )
    # the panel title and text lines render on the figure when the panel is it
    panel.settings = {**panel_settings, **_FIGURE_LINES_OFF}
    panel.render(ax)
    panel.settings = panel_settings
    _apply_figure_labels(fig, title, None, None, [ax], panel_settings)

    fig._chart_metadata = {
        "type": "overlay",
        "panel": panel,
    }

    return fig


def Annotate(
    figure: plt.Figure,
    texts: Union[TextSettingAttrs, List[TextSettingAttrs]],
) -> DatachartFigure:
    """Add text annotations to an already rendered figure.

    Returns a new figure with the annotations riding the figure's chart
    metadata, styled by the current theme at call time — so they follow
    themes and survive `Panel` and `Grid` composition. The source figure and
    its charts are never modified.

    Works on chart figures (including polar ones), `Panel` output, and
    multi-subplot figures (`subplots=True`). On a multi-subplot figure every
    text names its target with a 0-based `subplot` index in render order; the
    figure is redrawn with the same subplot layout — each subplot scales on
    its own, without the source's `sharex`/`sharey`, which a `Grid` cell of
    the result restores — and the texts ride the per-subplot panels only, so they show in `Grid`
    cells but not in a `Panel` overlay of the figure. Grid figures are
    rejected — annotate the sources before composing.

    Examples:
        >>> from datachart.charts import LineChart
        >>> from datachart.utils import Annotate
        >>>
        >>> figure = LineChart(data=[{"x": i, "y": i**2} for i in range(10)])
        >>> annotated = Annotate(
        ...     figure,
        ...     texts={
        ...         "text": "growth accelerates",
        ...         "x": 4,
        ...         "y": 60,
        ...         "target": (7, 49),
        ...     },
        ... )
        >>>
        >>> # a multi-subplot figure: each text names its subplot
        >>> series = [[{"x": i, "y": k * i} for i in range(10)] for k in (1, 2, 3)]
        >>> annotated = Annotate(
        ...     LineChart(data=series, subplots=True),
        ...     texts={"text": "steepest", "x": 2, "y": 20, "subplot": 2},
        ... )

    Args:
        figure: A figure created by a datachart chart function or `Panel`.
        texts: The text annotation(s) to add. Each annotation places `text`
            at (`x`, `y`) — data coordinates by default, axes fractions with
            `"coords": "axes"` — draws a connector to the optional `target`
            data point, and takes a per-text `style` override. On a
            multi-subplot figure each one also names its `subplot` index.

    Returns:
        A new matplotlib Figure with the annotations added.

    Raises:
        ValueError: If the figure has no chart metadata or is a Grid figure;
            if a text names a `subplot` on a single-panel figure; if, on a
            multi-subplot figure, a text names no `subplot` or one out of
            range.
    """
    metadata = getattr(figure, "_chart_metadata", None)
    if metadata is None or metadata.get("type") is None:
        raise ValueError(
            "Figure is missing chart metadata. "
            "This figure was likely not created by a datachart chart function."
        )
    if metadata.get("type") == "grid":
        raise ValueError(
            "Grid figures cannot be annotated; annotate the source figures "
            "before composing them with Grid."
        )
    panel = metadata.get("panel")
    if panel is None:
        raise ValueError("Figure has invalid metadata: missing 'panel'")

    texts = texts if isinstance(texts, list) else [texts]
    if metadata.get("panels") is not None:
        return _annotate_subplots(figure, metadata, texts)

    for i, text in enumerate(texts):
        if text.get("subplot") is not None:
            raise ValueError(
                f"Text at index {i} names a `subplot`, but the figure has a "
                "single coordinate space; `subplot` targets the subplots of a "
                "figure drawn with `subplots=True`."
            )

    # existing groups are shared, never mutated: the chart-hash -> color
    # invariant holds, and the carrier claims no color-cycle slot (ADR 0018)
    new_panel = _with_text_carrier(panel, texts)

    fig = _new_figure(figsize=tuple(figure.get_size_inches()))
    ax = fig.subplots(
        subplot_kw=(
            {"projection": "polar"} if new_panel.projection == "polar" else None
        )
    )
    # the panel title and text lines render on the figure when the panel is it
    title = panel.settings.get("title")
    new_panel.settings = {**panel.settings, **_FIGURE_LINES_OFF}
    new_panel.render(ax)
    new_panel.settings = panel.settings
    _apply_figure_labels(fig, title, None, None, [ax], panel.settings)

    fig._chart_metadata = {
        "type": metadata["type"],
        "panel": new_panel,
    }

    return fig


def _with_text_carrier(panel: _PanelSeam, texts: List[TextSettingAttrs]) -> _PanelSeam:
    """A new panel: `panel`'s groups plus one carrier group holding `texts`."""
    carrier = _LayerGroup([_TextLayer(texts)], max_colors=0)
    return _PanelSeam(panel.groups + [carrier], panel.settings)


def _annotate_subplots(
    figure: plt.Figure, metadata: Dict[str, Any], texts: List[TextSettingAttrs]
) -> plt.Figure:
    """Redraw a multi-subplot figure with each text on its `subplot` panel.

    Only the targeted per-subplot panels gain a carrier; the combined
    composition panel that `Panel` consumes stays as it is (#125).
    """
    subplot_panels = metadata["panels"]
    count = len(subplot_panels)
    by_subplot: Dict[int, List[TextSettingAttrs]] = {}
    for i, text in enumerate(texts):
        index = text.get("subplot")
        if index is None:
            raise ValueError(
                f"Text at index {i} names no `subplot`: on a multi-subplot "
                "figure every text must name the 0-based index of the subplot "
                "it lands in."
            )
        if isinstance(index, bool) or not isinstance(index, int):
            raise ValueError(
                f"Text at index {i} has `subplot` {index!r}; it must be an "
                "integer index."
            )
        if not 0 <= index < count:
            raise ValueError(
                f"Text at index {i} has `subplot` {index}, out of range for "
                f"a figure with {count} subplots (0 to {count - 1})."
            )
        by_subplot.setdefault(index, []).append(text)

    new_panels = [
        _with_text_carrier(p, by_subplot[i]) if i in by_subplot else p
        for i, p in enumerate(subplot_panels)
    ]
    shape = metadata["shape"]

    fig = _new_figure(figsize=tuple(figure.get_size_inches()))
    axes = _render_subplot_panels(fig, new_panels, shape, GridSpec(1, 1, figure=fig)[0])
    _apply_figure_labels(
        fig,
        figure.get_suptitle(),
        figure.get_supxlabel(),
        figure.get_supylabel(),
        axes,
        metadata["panel"].settings,
    )

    fig._chart_metadata = {**metadata, "panels": new_panels}
    return fig


def _grid_from_rows(
    rows: List[List[Optional[plt.Figure]]],
    *,
    title: Optional[str],
    xlabel: Optional[str],
    ylabel: Optional[str],
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]],
    **furniture: Any,
) -> plt.Figure:
    """Turn nested rows into layout specs: colspans via the LCM of row lengths."""
    widths = []
    for r, row in enumerate(rows):
        if len(row) == 0:
            raise ValueError(f"Row {r} is empty")
        widths.append(len(row))
    total = math.lcm(*widths)

    figures = []
    specs = []
    for r, row in enumerate(rows):
        span = total // len(row)
        for c, cell in enumerate(row):
            if cell is None:
                continue
            if not isinstance(cell, plt.Figure):
                raise ValueError(
                    f"Cell ({r}, {c}) is not a matplotlib Figure: in nested rows "
                    "the layout comes from position; use the flat form with "
                    "'layout_spec' dicts for custom placement"
                )
            figures.append(cell)
            specs.append({"row": r, "col": c * span, "rowspan": 1, "colspan": span})

    if not figures:
        raise ValueError("At least one chart is required")

    # scale by visual columns, not the LCM grid width
    if figsize is None:
        base = figures[0].get_size_inches()
        figsize = (base[0] * max(widths), base[1] * len(rows))

    return _figure_grid_layout_impl(
        figures=figures,
        title=title,
        xlabel=xlabel,
        ylabel=ylabel,
        layout_specs=specs,
        figsize=figsize,
        **furniture,
    )


def Grid(
    charts: Union[
        List[Union[plt.Figure, GridItemSettingAttrs]],
        List[List[Optional[plt.Figure]]],
    ],
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    max_cols: Optional[int] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    sharex: Optional[bool] = None,
    sharey: Optional[bool] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    xmin: Optional[float] = None,
    xmax: Optional[float] = None,
    ymin: Optional[Union[int, float]] = None,
    ymax: Optional[Union[int, float]] = None,
    aspect_ratio: Optional[Union[ASPECT_RATIO, str]] = None,
    scalex: Optional[Union[AXIS_SCALE, str]] = None,
    scaley: Optional[Union[AXIS_SCALE, str]] = None,
) -> DatachartFigure:
    """Arrange rendered chart figures in a grid.

    Each figure's chart is redrawn into its grid cell. Nested rows define the
    layout directly: every inner list is one grid row, and a shorter row's
    cells stretch to fill the width. A flat list uses an automatic uniform
    grid governed by `max_cols`, with a `layout_spec` escape hatch for
    irregular grids (rowspans).

    Grids nest: a Grid figure placed in a cell occupies exactly that cell and
    rebuilds its internal layout inside it, to any depth. The nested grid
    keeps its own title (a heading spanning its subgrid) and its own
    sharex/sharey among its own cells; the outer grid's sharex/sharey applies
    only to its top-level cells. Panel figures also nest in a cell; the
    reverse — a Grid figure inside a Panel — stays an error.

    The grid's title, axis labels and legend are drawn once for the whole
    figure. Its limits, scales, `show_grid` and `aspect_ratio` apply to every
    cell, nested grids included; one left unset keeps what each cell's chart
    was built with.

    Series that share a label (their chart's `subtitle`, or the
    `legend_label` of a single-series figure in a `Panel`) draw in one colour
    across every cell, nested grids and subplot figures included. The first cell that shows a label
    decides its colour: a colour set in that chart's style, else the next
    palette colour. A series with a colour set in its own chart's style
    keeps that colour in every cell. Unlabelled series keep the colours their
    chart draws alone, and muted series keep the muted colour.

    Examples:
        >>> from datachart.charts import LineChart, BarChart, ScatterChart
        >>> from datachart.utils import Grid
        >>>
        >>> fig1 = LineChart(data=[{"x": i, "y": i**2} for i in range(10)], title="Line")
        >>> fig2 = BarChart(data=[{"label": "A", "y": 10}, {"label": "B", "y": 20}], title="Bar")
        >>> fig3 = ScatterChart(data=[{"x": i, "y": i * 2} for i in range(10)], title="Scatter")
        >>>
        >>> # Nested rows are the layout: fig1 spans the full top row
        >>> combined = Grid([[fig1], [fig2, fig3]], title="Dashboard")
        >>>
        >>> # None leaves a blank cell
        >>> combined = Grid([[fig1, fig2], [fig3, None]])
        >>>
        >>> # Flat list: automatic uniform grid
        >>> combined = Grid([fig1, fig2, fig3], max_cols=2)
        >>>
        >>> # Grids nest: a grid figure occupies one cell of the outer grid
        >>> inner = Grid([[fig1, fig2], [fig3]], title="Inner")
        >>> combined = Grid([inner, fig1], title="Outer")
        >>>
        >>> # Nested rows can hold grid (and Panel) figures too
        >>> combined = Grid([[inner, fig1], [fig2]])
        >>>
        >>> # Flat list with the layout_spec escape hatch (rowspans)
        >>> combined = Grid(
        ...     [
        ...         {"figure": fig1, "layout_spec": {"row": 0, "col": 0, "rowspan": 2, "colspan": 1}},
        ...         {"figure": fig2, "layout_spec": {"row": 0, "col": 1, "rowspan": 1, "colspan": 1}},
        ...         {"figure": fig3, "layout_spec": {"row": 1, "col": 1, "rowspan": 1, "colspan": 1}},
        ...     ]
        ... )

    Args:
        charts: Either nested rows — each inner list is one grid row of bare
            matplotlib Figures (or None for a blank cell) — or a flat list
            whose items are bare figures or dicts with a "figure" key and an
            optional "layout_spec" dict ('row', 'col', 'rowspan', 'colspan').
            Nested rows and layout_spec cannot be mixed.
        title: Optional title for the combined figure.
        description: Quieter text under the grid title, for the measure and
            unit, wrapped to the width the layout gives the plot. A nested grid
            keeps its own under its heading.
        caption: One quiet line at the foot of the grid, below the x label,
            for the source and notes. A nested grid keeps its own under
            its footer.
        xlabel: Optional x-axis label for the whole grid, drawn once below
            every cell. A nested grid keeps its own as a footer of its cell.
        ylabel: Optional y-axis label for the whole grid, drawn once to the
            left of every cell. A nested grid keeps its own beside its cell.
        max_cols: Maximum number of columns for the flat-list automatic grid.
            Default: 4.
        figsize: Size of the combined figure (width, height) in inches.
            If None, calculated from the first figure's size.
        sharex: Whether to share the x-axis across all subplots.
        sharey: Whether to share the y-axis across all subplots.
        show_legend: Whether to show one legend for the whole grid. It
            gathers the entries of every top-level cell and lists each label
            once, in order of first appearance. A cell's own legend stays.
        legend: The per-figure legend setting: title, location, column count,
            alignment and `show_muted`; each field falls back to the theme. The location
            picks the grid edge the legend sits on: an outside location its
            edge, `"upper center"` the top, `"lower center"` the bottom,
            `"center left"` the left, and any other the right. A set
            `show_muted` decides for every cell; unset, each cell keeps its
            own. In the grid legend a label drawn unmuted in any cell keys in
            its color, and labels muted in every cell come last. See
            [`LegendSettingAttrs`][datachart.typings.LegendSettingAttrs].
        show_grid: Which grid lines every cell shows (e.g., "both", "x", "y");
            `False` draws none. Default: each cell's own.
        xmin: Minimum value for the x-axis limits of every cell.
        xmax: Maximum value for the x-axis limits of every cell.
        ymin: Minimum value for the y-axis limits of every cell.
        ymax: Maximum value for the y-axis limits of every cell.
        aspect_ratio: The aspect ratio of every cell's axes box; `"geographic"`
            keeps a map of longitude against latitude at true proportions.
            Default: each cell's own. See
            [`ASPECT_RATIO`][datachart.constants.ASPECT_RATIO].
        scalex: The x-axis scale of every cell ("linear", "log", "symlog",
            "asinh"). Default: each cell's own.
        scaley: The y-axis scale of every cell. Default: each cell's own.

    Returns:
        A new matplotlib Figure containing all charts in a grid layout.

    Raises:
        ValueError: If charts is empty, rows are mixed with flat items, a cell
            is invalid, two `layout_spec` cells overlap, `max_cols` is not a
            positive integer, the legend location is unknown, a figure
            cannot be composed (missing metadata), a log scale meets a
            non-positive value, or cells that share an axis give it dates and
            numbers.
        TypeError: If `description` or `caption` is not a string.
    """
    _check_domains(locals(), {})
    description = _validate_figure_text("description", description)
    caption = _validate_figure_text("caption", caption)
    _validate_max_cols(max_cols)
    _validate_legend_location(legend)
    if not charts:
        raise ValueError("At least one chart is required")
    furniture = {
        "description": description,
        "caption": caption,
        "sharex": sharex,
        "sharey": sharey,
        "show_legend": show_legend,
        "legend": legend,
        "show_grid": show_grid,
        "xmin": xmin,
        "xmax": xmax,
        "ymin": ymin,
        "ymax": ymax,
        "aspect_ratio": aspect_ratio,
        "scalex": scalex,
        "scaley": scaley,
    }

    if any(isinstance(item, (list, tuple)) for item in charts):
        if not all(isinstance(item, (list, tuple)) for item in charts):
            raise ValueError(
                "Grid items cannot mix nested rows with flat entries: "
                "use all nested rows or a flat list"
            )
        return _grid_from_rows(
            list(map(list, charts)),
            title=title,
            xlabel=xlabel,
            ylabel=ylabel,
            figsize=figsize,
            **furniture,
        )

    items = []
    for i, item in enumerate(charts):
        if isinstance(item, plt.Figure):
            items.append({"figure": item})
        elif isinstance(item, dict):
            _validate_chart_dict(item, i, _GRID_CHART_KEYS)
            items.append(item)
        else:
            raise ValueError(f"Item at index {i} is not a matplotlib Figure or a dict")

    return _grid_from_dicts(
        items,
        title=title,
        xlabel=xlabel,
        ylabel=ylabel,
        max_cols=max_cols,
        figsize=figsize,
        **furniture,
    )
