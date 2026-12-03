"""The figure text lines beside the title: description and caption (#387, #388)."""

import io
import unittest
import warnings

import matplotlib
import numpy as np

matplotlib.use("Agg")

from datachart.charts import BarChart, Heatmap, LineChart, ScatterMatrix
from datachart.config import config
from datachart.constants import LEGEND_LOCATION, THEME
from datachart.utils import Annotate, Grid, Panel

LINE = [{"x": x, "y": x * x} for x in range(5)]
LINE2 = [{"x": x, "y": 2 * x} for x in range(5)]
BARS = [{"label": k, "y": v} for k, v in zip("ABC", [3, 5, 2])]
LONG = (
    "Mean score (%) of three seeds per training step on the held-out split, "
    "where the runs differ only in their learning-rate schedule"
)


def drawn(figure):
    figure.canvas.draw()
    return figure


def line_text(figure, string):
    """The one figure-level text artist holding `string`."""
    (text,) = [t for t in figure.texts if t.get_text() == string]
    return text


def box(artist):
    return artist.get_window_extent()


def axes_top(figure):
    return max(ax.get_tightbbox().y1 for ax in figure.axes)


def axes_box_top(figure):
    return max(ax.get_window_extent().y1 for ax in figure.axes)


class TestFigureTextInput(unittest.TestCase):
    def fronts(self):
        figure = LineChart(LINE)
        return [
            ("LineChart", lambda **kw: LineChart(LINE, **kw)),
            (
                "ScatterMatrix",
                lambda **kw: ScatterMatrix(
                    [{"a": 1.0, "b": 2.0}, {"a": 2.0, "b": 1.0}], **kw
                ),
            ),
            ("Panel", lambda **kw: Panel([figure], **kw)),
            ("Grid", lambda **kw: Grid([figure], **kw)),
        ]

    def test_non_string_raises_type_error_naming_parameter_and_type(self):
        for name, front in self.fronts():
            for parameter in ("description", "caption"):
                with self.subTest(front=name, parameter=parameter):
                    with self.assertRaisesRegex(
                        TypeError, rf"`{parameter}` must be a string, got int"
                    ):
                        front(**{parameter: 3})

    def test_array_raises_type_error_not_an_ambiguous_truth_value(self):
        with self.assertRaisesRegex(
            TypeError, r"`caption` must be a string, got ndarray"
        ):
            LineChart(LINE, caption=np.array(["a", "b"]))

    def test_empty_string_draws_no_line(self):
        for name, front in self.fronts():
            with self.subTest(front=name):
                bare = front()
                empty = front(description="", caption="")
                self.assertEqual(len(empty.texts), len(bare.texts))


class TestDescription(unittest.TestCase):
    def tearDown(self):
        config.reset()

    def test_drawn_with_the_theme_style(self):
        config.set_theme(THEME.DARK)
        figure = drawn(LineChart(LINE, title="T", description="Score (%)"))
        text = line_text(figure, "Score (%)")
        self.assertEqual(text.get_fontsize(), config["font_description_size"])
        self.assertEqual(
            matplotlib.colors.to_hex(text.get_color()),
            config["font_description_color"].lower(),
        )
        self.assertEqual(text.get_fontstyle(), config["font_description_style"])
        self.assertEqual(text.get_fontweight(), config["font_description_weight"])

    def test_sits_between_title_and_axes(self):
        for front, data in ((LineChart, LINE), (BarChart, BARS)):
            with self.subTest(front=front.__name__):
                figure = drawn(front(data, title="Title", description="Score (%)"))
                title = box(line_text(figure, "Title"))
                text = box(line_text(figure, "Score (%)"))
                self.assertLessEqual(text.y1, title.y0)
                self.assertGreaterEqual(text.y0, axes_top(figure))

    def test_sits_above_an_outside_top_legend(self):
        figure = drawn(
            LineChart(
                [LINE, LINE2],
                subtitle=["a", "b"],
                title="Title",
                description="Score (%)",
                show_legend=True,
                legend={"location": LEGEND_LOCATION.OUTSIDE_TOP},
            )
        )
        text = box(line_text(figure, "Score (%)"))
        legend = figure.axes[0].get_legend().get_window_extent()
        self.assertGreaterEqual(text.y0, legend.y1)

    def test_takes_the_title_place_without_a_title(self):
        with_title = drawn(LineChart(LINE, title="Title", description="Score (%)"))
        alone = drawn(LineChart(LINE, description="Score (%)"))
        # at the top, as a title is, and the plot keeps the freed height
        self.assertAlmostEqual(
            box(line_text(alone, "Score (%)")).y1,
            box(line_text(with_title, "Title")).y1,
            delta=1,
        )
        self.assertGreater(axes_box_top(alone), axes_box_top(with_title))

    def test_aligns_with_the_title(self):
        for alignment in ("left", "center"):
            with self.subTest(alignment=alignment):
                config.update({"font_title_alignment": alignment})
                figure = drawn(LineChart(LINE, title="A title", description="Desc"))
                title = box(line_text(figure, "A title"))
                text = box(line_text(figure, "Desc"))
                if alignment == "left":
                    self.assertAlmostEqual(text.x0, title.x0, delta=0.5)
                else:
                    centre = (title.x0 + title.x1) / 2
                    self.assertAlmostEqual((text.x0 + text.x1) / 2, centre, delta=0.5)

    def test_each_line_reserves_height(self):
        one = drawn(LineChart(LINE, title="T", description="a"))
        two = drawn(LineChart(LINE, title="T", description="a\nb"))
        self.assertLess(axes_box_top(two), axes_box_top(one))
        self.assertGreaterEqual(box(line_text(two, "a\nb")).y0, axes_top(two))

    def test_a_long_description_wraps_to_the_plot_width(self):
        short = drawn(LineChart(LINE, title="T", description="Score (%)"))
        figure = drawn(LineChart(LINE, title="T", description=LONG))
        (text,) = [t for t in figure.texts if "\n" in t.get_text()]
        self.assertEqual(" ".join(text.get_text().split()), LONG)
        self.assertLessEqual(box(text).width, box(figure.axes[0]).width + 0.5)
        self.assertLess(axes_box_top(figure), axes_box_top(short))
        self.assertGreaterEqual(box(text).y0, axes_top(figure))

    def test_a_math_span_wraps_whole(self):
        span = "$" + " + ".join("abcdefghijklmnopqrstuvwxyz") + "$"
        figure = drawn(LineChart(LINE, title="T", description=f"Sum {span} end"))
        (text,) = [t for t in figure.texts if "Sum" in t.get_text()]
        for line in text.get_text().split("\n"):
            self.assertEqual(line.count("$") % 2, 0, line)

    def test_a_long_description_keeps_a_fixed_aspect_plot_drawn(self):
        figure = Heatmap(
            {"z": [[1, 2]] * 6},
            title="T",
            description=" ".join([LONG] * 2),
            aspect_ratio="equal",
        )
        widths = [drawn(figure).axes[0].get_window_extent().width for _ in range(3)]
        self.assertGreater(widths[0], 50)
        self.assertEqual(widths[0], widths[-1])
        (text,) = [t for t in figure.texts if "\n" in t.get_text()]
        self.assertLessEqual(box(text).x1, figure.bbox.x1)

    def test_a_dollar_sign_in_a_word_keeps_the_text(self):
        figure = drawn(
            LineChart(LINE, title="T", description="Revenue (US$) per quarter")
        )
        line_text(figure, "Revenue (US$) per quarter")

    def test_a_description_taller_than_the_figure_draws(self):
        figure = LineChart(
            LINE, title="T", description=" ".join([LONG] * 12), figsize=(3, 3)
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            drawn(figure)

    def test_escaped_dollar_signs_wrap_as_plain_text(self):
        description = (
            r"Revenue (\$ million) per quarter for the five largest sales regions"
            r" of the company, against the marketing spend (\$ thousand) in the"
            r" quarter before it"
        )
        figure = drawn(LineChart(LINE, title="T", description=description))
        (text,) = [t for t in figure.texts if "Revenue" in t.get_text()]
        self.assertLessEqual(box(text).width, box(figure.axes[0]).width + 0.5)

    def test_plain_dollar_signs_never_wrap_into_math(self):
        for description in (
            r"Revenue (US$) per quarter for the five largest sales regions of the"
            r" company, against the marketing spend (\$ thousand) in the quarter",
            "Revenue in US$ million per quarter for the five largest regions, CA$"
            " thousand for the rest of them, and AU$ elsewhere",
        ):
            with self.subTest(description=description[:20]):
                figure = drawn(LineChart(LINE, title="T", description=description))
                (text,) = [t for t in figure.texts if "Revenue" in t.get_text()]
                self.assertLessEqual(box(text).width, box(figure.axes[0]).width + 0.5)
                for line in text.get_text().split("\n"):
                    self.assertFalse(matplotlib.cbook.is_math_text(line), line)

    def test_keeps_its_own_line_breaks(self):
        figure = drawn(LineChart(LINE, title="T", description="Score\n(%)"))
        line_text(figure, "Score\n(%)")

    def test_composed_figures_keep_the_line(self):
        source = LineChart(LINE, title="T", description="Desc")
        for name, figure in (
            ("Panel", Panel([source], title="T", description="Desc")),
            ("Annotate", Annotate(source, [])),
            (
                "Annotate subplots",
                Annotate(
                    LineChart(
                        [LINE, LINE2], subplots=True, title="T", description="Desc"
                    ),
                    {"text": "x", "x": 1, "y": 1, "subplot": 0},
                ),
            ),
            (
                "ScatterMatrix",
                ScatterMatrix(
                    [{"a": 1.0, "b": 2.0}, {"a": 2.0, "b": 1.0}, {"a": 3.0, "b": 3.0}],
                    title="T",
                    description="Desc",
                ),
            ),
        ):
            with self.subTest(figure=name):
                drawn(figure)
                text = box(line_text(figure, "Desc"))
                self.assertLessEqual(text.y1, box(line_text(figure, "T")).y0)
                self.assertGreaterEqual(text.y0, axes_top(figure))


def lowest_other(figure, caption):
    """The bottom of every drawn artist but the caption, in display units."""
    caption.set_visible(False)
    try:
        bottom = figure.get_tightbbox().y0 * figure.dpi
    finally:
        caption.set_visible(True)
    return bottom


class TestCaption(unittest.TestCase):
    def tearDown(self):
        config.reset()

    def test_drawn_with_the_theme_style(self):
        config.set_theme(THEME.QUILL)
        figure = drawn(LineChart(LINE, caption="Source: s"))
        text = line_text(figure, "Source: s")
        self.assertEqual(text.get_fontsize(), config["font_caption_size"])
        self.assertEqual(
            matplotlib.colors.to_hex(text.get_color()),
            config["font_caption_color"].lower(),
        )
        self.assertEqual(text.get_fontstyle(), config["font_caption_style"])
        self.assertEqual(text.get_fontweight(), config["font_caption_weight"])

    def test_is_the_lowest_text_of_the_figure(self):
        cases = {
            "x label": LineChart(LINE, title="T", xlabel="Step", caption="Source: s"),
            "bottom colorbar": Heatmap(
                {"z": [[1, 2], [3, 4]]},
                xlabel="Column",
                show_colorbar=True,
                colorbar={"location": "bottom", "label": "Value"},
                caption="Source: s",
            ),
            "bottom legend": LineChart(
                [LINE, LINE2],
                subtitle=["a", "b"],
                xlabel="Step",
                show_legend=True,
                legend={"location": LEGEND_LOCATION.OUTSIDE_BOTTOM},
                caption="Source: s",
            ),
            "subplots": BarChart(
                [BARS, BARS], subplots=True, xlabel="Label", caption="Source: s"
            ),
        }
        for name, figure in cases.items():
            with self.subTest(case=name):
                drawn(figure)
                caption = line_text(figure, "Source: s")
                self.assertLessEqual(box(caption).y1, lowest_other(figure, caption))
                self.assertGreaterEqual(box(caption).y0, 0)

    def test_aligns_with_the_title(self):
        for alignment in ("left", "center"):
            with self.subTest(alignment=alignment):
                config.update({"font_title_alignment": alignment})
                figure = drawn(LineChart(LINE, title="A title", caption="Source: s"))
                title = box(line_text(figure, "A title"))
                text = box(line_text(figure, "Source: s"))
                if alignment == "left":
                    self.assertAlmostEqual(text.x0, title.x0, delta=0.5)
                else:
                    centre = (title.x0 + title.x1) / 2
                    self.assertAlmostEqual((text.x0 + text.x1) / 2, centre, delta=0.5)

    def test_each_line_reserves_height(self):
        one = drawn(LineChart(LINE, xlabel="X", caption="a"))
        two = drawn(LineChart(LINE, xlabel="X", caption="a\nb"))
        self.assertGreater(two.axes[0].get_position().y0, one.axes[0].get_position().y0)
        caption = line_text(two, "a\nb")
        self.assertLessEqual(box(caption).y1, lowest_other(two, caption))

    def test_keeps_its_gap_from_the_x_label(self):
        figure = drawn(LineChart(LINE, xlabel="X", caption="Source: s"))
        (xlabel,) = [t for t in figure.texts if t.get_text() == "X"]
        gap = box(xlabel).y0 - box(line_text(figure, "Source: s")).y1
        self.assertAlmostEqual(gap, 12 * figure.dpi / 72, delta=1.0)

    def test_a_tight_save_keeps_the_caption(self):
        figure = LineChart(LINE, xlabel="X", caption="Source: s")
        # the notebook display saves this way too
        figure.savefig(io.BytesIO(), format="png", bbox_inches="tight")
        tight = figure.get_tightbbox()
        caption = box(line_text(figure, "Source: s"))
        self.assertLessEqual(tight.y0 * figure.dpi, caption.y0)

    def test_composed_figures_keep_the_line(self):
        source = LineChart(LINE, title="T", caption="Source: s")
        for name, figure in (
            ("Panel", Panel([source], caption="Source: s")),
            ("Annotate", Annotate(source, [])),
        ):
            with self.subTest(figure=name):
                drawn(figure)
                caption = line_text(figure, "Source: s")
                self.assertLessEqual(box(caption).y1, lowest_other(figure, caption))


def any_text(figure, string):
    """The one text artist anywhere in the figure holding `string`."""
    texts = list(figure.texts)
    for ax in figure.axes:
        texts += list(ax.texts) + [ax.title]
    (text,) = [t for t in texts if t.get_text() == string]
    return text


def plot_axes(figure, title):
    """The axes whose title or heading text reads `title`."""
    (ax,) = [ax for ax in figure.axes if ax.get_title() == title]
    return ax


class TestGrid(unittest.TestCase):
    def tearDown(self):
        config.reset()

    def test_grid_lines_sit_under_its_title_and_at_its_foot(self):
        figure = drawn(
            Grid(
                [LineChart(LINE), BarChart(BARS)],
                title="Grid",
                description="Grid desc",
                caption="Grid source",
                xlabel="Grid x",
            )
        )
        text = box(any_text(figure, "Grid desc"))
        self.assertLessEqual(text.y1, box(any_text(figure, "Grid")).y0)
        self.assertGreaterEqual(text.y0, axes_top(figure))
        caption = any_text(figure, "Grid source")
        self.assertLessEqual(box(caption).y1, lowest_other(figure, caption))

    def test_a_cell_keeps_its_own_lines(self):
        cell = LineChart(
            LINE, title="Cell", description="Cell desc", caption="Cell source"
        )
        figure = drawn(Grid([[cell, BarChart(BARS, title="Other")]]))
        title = box(any_text(figure, "Cell"))
        text = box(any_text(figure, "Cell desc"))
        caption = box(any_text(figure, "Cell source"))
        ax = [a for a in figure.axes if a.lines][0]
        self.assertLessEqual(text.y1, title.y0)
        self.assertGreaterEqual(text.y0, ax.get_tightbbox().y1)
        self.assertLessEqual(caption.y1, ax.get_tightbbox().y0)
        # inside its cell: left of the neighbouring cell
        other = plot_axes(figure, "Other").get_window_extent()
        self.assertLessEqual(max(text.x1, caption.x1), other.x0)
        for line in (title, text, caption):
            self.assertAlmostEqual(line.x0, ax.get_window_extent().x0, delta=0.5)

    def test_a_cell_description_wraps_to_its_cell(self):
        cell = LineChart(LINE, title="Cell", description=LONG)
        figure = drawn(Grid([[cell, BarChart(BARS, title="Other")]]))
        texts = [t for ax in figure.axes for t in ax.texts]
        (text,) = [t for t in texts if "\n" in t.get_text()]
        ax = [a for a in figure.axes if a.lines][0]
        self.assertLessEqual(box(text).width, ax.get_window_extent().width + 0.5)
        self.assertLessEqual(box(text).y1, box(any_text(figure, "Cell")).y0)
        self.assertGreaterEqual(box(text).y0, ax.get_tightbbox().y1)

    def test_a_cell_caption_keeps_its_gap_from_the_chart(self):
        for rows in (1, 3, 6):
            with self.subTest(rows=rows):
                cell = LineChart(LINE, title="Cell", caption="Cell source")
                above = [[BarChart(BARS, title=f"Row {i}")] for i in range(rows - 1)]
                figure = drawn(Grid(above + [[cell]]))
                ax = [a for a in figure.axes if a.lines][0]
                caption = box(any_text(figure, "Cell source"))
                gap = ax.get_tightbbox().y0 - caption.y1
                self.assertAlmostEqual(gap, 12 * figure.dpi / 72, delta=1.0)

    def test_a_nested_caption_keeps_its_gap_over_described_cells(self):
        cells = [LineChart(LINE, description="Cell measure") for _ in range(2)]
        inner = Grid([cells], caption="Nested source")
        figure = drawn(Grid([[inner], [BarChart(BARS)]], figsize=(8, 16)))
        lowest = min(a.get_tightbbox().y0 for a in figure.axes if a.lines)
        caption = box(any_text(figure, "Nested source"))
        self.assertAlmostEqual(lowest - caption.y1, 12 * figure.dpi / 72, delta=1.0)

    def test_a_cell_keeps_the_styles_it_was_built_with(self):
        config.set_theme(THEME.DARK)
        cell = LineChart(LINE, title="Cell", description="Desc", caption="Source")
        built = {
            "Cell": config["font_subtitle_color"],
            "Desc": config["font_description_color"],
            "Source": config["font_caption_color"],
        }
        config.reset()
        figure = drawn(Grid([cell]))
        for string, color in built.items():
            with self.subTest(text=string):
                self.assertEqual(
                    matplotlib.colors.to_hex(any_text(figure, string).get_color()),
                    color.lower(),
                )

    def test_a_cell_with_only_a_caption_keeps_its_title_on_its_axes(self):
        cell = LineChart(LINE, title="Cell", caption="Cell source")
        figure = drawn(Grid([cell]))
        self.assertEqual(figure.axes[0].get_title(), "Cell")

    def test_a_nested_grid_keeps_its_lines_on_its_own_cells(self):
        inner = Grid(
            [LineChart(LINE), BarChart(BARS)],
            title="Inner",
            description="Inner desc",
            caption="Inner source",
            xlabel="Inner x",
        )
        figure = drawn(Grid([[inner], [BarChart(BARS, title="Below")]]))
        heading = box(any_text(figure, "Inner"))
        text = box(any_text(figure, "Inner desc"))
        caption = box(any_text(figure, "Inner source"))
        cells = [a for a in figure.axes if a.lines or a.patches]
        inner_cells = [a for a in cells if a.get_title() != "Below"]
        top = max(a.get_tightbbox().y1 for a in inner_cells)
        self.assertLessEqual(text.y1, heading.y0)
        self.assertGreaterEqual(text.y0, top)
        self.assertLessEqual(caption.y1, box(any_text(figure, "Inner x")).y0)
        below = plot_axes(figure, "Below").get_tightbbox()
        self.assertGreaterEqual(caption.y0, below.y1)
        left = min(a.get_window_extent().x0 for a in inner_cells)
        for line in (text, caption):
            self.assertAlmostEqual(line.x0, left, delta=0.5)

    def test_a_subplots_figure_keeps_its_lines_in_a_cell(self):
        source = BarChart(
            [BARS, BARS],
            subplots=True,
            title="Subs",
            description="Subs desc",
            caption="Subs source",
        )
        figure = drawn(Grid([source, LineChart(LINE)]))
        self.assertLessEqual(
            box(any_text(figure, "Subs desc")).y1, box(any_text(figure, "Subs")).y0
        )
        any_text(figure, "Subs source")


class TestReservedHeight(unittest.TestCase):
    def test_a_save_after_a_raster_save_reserves_the_same_band(self):
        def pdf_position(figure):
            figure.savefig(io.BytesIO(), format="pdf")
            return figure.axes[0].get_position().bounds

        alone = LineChart(LINE, title="T", description="Desc")
        after = LineChart(LINE, title="T", description="Desc")
        after.savefig(io.BytesIO(), format="png", dpi=300)
        for got, want in zip(pdf_position(after), pdf_position(alone)):
            self.assertAlmostEqual(got, want, places=3)

    def test_a_caller_rect_holds_with_and_without_a_line(self):
        for description in (None, "Desc"):
            with self.subTest(description=description):
                figure = LineChart(LINE, title="T", description=description)
                figure.get_layout_engine().set(rect=(0, 0, 1, 0.8))
                drawn(figure)
                self.assertEqual(
                    figure.get_layout_engine().get()["rect"], (0, 0, 1, 0.8)
                )
                self.assertLess(figure.axes[0].get_position().y1, 0.8)


class TestLayoutWithoutLines(unittest.TestCase):
    def test_a_figure_without_lines_lays_out_on_the_whole_figure(self):
        figure = drawn(LineChart(LINE, title="T", xlabel="X"))
        self.assertEqual(figure.get_layout_engine().get()["rect"], (0, 0, 1, 1))
        empty = drawn(LineChart(LINE, title="T", xlabel="X", description=""))
        self.assertEqual(
            figure.axes[0].get_position().bounds, empty.axes[0].get_position().bounds
        )


if __name__ == "__main__":
    unittest.main()
