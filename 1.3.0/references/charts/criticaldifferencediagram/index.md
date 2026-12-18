# CriticalDifferenceDiagram

Each model's average rank across many datasets, with a bar joining the models whose differences are not significant. The [Critical Difference Diagram guide](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/charts/criticaldifferencediagram/index.md) shows every feature on real data; this page is the contract: the function, the shape of its data, the keys `style` takes, and the constant each parameter accepts.

## Function

### datachart.charts.CriticalDifferenceDiagram

```
CriticalDifferenceDiagram(
    data: list[CriticalDifferenceRecordAttrs],
    *,
    test: CRITICAL_DIFFERENCE_TEST | str | None = None,
    alpha: float | None = None,
    higher_is_better: bool | None = None,
    show_values: bool | None = None,
    title: str | None = None,
    description: str | None = None,
    caption: str | None = None,
    figsize: FIG_SIZE | tuple[float, float] | None = None,
    style: (
        CriticalDifferenceStyleAttrs
        | list[CriticalDifferenceStyleAttrs | None]
        | None
    ) = None,
    label: str | list[str | None] | None = None,
    dataset: str | list[str | None] | None = None,
    value: str | list[str | None] | None = None
) -> DatachartFigure
```

Creates the critical difference diagram.

A critical difference diagram compares models scored on many datasets. Each model sits at its average rank (1 = best), and a bar joins the models of a tie group: those whose differences are not statistically significant. Use it to show which models lead a benchmark and which of them the evidence cannot separate. For the ranks, p-values and tie groups as numbers, use critical_difference.

Examples:

```
>>> from datachart.charts import CriticalDifferenceDiagram
>>> scores = {
...     "Forest": [0.91, 0.84, 0.88, 0.79, 0.93, 0.86, 0.90, 0.82],
...     "Boosting": [0.90, 0.86, 0.87, 0.81, 0.92, 0.88, 0.89, 0.83],
...     "Linear": [0.80, 0.75, 0.78, 0.70, 0.85, 0.77, 0.79, 0.72],
... }
>>> figure = CriticalDifferenceDiagram(
...     data=[
...         {"label": model, "dataset": f"task {n}", "value": accuracy}
...         for model, accuracies in scores.items()
...         for n, accuracy in enumerate(accuracies)
...     ],
...     title="Accuracy on eight tasks",
... )
```

| PARAMETER          | DESCRIPTION                                                                                                                                                                                                                                                                                                               |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `data`             | The scores: one {label, dataset, value} dict per model and dataset, where label names the model. A dataset that lacks a score for any model is dropped with one warning, and a record whose model or dataset name is None is left out. See CriticalDifferenceRecordAttrs. **TYPE:** `list[CriticalDifferenceRecordAttrs]` |
| `test`             | The test that compares each pair of models: "wilcoxon" (default), the Wilcoxon signed-rank test with Holm's correction, or "nemenyi", which also draws the critical distance above the axis. See CRITICAL_DIFFERENCE_TEST. **TYPE:** \`CRITICAL_DIFFERENCE_TEST                                                           |
| `alpha`            | The significance level, strictly between 0 and 1 (default 0.05). **TYPE:** \`float                                                                                                                                                                                                                                        |
| `higher_is_better` | Whether a higher score ranks better (default True); set it to False for errors or losses. **TYPE:** \`bool                                                                                                                                                                                                                |
| `show_values`      | Whether to write each model's average rank beside its name; shown unless set to False. **TYPE:** \`bool                                                                                                                                                                                                                   |
| `title`            | The title of the chart. **TYPE:** \`str                                                                                                                                                                                                                                                                                   |
| `description`      | Quieter text under the title, for the measure and unit, wrapped to the width the layout gives the plot; it takes the title's place when there is no title. **TYPE:** \`str                                                                                                                                                |
| `caption`          | One quiet line at the foot of the figure, for the source and notes. **TYPE:** \`str                                                                                                                                                                                                                                       |
| `figsize`          | The size of the figure as (width, height) in inches. When omitted, the height follows the number of models. Names too long for the width shrink, and a warning asks for a larger figsize when they still do not fit. See FIG_SIZE. **TYPE:** \`FIG_SIZE                                                                   |
| `style`            | The style of the diagram. See CriticalDifferenceStyleAttrs. **TYPE:** \`CriticalDifferenceStyleAttrs                                                                                                                                                                                                                      |
| `label`            | The key name in data for the model names (default: "label"). **TYPE:** \`str                                                                                                                                                                                                                                              |
| `dataset`          | The key name in data for the dataset names (default: "dataset"). **TYPE:** \`str                                                                                                                                                                                                                                          |
| `value`            | The key name in data for the scores (default: "value"). **TYPE:** \`str                                                                                                                                                                                                                                                   |

| RETURNS           | DESCRIPTION                                            |
| ----------------- | ------------------------------------------------------ |
| `DatachartFigure` | The figure containing the critical difference diagram. |

| RAISES       | DESCRIPTION                                                                                                                                                                           |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ValueError` | If data holds several lists of records, a record lacks a key, a model and dataset pair repeats, test or alpha is invalid, or fewer than three models or two complete datasets remain. |

## Data

Each record in `data` is a [`CriticalDifferenceRecordAttrs`](#datachart.typings.CriticalDifferenceRecordAttrs); the `label`, `dataset` and `value` parameters rename its keys.

### datachart.typings.CriticalDifferenceRecordAttrs

Bases: `TypedDict`

One score of the critical difference diagram: a model on a dataset.

| ATTRIBUTE | DESCRIPTION                                                                                                           |
| --------- | --------------------------------------------------------------------------------------------------------------------- |
| `label`   | The name of the model. **TYPE:** `str`                                                                                |
| `dataset` | The name of the dataset the model was scored on. **TYPE:** `str`                                                      |
| `value`   | The model's score on the dataset; None, NaN or an infinity marks it missing, which drops the dataset. **TYPE:** \`int |

## Style

`style` takes the keys of [`CriticalDifferenceStyleAttrs`](#datachart.typings.CriticalDifferenceStyleAttrs). Every key falls back to the theme, so the same keys set the default look through [`config`](https://eriknovak.github.io/datachart/1.3.0/references/config/index.md).

### datachart.typings.CriticalDifferenceStyleAttrs

Bases: `TypedDict`

The typing for the critical difference diagram style.

The `axis` and `tick` keys style the rank axis, the `name` keys the model names, the `line` keys the elbow lines from a rank to its name, the `group` and `dot` keys the tie group bars and their member dots, and the `distance` keys the critical distance bar drawn for the Nemenyi test.

| ATTRIBUTE                | DESCRIPTION                                                                                                                       |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------- |
| `plot_cd_axis_color`     | The color of the rank axis, its ticks and tick labels; None takes axes_spines_color, else the general font color. **TYPE:** \`str |
| `plot_cd_axis_width`     | The line width of the rank axis and its ticks. **TYPE:** \`int                                                                    |
| `plot_cd_tick_length`    | The length of the whole-rank ticks, in points; the half-rank ticks are half as long. **TYPE:** \`int                              |
| `plot_cd_name_size`      | The font size of the model names and their average ranks; None takes the general font size. **TYPE:** \`int                       |
| `plot_cd_name_color`     | The color of the model names and their average ranks; None takes the general font color. **TYPE:** \`str                          |
| `plot_cd_line_color`     | The color of the elbow lines; None follows the axis color. **TYPE:** \`str                                                        |
| `plot_cd_line_width`     | The line width of the elbow lines. **TYPE:** \`int                                                                                |
| `plot_cd_group_color`    | The color of the tie group bars and dots; None takes the first color of color_general_multiple. **TYPE:** \`str                   |
| `plot_cd_group_width`    | The line width of the tie group bars, in points. **TYPE:** \`int                                                                  |
| `plot_cd_dot_size`       | The size of the member dots, in points. **TYPE:** \`int                                                                           |
| `plot_cd_dot_edge_color` | The edge color of the member dots; None takes the figure background. **TYPE:** \`str                                              |
| `plot_cd_dot_edge_width` | The edge width of the member dots. **TYPE:** \`int                                                                                |
| `plot_cd_distance_color` | The color of the critical distance bar and its label; None follows the axis color. **TYPE:** \`str                                |
| `plot_cd_distance_width` | The line width of the critical distance bar. **TYPE:** \`int                                                                      |

## Constants

The parameters that accept a constant, with the class in [datachart.constants](https://eriknovak.github.io/datachart/1.3.0/references/constants/index.md) that lists its values.

| Parameter | Constant                                                                                                                                     |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `test`    | [`CRITICAL_DIFFERENCE_TEST`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.CRITICAL_DIFFERENCE_TEST) |
| `figsize` | [`FIG_SIZE`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.FIG_SIZE)                                 |

## Composition

Whether the figure composes with each composition function.

| Function                                                                                       | Composes |
| ---------------------------------------------------------------------------------------------- | -------- |
| [`Grid`](https://eriknovak.github.io/datachart/1.3.0/references/utils/#datachart.utils.Grid)   | yes      |
| [`Panel`](https://eriknovak.github.io/datachart/1.3.0/references/utils/#datachart.utils.Panel) | no       |
