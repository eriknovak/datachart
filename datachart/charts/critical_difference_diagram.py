from typing import List, Optional, Tuple, Union


from ..utils._internal.plot_engine import render
from ..utils._internal.figures import DatachartFigure
from ..typings import CriticalDifferenceRecordAttrs, CriticalDifferenceStyleAttrs
from ..constants import CRITICAL_DIFFERENCE_TEST, FIG_SIZE

# ================================================
# Main Chart Definition
# ================================================


def CriticalDifferenceDiagram(
    data: List[CriticalDifferenceRecordAttrs],
    *,
    test: Optional[Union[CRITICAL_DIFFERENCE_TEST, str]] = None,
    alpha: Optional[float] = None,
    higher_is_better: Optional[bool] = None,
    show_values: Optional[bool] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    style: Optional[
        Union[
            CriticalDifferenceStyleAttrs, List[Optional[CriticalDifferenceStyleAttrs]]
        ]
    ] = None,
    label: Optional[Union[str, List[Optional[str]]]] = None,
    dataset: Optional[Union[str, List[Optional[str]]]] = None,
    value: Optional[Union[str, List[Optional[str]]]] = None,
) -> DatachartFigure:
    """Creates the critical difference diagram.

    A critical difference diagram compares models scored on many datasets.
    Each model sits at its average rank (1 = best), and a bar joins the
    models of a tie group: those whose differences are not statistically
    significant. Use it to show which models lead a benchmark and which of
    them the evidence cannot separate. For the ranks, p-values and tie groups
    as numbers, use
    [`critical_difference`][datachart.utils.stats.critical_difference].

    Examples:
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

    Args:
        data: The scores: one `{label, dataset, value}` dict per model and
            dataset, where `label` names the model. A dataset that lacks a
            score for any model is dropped with one warning, and a record
            whose model or dataset name is `None` is left out. See
            [`CriticalDifferenceRecordAttrs`][datachart.typings.CriticalDifferenceRecordAttrs].
        test: The test that compares each pair of models: `"wilcoxon"`
            (default), the Wilcoxon signed-rank test with Holm's correction,
            or `"nemenyi"`, which also draws the critical distance above the
            axis. See
            [`CRITICAL_DIFFERENCE_TEST`][datachart.constants.CRITICAL_DIFFERENCE_TEST].
        alpha: The significance level, strictly between 0 and 1 (default
            0.05).
        higher_is_better: Whether a higher score ranks better (default
            `True`); set it to `False` for errors or losses.
        show_values: Whether to write each model's average rank beside its
            name; shown unless set to `False`.
        title: The title of the chart.
        description: Quieter text under the title, for the measure and
            unit, wrapped to the width the layout gives the plot; it takes
            the title's place when there is no title.
        caption: One quiet line at the foot of the figure, for the source
            and notes.
        figsize: The size of the figure as (width, height) in inches. When
            omitted, the height follows the number of models. Names too long
            for the width shrink, and a warning asks for a larger `figsize`
            when they still do not fit. See
            [`FIG_SIZE`][datachart.constants.FIG_SIZE].
        style: The style of the diagram. See
            [`CriticalDifferenceStyleAttrs`][datachart.typings.CriticalDifferenceStyleAttrs].
        label: The key name in data for the model names (default: "label").
        dataset: The key name in data for the dataset names (default:
            "dataset").
        value: The key name in data for the scores (default: "value").

    Returns:
        The figure containing the critical difference diagram.

    Raises:
        ValueError: If `data` holds several lists of records, a record lacks
            a key, a model and dataset pair repeats, `test` or `alpha` is
            invalid, or fewer than three models or two complete datasets
            remain.

    """
    params = dict(locals())

    return render("criticaldifferencediagram", params)
