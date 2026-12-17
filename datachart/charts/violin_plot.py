from typing import Union, List, Optional, Tuple


from ..utils._internal.plot_engine import render
from ..utils._internal.figures import DatachartFigure
from ..utils._internal.validate import validate_bandwidth
from ..typings import (
    EmphasisRuleAttrs,
    LegendSettingAttrs,
    ViolinRecordAttrs,
    ViolinStyleAttrs,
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
    VALUE_FORMAT,
    ASPECT_RATIO,
    EMPHASIS,
    FIG_SIZE,
    SHOW_GRID,
    ORIENTATION,
    AXIS_SCALE,
    SORT,
    VIOLIN_INNER,
    BANDWIDTH,
)

# ================================================
# Main Chart Definition
# ================================================


def ViolinPlot(
    data: Union[List[ViolinRecordAttrs], List[List[ViolinRecordAttrs]]],
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    subtitle: Optional[Union[str, List[Optional[str]]]] = None,
    emphasis: Optional[Union[EMPHASIS, str, List[Optional[str]]]] = None,
    emphasis_rule: Optional[EmphasisRuleAttrs] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    xmin: Optional[Union[int, float]] = None,
    xmax: Optional[Union[int, float]] = None,
    ymin: Optional[Union[int, float]] = None,
    ymax: Optional[Union[int, float]] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    show_values: Optional[bool] = None,
    show_count: Optional[bool] = None,
    value_format: Optional[Union[VALUE_FORMAT, str]] = None,
    aspect_ratio: Optional[Union[ASPECT_RATIO, str]] = None,
    orientation: Optional[Union[ORIENTATION, str]] = None,
    sort: Optional[Union[SORT, str]] = None,
    scaley: Optional[Union[AXIS_SCALE, str]] = None,
    subplots: Optional[bool] = None,
    max_cols: Optional[int] = None,
    sharex: Optional[bool] = None,
    sharey: Optional[bool] = None,
    style: Optional[Union[ViolinStyleAttrs, List[Optional[ViolinStyleAttrs]]]] = None,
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
    value: Optional[Union[str, List[Optional[str]]]] = None,
    inner: Optional[Union[VIOLIN_INNER, str]] = None,
    bandwidth: Optional[Union[BANDWIDTH, str, float]] = None,
    split: Optional[str] = None,
) -> DatachartFigure:
    """Creates the violin plot.

    A violin plot draws the kernel density estimate of each group's numeric
    distribution as a mirrored profile, showing shape (multimodality, skew,
    tails) that a box plot hides. Use it to compare distributions across groups
    when shape matters and each group has enough samples for a density
    estimate.

    Examples:
        >>> from datachart.charts import ViolinPlot
        >>> figure = ViolinPlot(
        ...     data=[
        ...         {"label": "Group A", "value": 10},
        ...         {"label": "Group A", "value": 15},
        ...         {"label": "Group A", "value": 12},
        ...         {"label": "Group B", "value": 20},
        ...         {"label": "Group B", "value": 25},
        ...         {"label": "Group B", "value": 22},
        ...     ],
        ...     title="Basic Violin Plot",
        ...     xlabel="Group",
        ...     ylabel="Value"
        ... )

    Args:
        data: The data points for the violin plot(s). Can be a single list of data points
            for one chart, or a list of lists for subplots (requires `subplots=True`).
            Each data point should have a `label` (category) and `value` (numeric).
        title: The title of the chart.
        description: Quieter text under the title, for the measure and
            unit, wrapped to the width the layout gives the plot; it takes
            the title's place when there is no title.
        caption: One quiet line at the foot of the figure, for the source
            and notes.
        xlabel: The x-axis label.
        ylabel: The y-axis label.
        subtitle: The subtitle(s) for individual charts: the subplot title and the
            legend label.
        emphasis: The emphasis role(s), aligned with the violin labels of one
            call in input order, whatever the `sort` (a single value applies
            to every violin): "background" mutes
            a violin body and its inner marks, "highlight" outlines the body
            thinly, or puts a soft halo around it where that would not show,
            unless every other violin is muted, None leaves it unchanged.
        emphasis_rule: A rule that highlights the groups matching it and mutes the rest:
            `{"above": v}` or `{"below": v}` (strict), `{"between": (lo, hi)}`
            (inclusive), `{"top": n}` or `{"bottom": n}`, read against a summary of each
            group's values, chosen by `by`: `"median"` (default), `"mean"`, `"min"`,
            `"max"`, or `"sum"`. An explicit `emphasis` role wins, and a count ranks
            across every group of every chart. See
            [`EmphasisRuleAttrs`][datachart.typings.EmphasisRuleAttrs].
        figsize: The size of the figure.
        xmin: The minimum x-axis value.
        xmax: The maximum x-axis value.
        ymin: The minimum y-axis value.
        ymax: The maximum y-axis value.
        show_legend: Whether to show the legend.
        legend: The per-figure legend setting: title, location, column count,
            alignment and `show_muted`; each field falls back to the theme. See
            [`LegendSettingAttrs`][datachart.typings.LegendSettingAttrs].
        show_grid: Which grid lines to show (e.g., "both", "x", "y");
            `False` draws none.
        show_values: Whether to print each group's median beside its median line.
        show_count: Whether to add each group's sample size under its label, as
            `n = 1,000`: the number of finite values the violin summarises. A
            split violin gives one count per half, left (or lower) half first.
            Ignored where subplots share the category axis.
        value_format: Format string for the value labels: a
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT] constant or any
            `"{x:.1f}"`, `"{:.1f}%"`, or `"%g"` style string.
        aspect_ratio: The aspect ratio of the axes ("auto" or "equal"). See
            [`ASPECT_RATIO`][datachart.constants.ASPECT_RATIO].
        orientation: The orientation of the violins (vertical or horizontal).
        sort: The order the groups are drawn in: None (input order),
            "ascending", or "descending" by each group's median; ties keep
            input order. One call draws one violin dataset per axes, so there
            is no second series to key on and no `sort_by`. See
            [`SORT`][datachart.constants.SORT].
        scaley: The y-axis scale (e.g., "log", "linear").
        subplots: Whether to create separate subplots for each chart; required
            for a list of datasets.
        max_cols: Maximum number of columns in subplots (when subplots=True).
        sharex: Whether to share the x-axis in subplots.
        sharey: Whether to share the y-axis in subplots.
        style: Style configuration(s) for the violin(s).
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
        label: The key name in data for label/category values (default: "label").
        value: The key name in data for numeric values (default: "value").
        inner: The marks drawn inside each body: "box" (quartile bar, 1.5·IQR whisker,
            median dot), "quartiles" (dashed median, dotted Q1/Q3), "median" (one line),
            or "none" (body only). None takes the theme's
            `chart_default_violin_inner`. See
            [`VIOLIN_INNER`][datachart.constants.VIOLIN_INNER].
        bandwidth: The KDE bandwidth: None or "scott" (Scott's rule), "silverman", or a
            scalar factor. See [`BANDWIDTH`][datachart.constants.BANDWIDTH].
        split: The key name in data whose exactly two distinct values become the
            left and right halves of each violin, colored from the multiple
            palette and listed in the legend.

    Returns:
        The figure containing the violin plot.

    """
    params = dict(locals())

    validate_bandwidth(bandwidth)
    return render("violinplot", params)
