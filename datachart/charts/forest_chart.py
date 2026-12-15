from typing import Dict, List, Optional, Tuple, Union


from ..utils._internal.plot_engine import render
from ..utils._internal.figures import DatachartFigure
from ..typings import (
    DLineSettingAttrs,
    EmphasisRuleAttrs,
    ForestRecordAttrs,
    ForestStyleAttrs,
    HLineSettingAttrs,
    HSpanSettingAttrs,
    LegendSettingAttrs,
    TextSettingAttrs,
    VLineSettingAttrs,
    VSpanSettingAttrs,
)
from ..constants import (
    AXIS_SCALE,
    EMPHASIS,
    FIG_SIZE,
    LINE_MARKER,
    ORIENTATION,
    SHOW_GRID,
    SORT,
    VALUE_FORMAT,
)

# ================================================
# Main Chart Definition
# ================================================


def ForestChart(
    data: Union[List[ForestRecordAttrs], List[List[ForestRecordAttrs]]],
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    subtitle: Optional[Union[str, List[Optional[str]]]] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    xmin: Optional[Union[int, float]] = None,
    xmax: Optional[Union[int, float]] = None,
    ymin: Optional[Union[int, float]] = None,
    ymax: Optional[Union[int, float]] = None,
    orientation: Optional[Union[ORIENTATION, str]] = None,
    scaley: Optional[Union[AXIS_SCALE, str]] = None,
    subplots: Optional[bool] = None,
    max_cols: Optional[int] = None,
    sharex: Optional[bool] = None,
    sharey: Optional[bool] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    show_values: Optional[bool] = None,
    values_title: Optional[str] = None,
    value_format: Optional[Union[VALUE_FORMAT, str]] = None,
    sort: Optional[Union[SORT, str]] = None,
    marker: Optional[Union[LINE_MARKER, str]] = None,
    emphasis: Optional[Union[EMPHASIS, str, List[Optional[str]]]] = None,
    emphasis_rule: Optional[EmphasisRuleAttrs] = None,
    style: Optional[Union[ForestStyleAttrs, List[Optional[ForestStyleAttrs]]]] = None,
    group_style: Optional[Dict[str, ForestStyleAttrs]] = None,
    xtickrotate: Optional[Union[int, List[Optional[int]]]] = None,
    ytickrotate: Optional[Union[int, List[Optional[int]]]] = None,
    vlines: Optional[
        Union[
            VLineSettingAttrs,
            List[VLineSettingAttrs],
            List[Union[VLineSettingAttrs, List[VLineSettingAttrs], None]],
        ]
    ] = None,
    hlines: Optional[
        Union[
            HLineSettingAttrs,
            List[HLineSettingAttrs],
            List[Union[HLineSettingAttrs, List[HLineSettingAttrs], None]],
        ]
    ] = None,
    dlines: Optional[
        Union[
            DLineSettingAttrs,
            List[DLineSettingAttrs],
            List[Union[DLineSettingAttrs, List[DLineSettingAttrs], None]],
        ]
    ] = None,
    vspans: Optional[
        Union[
            VSpanSettingAttrs,
            List[VSpanSettingAttrs],
            List[Union[VSpanSettingAttrs, List[VSpanSettingAttrs], None]],
        ]
    ] = None,
    hspans: Optional[
        Union[
            HSpanSettingAttrs,
            List[HSpanSettingAttrs],
            List[Union[HSpanSettingAttrs, List[HSpanSettingAttrs], None]],
        ]
    ] = None,
    texts: Optional[
        Union[
            TextSettingAttrs,
            List[TextSettingAttrs],
            List[Union[TextSettingAttrs, List[TextSettingAttrs], None]],
        ]
    ] = None,
    label: Optional[Union[str, List[Optional[str]]]] = None,
    estimate: Optional[Union[str, List[Optional[str]]]] = None,
    low: Optional[Union[str, List[Optional[str]]]] = None,
    high: Optional[Union[str, List[Optional[str]]]] = None,
    group: Optional[Union[str, List[Optional[str]]]] = None,
    text: Optional[Union[str, List[Optional[str]]]] = None,
) -> DatachartFigure:
    """Creates the forest chart.

    A forest chart compares point estimates with their intervals across named
    rows: a marker at each `estimate` and a line from its `low` to its `high`
    bound, judged against a reference band or line. Intervals may be
    asymmetric; they are given as bounds, never as distances. Use it for
    confidence intervals of effects, differences between models, or any
    estimate whose uncertainty matters as much as its value.

    Rows read top to bottom in input order, or sorted by estimate within each
    group. Records with a `group` draw as blocks in first-seen group order,
    each under a bold header row naming the group, with the row names
    indented beneath it and a thin rule between blocks. Every row shares one
    color: a group takes its own only through `group_style`. `show_values`
    prints a value column past the far side of the frame, one cell per row:
    the estimate and its `[low, high]` bracket in `value_format`, or the
    record's `text`. A record without an estimate keeps its row, draws no
    mark, and its cell reads `n/a`; an interval past the axis limit ends in
    an arrowhead at the frame.

    An equivalence margin is a reference band (`vspans`, or `hspans` when
    vertical) and a zero line a reference line (`vlines` or `hlines`); the
    marks draw above both. The rows sit on the category index the dumbbell
    chart and the box plot share, so the chart composes with them in `Panel`,
    and in `Grid`.

    Examples:
        >>> from datachart.charts import ForestChart
        >>> figure = ForestChart(
        ...     data=[
        ...         {"label": "SSJ500k NER", "estimate": -1.2, "low": -3.4,
        ...          "high": 0.9, "group": "Named entities"},
        ...         {"label": "SloREL", "estimate": -6.1, "low": -9.8,
        ...          "high": -2.5, "group": "Relations"},
        ...     ],
        ...     xlabel="Local model minus Claude (F1 points)",
        ...     vspans={"xmin": -5, "xmax": 5, "label": "Equivalence margin (±5)"},
        ...     vlines={"x": 0},
        ...     show_legend=True,
        ...     show_values=True,
        ...     values_title="Difference [95% CI]",
        ...     value_format="{x:.1f}",
        ... )

    Args:
        data: The records of the chart: a list of `{label, estimate, low, high}` dicts
            with optional `group`, `text` and `emphasis` keys. `label` names the row and
            is unique within the list; `low <= estimate <= high`. A list of such lists
            overlays several charts, or draws one per subplot with `subplots`. See
            [`ForestRecordAttrs`][datachart.typings.ForestRecordAttrs].
        title: The title of the chart.
        description: Quieter text under the title, for the measure and
            unit, wrapped to the width the layout gives the plot; it takes
            the title's place when there is no title.
        caption: One quiet line at the foot of the figure, for the source
            and notes.
        xlabel: The label of the horizontal axis.
        ylabel: The label of the vertical axis.
        subtitle: The subtitle of each chart; the legend label of an overlaid
            chart.
        figsize: The size of the figure as (width, height) in inches. See
            [`FIG_SIZE`][datachart.constants.FIG_SIZE].
        xmin: The minimum value of the x-axis.
        xmax: The maximum value of the x-axis.
        ymin: The minimum value of the y-axis.
        ymax: The maximum value of the y-axis.
        orientation: Which axis the estimates run along: "horizontal" (default,
            one row per record, the first at the top) or "vertical" (one
            column per record). See [`ORIENTATION`][datachart.constants.ORIENTATION].
        scaley: The scale of the value axis ("linear", "log", "symlog", "logit"),
            whichever way it runs. See [`AXIS_SCALE`][datachart.constants.AXIS_SCALE].
        subplots: Whether to draw each data list in its own subplot.
        max_cols: The maximum number of subplot columns.
        sharex: Whether the subplots share the x-axis.
        sharey: Whether the subplots share the y-axis.
        show_legend: Whether to show the legend. The rows share one color and
            the header rows name the groups, so it lists only labelled
            references and overlaid charts.
        legend: The per-figure legend setting: title, location, column count,
            alignment and `show_muted`; each field falls back to the theme. See
            [`LegendSettingAttrs`][datachart.typings.LegendSettingAttrs].
        show_grid: Which grid lines to show ("both", "x", "y"); `False`
            draws none. Unset, the theme's grid runs along the value axis,
            whichever way it points. See
            [`SHOW_GRID`][datachart.constants.SHOW_GRID].
        show_values: Whether to print the value column: one cell per row past
            the far side of the frame (above it when vertical).
        values_title: The heading of the value column, level with the top of
            the frame (left of the cells when vertical). Ignored while
            `show_values` is off.
        value_format: Format string for the value column and the hover text: a
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT] constant or any
            `"{x:.1f}"`, `"{:+.1f}"`, or `"%g"` style string.
        sort: The order of the rows within each group: None (input order),
            "ascending", or "descending" by estimate. Groups keep their
            first-seen order, ties keep input order, and a row without an
            estimate sorts last. See [`SORT`][datachart.constants.SORT].
        marker: The marker of the estimates; a chart style sets it per chart.
            See [`LINE_MARKER`][datachart.constants.LINE_MARKER].
        emphasis: The emphasis role of each chart ("background" or "highlight"), or one
            role per chart. See [`EMPHASIS`][datachart.constants.EMPHASIS].
        emphasis_rule: A one-key dict that highlights the records matching it and mutes
            the rest: `{"above": v}` or `{"below": v}` (strict), `{"between": (lo, hi)}`
            (inclusive), `{"top": n}` or `{"bottom": n}`. Reads each record's estimate; a
            record's own `emphasis` key wins over the rule. See
            [`EmphasisRuleAttrs`][datachart.typings.EmphasisRuleAttrs].
        style: Style configuration(s) for each chart. See
            [`ForestStyleAttrs`][datachart.typings.ForestStyleAttrs].
        group_style: A style per group name, over the chart's style: the one
            way to give a group its own color or marker. See
            [`ForestStyleAttrs`][datachart.typings.ForestStyleAttrs].
        xtickrotate: Rotation angle for the x-axis tick labels.
        ytickrotate: Rotation angle for the y-axis tick labels.
        vlines: Vertical line(s) to plot.
        hlines: Horizontal line(s) to plot.
        dlines: Diagonal line(s) to plot, by slope and intercept.
        vspans: Vertical reference band(s) to shade.
        hspans: Horizontal reference band(s) to shade.
        texts: Text annotation(s) to draw.
        label: The key name in data for the row names (default: "label").
        estimate: The key name in data for the estimates (default: "estimate").
        low: The key name in data for the low bounds (default: "low").
        high: The key name in data for the high bounds (default: "high").
        group: The key name in data for the group names (default: "group").
        text: The key name in data for the custom cells (default: "text").

    Returns:
        The figure containing the forest chart.

    """
    params = dict(locals())

    return render("forestchart", params)
