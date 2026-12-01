"""Overlapping category tick labels thin when ordinal and warn when names (ADR 0098)."""

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from datachart.charts import BarChart, Heatmap, PyramidChart
from datachart.utils import Grid

from .text_overlap import overlapping_pairs

# eight 25-character names: the audit case of issue #358
LONG_NAMES = [f"{region} regional office".ljust(25, "x") for region in "ABCDEFGH"]
# sixty numeric categories: more than a default-width axis can label
YEARS = list(range(1965, 2025))


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def _bars(labels):
    return [{"label": label, "y": value} for value, label in enumerate(labels, 1)]


def _drawn(figure):
    """Draw the figure, as showing or saving it does, and return its renderer."""

    figure.canvas.draw()
    return figure.canvas.get_renderer()


def _overlap_warnings(caught) -> list:
    return [w for w in caught if "tick labels overlap" in str(w.message)]


def _shown_labels(axis) -> list:
    return [
        label.get_text() for label in axis.get_majorticklabels() if label.get_text()
    ]


def test_labels_that_fit_stay_untouched_and_silent():
    labels = ["north", "south", "east", "west"]
    figure = BarChart(data=_bars(labels))

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        _drawn(figure)

    assert _shown_labels(figure.axes[0].xaxis) == labels


def test_crowded_numeric_heatmap_columns_thin_to_a_regular_step():
    figure = Heatmap(data={"x": YEARS, "z": np.ones((4, len(YEARS))).tolist()})
    renderer = _drawn(figure)

    axis = figure.axes[0].xaxis
    shown = [label for label in axis.get_majorticklabels() if label.get_text()]
    kept = [YEARS.index(int(label.get_text())) for label in shown]
    assert len(axis.get_majorticklocs()) == len(YEARS)
    assert 1 < len(shown) < len(YEARS)
    assert kept[0] == 0 and len(set(np.diff(kept))) == 1
    assert overlapping_pairs(shown, renderer) == []


def test_overlapping_names_warn_once_and_all_stay():
    figure = BarChart(data=_bars(LONG_NAMES))

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _drawn(figure)

    (warning,) = _overlap_warnings(caught)
    message = str(warning.message)
    assert "x-axis" in message
    assert 'orientation="horizontal"' in message
    assert "xtickrotate" in message and "figsize" in message
    assert _shown_labels(figure.axes[0].xaxis) == LONG_NAMES


def test_overlap_warning_names_the_line_that_draws():
    figure = BarChart(data=_bars(LONG_NAMES))

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _drawn(figure)

    (warning,) = _overlap_warnings(caught)
    assert warning.filename == __file__


def test_grid_cell_with_overlapping_names_warns_once():
    chart = BarChart(data=_bars(LONG_NAMES))

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _drawn(Grid([[chart]]))

    assert len(_overlap_warnings(caught)) == 1


def test_pyramid_bands_it_thinned_itself_do_not_warn():
    bands = [f"{age}-{age + 4}" for age in range(0, 80, 5)]
    sides = [[{"label": band, "y": 10} for band in bands] for _ in range(2)]
    figure = PyramidChart(data=sides, figsize=(6, 3))

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _drawn(figure)

    assert _overlap_warnings(caught) == []


def test_grid_cells_with_different_advice_each_warn():
    names = [f"{name} {i}" for i in range(2) for name in LONG_NAMES]
    heatmap = Heatmap(data={"x": names, "z": [[1] * len(names)]})
    bars = BarChart(data=_bars(LONG_NAMES))

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _drawn(Grid([[heatmap, bars]]))

    messages = [str(w.message) for w in _overlap_warnings(caught)]
    assert len(messages) == 2
    assert sum('orientation="horizontal"' in m for m in messages) == 1


@pytest.mark.parametrize(
    "make, labels",
    [
        (
            lambda: Heatmap(
                data={"x": YEARS, "z": [[1] * len(YEARS)]},
                xticks=list(range(len(YEARS))),
                xticklabels=[str(year) for year in YEARS],
            ),
            [str(year) for year in YEARS],
        ),
        (lambda: BarChart(data=_bars(LONG_NAMES), xtickrotate=0), LONG_NAMES),
    ],
    ids=["ordinal-with-xticklabels", "names-with-xtickrotate"],
)
def test_user_set_ticks_are_neither_thinned_nor_warned(make, labels):
    figure = make()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _drawn(figure)

    assert _overlap_warnings(caught) == []
    assert _shown_labels(figure.axes[0].xaxis) == labels
