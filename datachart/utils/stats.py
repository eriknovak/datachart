"""The module containing the `stats` methods.

The `stats` module provides the statistics behind the charts: centers and
spreads, shape, correlation, a linear fit, bootstrap intervals, histogram bins,
smoothers, and density estimates. Every function takes plain Python lists.
A missing value (None, NaN, or an infinity) is ignored: each function computes
over the finite values, and a pair with a missing half is left out.

"""

import itertools
import warnings
from datetime import datetime, timezone
from numbers import Real
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Tuple,
    Union,
)

import matplotlib.dates as mdates
import numpy as np
from matplotlib.mlab import GaussianKDE

from ..constants import BANDWIDTH, CRITICAL_DIFFERENCE_TEST
from ..typings import CriticalDifferenceRecordAttrs, CriticalDifferenceResult
from ._internal.validate import caller_stacklevel, is_missing, validate_bandwidth

__all__ = [
    "count",
    "sum_values",
    "mean",
    "median",
    "mode",
    "stdev",
    "variance",
    "quantile",
    "iqr",
    "minimum",
    "maximum",
    "skewness",
    "kurtosis",
    "pearson",
    "spearman",
    "linear_fit",
    "bootstrap_ci",
    "critical_difference",
    "histogram",
    "rolling_mean",
    "ewma",
    "loess",
    "kde1d",
    "kde2d",
]

# ================================================
# Missing values
# ================================================


def _present(values: Any) -> Any:
    """The values without the missing ones: None, NaN, infinities, NaT."""

    if isinstance(values, np.ndarray) and values.dtype.kind in "fiubM":
        values = values.ravel()
        if values.dtype.kind == "f":
            return values[np.isfinite(values)]
        return values[~np.isnat(values)] if values.dtype.kind == "M" else values
    return [value for value in values if not is_missing(value)]


def _present_pairs(x: Any, y: Any) -> Tuple[Any, Any]:
    """The (x, y) pairs whose halves are both present, as two columns."""

    keep = [not (is_missing(a) or is_missing(b)) for a, b in zip(x, y)]
    if all(keep):
        return x, y
    return tuple(
        v[np.asarray(keep)] if isinstance(v, np.ndarray) else _kept(v, keep)
        for v in (x, y)
    )


def _kept(values: Any, keep: List[bool]) -> list:
    return [value for value, kept in zip(values, keep) if kept]


# ================================================
# Statistical values
# ================================================


def count(values: List[Union[int, float]]) -> int:
    """Counts the number of elements in a list.

    Examples:
        >>> from datachart.utils.stats import count
        >>> count([1, 2, 3, 4, 5])
        5

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The number of elements in the list.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    return len(values)


def sum_values(values: List[Union[int, float]]) -> float:
    """Calculates the sum of all values.

    Examples:
        >>> from datachart.utils.stats import sum_values
        >>> sum_values([1, 2, 3, 4, 5])
        15.0

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The sum of all values.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    return float(np.sum(values))


def mean(values: List[Union[int, float]]) -> float:
    """Calculates the mean of the values.

    Examples:
        >>> from datachart.utils.stats import mean
        >>> mean([1, 2, 3, 4, 5])
        3.0
        >>> mean([1, None, 3])
        2.0

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The mean of the values.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    return float(np.mean(values))


def median(values: List[Union[int, float]]) -> float:
    """Calculates the median of the values.

    Examples:
        >>> from datachart.utils.stats import median
        >>> median([1, 2, 3, 4, 5])
        3.0

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The median of the values.
    """

    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    return float(np.median(values))


def stdev(values: List[Union[int, float]]) -> float:
    """Calculates the standard deviation of the values.

    Examples:
        >>> from datachart.utils.stats import stdev
        >>> stdev([1, 2, 3, 4, 5])
        1.4142135623730951

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The standard deviation of the values.
    """

    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    return float(np.std(values))


def variance(values: List[Union[int, float]]) -> float:
    """Calculates the variance of the values.

    Examples:
        >>> from datachart.utils.stats import variance
        >>> variance([1, 2, 3, 4, 5])
        2.0

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The variance of the values.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    return float(np.var(values))


def quantile(values: List[Union[int, float]], q: float) -> float:
    """Calculates the quantile of the values.

    Examples:
        >>> from datachart.utils.stats import quantile
        >>> quantile([1, 2, 3, 4, 5], 25)
        2.0

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.
        q: The quantile to calculate (0-100).

    Returns:
        The quantile of the values.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    return float(np.percentile(values, q))


def iqr(values: List[Union[int, float]]) -> float:
    """Calculates the interquartile range (Q3 - Q1).

    The interquartile range is the difference between the 75th percentile
    (Q3) and the 25th percentile (Q1). It is a measure of statistical
    dispersion and is useful for identifying outliers.

    Examples:
        >>> from datachart.utils.stats import iqr
        >>> iqr([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        4.5

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The interquartile range of the values.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    return float(np.percentile(values, 75) - np.percentile(values, 25))


def _as_float(value: Any) -> Any:
    """A float for a numeric scalar; anything else (e.g. a datetime) as is."""

    return float(value) if isinstance(value, (Real, np.number)) else value


def minimum(values: List[Any]) -> Any:
    """Gets the minimum of the values.

    Numeric values return a float; any other ordered values, such as
    datetimes, return their minimum unchanged.

    Examples:
        >>> from datachart.utils.stats import minimum
        >>> minimum([1, 2, 3, 4, 5])
        1.0

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The minimum of the values: a float for numbers, else the value itself.

    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    return _as_float(np.min(values))


def maximum(values: List[Any]) -> Any:
    """Gets the maximum of the values.

    Numeric values return a float; any other ordered values, such as
    datetimes, return their maximum unchanged.

    Examples:
        >>> from datachart.utils.stats import maximum
        >>> maximum([1, 2, 3, 4, 5])
        5.0

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The maximum of the values: a float for numbers, else the value itself.

    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    return _as_float(np.max(values))


def pearson(x: List[Union[int, float]], y: List[Union[int, float]]) -> float:
    """Calculates the Pearson correlation coefficient between two lists.

    The Pearson correlation coefficient measures the linear relationship
    between two datasets. It ranges from -1 (perfect negative correlation)
    to 1 (perfect positive correlation), with 0 indicating no linear
    correlation. A temporal `x` (dates, datetimes, or `datetime64`) is
    correlated as matplotlib date numbers.

    Examples:
        >>> from datachart.utils.stats import pearson
        >>> round(pearson([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]), 6)
        1.0
        >>> round(pearson([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]), 6)
        -1.0

    Args:
        x: The first list of values, numeric or temporal.
        y: The second list of values; a pair with a missing half (None,
            NaN, an infinity) is left out.

    Returns:
        The Pearson correlation coefficient.

    Raises:
        TypeError: If x or y is not a list or numpy array, or x mixes
            temporal and numeric values.
        ValueError: If x and y have different lengths.
    """
    xs, ys, _ = _paired(x, y)
    if len(xs) == 0:
        raise ValueError("x and y must have at least one value.")
    return float(np.corrcoef(xs, ys)[0, 1])


def _is_temporal_column(values: Any, name: str) -> bool:
    """Whether the values are temporal; a mix of temporal and numeric raises."""

    from ._internal.layers import is_temporal

    if isinstance(values, np.ndarray) and values.dtype.kind == "M":
        return True
    flags = [is_temporal(value) for value in values]
    if any(flags) and not all(flags):
        raise TypeError(f"The {name} values must be all temporal or all numeric.")
    return any(flags)


def _x_numbers(x: Any) -> Tuple[np.ndarray, Callable[[np.ndarray], List[Any]]]:
    """The x values as floats, and the map from float positions back to x's type.

    A temporal x converts to matplotlib date numbers (days) and maps back to
    datetimes in the column's zone, naive when the column is naive.
    """

    from ._internal.layers import _column_tz, to_date_numbers

    if not _is_temporal_column(x, "x"):
        return np.asarray(x, dtype=float), lambda numbers: [float(v) for v in numbers]
    tz = None if isinstance(x, np.ndarray) else _column_tz(x)

    def as_dates(numbers: np.ndarray) -> List[datetime]:
        # date2num reads naive values as UTC, so naive ones map back through UTC
        dates = mdates.num2date(numbers, tz=tz or timezone.utc)
        return [d if tz else d.replace(tzinfo=None) for d in dates]

    return to_date_numbers(x), as_dates


def _paired(
    x: Any, y: Any
) -> Tuple[np.ndarray, np.ndarray, Callable[[np.ndarray], List[Any]]]:
    """The (x, y) inputs as float arrays, checked for type and equal length.

    A pair with a missing half is left out.

    The third item maps float x positions back to x's type (see `_x_numbers`).
    """

    # a pandas DatetimeIndex or datetime Series iterates as zone-aware Timestamps
    if getattr(getattr(x, "dtype", None), "kind", None) == "M":
        x = x if isinstance(x, np.ndarray) else list(x)
    if not isinstance(x, (list, np.ndarray)):
        raise TypeError("The x variable must be a list or numpy array.")
    if not isinstance(y, (list, np.ndarray)):
        raise TypeError("The y variable must be a list or numpy array.")
    if len(x) != len(y):
        raise ValueError("x and y must have the same length.")
    x, y = _present_pairs(x, y)
    xs, as_x = _x_numbers(x)
    return xs, np.asarray(y, dtype=float), as_x


def spearman(x: List[Union[int, float]], y: List[Union[int, float]]) -> float:
    """Calculates the Spearman rank correlation between two lists.

    The Spearman coefficient is the Pearson correlation of the ranks, so it
    measures any monotone relationship, not only a linear one, and is robust
    to outliers. It ranges from -1 to 1 like `pearson`, and likewise
    accepts a temporal `x`.

    Examples:
        >>> from datachart.utils.stats import spearman
        >>> round(spearman([1, 2, 3, 4, 5], [1, 4, 9, 16, 25]), 6)
        1.0
        >>> round(spearman([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]), 6)
        -1.0

    Args:
        x: The first list of values, numeric or temporal.
        y: The second list of values; a pair with a missing half (None,
            NaN, an infinity) is left out.

    Returns:
        The Spearman rank correlation; `nan` for fewer than two points or a
        constant list.

    Raises:
        TypeError: If x or y is not a list or numpy array, or x mixes
            temporal and numeric values.
        ValueError: If x and y have different lengths.
    """
    xs, ys, _ = _paired(x, y)
    if len(xs) < 2 or np.ptp(xs) == 0 or np.ptp(ys) == 0:
        return np.nan
    from scipy import stats as scipy_stats

    return float(scipy_stats.spearmanr(xs, ys).statistic)


def mode(values: List[Union[int, float]]) -> float:
    """Gets the most frequent value.

    Meant for discrete data, where values repeat; on continuous data every
    value tends to be unique and the mode is just the smallest one. Ties are
    broken by taking the smallest of the most frequent values.

    Examples:
        >>> from datachart.utils.stats import mode
        >>> mode([3, 1, 2, 3, 1])
        1.0

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The smallest most frequent value; `nan` for an empty list.

    Raises:
        TypeError: If values is not a list or numpy array.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return np.nan
    from scipy import stats as scipy_stats

    return float(scipy_stats.mode(np.asarray(values), keepdims=False).mode)


def _shape(name: str, values: Any) -> float:
    """The scipy shape statistic `name` of the values; nan when it is undefined."""

    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) < 2 or np.ptp(values) == 0:
        return np.nan
    from scipy import stats as scipy_stats

    return float(getattr(scipy_stats, name)(np.asarray(values, dtype=float)))


def skewness(values: List[Union[int, float]]) -> float:
    """Calculates the skewness of the values.

    Skewness measures the asymmetry of the distribution: positive when the
    tail extends to the right of the bulk, negative when it extends to the
    left, and zero for a symmetric distribution.

    Examples:
        >>> from datachart.utils.stats import skewness
        >>> skewness([1, 2, 3, 4, 5])
        0.0
        >>> round(skewness([1, 1, 1, 2, 10]), 3)
        1.457

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The skewness of the values; `nan` for fewer than two values or a
        constant list.

    Raises:
        TypeError: If values is not a list or numpy array.
    """
    return _shape("skew", values)


def kurtosis(values: List[Union[int, float]]) -> float:
    """Calculates the excess kurtosis of the values.

    Kurtosis measures how heavy the tails of the distribution are compared
    to a normal distribution, which scores zero: positive for heavier tails
    and sharper peaks, negative for lighter tails and flatter shapes.

    Examples:
        >>> from datachart.utils.stats import kurtosis
        >>> kurtosis([1, 2, 3, 4, 5])
        -1.3

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.

    Returns:
        The excess kurtosis of the values; `nan` for fewer than two values or
        a constant list.

    Raises:
        TypeError: If values is not a list or numpy array.
    """
    return _shape("kurtosis", values)


def linear_fit(
    x: List[Union[int, float]], y: List[Union[int, float]]
) -> Tuple[float, float, float]:
    """Fits a straight line to the (x, y) points.

    An ordinary least-squares fit of `y = slope * x + intercept`, with the
    coefficient of determination `r2` saying how much of the variation in
    `y` the line explains (1 is a perfect fit). A temporal `x` (dates,
    datetimes, or `datetime64`) is fitted as matplotlib date numbers, so the
    slope is per day and the intercept is relative to matplotlib's date epoch.

    Examples:
        >>> from datachart.utils.stats import linear_fit
        >>> slope, intercept, r2 = linear_fit([0, 1, 2, 3], [1, 3, 5, 7])
        >>> round(slope, 6), round(intercept, 6), round(r2, 6)
        (2.0, 1.0, 1.0)

    Args:
        x: The x values of the points, numeric or temporal.
        y: The y values of the points, one per x value; a point with a
            missing `x` or `y` (None, NaN, an infinity) is left out.

    Returns:
        The `(slope, intercept, r2)` of the fitted line, the slope per day
        for a temporal `x`; all `nan` for fewer than two points or a constant
        `x`, and `r2` alone `nan` for a constant `y`, which leaves no
        variation to explain.

    Raises:
        TypeError: If x or y is not a list or numpy array, or x mixes
            temporal and numeric values.
        ValueError: If x and y have different lengths.
    """
    xs, ys, _ = _paired(x, y)
    if len(xs) < 2 or np.ptp(xs) == 0:
        return (np.nan, np.nan, np.nan)
    from scipy import stats as scipy_stats

    fit = scipy_stats.linregress(xs, ys)
    # constant y: r is 0 or nan depending on the scipy version, so decide here
    r2 = np.nan if np.ptp(ys) == 0 else float(fit.rvalue**2)
    return (float(fit.slope), float(fit.intercept), r2)


def bootstrap_ci(
    values: List[Union[int, float]],
    statistic: Callable[[List[Union[int, float]]], float] = mean,
    level: float = 0.95,
    n_resamples: int = 1000,
    seed: Optional[Union[int, np.random.Generator]] = None,
) -> Tuple[float, float]:
    """Estimates a confidence interval of a statistic by bootstrapping.

    The values are resampled with replacement `n_resamples` times, the
    statistic is computed on each resample, and the interval is the central
    `level` share of those results (the percentile bootstrap). The half-width
    of the interval is a ready-made error bar for a `BarChart`.

    Examples:
        >>> from datachart.utils.stats import bootstrap_ci, median
        >>> low, high = bootstrap_ci([1, 2, 3, 4, 5, 6, 7, 8], seed=0)
        >>> low < 4.5 < high
        True
        >>> bootstrap_ci([1, 2, 3, 4, 100], statistic=median, seed=0)[1] <= 100
        True

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.
        statistic: The function of the values to estimate, `mean` by default.
        level: The confidence level, strictly between 0 and 1.
        n_resamples: The number of resamples to draw.
        seed: An integer or `numpy.random.Generator` that makes the resamples
            reproducible.

    Returns:
        The `(low, high)` bounds of the interval; both `nan` for fewer than
        two values.

    Raises:
        TypeError: If values is not a list or numpy array.
        ValueError: If level is not between 0 and 1 or n_resamples is not
            positive.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if not 0 < level < 1:
        raise ValueError("The `level` must be strictly between 0 and 1.")
    if n_resamples < 1:
        raise ValueError("The `n_resamples` must be a positive integer.")
    if len(values) < 2:
        return (np.nan, np.nan)
    from scipy import stats as scipy_stats

    result = scipy_stats.bootstrap(
        (np.asarray(values, dtype=float),),
        statistic,
        vectorized=False,
        confidence_level=level,
        n_resamples=n_resamples,
        method="percentile",
        rng=np.random.default_rng(seed),
    )
    return (
        float(result.confidence_interval.low),
        float(result.confidence_interval.high),
    )


# ================================================
# Rank comparisons
# ================================================

# the friedman test needs three models; a rank needs two datasets to average
CD_MIN_MODELS = 3
CD_MIN_DATASETS = 2


def critical_difference(
    data: List[CriticalDifferenceRecordAttrs],
    test: Union[CRITICAL_DIFFERENCE_TEST, str] = CRITICAL_DIFFERENCE_TEST.DEFAULT,
    alpha: float = 0.05,
    higher_is_better: bool = True,
) -> CriticalDifferenceResult:
    """Ranks models over many datasets and finds those that do not differ.

    The statistics behind a critical difference diagram. The models are
    ranked within each dataset (1 = best, tied scores share the average
    rank) and each model's ranks are averaged over the datasets. The
    Friedman test asks whether any model differs at all; a post-hoc test
    then compares every pair:

    - `"wilcoxon"`: a two-sided Wilcoxon signed-rank test per pair, its
      p-values adjusted with Holm's step-down method. A pair differs when its
      adjusted p-value is below `alpha`.
    - `"nemenyi"`: Demšar's critical distance. A pair differs when its
      average ranks are at least the critical distance apart.

    A tie group is a maximal set of models in which no pair differs. Its
    members need not be neighbours in rank: a model ranked between two tied
    models can differ from both. When the Friedman test is not significant,
    the result holds one tie group of all models.

    Examples:
        >>> from datachart.utils.stats import critical_difference
        >>> scores = {"A": [0.90, 0.80, 0.85], "B": [0.70, 0.75, 0.72],
        ...           "C": [0.60, 0.65, 0.62]}
        >>> records = [
        ...     {"label": model, "dataset": f"d{n}", "value": value}
        ...     for model, values in scores.items()
        ...     for n, value in enumerate(values)
        ... ]
        >>> critical_difference(records)["ranks"]
        {'A': 1.0, 'B': 2.0, 'C': 3.0}

    Args:
        data: The scores, one record per model and dataset, with the keys
            `label` (the model), `dataset`, and `value`. A dataset that
            lacks a score for any model is dropped with one warning.
        test: The post-hoc test, `"wilcoxon"` or `"nemenyi"`. See
            [`CRITICAL_DIFFERENCE_TEST`][datachart.constants.CRITICAL_DIFFERENCE_TEST].
        alpha: The significance level, strictly between 0 and 1.
        higher_is_better: Whether a higher score ranks better; set it to
            `False` for errors or losses.

    Returns:
        The average ranks, the number of datasets used, the Friedman
        statistic and p-value, the pairwise p-values, the tie groups, and
        the critical distance (Nemenyi only).

    Raises:
        ValueError: If a record lacks a key, a model and dataset pair
            repeats, `test` or `alpha` is invalid, or fewer than three models
            or two complete datasets remain.
    """
    from scipy import stats as scipy_stats

    # validate the parameters
    # none reads as the default, as for every constant
    test = CRITICAL_DIFFERENCE_TEST.check(test, "test") or (
        CRITICAL_DIFFERENCE_TEST.DEFAULT
    )
    if not 0 < alpha < 1:
        raise ValueError(f"The `alpha` must be strictly between 0 and 1, got {alpha}.")

    # build the dataset-by-model score table
    labels, scores, datasets = _score_table(data)
    complete = [d for d in datasets if all(m in scores[d] for m in labels)]
    dropped = [d for d in datasets if d not in complete]
    if dropped:
        warnings.warn(
            f"critical_difference dropped {len(dropped)} dataset(s) missing a "
            f"score for some model: {', '.join(map(str, dropped))}.",
            UserWarning,
            stacklevel=caller_stacklevel(),
        )
    k, n = len(labels), len(complete)
    if k < CD_MIN_MODELS or n < CD_MIN_DATASETS:
        raise ValueError(
            f"critical_difference needs at least {CD_MIN_MODELS} models and "
            f"{CD_MIN_DATASETS} complete datasets; got {k} models and {n} "
            "complete datasets."
        )
    table = np.array([[scores[d][m] for m in labels] for d in complete], dtype=float)
    column = dict(zip(labels, table.T))

    # rank within each dataset and average over the datasets
    sign = -1.0 if higher_is_better else 1.0
    ranks = np.vstack([scipy_stats.rankdata(sign * row) for row in table])
    average = dict(zip(labels, ranks.mean(axis=0)))
    models = sorted(labels, key=lambda m: (average[m], str(m)))

    # the friedman test over all models
    friedman = scipy_stats.friedmanchisquare(*table.T)

    # the post-hoc test of every pair, the better-ranked model first
    pairs = list(itertools.combinations(models, 2))
    if test == CRITICAL_DIFFERENCE_TEST.WILCOXON:
        p_values = _holm([_wilcoxon(column[a], column[b]) for a, b in pairs])
        tied = [pair for pair, p in zip(pairs, p_values) if p >= alpha]
        critical_distance = None
    else:
        spread = np.sqrt(k * (k + 1) / (6 * n))
        q_alpha = scipy_stats.studentized_range.ppf(1 - alpha, k, np.inf) / np.sqrt(2)
        critical_distance = float(q_alpha * spread)
        gaps = [abs(average[a] - average[b]) for a, b in pairs]
        # the nemenyi p-value: the studentized range tail at the scaled gap
        p_values = [
            float(
                scipy_stats.studentized_range.sf(gap / spread * np.sqrt(2), k, np.inf)
            )
            for gap in gaps
        ]
        tied = [pair for pair, gap in zip(pairs, gaps) if gap < critical_distance]

    # the tie groups: maximal cliques of the pairs that do not differ
    # a nan p-value (every model tied on every dataset) counts as not significant
    if not friedman.pvalue < alpha:
        warnings.warn(
            f"The Friedman test p = {friedman.pvalue:.3g} is not below alpha = "
            f"{alpha}: no model differs, so the result holds one tie group of "
            "all models.",
            UserWarning,
            stacklevel=caller_stacklevel(),
        )
        groups = [list(models)]
    else:
        groups = _tie_groups(models, tied)

    return {
        "ranks": {m: float(average[m]) for m in models},
        "n_datasets": n,
        "friedman_statistic": float(friedman.statistic),
        "friedman_p": float(friedman.pvalue),
        "p_values": dict(zip(pairs, p_values)),
        "groups": groups,
        "critical_distance": critical_distance,
    }


def _score_table(
    data: List[CriticalDifferenceRecordAttrs],
) -> Tuple[List[Any], Dict[Any, Dict[Any, float]], List[Any]]:
    """The models and datasets in first-seen order, and each dataset's present scores."""

    models, datasets, scores, seen = [], [], {}, set()
    for index, record in enumerate(data):
        for key in ("label", "dataset", "value"):
            if key not in record:
                raise ValueError(
                    f"critical_difference record {index} lacks the key {key!r}."
                )
        model, dataset, value = record["label"], record["dataset"], record["value"]
        if (model, dataset) in seen:
            raise ValueError(
                f"critical_difference got two scores for model {model!r} on dataset {dataset!r}."
            )
        seen.add((model, dataset))
        if model not in models:
            models.append(model)
        if dataset not in scores:
            datasets.append(dataset)
            scores[dataset] = {}
        if not is_missing(value):
            scores[dataset][model] = float(value)
    return models, scores, datasets


def _wilcoxon(a: np.ndarray, b: np.ndarray) -> float:
    """The two-sided Wilcoxon signed-rank p-value of a pair, Pratt's zero handling."""

    from scipy import stats as scipy_stats

    # identical columns give no evidence of a difference; scipy divides 0/0
    if np.array_equal(a, b):
        return 1.0
    return float(scipy_stats.wilcoxon(a, b, zero_method="pratt").pvalue)


def _holm(p_values: List[float]) -> List[float]:
    """Holm's step-down adjustment of the p-values, in their input order."""

    m = len(p_values)
    order = np.argsort(p_values, kind="stable")
    scaled = (m - np.arange(m)) * np.asarray(p_values)[order]
    adjusted = np.empty(m)
    adjusted[order] = np.minimum(1.0, np.maximum.accumulate(scaled))
    return [float(p) for p in adjusted]


def _tie_groups(models: List[Any], tied: List[Tuple[Any, Any]]) -> List[List[Any]]:
    """The maximal cliques of the tied pairs, each in rank order, singletons dropped.

    A Bron–Kerbosch search with pivoting; `models` is in rank order.
    """

    neighbours = {m: set() for m in models}
    for a, b in tied:
        neighbours[a].add(b)
        neighbours[b].add(a)
    rank = {m: i for i, m in enumerate(models)}
    found = []

    def expand(clique: set, candidates: set, excluded: set) -> None:
        if not candidates and not excluded:
            if len(clique) > 1:
                found.append(sorted(clique, key=rank.get))
            return
        pivot = max(
            candidates | excluded, key=lambda m: len(candidates & neighbours[m])
        )
        for m in list(candidates - neighbours[pivot]):
            expand(clique | {m}, candidates & neighbours[m], excluded & neighbours[m])
            candidates = candidates - {m}
            excluded = excluded | {m}

    expand(set(), set(models), set())
    return sorted(found, key=lambda group: [rank[m] for m in group])


# ================================================
# Binning
# ================================================


def histogram(
    values: List[Union[int, float]],
    bins: Union[str, int, List[Union[int, float]]] = "auto",
) -> Tuple[List[int], List[float]]:
    """Bins the values into histogram counts and edges.

    The `bins` are passed straight to `numpy.histogram_bin_edges`: a rule
    name such as `"auto"`, `"fd"`, `"rice"`, or `"sturges"` picks the edges
    from the data, an integer sets the number of equal-width bins, and a list
    gives the edges explicitly. These rules are unrelated to the
    `CONTOUR_LEVELS` rules that share their names.

    Examples:
        >>> from datachart.utils.stats import histogram
        >>> histogram([1, 2, 2, 3, 3, 3, 4], bins=3)
        ([1, 2, 4], [1.0, 2.0, 3.0, 4.0])

    Args:
        values: The list of values; missing ones (None, NaN, infinities)
            are ignored.
        bins: A bin rule name, a number of bins, or a list of bin edges.

    Returns:
        The `(counts, edges)` lists, with one more edge than counts; both
        empty for an empty list.

    Raises:
        TypeError: If values is not a list or numpy array.
        ValueError: If the bin rule is unknown.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    values = _present(values)
    if len(values) == 0:
        return ([], [])
    edges = np.histogram_bin_edges(values, bins=bins)
    counts, _ = np.histogram(values, bins=edges)
    return (counts.tolist(), edges.tolist())


# ================================================
# Smoothers
# ================================================


def rolling_mean(values: List[Union[int, float]], window: int) -> List[float]:
    """Smooths the values with a trailing moving average.

    Each output is the mean of the `window` values ending at that index, so
    the result lines up with the input and is `nan` until the window fills.
    A window averages its finite values, and is `nan` when it has none.

    Examples:
        >>> from datachart.utils.stats import rolling_mean
        >>> rolling_mean([1, 2, 3, 4, 5], 3)
        [nan, nan, 2.0, 3.0, 4.0]

    Args:
        values: The list of values; a window averages its finite values.
        window: The number of values averaged, at least 1.

    Returns:
        The smoothed values, one per input value.

    Raises:
        TypeError: If values is not a list or numpy array, or the window is
            not an integer.
        ValueError: If the window is not positive.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    if not isinstance(window, (int, np.integer)):
        raise TypeError("The `window` must be an integer.")
    if window < 1:
        raise ValueError("The `window` must be a positive integer.")
    series = np.asarray([np.nan if is_missing(v) else v for v in values], dtype=float)
    present = np.isfinite(series)
    result = np.full(len(series), np.nan)
    if len(series) >= window:
        sums = np.convolve(np.where(present, series, 0), np.ones(window), "valid")
        counts = np.convolve(present, np.ones(window), "valid")
        with np.errstate(invalid="ignore", divide="ignore"):
            result[window - 1 :] = np.where(counts > 0, sums / counts, np.nan)
    return result.tolist()


def ewma(values: List[Union[int, float]], alpha: float) -> List[float]:
    """Smooths the values with an exponentially weighted moving average.

    Each output blends the current value with the previous output,
    `alpha * value + (1 - alpha) * previous`, starting from the first value.
    A larger `alpha` follows the data more closely; a smaller one smooths
    harder. A missing value outputs `nan` and leaves the average unchanged.

    Examples:
        >>> from datachart.utils.stats import ewma
        >>> ewma([1, 2, 3], 0.5)
        [1.0, 1.5, 2.25]

    Args:
        values: The list of values; a missing one outputs `nan`.
        alpha: The weight of the current value, in `(0, 1]`.

    Returns:
        The smoothed values, one per input value.

    Raises:
        TypeError: If values is not a list or numpy array.
        ValueError: If alpha is not in `(0, 1]`.
    """
    if not isinstance(values, (list, np.ndarray)):
        raise TypeError("The values variable must be a list or numpy array.")
    if not 0 < alpha <= 1:
        raise ValueError("The `alpha` must be in the interval (0, 1].")
    result: List[float] = []
    previous = None
    for value in values:
        if is_missing(value):
            result.append(np.nan)
            continue
        previous = value if previous is None else previous
        previous = float(alpha * value + (1 - alpha) * previous)
        result.append(previous)
    return result


def loess(
    x: List[Union[int, float]], y: List[Union[int, float]], frac: float = 0.3
) -> List[Dict[str, float]]:
    """Smooths the (x, y) points with a locally weighted linear fit.

    At each `x` a straight line is fitted to the nearest `frac` share of the
    points, weighted by a tricube kernel so closer points count more, and the
    smoothed `y` is that line's value there (LOESS/LOWESS). The result is a
    list of `{x, y}` points sorted by `x`, ready for `LineChart`. A smaller `frac` follows the
    data more closely. A temporal `x` (dates, datetimes, or `datetime64`) is
    smoothed as date numbers and the curve's `x` values come back as
    datetimes, in the input's zone.

    Examples:
        >>> from datachart.utils.stats import loess
        >>> curve = loess([5, 1, 3, 2, 4], [11, 3, 7, 5, 9], frac=0.6)
        >>> [(point["x"], round(point["y"], 6)) for point in curve]
        [(1.0, 3.0), (2.0, 5.0), (3.0, 7.0), (4.0, 9.0), (5.0, 11.0)]

    Args:
        x: The x values of the points, numeric or temporal.
        y: The y values of the points, one per x value; a point with a
            missing `x` or `y` (None, NaN, an infinity) is left out.
        frac: The share of the points each local fit uses, in `(0, 1]`.

    Returns:
        The `{x, y}` points of the smoothed curve, sorted by `x`; the `y` is
        `nan` for fewer than two points. A point with a missing `x` or `y`
        is left out.

    Raises:
        TypeError: If x or y is not a list or numpy array, or x mixes
            temporal and numeric values.
        ValueError: If x and y have different lengths or frac is not in
            `(0, 1]`.
    """
    xs, ys, as_x = _paired(x, y)
    if not 0 < frac <= 1:
        raise ValueError("The `frac` must be in the interval (0, 1].")
    order = np.argsort(xs, kind="stable")
    xs, ys = xs[order], ys[order]
    n = len(xs)
    if n < 2:
        return [{"x": xi, "y": np.nan} for xi in as_x(xs)]
    k = max(2, int(np.ceil(frac * n)))
    smoothed = []
    for xi in xs:
        # centre x on the fit point so the normal equations stay well scaled
        dx = xs - xi
        distance = np.abs(dx)
        span = np.sort(distance)[k - 1]
        if span > 0:
            weight = np.clip(1 - (distance / span) ** 3, 0, None) ** 3
        else:
            # duplicate x collapse the span: average the points sitting on it
            weight = (distance == 0).astype(float)
        sw, sx, sy = weight.sum(), (weight * dx).sum(), (weight * ys).sum()
        sxx, sxy = (weight * dx * dx).sum(), (weight * dx * ys).sum()
        denominator = sw * sxx - sx * sx
        # a singular fit (all weighted x equal) falls back to the local mean
        if denominator <= 1e-12 * sw * sxx:
            smoothed.append(sy / sw)
            continue
        slope = (sw * sxy - sx * sy) / denominator
        smoothed.append((sy - slope * sx) / sw)
    return [{"x": xi, "y": float(yi)} for xi, yi in zip(as_x(xs), smoothed)]


# ================================================
# Kernel density estimates
# ================================================


def _kde(points: np.ndarray, bandwidth, cut: float) -> Tuple[GaussianKDE, np.ndarray]:
    """The kernel over the (n_dims, n_points) array and its per-axis padding."""

    validate_bandwidth(bandwidth)
    if isinstance(bandwidth, str):
        BANDWIDTH.check(bandwidth, "bandwidth")
    if points.shape[1] < 2:
        raise ValueError("A density estimate needs at least two points.")
    if cut < 0:
        raise ValueError("The `cut` must be a non-negative number.")
    # a singular covariance: equal values, or 2-D points on one line
    if np.linalg.matrix_rank(np.atleast_2d(np.cov(points))) < len(points):
        raise ValueError("The values have no spread, so they have no density.")
    kde = GaussianKDE(points, bandwidth)
    # pad each axis by `cut` kernel widths (about `factor * std`)
    padding = cut * kde.covariance_factor() * points.std(axis=1, ddof=1)
    return kde, padding


def kde1d(
    values: List[Union[int, float]],
    *,
    bandwidth: Optional[Union[BANDWIDTH, str, float]] = None,
    grid_size: Optional[int] = None,
    cut: float = 3,
    xlim: Optional[Tuple[float, float]] = None,
) -> Dict[str, List[float]]:
    """Estimates the density of the values as a curve.

    A Gaussian kernel density estimate evaluated on `grid_size` evenly spaced
    points over the range of the values, extended by `cut` bandwidths on each
    side so the curve tails off instead of being clipped at the extremes, or
    over an explicit `xlim` so several curves share one grid. The
    result is an `{x, y}` dict of columns ready for `LineChart`, the shape
    `kde2d` returns; the curve integrates to 1, so it overlays a density
    `Histogram` of the same values.

    Examples:
        >>> from datachart.utils.stats import kde1d
        >>> curve = kde1d([1, 2, 2, 3, 3, 3, 4, 4, 5], grid_size=5, cut=0)
        >>> [round(x, 2) for x in curve["x"]]
        [1.0, 2.0, 3.0, 4.0, 5.0]
        >>> round(sum(curve["y"]), 2)
        0.94

    Args:
        values: The values to estimate the density of; missing ones (None,
            NaN, infinities) are ignored.
        bandwidth: The kernel bandwidth: None or "scott" (Scott's rule),
            "silverman", or a scalar factor. See `BANDWIDTH`.
        grid_size: The number of points the curve is evaluated on; 100 by
            default.
        cut: How many bandwidths to extend the grid past the extremes.
        xlim: The `(min, max)` range of the grid; overrides the padded range.

    Returns:
        The density curve as `{"x": [...], "y": [...]}`, one `y` per `x`.

    Raises:
        ValueError: If the bandwidth is invalid, there are fewer than two
            finite values, or the values are all equal.
    """
    grid_size = 100 if grid_size is None else grid_size
    points = np.asarray(_present(values), dtype=float).reshape(1, -1)
    kde, (padding,) = _kde(points, bandwidth, cut)
    lo, hi = xlim or (points.min() - padding, points.max() + padding)
    grid = np.linspace(lo, hi, grid_size)
    density = kde.evaluate(grid)
    return {"x": grid.tolist(), "y": density.tolist()}


def kde2d(
    x: List[Union[int, float]],
    y: List[Union[int, float]],
    *,
    bandwidth: Optional[Union[BANDWIDTH, str, float]] = None,
    grid_size: Optional[Union[int, Tuple[int, int]]] = None,
    cut: float = 3,
    xlim: Optional[Tuple[Any, Any]] = None,
    ylim: Optional[Tuple[float, float]] = None,
) -> Dict[str, List]:
    """Estimates the density of the (x, y) points as a gridded surface.

    A Gaussian kernel density estimate evaluated on a `grid_size` × `grid_size`
    grid over the range of the points, extended by `cut` bandwidths on each
    side so the outer contours close instead of being clipped, or over explicit
    `xlim`/`ylim` so several surfaces share one grid. The result is
    an `{x, y, z}` chart dict ready for `ContourChart` — the density chart of
    a scattered dataset is `ContourChart(kde2d(x, y))`. A temporal `x`
    (dates, datetimes, or `datetime64`) gives a grid of datetime `x` values,
    in the input's zone, and `xlim` may then be a pair of datetimes.

    Examples:
        >>> from datachart.utils.stats import kde2d
        >>> surface = kde2d([1, 2, 3, 4], [1, 3, 2, 4], grid_size=(3, 2), cut=0)
        >>> surface["x"], surface["y"]
        ([1.0, 2.5, 4.0], [1.0, 4.0])
        >>> [[round(z, 3) for z in row] for row in surface["z"]]
        [[0.075, 0.038, 0.001], [0.001, 0.038, 0.075]]

    Args:
        x: The x values of the points, numeric or temporal.
        y: The y values of the points, one per x value; a point with a
            missing `x` or `y` (None, NaN, an infinity) is left out.
        bandwidth: The kernel bandwidth: None or "scott" (Scott's rule),
            "silverman", or a scalar factor. See `BANDWIDTH`.
        grid_size: The number of grid columns and rows, as one number or an
            `(x, y)` pair; 100 by default.
        cut: How many bandwidths to extend the grid past the extremes.
        xlim: The `(min, max)` x range of the grid; overrides the padded range.
        ylim: The `(min, max)` y range of the grid; overrides the padded range.

    Returns:
        The `{x, y, z}` chart dict of the density surface.

    Raises:
        TypeError: If x or xlim mixes temporal and numeric values, or xlim
            is temporal while x is not, or the other way around.
        ValueError: If the bandwidth is invalid, x and y differ in length,
            there are fewer than two finite points, or the
            points have no spread (all equal, or on one straight line).
    """
    grid_size = 100 if grid_size is None else grid_size
    if len(x) != len(y):
        raise ValueError("x and y must have the same length.")
    x, y = _present_pairs(x, y)
    xs, as_x = _x_numbers(x)
    points = np.asarray([xs, np.asarray(y, dtype=float)])
    kde, (pad_x, pad_y) = _kde(points, bandwidth, cut)
    n_cols, n_rows = (grid_size, grid_size) if isinstance(grid_size, int) else grid_size
    if xlim is None:
        x_lo, x_hi = xs.min() - pad_x, xs.max() + pad_x
    elif _is_temporal_column(xlim, "xlim") != _is_temporal_column(x, "x"):
        raise TypeError("The xlim must be temporal exactly when x is.")
    else:
        x_lo, x_hi = _x_numbers(xlim)[0]
    y_lo, y_hi = ylim or (points[1].min() - pad_y, points[1].max() + pad_y)
    grid_x = np.linspace(x_lo, x_hi, n_cols)
    grid_y = np.linspace(y_lo, y_hi, n_rows)
    mesh_x, mesh_y = np.meshgrid(grid_x, grid_y)
    density = kde.evaluate(np.vstack([mesh_x.ravel(), mesh_y.ravel()]))
    return {
        "x": as_x(grid_x),
        "y": grid_y.tolist(),
        "z": density.reshape(mesh_x.shape).tolist(),
    }
