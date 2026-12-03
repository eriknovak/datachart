# Forest Chart

A forest chart shows an estimate and its interval for every row, so the reader sees at once which rows sit inside a reference range and which do not, and how sure each estimate is. It is the figure behind an equivalence test, a subgroup analysis or a meta-analysis: a marker at each estimate, a line from its low to its high bound, and a band or a line to judge them against. This guide shows how to create forest charts with the [datachart.charts.ForestChart](https://eriknovak.github.io/datachart/1.2.0/references/charts/forestchart/#datachart.charts.ForestChart) function, starting with the basics and building up to worked examples.

Looking for a specific customization? Jump straight to the [quick reference](#customizing-the-forest-chart), which maps common tasks to the parameter or style attribute you need.

```
from datachart.charts import ForestChart
```

## Basics

The examples in this guide share one dataset: a small open model fine-tuned for Slovenian information extraction, compared with a large hosted model on seven test sets in three task families. Each row holds the difference in F1 score, the small model minus the large one, in points, with a 95% bootstrap interval (resampling the test set to get a range for the difference). The values are illustrative, shaped like the equivalence test that motivated the chart. The question is whether the small model is as good as the large one: a difference whose whole interval sits within ±5 points counts as equivalent. The data lives in a hidden cell; `tests` holds one record per test set, `more` adds five harder test sets, and `second` holds the same comparison for a second small model.

Each record is a dictionary with a `label` (the row), an `estimate`, and its `low` and `high` bounds, here with the `group` the test set belongs to:

```
tests[:3]
```

**Basic example.** Only the `data` argument is required. Every record is one row, the first at the top: a marker at its estimate and a capped line from its low to its high bound. The records carry a `group`, so the rows draw in blocks under a bold header per group:

```
ForestChart(
    # add the data to the chart
    data=tests
).show()
```

## Customizing the Forest Chart

Every customization is either a keyword argument of `ForestChart` or a `plot_forest_*` attribute of its `style` dictionary. The table maps common tasks to the one you need and links to the subsection that shows it.

| I want to…                                        | Use                                               | See                                                                                                       |
| ------------------------------------------------- | ------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| add a title and axis labels                       | `title`, `xlabel`, `ylabel`                       | [Title, axis labels and limits](#title-axis-labels-and-limits)                                            |
| fix the value axis range                          | `xmin`, `xmax`, `ymin`, `ymax`                    | [Title, axis labels and limits](#title-axis-labels-and-limits)                                            |
| resize the figure                                 | `figsize`                                         | [Figure size and grid](#figure-size-and-grid)                                                             |
| change the grid lines                             | `show_grid`                                       | [Figure size and grid](#figure-size-and-grid)                                                             |
| split the rows into named blocks                  | the `"group"` key of a record                     | [Group blocks](#group-blocks)                                                                             |
| print each estimate and interval beside its row   | `show_values`, `values_title`, `value_format`     | [Value column](#value-column)                                                                             |
| replace one row's cell with a note                | the `"text"` key of a record                      | [Value column](#value-column)                                                                             |
| mark a reference range or value                   | `vspans`, `hspans`, `vlines`, `hlines`            | [Reference bands and lines](#reference-bands-and-lines)                                                   |
| order the rows by estimate                        | `sort`                                            | [Row order](#row-order)                                                                                   |
| run the estimates up the page                     | `orientation`                                     | [Orientation](#orientation)                                                                               |
| highlight some rows, mute the rest                | `emphasis_rule`, the `"emphasis"` key of a record | [Emphasis](#emphasis)                                                                                     |
| give one group its own color or marker            | `group_style`                                     | [Group style](#group-style)                                                                               |
| change the marker, the caps and the interval line | `marker`, `style={"plot_forest_cap_size": ...}`   | [Forest style](#forest-style)                                                                             |
| put a note on the chart                           | `texts`                                           | [Text annotations](#text-annotations)                                                                     |
| compare two sets of estimates on the same rows    | `data` as a list of lists, `subtitle`             | [Multiple Forest Charts](#multiple-forest-charts)                                                         |
| draw each set in its own subplot                  | `subplots`, `sharex`, `sharey`, `max_cols`        | [Subplots](#subplots)                                                                                     |
| combine with other charts                         | `Panel`, `Grid`                                   | [Composing forest charts](#composing-forest-charts)                                                       |
| use a logarithmic value axis                      | `scaley`                                          | [Axis scales](#axis-scales)                                                                               |
| restyle every chart at once                       | `config.set_theme`                                | [Themes](#themes)                                                                                         |
| save the chart to a file                          | `save_figure`                                     | [Saving Figures](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/saving/index.md) guide |

The parameters that accept a constant, with the class in [datachart.constants](https://eriknovak.github.io/datachart/1.2.0/references/constants/index.md) that lists its values:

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

The full list of style attributes is in the [datachart.typings.ForestStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/charts/forestchart/#datachart.typings.ForestStyleAttrs) type; the full list of parameters is in the [datachart.charts.ForestChart](https://eriknovak.github.io/datachart/1.2.0/references/charts/forestchart/#datachart.charts.ForestChart) reference.

### Title, axis labels and limits

Without a title and axis labels the reader cannot tell what the estimates measure or which way a positive difference points; `title`, `xlabel` and `ylabel` say it. The axis arguments are spatial: in the default horizontal chart `xlabel` names the value axis. `xmin` and `xmax` fix the value axis range, and an interval that runs past it ends in an arrowhead at the frame, so a fixed range never hides that a bound lies further out. Here the range stops at −8, and the SloREL and News-Ev-sl intervals, which reach −9.8 and −8.1, end in arrowheads:

```
ForestChart(
    data=tests,
    # add the title and the value axis label
    title="Small model vs large model",
    xlabel="Small model minus large model (F1 points)",
    # fix the value axis range; the cut interval ends in an arrowhead
    xmin=-8,
    xmax=6,
).show()
```

### Figure size and grid

Every row needs height, and a chart with a few rows should not get much. `figsize` takes a `(width, height)` tuple in inches or one of the presets in [datachart.constants.FIG_SIZE](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.FIG_SIZE).

The grid lines carry an estimate across to the value axis. By default they follow the values, whichever way the chart runs; `show_grid` takes a [SHOW_GRID](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.SHOW_GRID) member or `False` to draw none:

```
from datachart.constants import FIG_SIZE, SHOW_GRID

ForestChart(
    data=tests,
    title="Small model vs large model",
    xlabel="Small model minus large model (F1 points)",
    # a full-width, medium-height figure
    figsize=FIG_SIZE.FULL_MEDIUM,
    # no grid lines
    show_grid=False,
).show()
```

### Group blocks

Seven test sets read faster as three task families than as one list. A record's `group` key puts it in a block: blocks draw in the order their groups first appear, each opens with a header row naming the group in bold, the row names sit indented under it, and a thin rule separates the blocks across the names, the plot and the value column. Every row keeps the same color, because the headers already name the groups. Records without a `group` form one block of their own, and a chart without groups draws a plain list. The `plot_forest_header_weight`, `plot_forest_indent`, `plot_forest_rule_color` and `plot_forest_rule_width` style attributes set the look of the blocks; a rule width of `0` draws no rules:

```
ForestChart(
    data=tests,
    title="Small model vs large model",
    xlabel="Small model minus large model (F1 points)",
    # a deeper indent and a darker rule between the blocks
    style={"plot_forest_indent": 20, "plot_forest_rule_color": "#888888"},
).show()
```

### Value column

A reader who needs the numbers should not have to read them off the axis. `show_values=True` prints a value column past the far side of the frame, one cell per row: the estimate, aligned on its last digit, then its `[low, high]` bracket. `values_title` heads the column, level with the top of the frame, and `value_format` formats every number in the column and in the hover text: a [VALUE_FORMAT](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.VALUE_FORMAT) constant or any `"{x:.1f}"`, `"{:+.1f}"` or `"%g"` style string. A record's `text` key replaces its cell with a note, and a record without an estimate keeps its row, draws no mark, and reads `n/a`. The column sits outside the frame, so grid lines and bands never run under it, and the layout shrinks the plot to make room:

```
data = tests + [
    {"label": "SloIE triples", "estimate": None, "low": None, "high": None, "group": "Relations"},
    {"label": "SloBENCH COPA", "estimate": 2.8, "low": -0.4, "high": 5.9,
     "group": "Events", "text": "excluded: leakage"},
]

ForestChart(
    data=data,
    title="Small model vs large model",
    xlabel="Small model minus large model (F1 points)",
    # print each estimate and interval, under a heading
    show_values=True,
    values_title="Difference [95% CI]",
    value_format="{x:.1f}",
).show()
```

### Reference bands and lines

An estimate means little until it is held against the range that matters. An equivalence margin is a reference band and a zero line is a reference line, so `vspans` and `vlines` (or `hspans` and `hlines` in a vertical chart) draw them with no option of the chart's own. The marks draw above both, so a zero line never cuts a marker. A band's `label` names it in the legend, which `show_legend=True` turns on; the header rows name the groups, so the legend lists only the references:

```
MARGIN = {"xmin": -5, "xmax": 5, "label": "Equivalence margin (±5)"}
ZERO = {"x": 0, "style": {"plot_vline_color": "#404040", "plot_vline_width": 0.8}}

ForestChart(
    data=tests,
    title="Small model vs large model",
    xlabel="Small model minus large model (F1 points)",
    # the margin as a band, zero as a line
    vspans=MARGIN,
    vlines=ZERO,
    show_legend=True,
    show_values=True,
    values_title="Difference [95% CI]",
    value_format="{x:.1f}",
).show()
```

### Row order

The input order is the order the test sets were run in; ranking them by the difference shows where the small model falls furthest behind. `sort` orders the rows by estimate within each group ([SORT](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.SORT)): `SORT.ASCENDING` puts the smallest first, `SORT.DESCENDING` the largest, `None` keeps the input order. The groups keep their order, ties keep the input order, and a row without an estimate sorts last:

```
from datachart.constants import SORT

ForestChart(
    data=tests,
    title="Small model vs large model, largest shortfall first",
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines=ZERO,
    # the largest shortfall first in every group
    sort=SORT.ASCENDING,
).show()
```

### Orientation

A difference reads as a rise or a fall when the values run up the page. `orientation=ORIENTATION.VERTICAL` ([ORIENTATION](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.ORIENTATION)) draws one column per row, the first at the left. The value column moves above the frame as two-line cells, the estimate over its bracket, and a bracket under the names ties each group to its columns. Names that do not fit flat wrap at spaces and hyphens, and rotate when even that does not fit. Two-line cells crowd past about seven columns, so a longer list reads better horizontally:

```
from datachart.constants import ORIENTATION

ForestChart(
    data=tests,
    title="Small model vs large model",
    ylabel="Small model minus large model (F1 points)",
    # run the estimates up the page
    orientation=ORIENTATION.VERTICAL,
    hspans={"ymin": -5, "ymax": 5, "label": "Equivalence margin (±5)"},
    hlines={"y": 0, "style": {"plot_hline_color": "#404040", "plot_hline_width": 0.8}},
    show_legend=True,
    show_values=True,
    values_title="Difference [95% CI]",
    value_format="{x:.1f}",
    figsize=FIG_SIZE.FULL_MEDIUM,
).show()
```

### Emphasis

When one row is the point of the figure, the others should step back. `emphasis_rule` highlights the rows whose estimate matches it and mutes the rest: `{"above": v}` or `{"below": v}` (strict), `{"between": (lo, hi)}` (inclusive), `{"top": n}` or `{"bottom": n}` ([EmphasisRuleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.EmphasisRuleAttrs)). A muted row draws in the theme's muted grey and its cell fades with it. A record's own `emphasis` key wins over the rule, and a row without an estimate never matches. The [Highlighting](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/highlighting/index.md) guide shows emphasis on every chart. Here the rule picks the test sets where the small model trails by more than four points:

```
ForestChart(
    data=tests,
    title="Where the small model trails by more than four points",
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines=ZERO,
    # highlight the large shortfalls, mute the rest
    emphasis_rule={"below": -4},
    show_values=True,
    value_format="{x:.1f}",
).show()
```

### Group style

All rows share one color by default, but sometimes one group is different in kind, say the task family a model was not trained on. `group_style` maps a group name to a style dictionary laid over the chart's own style, the one way to give a group its own color or marker; any key it leaves out keeps the chart's value. A name no record uses raises an error, so a typo does not pass silently:

```
ForestChart(
    data=tests,
    title="Relations were held out of the fine-tuning",
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines=ZERO,
    # one group in its own color and marker
    group_style={"Relations": {"plot_forest_color": "#B5563A", "plot_forest_marker": "D"}},
).show()
```

### Forest style

The `style` dictionary sets the look of the marks: the estimate's color, size, marker and edge, the interval's color and width, and the size of the end caps; the attributes are listed in [datachart.typings.ForestStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/charts/forestchart/#datachart.typings.ForestStyleAttrs), and any attribute left out keeps the value of the active theme. `marker` sets the estimate marker from [LINE_MARKER](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.LINE_MARKER) on the call itself. The caps keep an end visible where it lands on a band edge; a cap size of `0` draws none. A square marker and a thicker, lighter interval put the weight on the estimate:

```
from datachart.constants import LINE_MARKER

ForestChart(
    data=tests,
    title="Small model vs large model",
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines=ZERO,
    # a square estimate
    marker=LINE_MARKER.SQUARE,
    # a larger mark, a thicker light interval and no caps
    style={
        "plot_forest_size": 60,
        "plot_forest_interval_color": "#9bbcd6",
        "plot_forest_interval_width": 2.5,
        "plot_forest_cap_size": 0,
    },
).show()
```

### Text annotations

Where a band marks a range, a note explains a row. `texts` places text on the chart, with an optional `target` to draw a connector to a point; the position is in data coordinates by default (the value and the row position in a horizontal chart) or in axes fractions with `"coords": "axes"`, which keeps the note in place whatever the axis limits. Row positions count from `0` at the top, and every header row takes a position of its own, so in `tests` the SloREL row sits at position `5`. The [Text Annotations](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/annotations/index.md) guide covers placement, connector looks and styling. The note below points at SloREL, the one relation task where the small model falls clearly short:

```
ForestChart(
    data=tests,
    title="Small model vs large model",
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines=ZERO,
    # a note pinned to the axes, pointing at SloREL's estimate
    texts={
        "text": "whole interval\nbelow zero",
        "x": 0.74,
        "y": 0.55,
        "coords": "axes",
        "target": (-6.1, 5),
    },
).show()
```

## Multiple Forest Charts

A list of record lists overlays several forest charts on the same rows, each in its own color from the palette, and `subtitle` names each one in the legend. The rows are the union of every list's rows, in first-seen order. The value column shows the first chart's numbers only, so two sets of cells never print over each other:

```
ForestChart(
    # two small models against the same large model
    data=[tests, second],
    subtitle=["Model A", "Model B"],
    title="Two small models vs the large model",
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines=ZERO,
    show_legend=True,
).show()
```

### Subplots

Overlaid intervals on the same row can hide each other. `subplots=True` draws each list in its own subplot instead, `max_cols` sets how many sit side by side, and `sharex` and `sharey` share an axis between them; with a shared category axis, a sorted chart takes the first subplot's row order so the rows line up:

```
ForestChart(
    data=[tests, second],
    subtitle=["Model A", "Model B"],
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines=ZERO,
    # one subplot per model, sharing the value and the category axes
    subplots=True,
    sharex=True,
    sharey=True,
    figsize=FIG_SIZE.FULL_MEDIUM,
).show()
```

### Composing forest charts

A forest chart sits on the same category index as the dumbbell chart and the box plot, so it composes with them in a [Panel](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/panel/index.md), and it fills one cell of a [Grid](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/grid/index.md) like any other chart. Here a grid puts the equivalence result next to the same rows ordered by the difference:

```
from datachart.utils import Grid

Grid(
    [
        [
            ForestChart(data=tests, title="Input order", vspans=MARGIN, vlines=ZERO),
            ForestChart(data=tests, title="Sorted", vspans=MARGIN, vlines=ZERO, sort=SORT.ASCENDING),
        ]
    ],
    xlabel="Small model minus large model (F1 points)",
    figsize=FIG_SIZE.FULL_MEDIUM,
).show()
```

## Additional Features

### Axis scales

Ratios, such as odds ratios and hazard ratios, are symmetric on a logarithmic scale: a ratio of 2 sits as far from 1 as a ratio of 0.5. `scaley` sets the scale of the value axis whichever way it runs, as on the box plot and the dumbbell chart. A log axis labels its powers of ten, so it reads best over a range of a decade or more. `ratios` holds illustrative odds ratios of four risk factors, from a strongly protective one to a strong risk:

```
from datachart.constants import AXIS_SCALE

ratios = [
    {"label": "Regular exercise", "estimate": 0.28, "low": 0.15, "high": 0.52},
    {"label": "Moderate drinking", "estimate": 0.85, "low": 0.62, "high": 1.17},
    {"label": "Obesity", "estimate": 2.4, "low": 1.6, "high": 3.6},
    {"label": "Smoking", "estimate": 6.1, "low": 3.9, "high": 9.5},
]

ForestChart(
    data=ratios,
    title="Odds ratio by risk factor",
    xlabel="Odds ratio (log scale)",
    # ratios read symmetrically around 1 on a log axis
    scaley=AXIS_SCALE.LOG,
    vlines={"x": 1, "style": {"plot_vline_color": "#404040"}},
    show_values=True,
    value_format="{x:.2f}",
).show()
```

### Themes

A theme sets the mark colors, the fonts and the furniture of every chart at once, which is the way to restyle a whole document rather than one chart. Apply one with [datachart.config.Config.set_theme](https://eriknovak.github.io/datachart/1.2.0/references/config/#datachart.config.Config.set_theme) as the [Themes](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/themes/index.md) guide shows; the style is resolved when the chart is built, so the theme can be reset right after the call:

```
from datachart.config import config
from datachart.constants import THEME

config.set_theme(THEME.DARK)
figure = ForestChart(
    data=tests,
    title="Small model vs large model",
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines={"x": 0},
    show_values=True,
    value_format="{x:.1f}",
)
config.set_theme(THEME.DEFAULT)
figure.show()
```

## Real-World Examples

The examples below put the features above to work on realistic data, each one answering a question. Each example says what its data is.

### Example 1: Is the Small Model as Good as the Large One? (An Equivalence Test, With a Margin Band, a Value Column and Muted Rows)

`more` holds all twelve test sets of the shared dataset, among them one that has no result yet, one excluded for training-data leakage, and one whose interval runs far below the rest (illustrative values). An equivalence test asks whether each interval lies inside the margin, so the margin is a band, zero is a line, the value column gives the numbers, and `emphasis_rule` mutes every row except the two test sets whose estimates lie outside the margin. The axis range stops at −11.5, so the long Janes-Ev interval ends in an arrowhead:

```
data = [dict(record) for record in more]
copa = next(record for record in data if record["label"] == "SloBENCH COPA")
copa["text"] = "excluded: leakage"

ForestChart(
    data=data,
    title="Is the small model equivalent to the large one?",
    xlabel="Small model minus large model (F1 points)",
    vspans=MARGIN,
    vlines=ZERO,
    xmin=-11.5,
    xmax=6.5,
    # mute every row except the estimates outside the margin
    emphasis_rule={"below": -5},
    show_legend=True,
    show_values=True,
    values_title="Difference [95% CI]",
    value_format="{x:.1f}",
    figsize=(7, 7.5),
).show()
```

### Example 2: Which Patients Benefit? (A Subgroup Analysis, Sorted Within Families, With a Rule)

`subgroups` holds illustrative hazard ratios of a new treatment against the standard one in eight patient subgroups of a trial, in three subgroup families. A ratio below 1 means fewer events under the new treatment. The question a subgroup analysis asks is whether the effect holds everywhere, so a line marks no effect at 1, the rows sort by the ratio within each family, the value column prints each ratio with its interval, and `emphasis_rule` highlights the subgroups with the strongest benefit. The ratios stay within one decade, so a linear axis reads them directly:

```
ForestChart(
    data=subgroups,
    title="Hazard ratio of the new treatment by subgroup",
    xlabel="Hazard ratio (below 1 favors the new treatment)",
    vlines={"x": 1, "style": {"plot_vline_color": "#404040", "plot_vline_width": 0.8}},
    # the strongest benefit first in every family
    sort=SORT.ASCENDING,
    show_values=True,
    values_title="HR [95% CI]",
    value_format="{x:.2f}",
    # the subgroups whose ratio is below 0.75
    emphasis_rule={"below": 0.75},
).show()
```

### Example 3: Did the Second Model Close the Gap? (Two Models Side by Side in a Grid, With a Shared Margin)

`tests` and `second` hold the same seven test sets for two small models (illustrative values). The question is whether the second model moved its intervals into the margin, so each model gets its own forest chart in one grid row, with the same value range so the intervals compare by position, and `emphasis_rule` highlights the rows whose estimate sits more than four points below zero:

```
def model(data, title):
    return ForestChart(
        data=data,
        title=title,
        vspans=MARGIN,
        vlines=ZERO,
        xmin=-10,
        xmax=6,
        emphasis_rule={"below": -4},
        show_values=True,
        value_format="{x:.1f}",
    )


Grid(
    [[model(tests, "Model A"), model(second, "Model B")]],
    title="Did the second model close the gap?",
    xlabel="Small model minus large model (F1 points)",
    figsize=(12, 4.5),
).show()
```
