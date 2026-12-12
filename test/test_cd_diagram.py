import io
import unittest
import warnings

import matplotlib

matplotlib.use("Agg")
import numpy as np

from datachart.charts import CriticalDifferenceDiagram, LineChart
from datachart.config import config
from datachart.utils import Grid, Panel

LONG_NAMES = [
    "Gradient boosted trees (tuned)",
    "Random forest (default settings)",
    "Support vector machine, RBF",
    "Multilayer perceptron, 3 layers",
    "Logistic regression with L2",
    "k-nearest neighbours (k = 5)",
]


def records(models, n_datasets=24, seed=3):
    """One score per model and dataset; the first model tends to score highest."""

    skill = np.linspace(0.9, 0.78, len(models))
    noise = np.random.default_rng(seed).normal(0, 0.02, (n_datasets, len(models)))
    return [
        {"label": model, "dataset": f"d{n}", "value": float(skill[i] + noise[n, i])}
        for n in range(n_datasets)
        for i, model in enumerate(models)
    ]


def save(figure, dpi=100):
    figure.savefig(io.BytesIO(), format="png", dpi=dpi)


def shown(figure):
    """The texts the diagram shows, in drawing order."""

    return [t.get_text() for t in figure.axes[0].texts if t.get_visible()]


def critical_distance(figure):
    """The distance the bar's label prints; None without a bar."""

    labels = [text for text in shown(figure) if text.startswith("CD = ")]
    return float(labels[0].split(" = ")[1]) if labels else None


def name_spill(figure, ax, dpi):
    """How far the widest text runs past the axes at a dpi, in points."""

    figure.set_dpi(dpi)
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    box = ax.get_window_extent(renderer)
    texts = [t.get_window_extent(renderer) for t in ax.texts if t.get_visible()]
    spill = max(max(box.x0 - t.x0, t.x1 - box.x1) for t in texts)
    return spill * 72 / dpi


class CriticalDifferenceCase(unittest.TestCase):
    def setUp(self):
        config.reset()
        self.addCleanup(config.reset)
        self.models = ["A", "B", "C", "D", "E", "F"]


class TestDiagram(CriticalDifferenceCase):
    def test_names_carry_their_average_ranks_best_first(self):
        texts = shown(CriticalDifferenceDiagram(records(self.models)))
        self.assertRegex(texts[0], r"^A  \d\.\d\d$")
        self.assertRegex(texts[5], r"^\d\.\d\d  F$")
        self.assertIn("average rank (1 = best)", texts)

    def test_only_nemenyi_draws_the_critical_distance(self):
        data = records(self.models)
        self.assertIsNone(critical_distance(CriticalDifferenceDiagram(data)))
        nemenyi = CriticalDifferenceDiagram(data, test="nemenyi")
        # Demšar's table: q = 2.850 for six models at 0.05
        self.assertAlmostEqual(
            critical_distance(nemenyi), 2.850 * np.sqrt(6 * 7 / (6 * 24)), places=2
        )

    def test_lower_is_better_puts_the_lowest_score_first(self):
        data = records(self.models)
        figure = CriticalDifferenceDiagram(data, higher_is_better=False)
        self.assertTrue(shown(figure)[0].startswith("F"))

    def test_show_values_false_hides_the_ranks(self):
        figure = CriticalDifferenceDiagram(records(self.models), show_values=False)
        self.assertEqual(set(shown(figure)[:6]), set(self.models))

    def test_numpy_false_reads_as_false(self):
        figure = CriticalDifferenceDiagram(
            records(self.models), higher_is_better=np.False_, show_values=np.False_
        )
        self.assertEqual(shown(figure)[0], "F")

    def test_remapped_record_keys(self):
        data = [
            {"model": r["label"], "task": r["dataset"], "f1": r["value"]}
            for r in records(self.models)
        ]
        figure = CriticalDifferenceDiagram(
            data, label="model", dataset="task", value="f1"
        )
        self.assertTrue(shown(figure)[0].startswith("A"))

    def test_record_without_a_label_is_left_out(self):
        data = records(self.models) + [{"label": None, "dataset": "d0", "value": 0.5}]
        names = [text.split()[0] for text in shown(CriticalDifferenceDiagram(data))[:3]]
        self.assertEqual(names, ["A", "B", "C"])

    def test_rejects_several_datasets(self):
        data = records(self.models)
        with self.assertRaisesRegex(ValueError, "Grid"):
            CriticalDifferenceDiagram([data, data])

    def test_rejects_an_unknown_test(self):
        with self.assertRaisesRegex(ValueError, "test"):
            CriticalDifferenceDiagram(records(self.models), test="bonferroni")


class TestComposition(CriticalDifferenceCase):
    def test_nests_in_a_grid(self):
        diagram = CriticalDifferenceDiagram(records(self.models))
        grid = Grid([[diagram, LineChart([{"x": 0, "y": 1}, {"x": 1, "y": 2}])]])
        self.assertTrue(shown(grid)[0].startswith("A"))

    def test_panel_rejects_it(self):
        diagram = CriticalDifferenceDiagram(records(self.models))
        line = LineChart([{"x": 0, "y": 1}, {"x": 1, "y": 2}])
        with self.assertRaisesRegex(ValueError, "Grid"):
            Panel([diagram, line])


class TestLayout(CriticalDifferenceCase):
    def test_more_models_make_a_taller_figure(self):
        few = CriticalDifferenceDiagram(records(self.models))
        many = CriticalDifferenceDiagram(records(list("ABCDEFGHIJKL")))
        self.assertGreater(many.get_figheight(), few.get_figheight())

    def test_wrapped_description_makes_a_taller_figure(self):
        data = records(self.models)
        short = CriticalDifferenceDiagram(data, description="Accuracy")
        long = CriticalDifferenceDiagram(data, description="Accuracy " * 30)
        self.assertGreater(long.get_figheight(), short.get_figheight())

    def test_taller_figure_keeps_the_row_spacing(self):
        steps = []
        for height in (3, 6):
            figure = CriticalDifferenceDiagram(
                records(self.models), figsize=(6.4, height)
            )
            figure.canvas.draw()
            renderer = figure.canvas.get_renderer()
            first, second = (
                t.get_window_extent(renderer).y0 for t in figure.axes[0].texts[:2]
            )
            steps.append(first - second)
        self.assertAlmostEqual(*steps, delta=1)

    def test_long_names_fit_at_every_dpi(self):
        figure = CriticalDifferenceDiagram(records(LONG_NAMES))
        for dpi in (100, 150, 300):
            with self.subTest(dpi=dpi):
                self.assertLess(name_spill(figure, figure.axes[0], dpi), 0.5)

    def test_long_names_fit_in_a_nested_grid(self):
        def line():
            data = [{"x": n, "y": n * 1e5} for n in range(9)]
            return LineChart(data, title="t", ylabel="long label")

        diagram = CriticalDifferenceDiagram(records(LONG_NAMES))
        grid = Grid([[Grid([[diagram, line()]])], [line()]], figsize=(16, 6))
        (ax,) = [ax for ax in grid.axes if ax.texts]
        self.assertLess(name_spill(grid, ax, 100), 0.5)

    def test_names_that_never_fit_warn_once(self):
        figure = CriticalDifferenceDiagram(records([n * 3 for n in LONG_NAMES]))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            save(figure, dpi=100)
            save(figure, dpi=200)
        messages = [w for w in caught if "names are cut off" in str(w.message)]
        self.assertEqual(len(messages), 1)

    def test_cut_off_names_warning_names_the_callers_line(self):
        figure = CriticalDifferenceDiagram(records([n * 3 for n in LONG_NAMES]))
        with self.assertWarnsRegex(UserWarning, "names are cut off") as caught:
            figure.savefig(io.BytesIO(), format="png")
        self.assertEqual(caught.filename, __file__)

    def test_theme_reset_after_the_call_keeps_the_layout(self):
        with config.override({"axes_ticks_label_size": 20, "font_xlabel_size": 20}):
            figure = CriticalDifferenceDiagram(records(self.models), test="nemenyi")
            figure.canvas.draw()
            limits = figure.axes[0].get_ylim()
        figure.canvas.draw()
        self.assertEqual(figure.axes[0].get_ylim(), limits)

    def test_theme_reset_after_the_call_keeps_the_ranks_hidden(self):
        with config.override({"chart_default_show_values": False}):
            figure = CriticalDifferenceDiagram(records(self.models))
        self.assertIn(self.models[0], shown(Grid([[figure]])))

    def test_tie_groups_side_by_side_stay_a_dot_apart(self):
        # two groups end 0.36 ranks apart, less than a dot on the narrowest axis
        rng = np.random.default_rng(81)
        scores = rng.normal(0, 0.01, (60, 10)) - np.repeat(np.arange(5) * 0.01, 2)
        data = [
            {"label": f"M{i} ".ljust(36, "a"), "dataset": f"d{n}", "value": value}
            for n, row in enumerate(scores)
            for i, value in enumerate(row)
        ]
        figure = CriticalDifferenceDiagram(data)
        figure.canvas.draw()
        ax = figure.axes[0]
        dots = [line for line in ax.lines if line.get_marker() == "o"]
        dot = dots[0].get_markersize() + dots[0].get_markeredgewidth()
        bars = sorted(
            (line.get_ydata()[0], min(line.get_xdata()), max(line.get_xdata()))
            for line in dots
        )
        points = ax.get_window_extent().width * 72 / figure.dpi / np.ptp(ax.get_xlim())
        for (y, _, end), (next_y, start, _) in zip(bars, bars[1:]):
            if y == next_y:
                self.assertGreaterEqual((start - end) * points, dot)

    def test_redraws_keep_the_same_rank_labels(self):
        # ten models leave room for only some of the rank labels
        models = [f"M{n} ".ljust(36, "a") for n in range(10)]
        figure = CriticalDifferenceDiagram(records(models))
        labels = []
        for _ in range(3):
            figure.canvas.draw()
            labels.append(shown(figure))
        self.assertEqual(labels[0], labels[1])
        self.assertEqual(labels[0], labels[2])

    def test_zoomed_view_survives_a_save(self):
        figure = CriticalDifferenceDiagram(records(self.models))
        figure.canvas.draw()
        figure.axes[0].set_xlim(2, 4)
        save(figure, dpi=300)
        self.assertEqual(figure.axes[0].get_xlim(), (2, 4))

    def test_critical_distance_longer_than_the_axis_is_drawn_whole(self):
        data = records(["A", "B", "C"], n_datasets=2)
        with warnings.catch_warnings():
            # two datasets never make the Friedman test significant
            warnings.simplefilter("ignore")
            figure = CriticalDifferenceDiagram(data, test="nemenyi")
        figure.canvas.draw()
        self.assertGreater(critical_distance(figure), 2)
        self.assertGreater(figure.axes[0].get_xlim()[1], 1 + critical_distance(figure))

    def test_dropped_dataset_warning_names_the_callers_line(self):
        data = records(self.models)[1:]
        with self.assertWarnsRegex(UserWarning, "dropped 1 dataset") as caught:
            CriticalDifferenceDiagram(data)
        self.assertEqual(caught.filename, __file__)


if __name__ == "__main__":
    unittest.main()
