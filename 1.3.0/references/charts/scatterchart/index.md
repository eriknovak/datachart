# ScatterChart

One point per observation, placed by two numeric variables. The [Scatter Chart guide](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/charts/scatterchart/index.md) shows every feature on real data; this page is the contract: the function, the shape of its data, the keys `style` takes, and the constant each parameter accepts.

## Function

### datachart.charts.ScatterChart

```
ScatterChart(
    data: (
        list[ScatterRecordAttrs]
        | list[list[ScatterRecordAttrs]]
    ),
    *,
    title: str | None = None,
    description: str | None = None,
    caption: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    subtitle: str | list[str | None] | None = None,
    emphasis: (
        EMPHASIS | str | list[str | None] | None
    ) = None,
    emphasis_rule: EmphasisRuleAttrs | None = None,
    figsize: FIG_SIZE | tuple[float, float] | None = None,
    xmin: int | float | datetime | None = None,
    xmax: int | float | datetime | None = None,
    ymin: int | float | None = None,
    ymax: int | float | None = None,
    show_legend: bool | None = None,
    legend: LegendSettingAttrs | None = None,
    show_grid: SHOW_GRID | str | bool | None = None,
    show_colorbar: bool | None = None,
    show_xerr: bool | None = None,
    show_yerr: bool | None = None,
    show_regression: bool | None = None,
    show_ci: bool | None = None,
    ci_level: float | None = None,
    show_correlation: bool | None = None,
    regression_mode: REGRESSION_MODE | str | None = None,
    pareto_front: SCATTER_PARETO_FRONT | str | None = None,
    show_values: bool | None = None,
    value_format: VALUE_FORMAT | str | None = None,
    value_step: int | None = None,
    aspect_ratio: ASPECT_RATIO | str | None = None,
    scalex: AXIS_SCALE | str | None = None,
    scaley: AXIS_SCALE | str | None = None,
    subplots: bool | None = None,
    max_cols: int | None = None,
    sharex: bool | None = None,
    sharey: bool | None = None,
    style: (
        ScatterStyleAttrs
        | list[ScatterStyleAttrs | None]
        | None
    ) = None,
    norm: COLOR_NORM | str | list[str | None] | None = None,
    vmin: float | list[float | None] | None = None,
    vmax: float | list[float | None] | None = None,
    vcenter: float | list[float | None] | None = None,
    xticks: (
        list[int | float | datetime]
        | list[list[int | float | datetime]]
        | None
    ) = None,
    xticklabels: list[str] | list[list[str]] | None = None,
    xtickrotate: int | list[int | None] | None = None,
    yticks: (
        list[int | float] | list[list[int | float]] | None
    ) = None,
    yticklabels: list[str] | list[list[str]] | None = None,
    ytickrotate: int | list[int | None] | None = None,
    xticks_format: (
        VALUE_FORMAT | DATE_FORMAT | str | None
    ) = None,
    yticks_format: (
        VALUE_FORMAT | DATE_FORMAT | str | None
    ) = None,
    colorbar: (
        ColorbarSettingAttrs
        | list[ColorbarSettingAttrs | None]
        | None
    ) = None,
    vlines: (
        VLineSettingAttrs
        | list[VLineSettingAttrs]
        | list[
            VLineSettingAttrs
            | list[VLineSettingAttrs]
            | None
        ]
        | None
    ) = None,
    hlines: (
        HLineSettingAttrs
        | list[HLineSettingAttrs]
        | list[
            HLineSettingAttrs
            | list[HLineSettingAttrs]
            | None
        ]
        | None
    ) = None,
    dlines: (
        DLineSettingAttrs
        | list[DLineSettingAttrs]
        | list[
            DLineSettingAttrs
            | list[DLineSettingAttrs]
            | None
        ]
        | None
    ) = None,
    brackets: (
        BracketSettingAttrs
        | list[BracketSettingAttrs]
        | list[
            BracketSettingAttrs
            | list[BracketSettingAttrs]
            | None
        ]
        | None
    ) = None,
    vspans: (
        VSpanSettingAttrs
        | list[VSpanSettingAttrs]
        | list[
            VSpanSettingAttrs
            | list[VSpanSettingAttrs]
            | None
        ]
        | None
    ) = None,
    hspans: (
        HSpanSettingAttrs
        | list[HSpanSettingAttrs]
        | list[
            HSpanSettingAttrs
            | list[HSpanSettingAttrs]
            | None
        ]
        | None
    ) = None,
    texts: (
        TextSettingAttrs
        | list[TextSettingAttrs]
        | list[
            TextSettingAttrs | list[TextSettingAttrs] | None
        ]
        | None
    ) = None,
    x: str | list[str | None] | None = None,
    y: str | list[str | None] | None = None,
    size: str | list[str | None] | None = None,
    hue: str | list[str | None] | None = None,
    annotation: str | list[str | None] | None = None,
    xerr: str | list[str | None] | None = None,
    yerr: str | list[str | None] | None = None,
    size_range: tuple[float, float] | None = None
) -> DatachartFigure
```

Creates a scatter chart.

Each point is one observation placed by two numeric variables, optionally with a third encoded as marker size. Use it to check whether two variables are related, spot clusters and outliers, and quantify the link with the optional regression line and correlation coefficient. For ordered series use LineChart.

Examples:

```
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
```

| PARAMETER          | DESCRIPTION                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `data`             | The data points for the scatter chart(s). Can be a single list of data points for one chart, or a list of lists for multiple charts/subplots. A point may carry its own emphasis role, which wins over its chart's. **TYPE:** \`list[ScatterRecordAttrs]                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `title`            | The title of the chart. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `description`      | Quieter text under the title, for the measure and unit, wrapped to the width the layout gives the plot; it takes the title's place when there is no title. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `caption`          | One quiet line at the foot of the figure, for the source and notes. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `xlabel`           | The x-axis label. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `ylabel`           | The y-axis label. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `subtitle`         | The subtitle(s) for individual charts. Used as legend labels. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `emphasis`         | The emphasis role(s) for individual charts, aligned like style: "background" mutes a chart (theme muted color, lowered alpha, behind the others, no legend entry unless legend sets show_muted), "highlight" brings it to the front, with a thin contrasting edge, or a soft halo where that would not show, unless every other chart is muted, None leaves it unchanged. **TYPE:** \`EMPHASIS                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `emphasis_rule`    | A rule that highlights the series matching it and mutes the rest: {"above": v} or {"below": v} (strict), {"between": (lo, hi)} (inclusive), {"top": n} or {"bottom": n}, read against a summary of each series's own y values, chosen by by: "mean" (default), "median", "min", "max", or "sum". An explicit emphasis role wins, and a count ranks across every series. See EmphasisRuleAttrs. **TYPE:** \`EmphasisRuleAttrs                                                                                                                                                                                                                                                                                                                                                                                                               |
| `figsize`          | The size of the figure. **TYPE:** \`FIG_SIZE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `xmin`             | The minimum x-axis value. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `xmax`             | The maximum x-axis value. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `ymin`             | The minimum y-axis value. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `ymax`             | The maximum y-axis value. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `show_legend`      | Whether to show the legend. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `legend`           | The per-figure legend setting: title, location, column count, alignment and show_muted; each field falls back to the theme. See LegendSettingAttrs. **TYPE:** \`LegendSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `show_grid`        | Which grid lines to show (e.g., "both", "x", "y"); False draws none. **TYPE:** \`SHOW_GRID                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `show_colorbar`    | Whether a numeric hue shows the colorbar that keys its colors; True by default. A categorical hue draws none. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `show_xerr`        | Whether to draw the x-axis error bars; True by default, so a point carrying the key gets its bar. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `show_yerr`        | Whether to draw the y-axis error bars, as show_xerr. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `show_regression`  | Whether to show the regression line. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `show_ci`          | Whether to show the confidence interval around the regression line; a fit on fewer than three points draws its line alone. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `ci_level`         | The confidence interval level (default 0.95). **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `show_correlation` | Whether to print the Pearson correlation coefficient (r-value) as a correlation readout, in the corner of the axes with the fewest markers under it (the top left one on ties). **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `regression_mode`  | Which points the regression line and the correlation readout are computed over. See REGRESSION_MODE: "overall" (default) fits every point at once; "group" fits each hue group on its own, drawing its line, band and correlation readout in the group's color (the muted color for a group whose points are all muted), so a trend the groups share is not hidden by the pooled one (Simpson's paradox). The readouts stack in the legend's order, each led by its group's name. A group with fewer than two points with finite x and y draws no fit, and one whose x or y holds a single value prints no readout. Without hue, or with a numeric one, "group" is "overall"; without show_regression or show_correlation, it has no effect. **TYPE:** \`REGRESSION_MODE                                                                   |
| `pareto_front`     | Which direction is better on each axis, to draw the Pareto front: the points no other point is at least as good as on both axes and strictly better than on one. See SCATTER_PARETO_FRONT, e.g. "min_x_max_y" for quality against cost; None (default) draws none. The front is a step line under the markers, in the theme's diagonal reference line style, with the legend entry "Pareto front". One front covers every hue group and every series on the axes that asks for the same direction, muted points included; with subplots=True each subplot draws its own. A point with a missing or non-finite x or y, or a missing size, is left out. A front of one point draws no line. **TYPE:** \`SCATTER_PARETO_FRONT                                                                                                                 |
| `show_values`      | Whether to print each point's y value beside it. Cannot be combined with annotation: a point carries its annotation or its value. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `value_format`     | Format string for the value labels: a VALUE_FORMAT constant or any "{x:.1f}", "{:.1f}%", or "%g" style string. Dates take a DATE_FORMAT pattern or any other strftime pattern instead; without one they print the full date. **TYPE:** \`VALUE_FORMAT                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `value_step`       | Label every Nth point (1 labels all of them). Defaults to the smallest step that keeps neighbouring labels apart. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `aspect_ratio`     | The aspect ratio of the axes ("auto" or "equal"). See ASPECT_RATIO. **TYPE:** \`ASPECT_RATIO                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `scalex`           | The x-axis scale (e.g., "log", "linear"). **TYPE:** \`AXIS_SCALE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `scaley`           | The y-axis scale (e.g., "log", "linear"). **TYPE:** \`AXIS_SCALE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `subplots`         | Whether to create separate subplots for each chart. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `max_cols`         | Maximum number of columns in subplots (when subplots=True). **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `sharex`           | Whether to share the x-axis in subplots. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `sharey`           | Whether to share the y-axis in subplots. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `style`            | Style configuration(s) for the scatter markers. **TYPE:** \`ScatterStyleAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `norm`             | The normalization(s) mapping a numeric hue onto its colormap. "centered" and "twoslope" hold vcenter in the middle of the theme's diverging colormap; see COLOR_NORM. **TYPE:** \`COLOR_NORM                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `vmin`             | The numeric hue value(s) drawn at the low end of the colormap; by default the smallest value. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `vmax`             | The numeric hue value(s) drawn at the high end of the colormap; by default the largest value. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `vcenter`          | The value(s) a centred normalization holds in the middle of the colormap (0 by default); ignored by every other norm. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `xticks`           | Custom x-axis tick positions. **TYPE:** \`list\[int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `xticklabels`      | Custom x-axis tick labels. **TYPE:** \`list[str]                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `xtickrotate`      | Rotation angle for x-axis tick labels. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `yticks`           | Custom y-axis tick positions. **TYPE:** \`list\[int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `yticklabels`      | Custom y-axis tick labels. **TYPE:** \`list[str]                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `ytickrotate`      | Rotation angle for y-axis tick labels. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `xticks_format`    | The x-axis tick label format: a DATE_FORMAT member or strftime pattern on a datetime axis, else a VALUE_FORMAT member or "{x:.1f}" style string. **TYPE:** \`VALUE_FORMAT                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `yticks_format`    | The y-axis tick label format, as xticks_format. **TYPE:** \`VALUE_FORMAT                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `colorbar`         | The colorbar setting(s) of a numeric hue: label, location, tick format, and tick positions. See ColorbarSettingAttrs. **TYPE:** \`ColorbarSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `vlines`           | Vertical line(s) to plot. **TYPE:** \`VLineSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `hlines`           | Horizontal line(s) to plot. **TYPE:** \`HLineSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `dlines`           | Diagonal line(s) to plot, by slope and intercept. **TYPE:** \`DLineSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `brackets`         | Pairwise comparison bracket(s) to draw between two categories, with an optional text such as a p-value. **TYPE:** \`BracketSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `vspans`           | Vertical reference band(s) to shade, between two x positions. **TYPE:** \`VSpanSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `hspans`           | Horizontal reference band(s) to shade, between two y positions. **TYPE:** \`HSpanSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `texts`            | Text annotation(s) to draw. **TYPE:** \`TextSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `x`                | The key name in data for x-axis values (default: "x"). **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `y`                | The key name in data for y-axis values (default: "y"). **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `size`             | The key name in data for marker size values (for bubble charts). **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `hue`              | The key name in data for the point colors. When every value is a number (bools excluded), the points take a sequential colormap from the smallest value to the largest, the theme's color_scatter_hue_continuous, outlined in plot_scatter_hue_edge_color; a point missing its value draws in the muted color. Any other column groups the points, one palette color and legend entry per level. Pass integer ids such as cluster numbers as strings to keep them as groups. Numeric-hue series drawn together share one scale and one colorbar, set by the first of them (its norm, vmin, vmax, vcenter and colorbar), and take distinct markers; with subplots=True each subplot keeps its own. Each series decides on its own: a series whose values are not all numbers keeps its palette colors beside a numeric one. **TYPE:** \`str |
| `annotation`       | The key name in data for the point annotations (default: "annotation"), aligned like style for multiple charts; None in the list leaves that chart unannotated. Each annotation is drawn beside its marker at the spot with the least overlap against the other markers, annotations, and the axes edge; points without the key stay unannotated. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `xerr`             | The key name in data for the x-axis error values (default: "xerr"). The value is a distance from the point: one number reaches the same distance both ways, a (low, high) pair reaches low left and high right. A point without the key draws no bar. Each bar runs from the edge of its marker outward, in the point's own color, which plot_scatter_error_color overrides. Where the points hold dates, the distance is a number of days. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                |
| `yerr`             | The key name in data for the y-axis error values (default: "yerr"), read like xerr. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `size_range`       | Tuple of (min_size, max_size) for bubble charts (default: (20, 200)). Marker area is proportional to the size value: the largest value, pooled across hue groups and composed figures on one axes, draws at max_size, and a value half as large draws at half the area. A value whose area would fall below min_size draws at min_size, so small values stay visible. A constant size column draws every marker midway between the two. A point whose size is missing (no key, None or NaN) draws no marker, and a negative value raises ValueError. Within each hue group or series, bubbles draw largest first, so a small one stays on top of a larger one of its group. **TYPE:** \`tuple[float, float]                                                                                                                                |

| RETURNS           | DESCRIPTION                              |
| ----------------- | ---------------------------------------- |
| `DatachartFigure` | The figure containing the scatter chart. |

## Data

Each record in `data` is a [`ScatterRecordAttrs`](#datachart.typings.ScatterRecordAttrs); the `emphasis`, `x`, `y`, `size`, `hue`, `annotation`, `xerr` and `yerr` parameters rename its keys.

### datachart.typings.ScatterRecordAttrs

Bases: `TypedDict`

One record of the scatter chart.

| ATTRIBUTE    | DESCRIPTION                                                                                                                                                           |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `x`          | The x-axis value. **TYPE:** \`int                                                                                                                                     |
| `y`          | The y-axis value. **TYPE:** \`int                                                                                                                                     |
| `size`       | The marker size (for bubble charts). **TYPE:** \`int                                                                                                                  |
| `hue`        | The point's color value: a number places it on the sequential hue colormap, anything else names its group. **TYPE:** \`str                                            |
| `annotation` | The text drawn beside the point. **TYPE:** \`str                                                                                                                      |
| `emphasis`   | The point's own emphasis role ("background" or "highlight"); wins over the chart's emphasis and emphasis_rule. **TYPE:** \`EMPHASIS                                   |
| `xerr`       | The x-axis error, as a distance from the point: one number reaches the same distance both ways, a (low, high) pair reaches low left and high right. **TYPE:** \`float |
| `yerr`       | The y-axis error, as a distance from the point, read like xerr. **TYPE:** \`float                                                                                     |

## Style

`style` takes the keys of [`ScatterStyleAttrs`](#datachart.typings.ScatterStyleAttrs). The chart also reads the shared groups it draws: value labels ([`ValueLabelStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.ValueLabelStyleAttrs)), the regression line ([`RegressionStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.RegressionStyleAttrs)), reference lines ([`VLineStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.VLineStyleAttrs), [`HLineStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.HLineStyleAttrs) and [`DLineStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.DLineStyleAttrs)), pairwise brackets ([`BracketStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.BracketStyleAttrs)), reference bands ([`VSpanStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.VSpanStyleAttrs) and [`HSpanStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.HSpanStyleAttrs)) and text annotations ([`TextStyleAttrs`](https://eriknovak.github.io/datachart/1.3.0/references/typings/#datachart.typings.TextStyleAttrs)). Every key falls back to the theme, so the same keys set the default look through [`config`](https://eriknovak.github.io/datachart/1.3.0/references/config/index.md).

### datachart.typings.ScatterStyleAttrs

Bases: `TypedDict`

The typing for the scatter chart style.

| ATTRIBUTE                     | DESCRIPTION                                                                                                        |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `plot_scatter_color`          | The scatter marker color. **TYPE:** \`str                                                                          |
| `plot_scatter_alpha`          | The alpha value of the markers. **TYPE:** \`float                                                                  |
| `plot_scatter_size`           | The marker size. **TYPE:** \`int                                                                                   |
| `plot_scatter_marker`         | The marker shape. **TYPE:** \`LINE_MARKER                                                                          |
| `plot_scatter_zorder`         | The zorder of the scatter. **TYPE:** \`int                                                                         |
| `plot_scatter_edge_width`     | The edge width of markers. **TYPE:** \`int                                                                         |
| `plot_scatter_edge_color`     | The edge color of markers. **TYPE:** \`str                                                                         |
| `plot_scatter_hue_edge_color` | The edge color of markers colored by a numeric hue, which keeps the pale end of the scale visible. **TYPE:** \`str |
| `plot_scatter_error_color`    | The color of the error bars; None takes the color of the point they belong to. **TYPE:** \`str                     |
| `plot_scatter_error_width`    | The error bar line width. **TYPE:** \`int                                                                          |
| `plot_scatter_error_capsize`  | The half-width of the cap drawn at each end of an error bar; 0 draws none. **TYPE:** \`int                         |

## Constants

The parameters that accept a constant, with the class in [datachart.constants](https://eriknovak.github.io/datachart/1.3.0/references/constants/index.md) that lists its values.

| Parameter                                                       | Constant                                                                                                                                                                                                                                                                                                                                                                 |
| --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `regression_mode`                                               | [`REGRESSION_MODE`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.REGRESSION_MODE)                                                                                                                                                                                                                                               |
| `pareto_front`                                                  | [`SCATTER_PARETO_FRONT`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.SCATTER_PARETO_FRONT)                                                                                                                                                                                                                                     |
| `xticks_format`                                                 | [`VALUE_FORMAT`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.VALUE_FORMAT), [`DATE_FORMAT`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.DATE_FORMAT)                                                                                                                                 |
| `emphasis`                                                      | [`EMPHASIS`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.EMPHASIS)                                                                                                                                                                                                                                                             |
| `figsize`                                                       | [`FIG_SIZE`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.FIG_SIZE)                                                                                                                                                                                                                                                             |
| `legend={"location": ..., "alignment": ...}`                    | [`LEGEND_LOCATION`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.LEGEND_LOCATION), [`LEGEND_ALIGN`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.LEGEND_ALIGN)                                                                                                                         |
| `show_grid`                                                     | [`SHOW_GRID`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.SHOW_GRID)                                                                                                                                                                                                                                                           |
| `value_format`                                                  | [`VALUE_FORMAT`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.VALUE_FORMAT)                                                                                                                                                                                                                                                     |
| `aspect_ratio`                                                  | [`ASPECT_RATIO`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.ASPECT_RATIO)                                                                                                                                                                                                                                                     |
| `scalex`                                                        | [`AXIS_SCALE`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.AXIS_SCALE)                                                                                                                                                                                                                                                         |
| `scaley`                                                        | [`AXIS_SCALE`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.AXIS_SCALE)                                                                                                                                                                                                                                                         |
| `norm`                                                          | [`COLOR_NORM`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.COLOR_NORM)                                                                                                                                                                                                                                                         |
| `yticks_format`                                                 | [`VALUE_FORMAT`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.VALUE_FORMAT), [`DATE_FORMAT`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.DATE_FORMAT)                                                                                                                                 |
| `colorbar={"location": ..., "format": ..., "orientation": ...}` | [`COLORBAR_LOCATION`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.COLORBAR_LOCATION), [`VALUE_FORMAT`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.VALUE_FORMAT), [`ORIENTATION`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.ORIENTATION) |

## Composition

Whether the figure composes with each composition function.

| Function                                                                                       | Composes |
| ---------------------------------------------------------------------------------------------- | -------- |
| [`Grid`](https://eriknovak.github.io/datachart/1.3.0/references/utils/#datachart.utils.Grid)   | yes      |
| [`Panel`](https://eriknovak.github.io/datachart/1.3.0/references/utils/#datachart.utils.Panel) | yes      |
