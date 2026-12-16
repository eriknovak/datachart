from typing import Union, List, Optional, Tuple


from ..utils._internal.plot_engine import render
from ..utils._internal.figures import DatachartFigure
from ..utils._internal.validate import validate_num_bins
from ..typings import (
    EmphasisRuleAttrs,
    LegendSettingAttrs,
    RadialRecordAttrs,
    LineStyleAttrs,
    BarStyleAttrs,
    HistStyleAttrs,
    ScatterStyleAttrs,
    TextSettingAttrs,
    VSpanSettingAttrs,
    HSpanSettingAttrs,
)
from ..constants import (
    BAR_MODE,
    EMPHASIS,
    FIG_SIZE,
    HISTOGRAM_BINS,
    RADIAL_DIRECTION,
    RADIAL_TYPE,
    AXIS_SCALE,
    SHOW_GRID,
    SORT,
    VALUE_FORMAT,
)

_RadialStyleAttrs = Union[
    LineStyleAttrs, BarStyleAttrs, HistStyleAttrs, ScatterStyleAttrs
]

# ================================================
# Main Chart Definition
# ================================================


def RadialChart(
    data: Union[List[RadialRecordAttrs], List[List[RadialRecordAttrs]]],
    *,
    mark: Optional[Union[RADIAL_TYPE, str]] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    subtitle: Optional[Union[str, List[Optional[str]]]] = None,
    emphasis: Optional[Union[EMPHASIS, str, List[Optional[str]]]] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    ymin: Optional[Union[int, float]] = None,
    ymax: Optional[Union[int, float]] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    show_yerr: Optional[bool] = None,
    show_area: Optional[bool] = None,
    show_values: Optional[bool] = None,
    show_tip_labels: Optional[bool] = None,
    show_border: Optional[bool] = None,
    value_format: Optional[Union[VALUE_FORMAT, str]] = None,
    bar_mode: Optional[Union[BAR_MODE, str]] = None,
    sort: Optional[Union[SORT, str]] = None,
    sort_by: Optional[str] = None,
    emphasis_rule: Optional[EmphasisRuleAttrs] = None,
    num_bins: Optional[Union[HISTOGRAM_BINS, str, int]] = None,
    start_angle: Optional[Union[str, int, float]] = None,
    direction: Optional[Union[RADIAL_DIRECTION, str]] = None,
    inner_radius: Optional[float] = None,
    scalex: None = None,
    scaley: Optional[Union[AXIS_SCALE, str]] = None,
    subplots: Optional[bool] = None,
    max_cols: Optional[int] = None,
    sharex: Optional[bool] = None,
    sharey: Optional[bool] = None,
    style: Optional[Union[_RadialStyleAttrs, List[Optional[_RadialStyleAttrs]]]] = None,
    texts: Optional[
        Union[
            TextSettingAttrs,
            List[TextSettingAttrs],
            List[Union[TextSettingAttrs, List[TextSettingAttrs], None]],
        ]
    ] = None,
    vlines: None = None,
    hlines: None = None,
    dlines: None = None,
    brackets: None = None,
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
    label: Optional[Union[str, List[Optional[str]]]] = None,
    x: Optional[Union[str, List[Optional[str]]]] = None,
    y: Optional[Union[str, List[Optional[str]]]] = None,
    yerr: Optional[Union[str, List[Optional[str]]]] = None,
) -> DatachartFigure:
    """Creates the radial chart.

    A radial chart plots series on polar axes: as a line (radar) profile, an
    area, bars, or a histogram, chosen with `mark`. Use the radar form to
    compare a few entities across several metrics on a shared scale, and the
    bar and histogram forms for cyclic categories such as hours, weekdays, or
    compass directions.

    Examples:
        >>> from datachart.charts import RadialChart
        >>> figure = RadialChart(
        ...     data=[
        ...         {"label": "N", "y": 5},
        ...         {"label": "E", "y": 10},
        ...         {"label": "S", "y": 15},
        ...         {"label": "W", "y": 20}
        ...     ],
        ...     title="Basic Radial Chart"
        ... )

    Args:
        data: The data points for the radial chart(s). Can be a single list of data
            points for one chart, or a list of lists for multiple charts/subplots.
            The line, bar, and scatter visuals take `label`/`y` points whose labels
            are placed evenly around the circle; the histogram visual takes numeric
            `x` observations in degrees, binned over [0, 360).
        mark: The visual the whole figure draws: "line" (default), "bar", "scatter", or
            "histogram". See [`RADIAL_TYPE`][datachart.constants.RADIAL_TYPE].
        title: The title of the chart.
        description: Quieter text under the title, for the measure and
            unit, wrapped to the width the layout gives the plot; it takes
            the title's place when there is no title.
        caption: One quiet line at the foot of the figure, for the source
            and notes.
        xlabel: The angular-axis label.
        ylabel: The radial-axis label.
        subtitle: The subtitle(s) for individual charts. Used as legend labels.
        emphasis: The emphasis role(s) for individual charts, aligned like
            `style`: "background" mutes a chart, "highlight" brings it
            to the front, lightly marked unless every other chart is muted,
            None leaves it unchanged.
        figsize: The size of the figure.
        ymin: The minimum radial-axis value.
        ymax: The maximum radial-axis value.
        show_legend: Whether to show the legend.
        legend: The per-figure legend setting: title, location, column count,
            alignment and `show_muted`; each field falls back to the theme. See
            [`LegendSettingAttrs`][datachart.typings.LegendSettingAttrs].
        show_grid: Which grid lines to draw: "x" the spokes only, "y" the
            rings only, "both" both, `False` neither. Left unset, spokes and
            rings are both drawn and the theme's own choice is the one drawn
            in the faint grid color; the other stays a darker grey.
        show_yerr: Whether to show the radial error: a band (line visual) or
            error bars (bar visual).
        show_area: Whether to fill the area inside the line (line visual).
        show_values: Whether to write each mark's value at its tip, rotated
            along the spoke.
        show_tip_labels: Whether to write the category labels at the mark
            tips, rotated along their spokes, instead of around the circle.
        show_border: Whether to draw the outer border circle. Defaults to the
            theme's spine visibility; `False` hides it.
        value_format: Format for the values written by `show_values` — a
            printf format (e.g. `"%.1f"`) or a `{x}`-style string. See
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT].
        bar_mode: How multiple bar series share the circle: "group", "stack", or
            "overlay" (bar visual). See [`BAR_MODE`][datachart.constants.BAR_MODE].
        sort: The order the categories are drawn in around the circle: None
            (input order), "ascending", or "descending" by value (bar
            visual). One order serves every series, keyed by the total
            across them; ties keep input order. See [`SORT`][datachart.constants.SORT].
        sort_by: The subtitle of the one series whose values key the sort
            instead of the total (bar visual). A category that series lacks
            sorts last.
        emphasis_rule: A one-key dict that highlights the bars matching it
            and mutes the rest (bar visual): `{"above": v}` or
            `{"below": v}` (strict), `{"between": (lo, hi)}` (inclusive),
            `{"top": n}` or `{"bottom": n}`. Reads each bar's own value; a
            record's own `emphasis` key wins over the rule.
        num_bins: The number of equal-width angular bins over [0, 360), or a
            [`HISTOGRAM_BINS`][datachart.constants.HISTOGRAM_BINS] rule that picks
            the edges from the data (histogram visual). Defaults to 20.
        start_angle: Where the first point sits: a compass location ("N", "NE",
            "E", "SE", "S", "SW", "W", "NW") or a numeric compass bearing in
            degrees clockwise from north. Defaults to "N".
        direction: Which way the angles increase: "clockwise" (default) or
            "counterclockwise". See
            [`RADIAL_DIRECTION`][datachart.constants.RADIAL_DIRECTION].
        inner_radius: The donut hole, as a fraction (0 <= f < 1) of the radial
            extent. Defaults to 0.
        scalex: Not supported; the angular axis has no scale. Raises when passed.
        scaley: The radial-axis scale (e.g., "log", "linear").
        subplots: Whether to create separate polar subplots for each chart.
        max_cols: Maximum number of columns in subplots (when subplots=True).
        sharex: Whether to share the angular axis in subplots.
        sharey: Whether to share the radial axis in subplots.
        style: Style configuration(s) for the chart(s); radial visuals obey the
            matching cartesian style family (`plot_line_*`, `plot_bar_*`,
            `plot_hist_*`, `plot_scatter_*`).
        texts: Text annotation(s) to draw. On the polar axes, data
            coordinates are (angle in radians, radius); axes-fraction
            coordinates (`"coords": "axes"`) are often easier.
        vlines: Not supported on a polar axes. Raises when passed.
        hlines: Not supported on a polar axes. Raises when passed.
        dlines: Not supported on a polar axes. Raises when passed.
        brackets: Not supported on a polar axes. Raises when passed.
        vspans: Angular wedge(s) to shade over the full radius; `xmin` and
            `xmax` are angles in degrees from the start angle, an omitted
            bound running to 0 or 360.
        hspans: Annulus (annuli) to shade over the full circle; `ymin` and
            `ymax` are radial values, an omitted bound running to the radial
            limit.
        label: The key name in data for the category labels (default: "label").
        x: The key name in data for the histogram observations (default: "x").
        y: The key name in data for radial values (default: "y").
        yerr: The key name in data for radial error values (default: "yerr").
            The value is a distance from `y`: one number reaches the same
            distance both ways, a `(low, high)` pair reaches `low` inwards and
            `high` outwards. A record without the key draws none.

    Returns:
        The figure containing the radial chart.

    """
    params = dict(locals())

    validate_num_bins(num_bins)
    return render("radialchart", params)
