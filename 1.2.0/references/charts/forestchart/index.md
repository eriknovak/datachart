# ForestChart

An estimate and its interval per row, judged against a reference band or line. The [Forest Chart guide](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/charts/forestchart/index.md) shows every feature on real data; this page is the contract: the function, the shape of its data, the keys `style` takes, and the constant each parameter accepts.

## Function

### datachart.charts.ForestChart

```
ForestChart(
    data: (
        list[ForestRecordAttrs]
        | list[list[ForestRecordAttrs]]
    ),
    *,
    title: str | None = None,
    description: str | None = None,
    caption: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    subtitle: str | list[str | None] | None = None,
    figsize: FIG_SIZE | tuple[float, float] | None = None,
    xmin: int | float | None = None,
    xmax: int | float | None = None,
    ymin: int | float | None = None,
    ymax: int | float | None = None,
    orientation: ORIENTATION | str | None = None,
    scaley: AXIS_SCALE | str | None = None,
    subplots: bool | None = None,
    max_cols: int | None = None,
    sharex: bool | None = None,
    sharey: bool | None = None,
    show_legend: bool | None = None,
    legend: LegendSettingAttrs | None = None,
    show_grid: SHOW_GRID | str | bool | None = None,
    show_values: bool | None = None,
    values_title: str | None = None,
    value_format: VALUE_FORMAT | str | None = None,
    sort: SORT | str | None = None,
    marker: LINE_MARKER | str | None = None,
    emphasis: (
        EMPHASIS | str | list[str | None] | None
    ) = None,
    emphasis_rule: EmphasisRuleAttrs | None = None,
    style: (
        ForestStyleAttrs
        | list[ForestStyleAttrs | None]
        | None
    ) = None,
    group_style: dict[str, ForestStyleAttrs] | None = None,
    xtickrotate: int | list[int | None] | None = None,
    ytickrotate: int | list[int | None] | None = None,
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
    label: str | list[str | None] | None = None,
    estimate: str | list[str | None] | None = None,
    low: str | list[str | None] | None = None,
    high: str | list[str | None] | None = None,
    group: str | list[str | None] | None = None,
    text: str | list[str | None] | None = None
) -> DatachartFigure
```

Creates the forest chart.

A forest chart compares point estimates with their intervals across named rows: a marker at each `estimate` and a line from its `low` to its `high` bound, judged against a reference band or line. Intervals may be asymmetric; they are given as bounds, never as distances. Use it for confidence intervals of effects, differences between models, or any estimate whose uncertainty matters as much as its value.

Rows read top to bottom in input order, or sorted by estimate within each group. Records with a `group` draw as blocks in first-seen group order, each under a bold header row naming the group, with the row names indented beneath it and a thin rule between blocks. Every row shares one color: a group takes its own only through `group_style`. `show_values` prints a value column past the far side of the frame, one cell per row: the estimate and its `[low, high]` bracket in `value_format`, or the record's `text`. A record without an estimate keeps its row, draws no mark, and its cell reads `n/a`; an interval past the axis limit ends in an arrowhead at the frame.

An equivalence margin is a reference band (`vspans`, or `hspans` when vertical) and a zero line a reference line (`vlines` or `hlines`); the marks draw above both. The rows sit on the category index the dumbbell chart and the box plot share, so the chart composes with them in `Panel`, and in `Grid`.

Examples:

```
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
```

| PARAMETER       | DESCRIPTION                                                                                                                                                                                                                                                                                                                                        |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `data`          | The records of the chart: a list of {label, estimate, low, high} dicts with optional group, text and emphasis keys. label names the row and is unique within the list; low \<= estimate \<= high. A list of such lists overlays several charts, or draws one per subplot with subplots. See ForestRecordAttrs. **TYPE:** \`list[ForestRecordAttrs] |
| `title`         | The title of the chart. **TYPE:** \`str                                                                                                                                                                                                                                                                                                            |
| `description`   | Quieter text under the title, for the measure and unit, wrapped to the width the layout gives the plot; it takes the title's place when there is no title. **TYPE:** \`str                                                                                                                                                                         |
| `caption`       | One quiet line at the foot of the figure, for the source and notes. **TYPE:** \`str                                                                                                                                                                                                                                                                |
| `xlabel`        | The label of the horizontal axis. **TYPE:** \`str                                                                                                                                                                                                                                                                                                  |
| `ylabel`        | The label of the vertical axis. **TYPE:** \`str                                                                                                                                                                                                                                                                                                    |
| `subtitle`      | The subtitle of each chart; the legend label of an overlaid chart. **TYPE:** \`str                                                                                                                                                                                                                                                                 |
| `figsize`       | The size of the figure as (width, height) in inches. See FIG_SIZE. **TYPE:** \`FIG_SIZE                                                                                                                                                                                                                                                            |
| `xmin`          | The minimum value of the x-axis. **TYPE:** \`int                                                                                                                                                                                                                                                                                                   |
| `xmax`          | The maximum value of the x-axis. **TYPE:** \`int                                                                                                                                                                                                                                                                                                   |
| `ymin`          | The minimum value of the y-axis. **TYPE:** \`int                                                                                                                                                                                                                                                                                                   |
| `ymax`          | The maximum value of the y-axis. **TYPE:** \`int                                                                                                                                                                                                                                                                                                   |
| `orientation`   | Which axis the estimates run along: "horizontal" (default, one row per record, the first at the top) or "vertical" (one column per record). See ORIENTATION. **TYPE:** \`ORIENTATION                                                                                                                                                               |
| `scaley`        | The scale of the value axis ("linear", "log", "symlog", "logit"), whichever way it runs. See AXIS_SCALE. **TYPE:** \`AXIS_SCALE                                                                                                                                                                                                                    |
| `subplots`      | Whether to draw each data list in its own subplot. **TYPE:** \`bool                                                                                                                                                                                                                                                                                |
| `max_cols`      | The maximum number of subplot columns. **TYPE:** \`int                                                                                                                                                                                                                                                                                             |
| `sharex`        | Whether the subplots share the x-axis. **TYPE:** \`bool                                                                                                                                                                                                                                                                                            |
| `sharey`        | Whether the subplots share the y-axis. **TYPE:** \`bool                                                                                                                                                                                                                                                                                            |
| `show_legend`   | Whether to show the legend. The rows share one color and the header rows name the groups, so it lists only labelled references and overlaid charts. **TYPE:** \`bool                                                                                                                                                                               |
| `legend`        | The per-figure legend setting: title, location, column count and alignment; each field falls back to the theme. See LegendSettingAttrs. **TYPE:** \`LegendSettingAttrs                                                                                                                                                                             |
| `show_grid`     | Which grid lines to show ("both", "x", "y"); False draws none. Unset, the theme's grid runs along the value axis, whichever way it points. See SHOW_GRID. **TYPE:** \`SHOW_GRID                                                                                                                                                                    |
| `show_values`   | Whether to print the value column: one cell per row past the far side of the frame (above it when vertical). **TYPE:** \`bool                                                                                                                                                                                                                      |
| `values_title`  | The heading of the value column, level with the top of the frame (left of the cells when vertical). Ignored while show_values is off. **TYPE:** \`str                                                                                                                                                                                              |
| `value_format`  | Format string for the value column and the hover text: a VALUE_FORMAT constant or any "{x:.1f}", "{:+.1f}", or "%g" style string. **TYPE:** \`VALUE_FORMAT                                                                                                                                                                                         |
| `sort`          | The order of the rows within each group: None (input order), "ascending", or "descending" by estimate. Groups keep their first-seen order, ties keep input order, and a row without an estimate sorts last. See SORT. **TYPE:** \`SORT                                                                                                             |
| `marker`        | The marker of the estimates; a chart style sets it per chart. See LINE_MARKER. **TYPE:** \`LINE_MARKER                                                                                                                                                                                                                                             |
| `emphasis`      | The emphasis role of each chart ("background" or "highlight"), or one role per chart. See EMPHASIS. **TYPE:** \`EMPHASIS                                                                                                                                                                                                                           |
| `emphasis_rule` | A one-key dict that highlights the records matching it and mutes the rest: {"above": v} or {"below": v} (strict), {"between": (lo, hi)} (inclusive), {"top": n} or {"bottom": n}. Reads each record's estimate; a record's own emphasis key wins over the rule. See EmphasisRuleAttrs. **TYPE:** \`EmphasisRuleAttrs                               |
| `style`         | Style configuration(s) for each chart. See ForestStyleAttrs. **TYPE:** \`ForestStyleAttrs                                                                                                                                                                                                                                                          |
| `group_style`   | A style per group name, over the chart's style: the one way to give a group its own color or marker. See ForestStyleAttrs. **TYPE:** \`dict[str, ForestStyleAttrs]                                                                                                                                                                                 |
| `xtickrotate`   | Rotation angle for the x-axis tick labels. **TYPE:** \`int                                                                                                                                                                                                                                                                                         |
| `ytickrotate`   | Rotation angle for the y-axis tick labels. **TYPE:** \`int                                                                                                                                                                                                                                                                                         |
| `vlines`        | Vertical line(s) to plot. **TYPE:** \`VLineSettingAttrs                                                                                                                                                                                                                                                                                            |
| `hlines`        | Horizontal line(s) to plot. **TYPE:** \`HLineSettingAttrs                                                                                                                                                                                                                                                                                          |
| `dlines`        | Diagonal line(s) to plot, by slope and intercept. **TYPE:** \`DLineSettingAttrs                                                                                                                                                                                                                                                                    |
| `vspans`        | Vertical reference band(s) to shade. **TYPE:** \`VSpanSettingAttrs                                                                                                                                                                                                                                                                                 |
| `hspans`        | Horizontal reference band(s) to shade. **TYPE:** \`HSpanSettingAttrs                                                                                                                                                                                                                                                                               |
| `texts`         | Text annotation(s) to draw. **TYPE:** \`TextSettingAttrs                                                                                                                                                                                                                                                                                           |
| `label`         | The key name in data for the row names (default: "label"). **TYPE:** \`str                                                                                                                                                                                                                                                                         |
| `estimate`      | The key name in data for the estimates (default: "estimate"). **TYPE:** \`str                                                                                                                                                                                                                                                                      |
| `low`           | The key name in data for the low bounds (default: "low"). **TYPE:** \`str                                                                                                                                                                                                                                                                          |
| `high`          | The key name in data for the high bounds (default: "high"). **TYPE:** \`str                                                                                                                                                                                                                                                                        |
| `group`         | The key name in data for the group names (default: "group"). **TYPE:** \`str                                                                                                                                                                                                                                                                       |
| `text`          | The key name in data for the custom cells (default: "text"). **TYPE:** \`str                                                                                                                                                                                                                                                                       |

| RETURNS           | DESCRIPTION                             |
| ----------------- | --------------------------------------- |
| `DatachartFigure` | The figure containing the forest chart. |

## Data

Each record in `data` is a [`ForestRecordAttrs`](#datachart.typings.ForestRecordAttrs); the `emphasis`, `label`, `estimate`, `low`, `high`, `group` and `text` parameters rename its keys.

### datachart.typings.ForestRecordAttrs

Bases: `TypedDict`

The record attributes for the forest chart.

| ATTRIBUTE  | DESCRIPTION                                                                                                             |
| ---------- | ----------------------------------------------------------------------------------------------------------------------- |
| `label`    | The name of the row (or column), unique within the chart. **TYPE:** `str`                                               |
| `estimate` | The point estimate; None keeps the row with no mark and an n/a cell. **TYPE:** \`int                                    |
| `low`      | The low bound of the interval, at most estimate. **TYPE:** \`int                                                        |
| `high`     | The high bound of the interval, at least estimate. **TYPE:** \`int                                                      |
| `group`    | The group block the row belongs to; blocks draw in first-seen order, each under a header row naming it. **TYPE:** \`str |
| `text`     | The row's value cell, in place of the formatted estimate and interval. **TYPE:** \`str                                  |
| `emphasis` | The record's own emphasis role ("background" or "highlight"); wins over the chart's emphasis_rule. **TYPE:** \`EMPHASIS |

## Style

`style` takes the keys of [`ForestStyleAttrs`](#datachart.typings.ForestStyleAttrs). The chart also reads the shared groups it draws: value labels ([`ValueLabelStyleAttrs`](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.ValueLabelStyleAttrs)), reference lines ([`VLineStyleAttrs`](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.VLineStyleAttrs), [`HLineStyleAttrs`](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.HLineStyleAttrs) and [`DLineStyleAttrs`](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.DLineStyleAttrs)), reference bands ([`VSpanStyleAttrs`](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.VSpanStyleAttrs) and [`HSpanStyleAttrs`](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.HSpanStyleAttrs)) and text annotations ([`TextStyleAttrs`](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.TextStyleAttrs)). Every key falls back to the theme, so the same keys set the default look through [`config`](https://eriknovak.github.io/datachart/1.2.0/references/config/index.md).

### datachart.typings.ForestStyleAttrs

Bases: `TypedDict`

The typing for the forest chart style.

The estimates take matplotlib scatter keys; the `interval_*` and `cap_size` keys style the line from each record's `low` to its `high`, with interval defaults copied from the scatter error bars so the two read alike. The `header_weight`, `indent`, `rule_*` and `value_gap` keys lay out the group blocks and the value column.

| ATTRIBUTE                    | DESCRIPTION                                                                                              |
| ---------------------------- | -------------------------------------------------------------------------------------------------------- |
| `plot_forest_color`          | The color of the estimates and intervals; None takes the chart's color from the palette. **TYPE:** \`str |
| `plot_forest_alpha`          | The alpha value of the estimates and intervals. **TYPE:** \`float                                        |
| `plot_forest_size`           | The size of the estimate markers, in points squared. **TYPE:** \`int                                     |
| `plot_forest_marker`         | The marker of the estimates. **TYPE:** \`LINE_MARKER                                                     |
| `plot_forest_edge_width`     | The edge width of the estimate markers; None takes plot_scatter_edge_width. **TYPE:** \`int              |
| `plot_forest_edge_color`     | The edge color of the estimate markers; None takes plot_scatter_edge_color. **TYPE:** \`str              |
| `plot_forest_zorder`         | The zorder of the estimates and intervals; above the reference lines by default. **TYPE:** \`int         |
| `plot_forest_interval_color` | The color of the intervals; None follows the estimate's color. **TYPE:** \`str                           |
| `plot_forest_interval_width` | The line width of the intervals. **TYPE:** \`int                                                         |
| `plot_forest_cap_size`       | The half-length of the end caps, in points; 0 draws none. **TYPE:** \`int                                |
| `plot_forest_header_weight`  | The font weight of the header rows naming the groups. **TYPE:** \`FONT_WEIGHT                            |
| `plot_forest_indent`         | How far the row names sit right of their header row, in points. **TYPE:** \`int                          |
| `plot_forest_rule_color`     | The color of the rules between group blocks. **TYPE:** \`str                                             |
| `plot_forest_rule_width`     | The line width of the rules between group blocks; 0 draws none. **TYPE:** \`int                          |
| `plot_forest_value_gap`      | The space between the frame and the value column, in points. **TYPE:** \`int                             |

## Constants

The parameters that accept a constant, with the class in [datachart.constants](https://eriknovak.github.io/datachart/1.2.0/references/constants/index.md) that lists its values.

| Parameter                                    | Constant                                                                                                                                                                                                                                         |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `marker`                                     | [`LINE_MARKER`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.LINE_MARKER)                                                                                                                               |
| `figsize`                                    | [`FIG_SIZE`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.FIG_SIZE)                                                                                                                                     |
| `orientation`                                | [`ORIENTATION`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.ORIENTATION)                                                                                                                               |
| `scaley`                                     | [`AXIS_SCALE`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.AXIS_SCALE)                                                                                                                                 |
| `legend={"location": ..., "alignment": ...}` | [`LEGEND_LOCATION`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.LEGEND_LOCATION), [`LEGEND_ALIGN`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.LEGEND_ALIGN) |
| `show_grid`                                  | [`SHOW_GRID`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.SHOW_GRID)                                                                                                                                   |
| `value_format`                               | [`VALUE_FORMAT`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.VALUE_FORMAT)                                                                                                                             |
| `sort`                                       | [`SORT`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.SORT)                                                                                                                                             |
| `emphasis`                                   | [`EMPHASIS`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.EMPHASIS)                                                                                                                                     |

## Composition

Whether the figure composes with each composition function.

| Function                                                                                       | Composes |
| ---------------------------------------------------------------------------------------------- | -------- |
| [`Grid`](https://eriknovak.github.io/datachart/1.2.0/references/utils/#datachart.utils.Grid)   | yes      |
| [`Panel`](https://eriknovak.github.io/datachart/1.2.0/references/utils/#datachart.utils.Panel) | yes      |
