from typing import Union, List, Optional, Tuple


from ..utils._internal.plot_engine import render
from ..utils._internal.figures import DatachartFigure
from ..typings import (
    EmphasisRuleAttrs,
    LegendSettingAttrs,
    BarRecordAttrs,
    BarStyleAttrs,
    VLineSettingAttrs,
    HLineSettingAttrs,
    DLineSettingAttrs,
    BracketSettingAttrs,
    VSpanSettingAttrs,
    HSpanSettingAttrs,
    TextSettingAttrs,
)
from ..constants import (
    DATE_FORMAT,
    ASPECT_RATIO,
    BAR_MARK,
    BAR_MODE,
    EMPHASIS,
    FIG_SIZE,
    SHOW_GRID,
    ORIENTATION,
    AXIS_SCALE,
    SORT,
    VALUE_FORMAT,
)

# ================================================
# Main Chart Definition
# ================================================


def BarChart(
    data: Union[List[BarRecordAttrs], List[List[BarRecordAttrs]]],
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    subtitle: Optional[Union[str, List[Optional[str]]]] = None,
    emphasis: Optional[Union[EMPHASIS, str, List[Optional[str]]]] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    xmin: Optional[Union[int, float]] = None,
    xmax: Optional[Union[int, float]] = None,
    ymin: Optional[Union[int, float]] = None,
    ymax: Optional[Union[int, float]] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    show_yerr: Optional[bool] = None,
    show_values: Optional[bool] = None,
    value_format: Optional[Union[VALUE_FORMAT, str]] = None,
    aspect_ratio: Optional[Union[ASPECT_RATIO, str]] = None,
    orientation: Optional[Union[ORIENTATION, str]] = None,
    bar_mode: Optional[Union[BAR_MODE, str]] = None,
    bar_mark: Optional[Union[BAR_MARK, str]] = None,
    stack_group: Optional[Union[str, List[Optional[str]]]] = None,
    sort: Optional[Union[SORT, str]] = None,
    sort_by: Optional[str] = None,
    emphasis_rule: Optional[EmphasisRuleAttrs] = None,
    scalex: Optional[Union[AXIS_SCALE, str]] = None,
    scaley: Optional[Union[AXIS_SCALE, str]] = None,
    subplots: Optional[bool] = None,
    max_cols: Optional[int] = None,
    sharex: Optional[bool] = None,
    sharey: Optional[bool] = None,
    style: Optional[Union[BarStyleAttrs, List[Optional[BarStyleAttrs]]]] = None,
    xticks: Optional[
        Union[List[Union[int, float]], List[List[Union[int, float]]]]
    ] = None,
    xticklabels: Optional[Union[List[str], List[List[str]]]] = None,
    xtickrotate: Optional[Union[int, List[Optional[int]]]] = None,
    yticks: Optional[
        Union[List[Union[int, float]], List[List[Union[int, float]]]]
    ] = None,
    yticklabels: Optional[Union[List[str], List[List[str]]]] = None,
    ytickrotate: Optional[Union[int, List[Optional[int]]]] = None,
    xticks_format: Optional[Union[VALUE_FORMAT, DATE_FORMAT, str]] = None,
    yticks_format: Optional[Union[VALUE_FORMAT, DATE_FORMAT, str]] = None,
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
    brackets: Optional[
        Union[
            BracketSettingAttrs,
            List[BracketSettingAttrs],
            List[Union[BracketSettingAttrs, List[BracketSettingAttrs], None]],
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
    y: Optional[Union[str, List[Optional[str]]]] = None,
    yerr: Optional[Union[str, List[Optional[str]]]] = None,
) -> DatachartFigure:
    """Creates the bar chart.

    Bars compare a numeric value across discrete categories: each label gets a bar whose
    length encodes its value. Use it when the categories are few and unordered (or
    ordinal) and the question is "which is bigger, and by how much"; several series can
    be grouped, stacked, or overlaid via `bar_mode`. For a continuous x-axis reach for
    [`LineChart`][datachart.charts.LineChart], for distributions for
    [`Histogram`][datachart.charts.Histogram].

    Examples:
        >>> from datachart.charts import BarChart
        >>> figure = BarChart(
        ...     data=[
        ...         {"label": "cat1", "y": 5},
        ...         {"label": "cat2", "y": 10},
        ...         {"label": "cat3", "y": 15},
        ...         {"label": "cat4", "y": 20},
        ...         {"label": "cat5", "y": 25}
        ...     ],
        ...     title="Basic Bar Chart",
        ...     xlabel="LABEL",
        ...     ylabel="Y"
        ... )

    Args:
        data: The data points for the bar chart(s). Can be a single list of data points
            for one chart, or a list of lists for multiple charts/subplots.
        title: The title of the chart.
        description: Quieter text under the title, for the measure and
            unit, wrapped to the width the layout gives the plot; it takes
            the title's place when there is no title.
        caption: One quiet line at the foot of the figure, for the source
            and notes.
        xlabel: The x-axis label.
        ylabel: The y-axis label.
        subtitle: The subtitle(s) for individual charts. Used as legend labels.
        emphasis: The emphasis role(s) for individual charts, aligned like
            `style`: "background" mutes a chart (theme muted color, lowered
            alpha, behind the others, no legend entry unless `legend` sets
            `show_muted`), "highlight" brings it to the front, with a
            thin outline, or a soft halo where that would not show, unless
            every other bar is muted, None leaves it unchanged.
            See [`EMPHASIS`][datachart.constants.EMPHASIS].
        figsize: The size of the figure as (width, height) in inches. See
            [`FIG_SIZE`][datachart.constants.FIG_SIZE].
        xmin: The minimum x-axis value.
        xmax: The maximum x-axis value.
        ymin: The minimum y-axis value.
        ymax: The maximum y-axis value.
        show_legend: Whether to show the legend.
        legend: The per-figure legend setting: title, location, column count,
            alignment and `show_muted`; each field falls back to the theme. See
            [`LegendSettingAttrs`][datachart.typings.LegendSettingAttrs].
        show_grid: Which grid lines to show ("both", "x", "y"); `False`
            draws none. See [`SHOW_GRID`][datachart.constants.SHOW_GRID].
        show_yerr: Whether to show y-axis error bars.
        show_values: Whether to show bar value labels at the edge of each bar.
        value_format: Format string for bar value labels: a
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT] constant or any
            `"{x:.1f}"`, `"{:.1f}%"`, or `"%g"` style string.
        aspect_ratio: The aspect ratio of the axes ("auto" or "equal"). See
            [`ASPECT_RATIO`][datachart.constants.ASPECT_RATIO].
        bar_mode: How multiple bar series share the axis: "group" (side-by-side),
            "stack" (stacked), or "overlay" (overlapping). See
            [`BAR_MODE`][datachart.constants.BAR_MODE].
        bar_mark: How each value is drawn: "bar" (a filled bar) or "lollipop"
            (a thin stem from zero with a dot at the value). Lollipops show a
            many-category ranking with less ink; they take no "stack" mode
            and no `stack_group`.
            See [`BAR_MARK`][datachart.constants.BAR_MARK].
        stack_group: The stack group(s) of the series under `bar_mode="group"`,
            aligned like `style`: series sharing a name stack in one bar slot,
            in series order, while a series given None keeps a slot of its
            own. One name stacks every series. Bars only; it takes neither
            the "stack" and "overlay" modes nor the "lollipop" mark.
        sort: The order the categories are drawn in: None (input order),
            "ascending", or "descending" by value. One order serves every
            series, keyed by the total across them; ties keep input order.
            See [`SORT`][datachart.constants.SORT].
        sort_by: The subtitle of the one series whose values key the sort
            instead of the total. A category that series lacks sorts last.
        emphasis_rule: A one-key dict that highlights the bars matching it and mutes the
            rest: `{"above": v}` or `{"below": v}` (strict), `{"between": (lo, hi)}`
            (inclusive), `{"top": n}` or `{"bottom": n}`. Reads each bar's own value; a
            record's own `emphasis` key wins over the rule. See
            [`EmphasisRuleAttrs`][datachart.typings.EmphasisRuleAttrs].
        orientation: The orientation of the bars ("vertical" or "horizontal").
            See [`ORIENTATION`][datachart.constants.ORIENTATION].
        scalex: The x-axis scale ("linear", "log", "symlog", "asinh"). Useful
            for horizontal bars. See [`AXIS_SCALE`][datachart.constants.AXIS_SCALE].
        scaley: The y-axis scale ("linear", "log", "symlog", "asinh"). Useful
            for vertical bars. See [`AXIS_SCALE`][datachart.constants.AXIS_SCALE].
        subplots: Whether to create separate subplots for each chart.
        max_cols: Maximum number of columns in subplots (when subplots=True).
        sharex: Whether to share the x-axis in subplots.
        sharey: Whether to share the y-axis in subplots.
        style: Style configuration(s) for the bar(s).
        xticks: Custom x-axis tick positions.
        xticklabels: Custom x-axis tick labels.
        xtickrotate: Rotation angle for x-axis tick labels.
        yticks: Custom y-axis tick positions.
        yticklabels: Custom y-axis tick labels.
        ytickrotate: Rotation angle for y-axis tick labels.
        xticks_format: The x-axis tick label format: a
            [`DATE_FORMAT`][datachart.constants.DATE_FORMAT] member or `strftime`
            pattern on a datetime axis, else a
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT] member or `"{x:.1f}"`
            style string.
        yticks_format: The y-axis tick label format, as `xticks_format`.
        vlines: Vertical line(s) to plot.
        hlines: Horizontal line(s) to plot.
        dlines: Diagonal line(s) to plot, by slope and intercept.
        brackets: Pairwise comparison bracket(s) to draw between two
            categories, with an optional text such as a p-value.
        vspans: Vertical reference band(s) to shade, between two x positions.
        hspans: Horizontal reference band(s) to shade, between two y positions.
        texts: Text annotation(s) to draw.
        label: The key name in data for label values (default: "label").
        y: The key name in data for y-axis values (default: "y").
        yerr: The key name in data for y-axis error values (default: "yerr").
            The value is a distance from `y`: one number reaches the same
            distance both ways, a `(low, high)` pair reaches `low` below and
            `high` above. A record without the key draws no error bar.

    Returns:
        The figure containing the bar chart.

    """
    params = dict(locals())
    return render("barchart", params)
