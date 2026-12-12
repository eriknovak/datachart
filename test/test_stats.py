import unittest
from datetime import datetime, timedelta, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

try:
    import pandas as pd
except ImportError:
    pd = None

from datachart.charts import ContourChart

from datachart.utils.stats import (
    count,
    stdev,
    quantile,
    minimum,
    maximum,
    sum_values,
    variance,
    iqr,
    pearson,
    mean,
    median,
    spearman,
    mode,
    skewness,
    kurtosis,
    linear_fit,
    bootstrap_ci,
    histogram,
    rolling_mean,
    ewma,
    loess,
    kde1d,
    kde2d,
    critical_difference,
)

# =====================================
# Test Stats
# =====================================


class TestStats(unittest.TestCase):

    def test_minimum_int(self):
        # check integer values
        int_list = [1, 2, 3, 4]
        min_val = minimum(int_list)
        self.assertEqual(min_val, 1)

    def test_minimum_float(self):
        # check float values
        float_list = [1.0, 2.0, 3.0, 4.0]
        min_val = minimum(float_list)
        self.assertEqual(min_val, 1.0)

    def test_maximum_int(self):
        # check integer values
        int_list = [1, 2, 3, 4]
        min_val = maximum(int_list)
        self.assertEqual(min_val, 4)

    def test_maximum_float(self):
        # check float values
        float_list = [1.0, 2.0, 3.0, 4.0]
        min_val = maximum(float_list)
        self.assertEqual(min_val, 4.0)

    # =====================================
    # Test sum_values
    # =====================================

    def test_sum_values_int(self):
        # check integer values
        int_list = [1, 2, 3, 4, 5]
        result = sum_values(int_list)
        self.assertEqual(result, 15.0)

    def test_sum_values_float(self):
        # check float values
        float_list = [1.5, 2.5, 3.0]
        result = sum_values(float_list)
        self.assertEqual(result, 7.0)

    def test_sum_values_empty(self):
        # check empty list
        empty_list = []
        result = sum_values(empty_list)
        self.assertEqual(result, 0.0)

    # =====================================
    # Test variance
    # =====================================

    def test_variance_int(self):
        # check integer values
        int_list = [1, 2, 3, 4, 5]
        result = variance(int_list)
        self.assertEqual(result, 2.0)

    def test_variance_float(self):
        # check float values
        float_list = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
        result = variance(float_list)
        self.assertEqual(result, 4.0)

    def test_variance_single(self):
        # check single value (variance should be 0)
        single_list = [5]
        result = variance(single_list)
        self.assertEqual(result, 0.0)

    # =====================================
    # Test iqr
    # =====================================

    def test_iqr_basic(self):
        # check basic interquartile range
        values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        result = iqr(values)
        self.assertEqual(result, 4.5)

    def test_iqr_symmetric(self):
        # check symmetric distribution
        values = [1, 2, 3, 4, 5, 6, 7]
        result = iqr(values)
        self.assertEqual(result, 3.0)

    # =====================================
    # Test pearson
    # =====================================

    def test_pearson_perfect_positive(self):
        # check perfect positive correlation
        x = [1, 2, 3, 4, 5]
        y = [1, 2, 3, 4, 5]
        result = pearson(x, y)
        self.assertAlmostEqual(result, 1.0, places=10)

    def test_pearson_perfect_negative(self):
        # check perfect negative correlation
        x = [1, 2, 3, 4, 5]
        y = [5, 4, 3, 2, 1]
        result = pearson(x, y)
        self.assertAlmostEqual(result, -1.0, places=10)

    def test_pearson_constant_is_nan(self):
        # check no correlation (constant y)
        x = [1, 2, 3, 4, 5]
        y = [3, 3, 3, 3, 3]
        result = pearson(x, y)
        # When one variable is constant, correlation is NaN
        self.assertTrue(result != result)  # NaN check

    def test_pearson_length_mismatch(self):
        # check that mismatched lengths raise ValueError
        x = [1, 2, 3]
        y = [1, 2]
        with self.assertRaises(ValueError):
            pearson(x, y)

    def test_pearson_type_error(self):
        # check that invalid types raise TypeError
        with self.assertRaises(TypeError):
            pearson("not a list", [1, 2, 3])
        with self.assertRaises(TypeError):
            pearson([1, 2, 3], "not a list")

    # Test spearman

    def test_spearman_monotone_is_one(self):
        # a monotone but non-linear relation ranks perfectly
        x = [1, 2, 3, 4, 5]
        y = [1, 4, 9, 16, 25]
        self.assertAlmostEqual(spearman(x, y), 1.0)
        self.assertAlmostEqual(spearman(x, y[::-1]), -1.0)

    def test_spearman_degenerate_is_nan(self):
        self.assertTrue(np.isnan(spearman([1], [2])))
        self.assertTrue(np.isnan(spearman([], [])))
        self.assertTrue(np.isnan(spearman([1, 2, 3], [4, 4, 4])))

    def test_spearman_invalid_inputs(self):
        with self.assertRaises(ValueError):
            spearman([1, 2, 3], [1, 2])
        with self.assertRaises(TypeError):
            spearman("abc", [1, 2, 3])
        with self.assertRaises(TypeError):
            spearman([1, 2, 3], "abc")

    # Test mode

    def test_mode_smallest_most_frequent(self):
        self.assertEqual(mode([3, 1, 2, 3, 1]), 1.0)
        self.assertEqual(mode([2.5, 2.5, 4]), 2.5)
        self.assertEqual(mode([7]), 7.0)

    def test_mode_empty_is_nan(self):
        self.assertTrue(np.isnan(mode([])))

    def test_mode_type_error(self):
        with self.assertRaises(TypeError):
            mode("abc")

    # Test skewness / kurtosis

    def test_skewness_sign(self):
        self.assertAlmostEqual(skewness([1, 2, 3, 4, 5]), 0.0)
        self.assertGreater(skewness([1, 1, 1, 2, 10]), 0)
        self.assertLess(skewness([-10, -2, -1, -1, -1]), 0)

    def test_kurtosis_is_excess(self):
        # a uniform spread has negative excess kurtosis, a heavy tail positive
        self.assertLess(kurtosis([1, 2, 3, 4, 5]), 0)
        self.assertGreater(kurtosis([0] * 20 + [50]), 0)

    def test_shape_degenerate_is_nan(self):
        for fn in (skewness, kurtosis):
            self.assertTrue(np.isnan(fn([])))
            self.assertTrue(np.isnan(fn([1])))
            self.assertTrue(np.isnan(fn([4, 4, 4])))

    def test_shape_type_error(self):
        with self.assertRaises(TypeError):
            skewness("abc")
        with self.assertRaises(TypeError):
            kurtosis("abc")

    # Test linear_fit

    def test_linear_fit_exact_line(self):
        slope, intercept, r2 = linear_fit([0, 1, 2, 3], [1, 3, 5, 7])
        self.assertAlmostEqual(slope, 2.0)
        self.assertAlmostEqual(intercept, 1.0)
        self.assertAlmostEqual(r2, 1.0)

    def test_linear_fit_r2_between_zero_and_one(self):
        _, _, r2 = linear_fit([1, 2, 3, 4, 5], [2, 1, 4, 3, 5])
        self.assertGreater(r2, 0)
        self.assertLess(r2, 1)

    def test_linear_fit_constant_y(self):
        slope, intercept, r2 = linear_fit([1, 2, 3], [5, 5, 5])
        self.assertEqual((slope, intercept), (0.0, 5.0))
        self.assertTrue(np.isnan(r2))

    def test_linear_fit_degenerate_is_nan(self):
        for x, y in ([], []), ([1], [2]), ([2, 2, 2], [1, 2, 3]):
            self.assertTrue(all(np.isnan(v) for v in linear_fit(x, y)))

    def test_linear_fit_invalid_inputs(self):
        with self.assertRaises(ValueError):
            linear_fit([1, 2, 3], [1, 2])
        with self.assertRaises(TypeError):
            linear_fit("abc", [1, 2, 3])

    # Test bootstrap_ci

    def test_bootstrap_ci_brackets_the_statistic(self):
        values = np.random.RandomState(0).normal(loc=10, size=50).tolist()
        low, high = bootstrap_ci(values, seed=0)
        self.assertLess(low, mean(values))
        self.assertGreater(high, mean(values))
        # a wider level gives a wider interval
        low99, high99 = bootstrap_ci(values, level=0.99, seed=0)
        self.assertLess(low99, low)
        self.assertGreater(high99, high)

    def test_bootstrap_ci_seed_is_deterministic(self):
        values = [1, 5, 2, 8, 3, 9, 4, 7]
        first = bootstrap_ci(values, seed=42)
        self.assertEqual(first, bootstrap_ci(values, seed=42))
        self.assertEqual(first, bootstrap_ci(values, seed=np.random.default_rng(42)))
        self.assertNotEqual(first, bootstrap_ci(values, seed=7))

    def test_bootstrap_ci_other_statistic(self):
        values = [1, 2, 3, 4, 100]
        low, high = bootstrap_ci(values, statistic=median, seed=0)
        self.assertLessEqual(low, median(values))
        self.assertGreaterEqual(high, median(values))
        self.assertLessEqual(high, 100)

    def test_bootstrap_ci_degenerate(self):
        self.assertTrue(all(np.isnan(v) for v in bootstrap_ci([], seed=0)))
        self.assertTrue(all(np.isnan(v) for v in bootstrap_ci([3], seed=0)))
        self.assertEqual(bootstrap_ci([5, 5, 5, 5], seed=0), (5.0, 5.0))

    def test_bootstrap_ci_invalid_inputs(self):
        with self.assertRaises(TypeError):
            bootstrap_ci("abc")
        with self.assertRaises(ValueError):
            bootstrap_ci([1, 2, 3], level=1.0)
        with self.assertRaises(ValueError):
            bootstrap_ci([1, 2, 3], n_resamples=0)

    # Test histogram

    def test_histogram_int_bins(self):
        counts, edges = histogram([1, 2, 2, 3, 3, 3, 4], bins=3)
        self.assertEqual(counts, [1, 2, 4])
        self.assertEqual(edges, [1.0, 2.0, 3.0, 4.0])
        self.assertIsInstance(counts, list)
        self.assertIsInstance(counts[0], int)

    def test_histogram_rules_and_edge_lists(self):
        values = np.random.RandomState(0).normal(size=200).tolist()
        for rule in ("auto", "fd", "rice", "sturges"):
            counts, edges = histogram(values, bins=rule)
            self.assertEqual(len(edges), len(counts) + 1)
            self.assertEqual(sum(counts), 200)
        counts, edges = histogram([1, 2, 3, 4], bins=[0, 2.5, 5])
        self.assertEqual(counts, [2, 2])
        self.assertEqual(edges, [0.0, 2.5, 5.0])

    def test_histogram_degenerate(self):
        self.assertEqual(histogram([]), ([], []))
        counts, edges = histogram([5, 5, 5])
        self.assertEqual(sum(counts), 3)
        self.assertEqual(len(edges), len(counts) + 1)

    def test_histogram_invalid_inputs(self):
        with self.assertRaises(ValueError):
            histogram([1, 2, 3], bins="no-such-rule")
        with self.assertRaises(TypeError):
            histogram("abc")

    # Test rolling_mean / ewma

    def test_rolling_mean_aligned_with_nan_head(self):
        result = rolling_mean([1, 2, 3, 4, 5], 3)
        self.assertEqual(len(result), 5)
        self.assertTrue(all(np.isnan(v) for v in result[:2]))
        self.assertEqual(result[2:], [2.0, 3.0, 4.0])
        self.assertEqual(rolling_mean([1, 2, 3], 1), [1.0, 2.0, 3.0])

    def test_rolling_mean_degenerate(self):
        self.assertEqual(rolling_mean([], 3), [])
        self.assertTrue(all(np.isnan(v) for v in rolling_mean([1, 2], 3)))

    def test_rolling_mean_invalid_inputs(self):
        with self.assertRaises(ValueError):
            rolling_mean([1, 2, 3], 0)
        with self.assertRaises(TypeError):
            rolling_mean([1, 2, 3], 1.5)
        with self.assertRaises(TypeError):
            rolling_mean("abc", 2)

    def test_ewma_recursion(self):
        result = ewma([1, 2, 3], 0.5)
        self.assertEqual(result, [1.0, 1.5, 2.25])
        self.assertEqual(ewma([4, 5, 6], 1.0), [4.0, 5.0, 6.0])
        self.assertEqual(ewma([], 0.3), [])

    def test_ewma_invalid_inputs(self):
        for alpha in (0, 1.5, -0.1):
            with self.assertRaises(ValueError):
                ewma([1, 2, 3], alpha)
        with self.assertRaises(TypeError):
            ewma("abc", 0.5)

    # Test loess

    def test_loess_recovers_a_line_and_sorts_by_x(self):
        x = [5, 1, 3, 2, 4]
        y = [11, 3, 7, 5, 9]
        curve = loess(x, y, frac=0.6)
        self.assertEqual([p["x"] for p in curve], [1.0, 2.0, 3.0, 4.0, 5.0])
        np.testing.assert_allclose([p["y"] for p in curve], [3, 5, 7, 9, 11])

    def test_loess_large_magnitude_x(self):
        # epoch-second sized x must not collapse the local fit to a mean
        x = [1e9 + i for i in range(10)]
        y = [2 * xi + 1 for xi in x]
        curve = loess(x, y, frac=0.5)
        np.testing.assert_allclose([p["y"] for p in curve], y, rtol=1e-9)

    def test_loess_smooths_noise(self):
        rng = np.random.RandomState(0)
        x = np.linspace(0, 10, 60)
        noise = rng.normal(scale=0.3, size=60)
        y = np.sin(x) + noise
        curve = loess(x.tolist(), y.tolist())
        fitted = np.asarray([p["y"] for p in curve])
        self.assertLess(np.abs(fitted - np.sin(x)).mean(), np.abs(noise).mean())

    def test_loess_duplicate_x_and_degenerate(self):
        curve = loess([1, 1, 2, 2], [0, 2, 4, 6], frac=0.5)
        self.assertEqual([p["x"] for p in curve], [1.0, 1.0, 2.0, 2.0])
        self.assertTrue(all(np.isfinite(p["y"]) for p in curve))
        self.assertEqual(loess([], []), [])
        (point,) = loess([1], [2])
        self.assertEqual(point["x"], 1.0)
        self.assertTrue(np.isnan(point["y"]))

    def test_loess_invalid_inputs(self):
        with self.assertRaises(ValueError):
            loess([1, 2, 3], [1, 2])
        for frac in (0, 1.5):
            with self.assertRaises(ValueError):
                loess([1, 2, 3], [1, 2, 3], frac=frac)
        with self.assertRaises(TypeError):
            loess("abc", [1, 2, 3])

    # Test kde1d / kde2d

    def test_kde1d_curve_integrates_to_one(self):
        values = np.random.RandomState(0).normal(size=300).tolist()
        curve = kde1d(values)
        self.assertEqual(set(curve), {"x", "y"})
        x, y = curve["x"], curve["y"]
        self.assertIsInstance(x, list)
        self.assertEqual(len(x), 100)
        self.assertEqual(len(y), 100)
        self.assertAlmostEqual(float(np.trapezoid(y, x)), 1.0, places=2)
        # the grid extends past the values by `cut` bandwidths
        self.assertLess(x[0], min(values))
        self.assertGreater(x[-1], max(values))

    def test_kde1d_cut_zero_spans_the_values(self):
        curve = kde1d([1, 2, 3, 4], grid_size=4, cut=0)
        self.assertEqual(curve["x"], [1.0, 2.0, 3.0, 4.0])

    def test_kde_gridsize_is_unknown(self):
        for kde, args in ((kde1d, ([1, 2, 3],)), (kde2d, ([1, 2, 3], [1, 3, 2]))):
            with self.subTest(kde=kde.__name__):
                with self.assertRaisesRegex(TypeError, "'gridsize'"):
                    kde(*args, gridsize=3)

    def test_kde2d_shape_and_symmetry(self):
        surface = kde2d([1, 2, 3, 4], [1, 3, 2, 4], grid_size=(3, 2), cut=0)
        self.assertEqual(surface["x"], [1.0, 2.5, 4.0])
        self.assertEqual(surface["y"], [1.0, 4.0])
        z = np.asarray(surface["z"])
        self.assertEqual(z.shape, (2, 3))
        np.testing.assert_allclose(z[0], z[1][::-1])

    def test_kde_limits_override_the_padded_range(self):
        curve = kde1d([1, 2, 3], grid_size=3, xlim=(0, 10))
        self.assertEqual(curve["x"], [0.0, 5.0, 10.0])
        surface = kde2d([1, 2, 3], [1, 3, 2], grid_size=2, xlim=(0, 4), ylim=(-1, 5))
        self.assertEqual(surface["x"], [0.0, 4.0])
        self.assertEqual(surface["y"], [-1.0, 5.0])

    def test_kde2d_bandwidth_smooths(self):
        x = [1, 2, 3, 4, 5]
        y = [5, 3, 1, 3, 5]
        narrow = np.asarray(kde2d(x, y, bandwidth=0.2, grid_size=20)["z"])
        wide = np.asarray(kde2d(x, y, bandwidth=2.0, grid_size=20)["z"])
        self.assertGreater(narrow.max(), wide.max())

    def test_kde_invalid_inputs(self):
        with self.assertRaises(ValueError):
            kde1d([1, 2, 3], bandwidth="gaussian")
        with self.assertRaises(ValueError):
            kde1d([1])
        with self.assertRaises(ValueError):
            kde2d([1, 2, 3], [1, 2])
        with self.assertRaises(ValueError):
            kde2d([1, 2, 3], [1, 2, 3], cut=-1)


# =====================================
# Test Stats: missing values
# =====================================

NAN, INF = float("nan"), float("inf")
# the same finite values, and with every kind of missing value among them
FINITE = [1.0, 4.0, 2.0, 8.0, 3.0]
HOLED = [1.0, None, 4.0, NAN, 2.0, INF, 8.0, -INF, 3.0]


class TestStatsMissingValues(unittest.TestCase):
    def test_mean_ignores_none(self):
        self.assertEqual(mean([1, None, 3]), 2.0)

    def test_one_value_helpers_ignore_missing_values(self):
        helpers = {
            "count": count,
            "sum_values": sum_values,
            "mean": mean,
            "median": median,
            "stdev": stdev,
            "variance": variance,
            "quantile": lambda v: quantile(v, 25),
            "iqr": iqr,
            "minimum": minimum,
            "maximum": maximum,
            "mode": mode,
            "skewness": skewness,
            "kurtosis": kurtosis,
        }
        for name, helper in helpers.items():
            with self.subTest(helper=name):
                self.assertEqual(helper(HOLED), helper(FINITE))
                self.assertEqual(helper(np.array(HOLED, dtype=float)), helper(FINITE))

    def test_all_missing_is_nan(self):
        for helper in (mean, median, minimum, maximum):
            with self.subTest(helper=helper.__name__):
                self.assertTrue(np.isnan(helper([None, NAN])))

    def test_minimum_skips_a_missing_date(self):
        days = [datetime(2024, 1, 2), None, datetime(2024, 1, 1)]
        self.assertEqual(minimum(days), datetime(2024, 1, 1))
        dates = np.array(["2024-01-02", "NaT", "2024-01-03"], dtype="datetime64[D]")
        self.assertEqual(minimum(dates), np.datetime64("2024-01-02"))

    def test_paired_helpers_drop_a_pair_with_a_missing_value(self):
        x, y = [1, 2, 3, 4, 5], [2, 1, 4, 3, 6]
        pairs = [(1, 2), (None, 7), (2, 1), (3, INF), (3, 4), (NAN, 9), (4, 3)]
        holed_x, holed_y = map(list, zip(*pairs, (5, 6)))
        for helper in (pearson, spearman, linear_fit, loess):
            with self.subTest(helper=helper.__name__):
                self.assertEqual(helper(holed_x, holed_y), helper(x, y))

    def test_bootstrap_ignores_missing_values(self):
        self.assertEqual(bootstrap_ci(HOLED, seed=0), bootstrap_ci(FINITE, seed=0))

    def test_histogram_ignores_missing_values(self):
        self.assertEqual(histogram(HOLED, bins=3), histogram(FINITE, bins=3))

    def test_densities_ignore_missing_values(self):
        self.assertEqual(kde1d(HOLED, grid_size=5), kde1d(FINITE, grid_size=5))
        y = [2.0, 1.0, 5.0, 3.0, 4.0]
        holed_y = [2.0, 9.0, 1.0, 9.0, 5.0, 9.0, 3.0, 9.0, 4.0]
        self.assertEqual(
            kde2d(HOLED, holed_y, grid_size=4), kde2d(FINITE, y, grid_size=4)
        )

    def test_smoothers_keep_one_value_per_input(self):
        smoothed = rolling_mean([1, None, 3, 5], 2)
        self.assertEqual(smoothed[2:], [3.0, 4.0])
        self.assertTrue(np.isnan(smoothed[0]))
        averaged = ewma([1, NAN, 3], 0.5)
        self.assertEqual(averaged[0], 1.0)
        self.assertTrue(np.isnan(averaged[1]))
        self.assertEqual(averaged[2], 2.0)


# =====================================
# Test Stats: temporal x
# =====================================


class Stamp(datetime):
    """A datetime subclass, standing in for a pandas Timestamp."""


class TestStatsTemporalX(unittest.TestCase):

    def setUp(self):
        self.days = [datetime(2024, 1, 1) + timedelta(days=i) for i in range(10)]
        self.y = [2.0 * i + (0.5 if i % 3 == 0 else -0.25) for i in range(10)]

    def forms(self):
        """The same days as a datetime list, a Timestamp list, and datetime64."""

        return {
            "datetime": self.days,
            "timestamp": [Stamp.fromisoformat(d.isoformat()) for d in self.days],
            "datetime64": np.array(self.days, dtype="datetime64[s]"),
        }

    def test_helpers_accept_every_temporal_form(self):
        for name, x in self.forms().items():
            with self.subTest(form=name):
                pearson(x, self.y)
                spearman(x, self.y)
                linear_fit(x, self.y)
                loess(x, self.y)
                kde2d(x, self.y, grid_size=5)

    def test_correlations_match_date_numbers(self):
        numbers = list(mdates.date2num(self.days))
        for name, x in self.forms().items():
            with self.subTest(form=name):
                self.assertAlmostEqual(pearson(x, self.y), pearson(numbers, self.y))
                self.assertAlmostEqual(spearman(x, self.y), spearman(numbers, self.y))

    def test_linear_fit_slope_is_per_day(self):
        slope, _, r2 = linear_fit(self.days, [2.0 * i for i in range(10)])
        self.assertAlmostEqual(slope, 2.0)
        self.assertAlmostEqual(r2, 1.0)

    def test_loess_returns_sorted_datetimes(self):
        curve = loess(list(reversed(self.days)), self.y)
        xs = [point["x"] for point in curve]
        self.assertTrue(all(isinstance(value, datetime) for value in xs))
        self.assertEqual(xs, sorted(xs))
        self.assertEqual([value.date() for value in xs], [d.date() for d in self.days])

    def test_loess_numeric_output_unchanged(self):
        curve = loess([5, 1, 3, 2, 4], [11, 3, 7, 5, 9], frac=0.6)
        self.assertEqual([type(point["x"]) for point in curve], [float] * 5)

    def test_loess_keeps_the_zone(self):
        zone = timezone(timedelta(hours=2))
        days = [d.replace(tzinfo=zone) for d in self.days]
        curve = loess(days, self.y)
        self.assertEqual(curve[0]["x"].utcoffset(), timedelta(hours=2))
        self.assertEqual(curve[0]["x"], days[0])

    def test_kde2d_returns_datetime_grid(self):
        surface = kde2d(self.days, self.y, grid_size=5, cut=0)
        self.assertTrue(all(isinstance(value, datetime) for value in surface["x"]))
        self.assertEqual(surface["x"][0].date(), self.days[0].date())
        self.assertEqual(surface["x"][-1].date(), self.days[-1].date())
        self.assertIsInstance(surface["y"][0], float)

    def test_kde2d_accepts_datetime_xlim(self):
        xlim = (datetime(2023, 12, 25), datetime(2024, 1, 20))
        surface = kde2d(self.days, self.y, grid_size=3, xlim=xlim)
        self.assertEqual(surface["x"][0].replace(tzinfo=None), xlim[0])
        self.assertEqual(surface["x"][-1].replace(tzinfo=None), xlim[1])

    def test_contour_chart_renders_kde2d(self):
        figure = ContourChart(kde2d(self.days, self.y, grid_size=10))
        self.assertIsNotNone(figure)
        plt.close(figure)

    def test_mixed_temporal_and_numeric_raises(self):
        mixed = [self.days[0], 1.0, self.days[2]]
        y = [1.0, 2.0, 3.0]
        for helper in (pearson, spearman, linear_fit, loess, kde2d):
            with self.subTest(helper=helper.__name__):
                with self.assertRaises(TypeError):
                    helper(mixed, y)
        with self.assertRaises(TypeError):
            kde2d([1.0, 2.0, 3.0, 4.0], [1.0, 3.0, 2.0, 4.0], xlim=(self.days[0], 3.0))

    def test_kde2d_xlim_kind_must_match_x(self):
        with self.assertRaises(TypeError):
            kde2d(self.days, self.y, xlim=(0.0, 1.0))
        with self.assertRaises(TypeError):
            kde2d(list(range(10)), self.y, xlim=(self.days[0], self.days[-1]))

    @unittest.skipIf(pd is None, "pandas is not installed")
    def test_helpers_accept_a_datetime_index(self):
        x = pd.DatetimeIndex(self.days)
        numbers = list(mdates.date2num(self.days))
        self.assertAlmostEqual(pearson(x, self.y), pearson(numbers, self.y))
        self.assertAlmostEqual(spearman(x, self.y), spearman(numbers, self.y))
        self.assertAlmostEqual(linear_fit(x, self.y)[0], linear_fit(numbers, self.y)[0])
        self.assertIsInstance(loess(x, self.y)[0]["x"], datetime)
        self.assertIsInstance(kde2d(x, self.y, grid_size=5)["x"][0], datetime)


class TestKdeWithoutSpread(unittest.TestCase):
    def test_equal_values_raise(self):
        with self.assertRaisesRegex(ValueError, "no spread"):
            kde1d([2, 2, 2, 2])
        with self.assertRaisesRegex(ValueError, "no spread"):
            kde2d([2, 2, 2], [1, 1, 1])


# =====================================
# Test Critical Difference
# =====================================


def _records(scores):
    """Long records from {model: [score per dataset]}."""

    return [
        {"label": model, "dataset": f"d{n}", "value": value}
        for model, values in scores.items()
        for n, value in enumerate(values)
    ]


def _skipping_scores():
    # A beats B on every dataset; C wins big on 3 and loses narrowly on 9,
    # so C ties with both while A and B differ, and C ranks last
    base = [10 * n for n in range(12)]
    return {
        "A": [b + 2 for b in base],
        "B": [b + 1 for b in base],
        "C": [b + 30 if n < 3 else b for n, b in enumerate(base)],
    }


class TestCriticalDifference(unittest.TestCase):

    def test_best_score_ranks_first(self):
        scores = {"A": [3, 3, 3], "B": [2, 2, 2], "C": [1, 1, 1]}
        result = critical_difference(_records(scores))
        self.assertEqual(result["ranks"], {"A": 1.0, "B": 2.0, "C": 3.0})

    def test_lower_is_better_flips_the_ranks(self):
        scores = {"A": [3, 3, 3], "B": [2, 2, 2], "C": [1, 1, 1]}
        result = critical_difference(_records(scores), higher_is_better=False)
        self.assertEqual(list(result["ranks"]), ["C", "B", "A"])
        self.assertEqual(result["ranks"]["C"], 1.0)

    def test_tied_scores_share_the_average_rank(self):
        scores = {"A": [5] * 6, "B": [5] * 6, "C": [1] * 6}
        result = critical_difference(_records(scores))
        self.assertEqual(result["ranks"], {"A": 1.5, "B": 1.5, "C": 3.0})

    def test_wilcoxon_p_values_are_holm_adjusted(self):
        from scipy import stats as scipy_stats

        scores = _skipping_scores()
        result = critical_difference(_records(scores))
        pairs = [("A", "B"), ("A", "C"), ("B", "C")]
        raw = [
            scipy_stats.wilcoxon(scores[a], scores[b], zero_method="pratt").pvalue
            for a, b in pairs
        ]
        # holm by hand: the k-th smallest of m p-values times (m - k + 1),
        # made monotone and capped at 1
        order = np.argsort(raw)
        adjusted, running = {}, 0.0
        for step, index in enumerate(order):
            running = max(running, min(1.0, (3 - step) * raw[index]))
            adjusted[pairs[index]] = running
        for pair in pairs:
            self.assertAlmostEqual(result["p_values"][pair], adjusted[pair])
        self.assertIsNone(result["critical_distance"])

    def test_tie_group_can_skip_a_model_ranked_between(self):
        result = critical_difference(_records(_skipping_scores()))
        self.assertEqual(list(result["ranks"]), ["A", "B", "C"])
        self.assertLess(result["friedman_p"], 0.05)
        self.assertEqual(result["groups"], [["A", "C"], ["B", "C"]])

    def test_identical_models_share_a_tie_group(self):
        # 20 datasets puts scipy's wilcoxon on its asymptotic path
        scores = {"A": [n + 5 for n in range(20)], "B": [n + 5 for n in range(20)]}
        scores["C"] = list(range(20))
        result = critical_difference(_records(scores))
        self.assertEqual(result["p_values"][("A", "B")], 1.0)
        self.assertEqual(result["groups"], [["A", "B"]])

    def test_friedman_not_significant_gives_one_group(self):
        # every model takes each rank once, so the average ranks are equal
        scores = {"A": [3, 2, 1], "B": [1, 3, 2], "C": [2, 1, 3]}
        with self.assertWarnsRegex(UserWarning, "Friedman test p = 1"):
            result = critical_difference(_records(scores))
        self.assertEqual(result["groups"], [["A", "B", "C"]])

    def test_incomplete_dataset_is_dropped_with_a_warning(self):
        records = _records(_skipping_scores())
        records = [
            r for r in records if not (r["label"] == "B" and r["dataset"] == "d4")
        ]
        records[0] = {**records[0], "value": None}
        with self.assertWarnsRegex(UserWarning, "d0, d4"):
            result = critical_difference(records)
        self.assertEqual(result["n_datasets"], 10)

    def test_duplicate_pair_raises(self):
        records = _records(_skipping_scores())
        records.append({"label": "A", "dataset": "d3", "value": 1})
        with self.assertRaisesRegex(ValueError, "'A'.*'d3'"):
            critical_difference(records)

    def test_two_models_raise(self):
        with self.assertRaisesRegex(ValueError, "2 models"):
            critical_difference(_records({"A": [1, 2, 3], "B": [2, 3, 4]}))

    def test_one_complete_dataset_raises(self):
        with self.assertRaisesRegex(ValueError, "1 complete dataset"):
            critical_difference(_records({"A": [1], "B": [2], "C": [3]}))

    def test_nemenyi_critical_distance_matches_demsar_table(self):
        # Demšar (2006), table 5a: q = 2.569 for four models at alpha 0.05
        scores = {m: [s + n for n in range(12)] for m, s in zip("ABCD", (4, 3, 2, 1))}
        result = critical_difference(_records(scores), test="nemenyi")
        self.assertAlmostEqual(
            result["critical_distance"], 2.569 * np.sqrt(4 * 5 / (6 * 12)), places=3
        )

    def test_nemenyi_ties_models_closer_than_the_critical_distance(self):
        scores = {m: [s + n for n in range(12)] for m, s in zip("ABCD", (4, 3, 2, 1))}
        result = critical_difference(_records(scores), test="nemenyi")
        # ranks 1..4 against a distance of about 1.35: neighbours tie, others differ
        self.assertEqual(result["groups"], [["A", "B"], ["B", "C"], ["C", "D"]])
        self.assertLess(result["p_values"][("A", "C")], 0.05)
        self.assertGreater(result["p_values"][("A", "B")], 0.05)

    def test_none_reads_as_the_default_test(self):
        records = _records(_skipping_scores())
        self.assertEqual(
            critical_difference(records, test=None), critical_difference(records)
        )

    def test_unknown_test_raises(self):
        with self.assertRaisesRegex(ValueError, "'bonferroni'"):
            critical_difference(_records(_skipping_scores()), test="bonferroni")


if __name__ == "__main__":
    unittest.main()
