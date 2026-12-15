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
    FIG_SIZE,
    SHOW_GRID,
    SORT,
    VALUE_FORMAT,
)

# ================================================
# Main Chart Definition
# ================================================


def PyramidChart(
    data: List[List[BarRecordAttrs]],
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
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    show_yerr: Optional[bool] = None,
    show_values: Optional[bool] = None,
    value_format: Optional[Union[VALUE_FORMAT, str]] = None,
    sort: Optional[Union[SORT, str]] = None,
    sort_by: Optional[str] = None,
    emphasis_rule: Optional[EmphasisRuleAttrs] = None,
    style: Optional[Union[BarStyleAttrs, List[Optional[BarStyleAttrs]]]] = None,
    xticks: Optional[List[Union[int, float]]] = None,
    xticklabels: Optional[List[str]] = None,
    xtickrotate: Optional[int] = None,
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
    """Creates the pyramid chart.

    A pyramid chart draws exactly two series as horizontal bars mirrored
    around a shared category axis, the first series to the left and the second
    to the right: the classic age-sex population pyramid. Use it to compare
    the distribution of two groups over the same ordered categories, such as
    age bands, where the symmetry (or lack of it) is the message.

    Both series are supplied as positive values; value ticks and labels show
    absolute values. Unlike the other chart fronts, the axis parameters are
    spatial: `xlabel`, `xticks`, and `xmax` address the horizontal value axis,
    and `ylabel` the vertical category axis. When the category labels would
    overlap, every band keeps its tick but only every k-th band is labelled,
    the smallest step that keeps the labels apart.

    Examples:
        >>> from datachart.charts import PyramidChart
        >>> figure = PyramidChart(
        ...     data=[
        ...         [
        ...             {"label": "0-14", "y": 12},
        ...             {"label": "15-29", "y": 18},
        ...             {"label": "30-44", "y": 22},
        ...         ],
        ...         [
        ...             {"label": "0-14", "y": 11},
        ...             {"label": "15-29", "y": 19},
        ...             {"label": "30-44", "y": 24},
        ...         ],
        ...     ],
        ...     subtitle=["Group A", "Group B"],
        ...     title="Basic Pyramid Chart",
        ...     show_legend=True,
        ... )

    Args:
        data: Exactly two lists of data points — the first is the left side,
            the second the right. Values are positive for both sides; the
            chart mirrors the left side itself.
        title: The title of the chart.
        description: Quieter text under the title, for the measure and
            unit, wrapped to the width the layout gives the plot; it takes
            the title's place when there is no title.
        caption: One quiet line at the foot of the figure, for the source
            and notes.
        xlabel: The label of the horizontal value axis.
        ylabel: The label of the vertical category axis.
        subtitle: The names of the two sides. Used as legend labels.
        figsize: The size of the figure as (width, height) in inches. See
            [`FIG_SIZE`][datachart.constants.FIG_SIZE].
        xmin: Not supported; the value axis is always symmetric around zero.
            Raises when passed.
        xmax: The maximum per-side value; the value axis spans (-xmax, xmax).
        show_legend: Whether to show the legend.
        legend: The per-figure legend setting: title, location, column count,
            alignment and `show_muted`; each field falls back to the theme. See
            [`LegendSettingAttrs`][datachart.typings.LegendSettingAttrs].
        show_grid: Which grid lines to show ("both", "x", "y"); `False`
            draws none. See [`SHOW_GRID`][datachart.constants.SHOW_GRID].
        show_yerr: Whether to show error bars on the bars.
        show_values: Whether to show bar value labels at the edge of each bar.
        value_format: Format string for bar value labels: a
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT] constant or any
            `"{x:.1f}"`, `"{:.1f}%"`, or `"%g"` style string.
        sort: The order the categories are drawn in: None (input order),
            "ascending", or "descending" by value. One order serves both
            sides, keyed by the total of the two; ties keep input order.
            See [`SORT`][datachart.constants.SORT].
        sort_by: The subtitle of the one side whose values key the sort
            instead of the total. A category that side lacks sorts last.
        emphasis_rule: A one-key dict that highlights the bars matching it
            and mutes the rest: `{"above": v}` or `{"below": v}` (strict),
            `{"between": (lo, hi)}` (inclusive), `{"top": n}` or
            `{"bottom": n}`. Reads each bar's positive value; a record's own
            `emphasis` key wins over the rule.
        style: Style configuration(s) for the bars, per side.
        xticks: Custom value-axis tick positions, as positive values; each is
            mirrored to both halves.
        xticklabels: Custom value-axis tick labels (same length as `xticks`),
            applied to both mirrored halves.
        xtickrotate: Rotation angle for value-axis tick labels.
        yticks: Custom category-axis tick positions.
        yticklabels: Custom category-axis tick labels.
        ytickrotate: Rotation angle for category-axis tick labels.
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
        y: The key name in data for the bar values (default: "y").
        yerr: The key name in data for the bar error values (default: "yerr").
            The value is a distance from `y`: one number reaches the same
            distance both ways, a `(low, high)` pair reaches `low` towards the
            centre and `high` away from it. A record without the key draws no
            error bar.

    Returns:
        The figure containing the pyramid chart.

    """
    params = dict(locals())

    if xmin is not None:
        raise ValueError(
            "PyramidChart does not support `xmin`: "
            "the value axis is always symmetric around zero."
        )
    if xticks is not None and any(tick < 0 for tick in xticks):
        raise ValueError(
            "PyramidChart `xticks` are positive positions; "
            "each is mirrored to both halves."
        )

    return render("pyramidchart", params)
