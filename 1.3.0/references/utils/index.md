# Utils Module

## datachart.utils

The module containing the `utils`.

The `utils` module provides a set of public utilities for the package: the composition of finished figures (`Panel`, `Grid`, `Annotate`), saving them (`save_figure`), the figure type every chart function returns (`DatachartFigure`), and the statistics behind the charts (`stats`).

This module exports only the public API intended for end users. Internal implementation details are located in the `_internal` submodule and should not be imported directly by external code.

## Choosing a Utility

Everything here takes or returns the figure a chart function returns: three ways to compose finished figures, one to save them, and the statistics behind them.

| I want to…                                                            | Use                                                                                    | Guide                                                                                                         |
| --------------------------------------------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| draw several charts in one coordinate space, with a second value axis | [`Panel`](#datachart.utils.Panel)                                                      | [Panel](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/utility/panel/index.md)                     |
| lay charts out side by side or in rows                                | [`Grid`](#datachart.utils.Grid)                                                        | [Grid](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/utility/grid/index.md)                       |
| add notes to a figure that is already drawn                           | [`Annotate`](#datachart.utils.Annotate)                                                | [Text Annotations](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/utility/annotations/index.md)    |
| write a figure to disk, in one format or several                      | [`save_figure`](#datachart.utils.save_figure)                                          | [Saving Figures](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/utility/saving/index.md)           |
| compute the number a chart shows                                      | [`stats`](https://eriknovak.github.io/datachart/1.3.0/references/utils/stats/index.md) | [Statistics](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/utility/stats/index.md)                |
| annotate or check the type of a figure a chart returned               | [`DatachartFigure`](#datachart.utils.DatachartFigure)                                  | [Interactive Figures](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/utility/interactive/index.md) |

## Composition

### datachart.utils.Panel

```
Panel(
    charts: list[plt.Figure | PanelItemSettingAttrs],
    *,
    title: str | None = None,
    description: str | None = None,
    caption: str | None = None,
    xlabel: str | None = None,
    ylabel_left: str | None = None,
    ylabel_right: str | None = None,
    figsize: FIG_SIZE | tuple[float, float] | None = None,
    show_legend: bool | None = None,
    legend: LegendSettingAttrs | None = None,
    show_grid: SHOW_GRID | str | bool | None = None,
    auto_secondary_axis: float | None = None,
    xmin: float | None = None,
    xmax: float | None = None,
    ymin: int | float | None = None,
    ymax: int | float | None = None,
    ymin_right: float | None = None,
    ymax_right: float | None = None,
    scalex: AXIS_SCALE | str | None = None,
    scaley: AXIS_SCALE | str | None = None,
    scaley_right: AXIS_SCALE | str | None = None,
    xticks: list[int | float | datetime] | None = None,
    xticklabels: list[str] | None = None,
    xtickrotate: int | None = None,
    yticks: list[int | float] | None = None,
    yticklabels: list[str] | None = None,
    ytickrotate: int | None = None,
    xticks_format: (
        VALUE_FORMAT | DATE_FORMAT | str | None
    ) = None,
    yticks_format: (
        VALUE_FORMAT | DATE_FORMAT | str | None
    ) = None,
    bar_mode: BAR_MODE | str | None = None,
    aspect_ratio: ASPECT_RATIO | str | None = None,
    emphasis_rule: EmphasisRuleAttrs | None = None
) -> DatachartFigure
```

Overlay rendered chart figures in one coordinate space.

Combines different chart types (LineChart, BarChart, ScatterChart, Histogram, BoxPlot, SwarmPlot) on a single plot, drawn in the order provided. Two value axes (primary and secondary) are supported for handling different scales.

A panel has an orientation, inferred from its figures: it is horizontal when every bar chart and histogram in it is horizontal, vertical otherwise. Mixing the two orientations raises `ValueError`. The *value axis* carries the quantities — y in a vertical panel, x in a horizontal one — and the *category axis* is the other. The parameters keep their spelling but address the axis by role: `ylabel_left`/`ylabel_right`, `ymin`/`ymax`, `ymin_right`/`ymax_right` and `scaley`/`scaley_right` set the primary/secondary value axis, `xlabel`, `xmin`/`xmax` and `scalex` the category axis. In a horizontal panel the secondary value axis sits at the top, so `"y_axis": "left"` means the bottom axis and `"right"` the top one, and the legend suffixes become `(B)`/`(T)`. Line and scatter figures follow the panel: in a horizontal panel their `x` runs along the category axis and their `y` along the value axis, so the same `LineChart` overlays vertical and horizontal bars.

Each axis keeps the scale its figures were built with: a figure drawn with `scaley="log"` stays log in the panel, on whichever value axis it lands. A figure that set no scale takes the one its axis resolves to. The panel's own `scalex`, `scaley` and `scaley_right` override that per axis; where two figures on one axis each set a different scale, the first one wins and the panel warns (`overlay_warn_scale_conflict` in the config). The two value axes scale independently, so linear bars on the primary axis against a log line on the secondary one is one panel.

Each axis keeps the ticks its figures were built with. The panel's own tick parameters override them per setting: the `x` ones on the category axis, the `y` ones on the primary value axis. The secondary value axis keeps its figures' ticks, unless `yticks_format` fits only that axis.

Dates and numbers never share a value axis: "auto" figures of dates go to one side and figures of numbers to the other.

Panel figures nest: `Panel([Panel([f1, f2]), f3])` is equivalent to `Panel([f1, f2, f3])`, to any depth. A nested panel contributes its figures with their per-figure options, axis scales and `bar_mode` intact, while the other panel-level settings (title, labels, limits, ticks, ...) always come from the outermost call. Dict options on a nested panel override its per-figure options only when explicitly given.

Examples:

```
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
```

| PARAMETER             | DESCRIPTION                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `charts`              | The figures to overlay. Each item is either a bare matplotlib Figure created by a datachart chart function — including another Panel figure, which flattens into this one — or a dict with a "figure" key plus optional per-figure options: - "y_axis": "left", "right", or "auto" (chart figures default to "auto"; a nested panel's figures keep their own assignment). "left"/"right" name the primary/secondary value axis — the bottom/top axis in a horizontal panel - "z_order": Integer for layering control (higher values on top) - "legend_label": Custom legend label (overrides chart subtitle) - "emphasis": "background" or "highlight" role for every layer of this figure. Background layers are muted (theme muted color, lowered alpha, behind the others) and left out of the legend unless legend sets show_muted; highlight layers come to the front among the data layers, with a slightly wider line, a thin outline or a soft halo unless every other layer is muted. A nested panel's figures keep their own roles. **TYPE:** \`list\[plt.Figure |
| `title`               | Title for the combined chart. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `description`         | Quieter text under the title, for the measure and unit, wrapped to the width the layout gives the plot; it takes the title's place when there is no title. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `caption`             | One quiet line at the foot of the figure, for the source and notes. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `xlabel`              | Label for the category axis. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `ylabel_left`         | Label for the primary value axis. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `ylabel_right`        | Label for the secondary value axis (if using dual axes). **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `figsize`             | Size of the figure (width, height) in inches. **TYPE:** \`FIG_SIZE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `show_legend`         | Whether to show the legend. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `legend`              | The per-figure legend setting: title, location, column count, alignment and show_muted; each field falls back to the theme. Its show_muted decides for every composed figure, and lists muted series last. See LegendSettingAttrs. **TYPE:** \`LegendSettingAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `show_grid`           | Which grid lines to show ("x", "y", "both", or None); False draws none. These name the matplotlib axes literally. **TYPE:** \`SHOW_GRID                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `auto_secondary_axis` | Threshold ratio for automatic secondary axis creation. Default is taken from config (overlay_auto_threshold, default 3.0). **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `xmin`                | Minimum value for the category-axis limits. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `xmax`                | Maximum value for the category-axis limits. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `ymin`                | Minimum value for the primary value-axis limits. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `ymax`                | Maximum value for the primary value-axis limits. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `ymin_right`          | Minimum value for the secondary value-axis limits. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `ymax_right`          | Maximum value for the secondary value-axis limits. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `scalex`              | The category-axis scale ("linear", "log", "symlog", "asinh"). Default: the scale of the first figure that was built with one. See AXIS_SCALE. **TYPE:** \`AXIS_SCALE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `scaley`              | The primary value-axis scale. Default: the scale of the first figure on that axis that was built with one. **TYPE:** \`AXIS_SCALE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `scaley_right`        | The secondary value-axis scale. Default: the scale of the first figure on that axis that was built with one. Inert on a polar panel, which has no secondary axis. **TYPE:** \`AXIS_SCALE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `xticks`              | The category-axis tick positions. Default: the ticks of the figures. New positions drop the figures' own tick labels. Bars, boxes and other labelled categories place their own ticks, so positions are rejected there. **TYPE:** \`list\[int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `xticklabels`         | The category-axis tick labels, one per tick. On labelled categories they replace the names, in the order drawn. **TYPE:** \`list[str]                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `xtickrotate`         | The rotation of the category-axis tick labels, in degrees. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `yticks`              | The primary value-axis tick positions. Default: the ticks of the figures on that axis. **TYPE:** \`list\[int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `yticklabels`         | The primary value-axis tick labels, one per tick. **TYPE:** \`list[str]                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `ytickrotate`         | The rotation of the primary value-axis tick labels, in degrees. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `xticks_format`       | The category-axis tick format: a value format, or a date format on a date axis. Default: the format of the first figure that was built with one. See VALUE_FORMAT and DATE_FORMAT. **TYPE:** \`VALUE_FORMAT                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `yticks_format`       | The value-axis tick format, as xticks_format. It lands on the primary value axis, or on the secondary one when only that axis holds what it formats: dates or numbers. Beside dates, a %d style string is a date format; format numbers with "{x:.1f}". Default: on each value axis, the format of the first figure on it that was built with one. **TYPE:** \`VALUE_FORMAT                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `bar_mode`            | How bar and histogram series share the axis: "group" (side-by-side bars; histograms overlay), "stack" (stacked), or "overlay" (overlapping). Default: the mode of the first figure that was built with one, then the config (overlay_bar_mode, default "group"). Lollipop bar figures take no "stack" mode, and figures built with a stack_group take only "group", where bars of one stack group stack across figures. See BAR_MODE. **TYPE:** \`BAR_MODE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `aspect_ratio`        | The aspect ratio of the axes box; "geographic" keeps a map of longitude against latitude at true proportions. Default: "auto". See ASPECT_RATIO. **TYPE:** \`ASPECT_RATIO                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `emphasis_rule`       | A rule that highlights the composed series matching it and mutes the rest: {"above": v} or {"below": v} (strict), {"between": (lo, hi)} (inclusive), {"top": n} or {"bottom": n}, read against a summary of each series' own value-axis values, chosen by by: "mean" (default), "median", "min", "max", or "sum". A figure's "emphasis" role or a role its records carry wins, and a count ranks across every composed series. See EmphasisRuleAttrs. **TYPE:** \`EmphasisRuleAttrs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |

| RETURNS           | DESCRIPTION                                         |
| ----------------- | --------------------------------------------------- |
| `DatachartFigure` | A matplotlib Figure containing the overlaid charts. |

| RAISES       | DESCRIPTION                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ValueError` | If charts is empty, an item is not a figure or a valid dict (an unknown key, a y_axis other than "left", "right" or "auto", a non-integer z_order), the legend location is unknown, a figure cannot be overlaid (missing metadata, Grid figure), the figures mix horizontal and vertical orientations, the panel stacks a lollipop bar figure, a figure built with a stack_group meets the "stack" or "overlay" bar mode, xticks is given where the figures have labelled categories, or a y_axis puts dates and numbers on one value axis. |
| `TypeError`  | If description or caption is not a string.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |

### datachart.utils.Grid

```
Grid(
    charts: (
        list[plt.Figure | GridItemSettingAttrs]
        | list[list[plt.Figure | None]]
    ),
    *,
    title: str | None = None,
    description: str | None = None,
    caption: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    max_cols: int | None = None,
    figsize: FIG_SIZE | tuple[float, float] | None = None,
    sharex: bool | None = None,
    sharey: bool | None = None,
    show_legend: bool | None = None,
    legend: LegendSettingAttrs | None = None,
    show_grid: SHOW_GRID | str | bool | None = None,
    xmin: float | None = None,
    xmax: float | None = None,
    ymin: int | float | None = None,
    ymax: int | float | None = None,
    aspect_ratio: ASPECT_RATIO | str | None = None,
    scalex: AXIS_SCALE | str | None = None,
    scaley: AXIS_SCALE | str | None = None
) -> DatachartFigure
```

Arrange rendered chart figures in a grid.

Each figure's chart is redrawn into its grid cell. Nested rows define the layout directly: every inner list is one grid row, and a shorter row's cells stretch to fill the width. A flat list uses an automatic uniform grid governed by `max_cols`, with a `layout_spec` escape hatch for irregular grids (rowspans).

Grids nest: a Grid figure placed in a cell occupies exactly that cell and rebuilds its internal layout inside it, to any depth. The nested grid keeps its own title (a heading spanning its subgrid) and its own sharex/sharey among its own cells; the outer grid's sharex/sharey applies only to its top-level cells. Panel figures also nest in a cell; the reverse — a Grid figure inside a Panel — stays an error.

The grid's title, axis labels and legend are drawn once for the whole figure. Its limits, scales, `show_grid` and `aspect_ratio` apply to every cell, nested grids included; one left unset keeps what each cell's chart was built with.

Series that share a label (their chart's `subtitle`, or the `legend_label` of a single-series figure in a `Panel`) draw in one colour across every cell, nested grids and subplot figures included. The first cell that shows a label decides its colour: a colour set in that chart's style, else the next palette colour. A series with a colour set in its own chart's style keeps that colour in every cell. Unlabelled series keep the colours their chart draws alone, and muted series keep the muted colour.

Examples:

```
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
```

| PARAMETER      | DESCRIPTION                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `charts`       | Either nested rows — each inner list is one grid row of bare matplotlib Figures (or None for a blank cell) — or a flat list whose items are bare figures or dicts with a "figure" key and an optional "layout_spec" dict ('row', 'col', 'rowspan', 'colspan'). Nested rows and layout_spec cannot be mixed. **TYPE:** \`list\[plt.Figure                                                                                                                                                                                                                             |
| `title`        | Optional title for the combined figure. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `description`  | Quieter text under the grid title, for the measure and unit, wrapped to the width the layout gives the plot. A nested grid keeps its own under its heading. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                          |
| `caption`      | One quiet line at the foot of the grid, below the x label, for the source and notes. A nested grid keeps its own under its footer. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `xlabel`       | Optional x-axis label for the whole grid, drawn once below every cell. A nested grid keeps its own as a footer of its cell. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `ylabel`       | Optional y-axis label for the whole grid, drawn once to the left of every cell. A nested grid keeps its own beside its cell. **TYPE:** \`str                                                                                                                                                                                                                                                                                                                                                                                                                         |
| `max_cols`     | Maximum number of columns for the flat-list automatic grid. Default: 4. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `figsize`      | Size of the combined figure (width, height) in inches. If None, calculated from the first figure's size. **TYPE:** \`FIG_SIZE                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `sharex`       | Whether to share the x-axis across all subplots. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `sharey`       | Whether to share the y-axis across all subplots. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `show_legend`  | Whether to show one legend for the whole grid. It gathers the entries of every top-level cell and lists each label once, in order of first appearance. A cell's own legend stays. **TYPE:** \`bool                                                                                                                                                                                                                                                                                                                                                                   |
| `legend`       | The per-figure legend setting: title, location, column count, alignment and show_muted; each field falls back to the theme. The location picks the grid edge the legend sits on: an outside location its edge, "upper center" the top, "lower center" the bottom, "center left" the left, and any other the right. A set show_muted decides for every cell; unset, each cell keeps its own. In the grid legend a label drawn unmuted in any cell keys in its color, and labels muted in every cell come last. See LegendSettingAttrs. **TYPE:** \`LegendSettingAttrs |
| `show_grid`    | Which grid lines every cell shows (e.g., "both", "x", "y"); False draws none. Default: each cell's own. **TYPE:** \`SHOW_GRID                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `xmin`         | Minimum value for the x-axis limits of every cell. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `xmax`         | Maximum value for the x-axis limits of every cell. **TYPE:** \`float                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `ymin`         | Minimum value for the y-axis limits of every cell. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `ymax`         | Maximum value for the y-axis limits of every cell. **TYPE:** \`int                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `aspect_ratio` | The aspect ratio of every cell's axes box; "geographic" keeps a map of longitude against latitude at true proportions. Default: each cell's own. See ASPECT_RATIO. **TYPE:** \`ASPECT_RATIO                                                                                                                                                                                                                                                                                                                                                                          |
| `scalex`       | The x-axis scale of every cell ("linear", "log", "symlog", "asinh"). Default: each cell's own. **TYPE:** \`AXIS_SCALE                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `scaley`       | The y-axis scale of every cell. Default: each cell's own. **TYPE:** \`AXIS_SCALE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |

| RETURNS           | DESCRIPTION                                                     |
| ----------------- | --------------------------------------------------------------- |
| `DatachartFigure` | A new matplotlib Figure containing all charts in a grid layout. |

| RAISES       | DESCRIPTION                                                                                                                                                                                                                                                                                                              |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `ValueError` | If charts is empty, rows are mixed with flat items, a cell is invalid, two layout_spec cells overlap, max_cols is not a positive integer, the legend location is unknown, a figure cannot be composed (missing metadata), a log scale meets a non-positive value, or cells that share an axis give it dates and numbers. |
| `TypeError`  | If description or caption is not a string.                                                                                                                                                                                                                                                                               |

### datachart.utils.Annotate

```
Annotate(
    figure: plt.Figure,
    texts: TextSettingAttrs | list[TextSettingAttrs],
) -> DatachartFigure
```

Add text annotations to an already rendered figure.

Returns a new figure with the annotations riding the figure's chart metadata, styled by the current theme at call time — so they follow themes and survive `Panel` and `Grid` composition. The source figure and its charts are never modified.

Works on chart figures (including polar ones), `Panel` output, and multi-subplot figures (`subplots=True`). On a multi-subplot figure every text names its target with a 0-based `subplot` index in render order; the figure is redrawn with the same subplot layout — each subplot scales on its own, without the source's `sharex`/`sharey`, which a `Grid` cell of the result restores — and the texts ride the per-subplot panels only, so they show in `Grid` cells but not in a `Panel` overlay of the figure. Grid figures are rejected — annotate the sources before composing.

Examples:

```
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
```

| PARAMETER | DESCRIPTION                                                                                                                                                                                                                                                                                                                        |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `figure`  | A figure created by a datachart chart function or Panel. **TYPE:** `plt.Figure`                                                                                                                                                                                                                                                    |
| `texts`   | The text annotation(s) to add. Each annotation places text at (x, y) — data coordinates by default, axes fractions with "coords": "axes" — draws a connector to the optional target data point, and takes a per-text style override. On a multi-subplot figure each one also names its subplot index. **TYPE:** \`TextSettingAttrs |

| RETURNS           | DESCRIPTION                                         |
| ----------------- | --------------------------------------------------- |
| `DatachartFigure` | A new matplotlib Figure with the annotations added. |

| RAISES       | DESCRIPTION                                                                                                                                                                              |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ValueError` | If the figure has no chart metadata or is a Grid figure; if a text names a subplot on a single-panel figure; if, on a multi-subplot figure, a text names no subplot or one out of range. |

## Output

### datachart.utils.save_figure

```
save_figure(
    figure: plt.Figure,
    path: str | os.PathLike,
    dpi: int = 300,
    fmt: (
        FIG_FORMAT | str | list[FIG_FORMAT | str] | None
    ) = None,
    transparent: bool = False,
) -> list[str]
```

Save the figure to one or more files.

Writes the rendered figure to disk in the format given by `fmt` or, when omitted, by the file extension. Use a vector format (PDF, SVG) for print and papers, PNG with `dpi` >= 300 for raster deliverables, and `transparent=True` to drop the figure background for slides and web pages. The theme is already baked into the figure, so saving never consults the global config.

Pass a list of formats to write the same figure several times in one call. `path` is then a stem: its extension is dropped when it names a supported format, and one file per format is written next to it. `dpi` and `transparent` apply to every file.

Examples:

```
>>> # 1. create the figure
>>> from datachart.charts import LineChart
>>> figure = LineChart({...})
```

```
>>> # 2. save the figure
>>> from datachart.utils.figure import save_figure
>>> from datachart.constants import FIG_FORMAT
>>> path = "/path/to/save/chart.png"
>>> save_figure(figure, path, dpi=300, fmt=FIG_FORMAT.PNG, transparent=True)
```

```
>>> # 3. save the same figure as a PDF and a PNG
>>> save_figure(figure, "/path/to/save/chart", fmt=[FIG_FORMAT.PDF, FIG_FORMAT.PNG])
['/path/to/save/chart.pdf', '/path/to/save/chart.png']
```

| PARAMETER     | DESCRIPTION                                                                                                                                     |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `figure`      | The figure to save. **TYPE:** `plt.Figure`                                                                                                      |
| `path`        | The path where the figure is saved. A stem when fmt is a list. **TYPE:** \`str                                                                  |
| `dpi`         | The DPI of the figure. **TYPE:** `int` **DEFAULT:** `300`                                                                                       |
| `fmt`         | The format of the figure, or a list of formats to write. If None, the format will be determined from the file extension. **TYPE:** \`FIG_FORMAT |
| `transparent` | Whether to make the background transparent. **TYPE:** `bool` **DEFAULT:** `False`                                                               |

| RETURNS     | DESCRIPTION                                             |
| ----------- | ------------------------------------------------------- |
| `list[str]` | The paths written, in the order the formats were given. |

| RAISES       | DESCRIPTION              |
| ------------ | ------------------------ |
| `ValueError` | If fmt is an empty list. |

## The Figure

Every chart function and composition returns a `DatachartFigure`: a matplotlib `Figure` the caller owns, shown by `show()`. Annotate a variable with it, or `isinstance`-check a figure a caller hands you. `Panel` and `Grid` accept any matplotlib figure a chart function returned.

### datachart.utils.DatachartFigure

Bases: `Figure`

A figure owned by the caller, never registered with pyplot.

Creating a chart never displays it and never accumulates global state; call `show()` to display the figure — inline in notebooks, in a GUI window in scripts.

#### show

```
show(warn: bool = True, interactive: bool = False)
```

Display the figure.

Showing is the only way a figure appears: in notebooks the figure is displayed inline as a PNG payload; elsewhere it is adopted into pyplot's figure manager and shown via `plt.show()`, so a GUI window opens where a backend supports one.

With `interactive=True` the figure becomes zoomable and pannable and hovering a mark shows its data: in notebooks the figure is displayed on an `ipympl` widget canvas with the matplotlib toolbar, in scripts the GUI window's toolbar already provides zoom and pan. Hovering a mark of any chart type annotates it with the series' legend label and one `name: value` line per field of the mark: its axis coordinates, named after the axis labels when set, or the summary an aggregate mark stands for — a box its quartiles, a histogram bin its range and count, a sankey link its endpoints and flow. The annotation wears the theme's text annotation style. The optional dependencies come with the `interactive` extra: `pip install "datachart[interactive]"`.

| PARAMETER     | DESCRIPTION                                                                                                         |
| ------------- | ------------------------------------------------------------------------------------------------------------------- |
| `warn`        | If True, warn when the backend cannot open a window. **TYPE:** `bool` **DEFAULT:** `True`                           |
| `interactive` | If True, display the figure with zoom, pan, and hover-to-inspect annotations. **TYPE:** `bool` **DEFAULT:** `False` |

| RAISES        | DESCRIPTION                                                       |
| ------------- | ----------------------------------------------------------------- |
| `ImportError` | If interactive is True and ipympl or mplcursors is not installed. |
