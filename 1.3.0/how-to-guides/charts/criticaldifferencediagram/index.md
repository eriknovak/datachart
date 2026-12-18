# Critical Difference Diagram

A critical difference diagram compares models that were scored on many datasets. Each model sits at its average rank, 1 being the best, and a bar joins the models whose differences are not statistically significant, so the reader sees in one figure which models lead a benchmark and which of them the evidence cannot separate. This guide shows how to create critical difference diagrams with the [datachart.charts.CriticalDifferenceDiagram](https://eriknovak.github.io/datachart/1.3.0/references/charts/criticaldifferencediagram/#datachart.charts.CriticalDifferenceDiagram) function, starting with the basics and building up to worked examples.

Looking for a specific customization? Jump straight to the [quick reference](#customizing-the-critical-difference-diagram), which maps common tasks to the parameter or style attribute you need.

```
from datachart.charts import CriticalDifferenceDiagram
```

## Basics

The examples in this guide share one dataset: the accuracy of eight time series classifiers on 112 public datasets of the UCR archive, averaged over 30 resamples of each dataset and rounded to four decimals. The source is the reference results of [timeseriesclassification.com](https://timeseriesclassification.com/results.php). HIVE-COTE 2.0 is a large ensemble, ROCKET and MultiROCKET-Hydra use random convolutions, InceptionTime is a deep network, QUANT and DrCIF are built on intervals, TSFresh on summary features, and 1NN-DTW, a nearest neighbor search, is the traditional baseline. The values live in a hidden cell, which builds `scores`, one record per classifier and dataset.

Each record is a dictionary with a `label` (the model), a `dataset` and a `value` (the score of that model on that dataset):

```
scores[:3]
```

**Basic example.** Only the `data` argument is required. The chart ranks the classifiers on every dataset, averages the ranks and tests each pair:

```
CriticalDifferenceDiagram(
    # add the data to the chart
    data=scores
).show()
```

Read it in three steps:

- **The axis** runs from the best rank on the left to the worst on the right. Each classifier has a line from its average rank to its name.
- **A bar** under the axis is a *tie group*: no two of its members differ significantly. HIVE-COTE 2.0 and MultiROCKET-Hydra share the lead, and the four classifiers behind them form a second group.
- **A model under no bar** differs significantly from every other one, as TSFresh and 1NN-DTW do here.

A tie group does not say that its models are equal, only that these datasets do not show a difference.

## Customizing the Critical Difference Diagram

Every customization is either a keyword argument of `CriticalDifferenceDiagram` or a `plot_cd_*` attribute of its `style` dictionary. The table maps common tasks to the one you need and links to the subsection that shows it.

| I want to…                                   | Use                                  | See                                                                                                       |
| -------------------------------------------- | ------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| add a title, the measure or the source       | `title`, `description`, `caption`    | [Title and figure text](#title-and-figure-text)                                                           |
| resize the figure                            | `figsize`                            | [Figure size](#figure-size)                                                                               |
| rank errors or losses, where lower is better | `higher_is_better`                   | [Errors instead of scores](#errors-instead-of-scores)                                                     |
| leave out the average ranks                  | `show_values`                        | [Average ranks](#average-ranks)                                                                           |
| use one critical distance for all pairs      | `test="nemenyi"`                     | [Choosing the test](#choosing-the-test)                                                                   |
| ask for stronger evidence                    | `alpha`                              | [Significance level](#significance-level)                                                                 |
| use my own record keys                       | `label`, `dataset`, `value`          | [Custom data keys](#custom-data-keys)                                                                     |
| keep a model that lacks some scores          | complete or drop its datasets        | [Missing scores](#missing-scores)                                                                         |
| read the p-values behind the bars            | `critical_difference`                | [The numbers behind the diagram](#the-numbers-behind-the-diagram)                                         |
| change the bars, the dots and the lines      | `style={"plot_cd_group_color": ...}` | [Diagram style](#diagram-style)                                                                           |
| put several diagrams in one figure           | `Grid`                               | [Composing with Grid](#composing-with-grid)                                                               |
| restyle every chart at once                  | `config.set_theme`                   | [Themes](#themes)                                                                                         |
| save the chart to a file                     | `save_figure`                        | [Saving Figures](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/utility/saving/index.md) guide |

The parameters that accept a constant, with the class in [datachart.constants](https://eriknovak.github.io/datachart/1.3.0/references/constants/index.md) that lists its values:

| Parameter | Constant                                                                                                                                     |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `test`    | [`CRITICAL_DIFFERENCE_TEST`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.CRITICAL_DIFFERENCE_TEST) |
| `figsize` | [`FIG_SIZE`](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.FIG_SIZE)                                 |

The full list of style attributes is in the [datachart.typings.CriticalDifferenceStyleAttrs](https://eriknovak.github.io/datachart/1.3.0/references/charts/criticaldifferencediagram/#datachart.typings.CriticalDifferenceStyleAttrs) type; the full list of parameters is in the [datachart.charts.CriticalDifferenceDiagram](https://eriknovak.github.io/datachart/1.3.0/references/charts/criticaldifferencediagram/#datachart.charts.CriticalDifferenceDiagram) reference.

### Title and figure text

The axis label says only that the numbers are average ranks, not what was ranked or on how many datasets. `title` names the comparison, `description` adds the measure under it, and `caption` puts the source at the foot of the figure. The [Figure Text](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/styling/figure-text/index.md) guide covers the three texts:

```
CriticalDifferenceDiagram(
    data=scores,
    # say what was ranked, how, and where the scores come from
    title="Average rank of eight time series classifiers",
    description="Accuracy on 112 UCR datasets; bars join classifiers that do not differ significantly",
    caption="Source: timeseriesclassification.com, reference results",
).show()
```

### Figure size

The height follows the number of models, so a diagram of four models is lower than one of twelve and the rows keep the same distance. `figsize` sets the size yourself: a `(width, height)` tuple in inches or one of the presets in [datachart.constants.FIG_SIZE](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.FIG_SIZE). Names too long for the width shrink, and a warning asks for a wider figure when they still do not fit. To choose only the width, keep the height the chart computed:

```
height = CriticalDifferenceDiagram(data=scores).get_figheight()

CriticalDifferenceDiagram(
    data=scores,
    title="Average rank of eight time series classifiers",
    # narrower, for half a page
    figsize=(5, height),
).show()
```

### Errors instead of scores

By default a higher value ranks better, which is right for accuracy or F1. For an error, a loss or a run time the order must turn around, or the worst model leads the figure. `higher_is_better=False` does that. Here the same accuracies are written as error rates, so the diagram is the same as before:

```
errors = [{**record, "value": 1 - record["value"]} for record in scores]

CriticalDifferenceDiagram(
    data=errors,
    title="Average rank by error rate",
    # the lowest error ranks first
    higher_is_better=False,
).show()
```

### Average ranks

The number beside each name is the model's average rank, the value a paper would report next to the figure. Where a table already lists them, `show_values=False` leaves only the names:

```
CriticalDifferenceDiagram(
    data=scores,
    title="Average rank of eight time series classifiers",
    # names only
    show_values=False,
).show()
```

### Choosing the test

Two tests can decide which pairs differ, the members of [datachart.constants.CRITICAL_DIFFERENCE_TEST](https://eriknovak.github.io/datachart/1.3.0/references/constants/#datachart.constants.CRITICAL_DIFFERENCE_TEST), and both run only after a Friedman test finds a difference somewhere among the models.

- `"wilcoxon"`, the default, compares each pair on its own with the Wilcoxon signed-rank test, and corrects the p-values for the number of pairs with Holm's method. A pair's verdict does not depend on which other models are in the comparison, apart from that correction. This is the usual choice in recent work.
- `"nemenyi"` compares average ranks against one *critical distance* for every pair: two models differ when their ranks are further apart than that. The chart draws the distance above the axis, so a reader can check each verdict by eye. It finds fewer differences, and adding a model can change the verdict on the others.

With the Nemenyi test TSFresh and 1NN-DTW fall within one critical distance, so a third bar joins them:

```
from datachart.constants import CRITICAL_DIFFERENCE_TEST

CriticalDifferenceDiagram(
    data=scores,
    title="Average rank of eight time series classifiers",
    # one critical distance for every pair
    test=CRITICAL_DIFFERENCE_TEST.NEMENYI,
).show()
```

### Significance level

`alpha` is the risk of calling two equal models different, 0.05 by default. A lower level asks for stronger evidence, so fewer pairs separate and the bars grow. At 0.01 the difference between MultiROCKET-Hydra and InceptionTime is no longer significant, and a new bar joins the first two groups. The groups overlap, and that is not a contradiction: the data separates InceptionTime from HIVE-COTE 2.0 but not from MultiROCKET-Hydra:

```
CriticalDifferenceDiagram(
    data=scores,
    title="Average rank at the 0.01 level",
    # ask for stronger evidence
    alpha=0.01,
).show()
```

### Custom data keys

Results files rarely use the names `label`, `dataset` and `value`. The parameters of the same names say which keys to read, so the records can stay as they are:

```
results = [
    {"model": r["label"], "task": r["dataset"], "accuracy": r["value"]} for r in scores
]

CriticalDifferenceDiagram(
    data=results,
    title="Average rank of eight time series classifiers",
    # the names the records use
    label="model",
    dataset="task",
    value="accuracy",
).show()
```

### Missing scores

A rank needs a score from every model, so a dataset that lacks one is dropped from the whole comparison, with one warning that says how many were. A model that failed on many datasets therefore costs all the others their evidence. Below, 1NN-DTW lacks its score on five datasets, and the diagram rests on the other 107. The loss reaches models that have every score: the difference between MultiROCKET-Hydra and InceptionTime was close to the 0.05 level, and is no longer significant:

```
failed = {"ACSF1", "Adiac", "Beef", "Car", "Crop"}
incomplete = [
    r for r in scores if not (r["label"] == "1NN-DTW" and r["dataset"] in failed)
]

CriticalDifferenceDiagram(
    data=incomplete,
    title="Average rank on the 107 complete datasets",
).show()
```

### The numbers behind the diagram

A bar says that a pair does not differ, but not how close the call was. [datachart.utils.stats.critical_difference](https://eriknovak.github.io/datachart/1.3.0/references/utils/stats/#datachart.utils.stats.critical_difference) runs the same tests on the same records and returns the average ranks, the Friedman test, the p-value of every pair and the tie groups, so the figure and the text of a report rest on the same numbers. MultiROCKET-Hydra against InceptionTime is the closest significant pair, which is why it did not survive the 0.01 level above:

```
from datachart.utils.stats import critical_difference

result = critical_difference(scores)

for (better, worse), p in result["p_values"].items():
    # the pairs of the two leaders with the classifier behind them
    if worse in ("MultiROCKET-Hydra", "InceptionTime"):
        print(f"{better} vs {worse}: p = {p:.3f}")
```

### Diagram style

The tie groups carry the message, so they take the theme's first color while the rest of the diagram stays neutral. The `plot_cd_*` keys of `style` change each part: the rank axis, the names, the lines, the bars with their dots, and the critical distance. [datachart.typings.CriticalDifferenceStyleAttrs](https://eriknovak.github.io/datachart/1.3.0/references/charts/criticaldifferencediagram/#datachart.typings.CriticalDifferenceStyleAttrs) lists them all. Thinner bars in a darker color, with lighter lines, suit a print figure:

```
CriticalDifferenceDiagram(
    data=scores,
    title="Average rank of eight time series classifiers",
    style={
        # the tie group bars and their member dots
        "plot_cd_group_color": "#b5362c",
        "plot_cd_group_width": 3,
        "plot_cd_dot_size": 5,
        # quieter lines from the ranks to the names
        "plot_cd_line_color": "#9a9a9a",
        "plot_cd_line_width": 0.8,
    },
).show()
```

## Multiple Critical Difference Diagrams

### Composing with Grid

One diagram answers one question, and a benchmark often asks several: another metric, another group of datasets, another year. The diagram owns its axes, so [datachart.utils.Panel](https://eriknovak.github.io/datachart/1.3.0/references/utils/#datachart.utils.Panel) rejects it; [datachart.utils.Grid](https://eriknovak.github.io/datachart/1.3.0/references/utils/#datachart.utils.Grid) arranges several in one figure, or one beside another chart. The [Grid](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/utility/grid/index.md) guide covers the layout options.

The example shows why benchmarks use many datasets. On every eighth dataset, 14 in all, long bars join HIVE-COTE 2.0 and MultiROCKET-Hydra with the classifiers behind them; on all 112 the two leaders stand apart:

```
from datachart.utils import Grid

datasets = sorted({r["dataset"] for r in scores})
few = set(datasets[::8])

Grid(
    [
        [
            CriticalDifferenceDiagram(
                data=[r for r in scores if r["dataset"] in few],
                title=f"{len(few)} datasets",
            )
        ],
        [CriticalDifferenceDiagram(data=scores, title=f"{len(datasets)} datasets")],
    ],
    title="More datasets separate more classifiers",
    figsize=(8, 5.6),
).show()
```

## Additional Features

### Themes

A theme sets the colors, the fonts and the line widths of every chart at once, which is the way to restyle a whole document rather than one chart. Apply one with [datachart.config.Config.set_theme](https://eriknovak.github.io/datachart/1.3.0/references/config/#datachart.config.Config.set_theme) as the [Themes](https://eriknovak.github.io/datachart/1.3.0/how-to-guides/styling/themes/index.md) guide shows; the style is resolved when the chart is built, so the theme can be reset right after the call:

```
from datachart.config import config
from datachart.constants import THEME

config.set_theme(THEME.DARK)
figure = CriticalDifferenceDiagram(
    data=scores,
    title="Average rank of eight time series classifiers",
    test="nemenyi",
)
config.set_theme(THEME.DEFAULT)
figure.show()
```

## Real-World Examples

The examples below put the features above to work on published results, each one answering a question. Each example names its source.

### Example 1: Does Tuning a Decision Tree Pay Off? (A Published Figure, With the Nemenyi Test and a Looser Level)

`tuning` holds the results from the paper that introduced this diagram: the area under the ROC curve (AUC) of the C4.5 decision tree on 14 datasets, untuned and with the minimum leaf size (*m*), the confidence factor (*cf*) or both tuned (Demšar, [Statistical Comparisons of Classifiers over Multiple Data Sets](https://www.jmlr.org/papers/v7/demsar06a.html), JMLR 2006, Table 6). With so few datasets the paper tests at the 0.10 level, and so does the figure, with the critical distance drawn above the axis.

```
CriticalDifferenceDiagram(
    data=tuning,
    title="Does tuning C4.5 pay off?",
    description="Average rank by AUC on 14 datasets, Nemenyi test at the 0.10 level",
    caption="Source: Demšar (2006), JMLR 7, Table 6",
    test="nemenyi",
    alpha=0.10,
).show()
```

Tuning the leaf size pays off: the two variants that tune *m* rank significantly better than the untuned tree. Tuning *cf* alone belongs to both groups, so 14 datasets are not enough to say whether it helps. The paper reads its figure the same way; its average ranks differ from these by up to 0.04, because it ranked the AUC values before rounding them to three decimals.

### Example 2: Whose Probabilities Can You Trust? (A Loss, Overlapping Groups and Dots)

Accuracy counts right answers. A system that acts on a predicted probability needs it to be honest, which the log loss measures: it punishes a confident wrong answer most. `losses` holds the log loss of the same eight classifiers on the same 112 datasets, from the same source, so a lower value must rank first:

```
CriticalDifferenceDiagram(
    data=losses,
    title="Whose probabilities can you trust?",
    description="Average rank by log loss on 112 UCR datasets, lower is better",
    caption="Source: timeseriesclassification.com, reference results",
    # a loss: the lowest value ranks first
    higher_is_better=False,
).show()
```

The order changes. MultiROCKET-Hydra drops from second to fifth and ROCKET to sixth, while InceptionTime joins the lead: a classifier can be right often and still misjudge how sure it is. The dots on the bars name the members of each group, and here they matter. The bar from MultiROCKET-Hydra to TSFresh passes over ROCKET without a dot, because ROCKET does differ significantly from MultiROCKET-Hydra. With the Wilcoxon test a model between two tied models can still differ from one of them.

### Example 3: Is the Best Classifier Worth Its Training Time? (A Diagram Over a Lollipop Chart in a Grid)

The two leading classifiers are tied on accuracy, so something else has to decide between them. `hours` holds the total training time of each classifier over the 112 datasets, as the same source records it. Run times depend on the machine, so only large gaps mean something. The lollipop chart takes its order from the average ranks, so both charts read from the best classifier to the worst, on a logarithmic axis:

```
from datachart.charts import BarChart
from datachart.constants import AXIS_SCALE, BAR_MARK, ORIENTATION

ranks = critical_difference(scores)["ranks"]

Grid(
    [
        [CriticalDifferenceDiagram(data=scores, title="Average rank by accuracy")],
        [
            BarChart(
                # the best average rank at the top
                data=[{"label": name, "y": hours[name]} for name in reversed(ranks)],
                title="Training time (hours, log scale)",
                orientation=ORIENTATION.HORIZONTAL,
                scalex=AXIS_SCALE.LOG,
                # room for the longest value label
                xmax=1000,
                # a log axis has no zero, so read the dots, not the lengths
                bar_mark=BAR_MARK.LOLLIPOP,
                show_values=True,
                value_format="{x:.1f}",
            )
        ],
    ],
    title="Is the best classifier worth its training time?",
    caption="Source: timeseriesclassification.com, reference results",
    figsize=(8, 6),
).show()
```

HIVE-COTE 2.0 needs about 198 hours and MultiROCKET-Hydra about 36 minutes, and these 112 datasets show no significant difference between their accuracies. The faster one is the sensible first choice. The [log loss above](#example-2-whose-probabilities-can-you-trust-a-loss-overlapping-groups-and-dots) is the reason to pay for the slower one: its probabilities are significantly better.
