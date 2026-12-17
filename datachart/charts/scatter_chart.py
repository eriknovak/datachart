from datetime import datetime
from typing import Union, List, Optional, Tuple


from ..utils._internal.plot_engine import render
from ..utils._internal.figures import DatachartFigure
from ..utils._internal.validate import validate_annotation
from ..typings import (
    ColorbarSettingAttrs,
    EmphasisRuleAttrs,
    LegendSettingAttrs,
    ScatterRecordAttrs,
    ScatterStyleAttrs,
    VLineSettingAttrs,
    HLineSettingAttrs,
    DLineSettingAttrs,
    BracketSettingAttrs,
    VSpanSettingAttrs,
    HSpanSettingAttrs,
    TextSettingAttrs,
)
from ..constants import (
    ASPECT_RATIO,
    COLOR_NORM,
    EMPHASIS,
    FIG_SIZE,
    SHOW_GRID,
    AXIS_SCALE,
    VALUE_FORMAT,
    DATE_FORMAT,
    REGRESSION_MODE,
    SCATTER_PARETO_FRONT,
)

# ================================================
# Main Chart Definition
# ================================================


def ScatterChart(
    data: Union[List[ScatterRecordAttrs], List[List[ScatterRecordAttrs]]],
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
    xmin: Optional[Union[int, float, datetime]] = None,
    xmax: Optional[Union[int, float, datetime]] = None,
    ymin: Optional[Union[int, float]] = None,
    ymax: Optional[Union[int, float]] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    show_colorbar: Optional[bool] = None,
    show_xerr: Optional[bool] = None,
    show_yerr: Optional[bool] = None,
    show_regression: Optional[bool] = None,
    show_ci: Optional[bool] = None,
    ci_level: Optional[float] = None,
    show_correlation: Optional[bool] = None,
    regression_mode: Optional[Union[REGRESSION_MODE, str]] = None,
    pareto_front: Optional[Union[SCATTER_PARETO_FRONT, str]] = None,
    show_values: Optional[bool] = None,
    value_format: Optional[Union[VALUE_FORMAT, str]] = None,
    value_step: Optional[int] = None,
    aspect_ratio: Optional[Union[ASPECT_RATIO, str]] = None,
    scalex: Optional[Union[AXIS_SCALE, str]] = None,
    scaley: Optional[Union[AXIS_SCALE, str]] = None,
    subplots: Optional[bool] = None,
    max_cols: Optional[int] = None,
    sharex: Optional[bool] = None,
    sharey: Optional[bool] = None,
    style: Optional[Union[ScatterStyleAttrs, List[Optional[ScatterStyleAttrs]]]] = None,
    norm: Optional[Union[COLOR_NORM, str, List[Optional[str]]]] = None,
    vmin: Optional[Union[float, List[Optional[float]]]] = None,
    vmax: Optional[Union[float, List[Optional[float]]]] = None,
    vcenter: Optional[Union[float, List[Optional[float]]]] = None,
    xticks: Optional[
        Union[
            List[Union[int, float, datetime]],
            List[List[Union[int, float, datetime]]],
        ]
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
    colorbar: Optional[
        Union[ColorbarSettingAttrs, List[Optional[ColorbarSettingAttrs]]]
    ] = None,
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
    x: Optional[Union[str, List[Optional[str]]]] = None,
    y: Optional[Union[str, List[Optional[str]]]] = None,
    size: Optional[Union[str, List[Optional[str]]]] = None,
    hue: Optional[Union[str, List[Optional[str]]]] = None,
    annotation: Optional[Union[str, List[Optional[str]]]] = None,
    xerr: Optional[Union[str, List[Optional[str]]]] = None,
    yerr: Optional[Union[str, List[Optional[str]]]] = None,
    size_range: Optional[Tuple[float, float]] = None,
) -> DatachartFigure:
    """Creates a scatter chart.

    Each point is one observation placed by two numeric variables, optionally
    with a third encoded as marker size. Use it to check whether two variables
    are related, spot clusters and outliers, and quantify the link with the
    optional regression line and correlation coefficient. For ordered series
    use [`LineChart`][datachart.charts.LineChart].

    Examples:
        >>> from datachart.charts import ScatterChart
        >>> # Basic scatter plot
        >>> figure = ScatterChart(
        ...     data=[
        ...         {"x": 1, "y": 5},
        ...         {"x": 2, "y": 10},
        ...         {"x": 3, "y": 15},
        ...         {"x": 4, "y": 20},
        ...         {"x": 5, "y": 25}
        ...     ],
        ...     title="Basic Scatter Chart",
        ...     xlabel="X",
        ...     ylabel="Y"
        ... )
        >>>
        >>> # Scatter with hue grouping
        >>> figure = ScatterChart(
        ...     data=[
        ...         {"x": 1, "y": 5, "category": "A"},
        ...         {"x": 2, "y": 10, "category": "B"},
        ...     ],
        ...     hue="category",
        ...     show_legend=True
        ... )
        >>>
        >>> # Bubble chart with size variable
        >>> figure = ScatterChart(
        ...     data=[
        ...         {"x": 1, "y": 5, "pop": 100},
        ...         {"x": 2, "y": 10, "pop": 200}
        ...     ],
        ...     size="pop",
        ...     size_range=(20, 200)
        ... )
        >>>
        >>> # Scatter with regression line
        >>> figure = ScatterChart(
        ...     data=[...],
        ...     show_regression=True,
        ...     show_ci=True,
        ...     ci_level=0.95
        ... )
        >>>
        >>> # One regression line per hue group
        >>> figure = ScatterChart(
        ...     data=[...],
        ...     hue="category",
        ...     show_regression=True,
        ...     regression_mode="group"
        ... )
        >>>
        >>> # Scatter with correlation annotation
        >>> figure = ScatterChart(
        ...     data=[...],
        ...     show_correlation=True
        ... )
        >>>
        >>> # Quality against cost, with the Pareto front
        >>> figure = ScatterChart(
        ...     data=[
        ...         {"x": 12, "y": 0.71},
        ...         {"x": 40, "y": 0.69},
        ...         {"x": 95, "y": 0.83}
        ...     ],
        ...     pareto_front="min_x_max_y",
        ...     show_legend=True
        ... )
        >>>
        >>> # Scatter with an annotation beside each point
        >>> figure = ScatterChart(
        ...     data=[
        ...         {"x": 1, "y": 5, "name": "A"},
        ...         {"x": 2, "y": 10, "name": "B"}
        ...     ],
        ...     annotation="name"
        ... )

    Args:
        data: The data points for the scatter chart(s). Can be a single list of data points
            for one chart, or a list of lists for multiple charts/subplots. A point
            may carry its own `emphasis` role, which wins over its chart's.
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
            thin contrasting edge, or a soft halo where that would not show,
            unless every other chart is muted, None leaves it unchanged.
        emphasis_rule: A rule that highlights the series matching it and mutes the rest:
            `{"above": v}` or `{"below": v}` (strict), `{"between": (lo, hi)}`
            (inclusive), `{"top": n}` or `{"bottom": n}`, read against a summary of each
            series's own `y` values, chosen by `by`: `"mean"` (default), `"median"`,
            `"min"`, `"max"`, or `"sum"`. An explicit `emphasis` role wins, and a count
            ranks across every series. See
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
        show_colorbar: Whether a numeric `hue` shows the colorbar that keys
            its colors; `True` by default. A categorical `hue` draws none.
        show_xerr: Whether to draw the x-axis error bars; `True` by default,
            so a point carrying the key gets its bar.
        show_yerr: Whether to draw the y-axis error bars, as `show_xerr`.
        show_regression: Whether to show the regression line.
        show_ci: Whether to show the confidence interval around the regression
            line; a fit on fewer than three points draws its line alone.
        ci_level: The confidence interval level (default 0.95).
        show_correlation: Whether to print the Pearson correlation coefficient
            (r-value) as a correlation readout, in the corner of the axes with
            the fewest markers under it (the top left one on ties).
        regression_mode: Which points the regression line and the correlation
            readout are computed over. See
            [`REGRESSION_MODE`][datachart.constants.REGRESSION_MODE]: "overall"
            (default) fits every point at once; "group" fits each `hue` group
            on its own, drawing its line, band and correlation readout in the
            group's color (the muted color for a group whose points are all
            muted), so a trend the groups share is not hidden by the pooled
            one (Simpson's paradox). The readouts stack in the legend's order,
            each led by its group's name. A group with fewer than two points
            with finite `x` and `y` draws no fit, and one whose `x` or `y`
            holds a single value prints no readout. Without `hue`, or with a
            numeric one, "group" is "overall"; without `show_regression` or
            `show_correlation`, it has no effect.
        pareto_front: Which direction is better on each axis, to draw the
            Pareto front: the points no other point is at least as good as on
            both axes and strictly better than on one. See
            [`SCATTER_PARETO_FRONT`][datachart.constants.SCATTER_PARETO_FRONT],
            e.g. "min_x_max_y" for quality against cost; `None` (default)
            draws none. The front is a step line under the markers, in the
            theme's diagonal reference line style, with the legend entry
            "Pareto front". One front covers every `hue` group and every
            series on the axes that asks for the same direction, muted points
            included; with `subplots=True` each subplot draws its own. A point
            with a missing or non-finite `x` or `y`, or a missing size, is
            left out. A front of one point draws no line.
        show_values: Whether to print each point's y value beside it. Cannot be
            combined with `annotation`: a point carries its annotation or its
            value.
        value_format: Format string for the value labels: a
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT] constant or any
            `"{x:.1f}"`, `"{:.1f}%"`, or `"%g"` style string. Dates take a
            [`DATE_FORMAT`][datachart.constants.DATE_FORMAT] pattern or any other
            `strftime` pattern instead; without one they print the full date.
        value_step: Label every Nth point (`1` labels all of them). Defaults
            to the smallest step that keeps neighbouring labels apart.
        aspect_ratio: The aspect ratio of the axes ("auto" or "equal"). See
            [`ASPECT_RATIO`][datachart.constants.ASPECT_RATIO].
        scalex: The x-axis scale (e.g., "log", "linear").
        scaley: The y-axis scale (e.g., "log", "linear").
        subplots: Whether to create separate subplots for each chart.
        max_cols: Maximum number of columns in subplots (when subplots=True).
        sharex: Whether to share the x-axis in subplots.
        sharey: Whether to share the y-axis in subplots.
        style: Style configuration(s) for the scatter markers.
        norm: The normalization(s) mapping a numeric `hue` onto its colormap.
            `"centered"` and `"twoslope"` hold `vcenter` in the middle of the
            theme's diverging colormap; see
            [`COLOR_NORM`][datachart.constants.COLOR_NORM].
        vmin: The numeric `hue` value(s) drawn at the low end of the colormap;
            by default the smallest value.
        vmax: The numeric `hue` value(s) drawn at the high end of the colormap;
            by default the largest value.
        vcenter: The value(s) a centred normalization holds in the middle of
            the colormap (0 by default); ignored by every other norm.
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
        colorbar: The colorbar setting(s) of a numeric `hue`: label, location,
            tick format, and tick positions. See
            [`ColorbarSettingAttrs`][datachart.typings.ColorbarSettingAttrs].
        vlines: Vertical line(s) to plot.
        hlines: Horizontal line(s) to plot.
        dlines: Diagonal line(s) to plot, by slope and intercept.
        brackets: Pairwise comparison bracket(s) to draw between two
            categories, with an optional text such as a p-value.
        vspans: Vertical reference band(s) to shade, between two x positions.
        hspans: Horizontal reference band(s) to shade, between two y positions.
        texts: Text annotation(s) to draw.
        x: The key name in data for x-axis values (default: "x").
        y: The key name in data for y-axis values (default: "y").
        size: The key name in data for marker size values (for bubble charts).
        hue: The key name in data for the point colors. When every value is
            a number (bools excluded), the points take a sequential colormap
            from the smallest value to the largest, the theme's
            `color_scatter_hue_continuous`, outlined in
            `plot_scatter_hue_edge_color`; a point missing its value draws in
            the muted color. Any other column groups the points, one palette
            color and legend entry per level. Pass integer ids such as cluster
            numbers as strings to keep them as groups. Numeric-hue series
            drawn together share one scale and one colorbar, set by the first
            of them (its `norm`, `vmin`, `vmax`, `vcenter` and `colorbar`), and
            take distinct markers; with `subplots=True` each subplot keeps
            its own. Each series decides on its own: a series whose values
            are not all numbers keeps its palette colors beside a numeric one.
        annotation: The key name in data for the point annotations (default:
            "annotation"), aligned like `style` for multiple charts; `None` in
            the list leaves that chart unannotated. Each annotation is drawn
            beside its marker at the spot with the least overlap against the
            other markers, annotations, and the axes edge; points without the
            key stay unannotated.
        xerr: The key name in data for the x-axis error values (default: "xerr").
            The value is a distance from the point: one number reaches the same
            distance both ways, a `(low, high)` pair reaches `low` left and
            `high` right. A point without the key draws no bar. Each bar runs
            from the edge of its marker outward, in the point's own color,
            which `plot_scatter_error_color` overrides. Where the points hold
            dates, the distance is a number of days.
        yerr: The key name in data for the y-axis error values (default: "yerr"),
            read like `xerr`.
        size_range: Tuple of (min_size, max_size) for bubble charts (default:
            (20, 200)). Marker area is proportional to the `size` value: the
            largest value, pooled across hue groups and composed figures on one
            axes, draws at `max_size`, and a value half as large draws at half
            the area. A value whose area would fall below `min_size` draws at
            `min_size`, so small values stay visible. A constant `size` column
            draws every marker midway between the two. A point whose size is
            missing (no key, `None` or NaN) draws no marker, and a negative
            value raises `ValueError`. Within each hue group or series,
            bubbles draw largest first, so a small one stays on top of a
            larger one of its group.

    Returns:
        The figure containing the scatter chart.

    """
    params = dict(locals())

    validate_annotation(annotation, show_values)
    return render("scatterchart", params)
