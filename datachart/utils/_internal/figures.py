"""Unmanaged figure construction and display.

Figures are created directly — never through pyplot — so they are owned by the
caller and garbage-collected like any object instead of accumulating in
pyplot's global figure manager. Displaying is explicit via
`DatachartFigure.show`, which with `interactive=True` also attaches the hover
annotations over the layers' registered hover targets (ADR 0031).
"""

import importlib
import inspect
import io
import itertools
import numbers
import re
import threading
import warnings

import numpy as np
from matplotlib import cbook
from matplotlib.backends.backend_agg import FigureCanvasAgg, RendererAgg
from matplotlib.collections import PathCollection, PolyCollection
from matplotlib.figure import Figure
from matplotlib.layout_engine import ConstrainedLayoutEngine
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, PathPatch
from matplotlib.transforms import ScaledTranslation

from ...constants import TITLE_ALIGN

# the one private matplotlib touchpoint, guarded below (ADR 0085)
try:
    import matplotlib._constrained_layout as _constrained_layout
except ImportError:
    _constrained_layout = None


def _in_notebook_kernel() -> bool:
    # kernel detection beats backend sniffing: the backend may resolve to
    # Agg inside Jupyter (MPLBACKEND, matplotlibrc) and inline display
    # must still win there
    try:
        from IPython.core.getipython import get_ipython
    except ImportError:
        return False
    shell = get_ipython()
    return shell is not None and shell.__class__.__name__ == "ZMQInteractiveShell"


def _import_interactive(name: str):
    """Import an `interactive` extra's package, naming the extra when it is missing."""

    try:
        return importlib.import_module(name)
    except ImportError as error:
        raise ImportError(
            f"`show(interactive=True)` needs the `{name.split('.')[0]}` package; "
            'install it with `pip install "datachart[interactive]"`.'
        ) from error


# numbers the widget canvases like pyplot numbers its figures
_widget_numbers = itertools.count(1)


def _axis_name(ax, which: str) -> str:
    """The visible label of an axis: its own, a shared sibling's, the figure's, or `x`/`y`.

    A twin axes labels only the axis it adds, so the shared one is read off
    the siblings in its slot — never a grid cell sharing the axis from another
    slot; a chart figure labels its single plot at the figure level.
    """

    shared = ax.get_shared_x_axes() if which == "x" else ax.get_shared_y_axes()
    slot = ax.get_position().bounds
    twins = [s for s in shared.get_siblings(ax) if s.get_position().bounds == slot]
    for candidate in [ax, *twins]:
        label = getattr(candidate, f"get_{which}label")().strip()
        if label:
            return label
    sup_label = getattr(ax.figure, f"_sup{which}label", None)
    if sup_label is not None and sup_label.get_text().strip():
        return sup_label.get_text().strip()
    return which


def _hover_value(ax, which: str, value) -> str:
    """Format a datum value like the axis formats its coordinates; text as is."""

    if isinstance(value, str):
        return value
    # a tick formatter may hand back the label object itself, not text
    return str(getattr(ax, f"format_{which}data")(value)).strip()


def _plain_value(value) -> str:
    """A field value as plain text: whole numbers without a fraction, reals positional."""

    if isinstance(value, numbers.Real) and not isinstance(value, numbers.Integral):
        if not np.isfinite(value):
            return str(value)
        return np.format_float_positional(value, precision=6, trim="-")
    return str(value)


def _hover_text(artist, datum: dict) -> str:
    """The annotation for a datum: legend label, then one `name: value` line per field.

    `x` and `y` are axis coordinates, named and formatted by the axes they
    are drawn on; every other field is shown under its own key, in the
    datum's order (ADR 0031).
    """

    ax = artist.axes if hasattr(artist, "axes") else artist[0].axes
    label = datum.get("label")
    lines = [] if label is None or str(label).startswith("_") else [str(label)]
    for key, value in datum.items():
        if key == "label":
            continue
        if key in ("x", "y"):
            lines.append(f"{_axis_name(ax, key)}: {_hover_value(ax, key, value)}")
        else:
            lines.append(f"{key}: {_plain_value(value)}")
    return "\n".join(lines)


def _selection_index(index):
    """The element index of an mplcursors selection, snapped to the nearest datum.

    Line segments pick a fractional index, step lines an `Index` carrying the
    source point as `.int`; collections, images, and contour sets pick a
    tuple, whose components snap the same way.
    """

    if isinstance(index, tuple):
        return tuple(_selection_index(component) for component in index)
    if hasattr(index, "int"):
        return int(index.int)
    return int(round(float(index)))


def _extend_pickers() -> None:
    """Teach mplcursors the two artist kinds it has no pick for.

    Registered through mplcursors' own single-dispatch seam, only where it
    has no implementation, so an upstream one wins once it exists. A filled
    polygon collection (a stacked band, a violin body, a hexagon) is picked
    by matplotlib's containment test, reporting the polygon and its vertex
    nearest the pointer at that vertex's distance; an arrow patch (a network
    edge) is picked like any other patch, by the distance to its outline.
    """

    from mplcursors._pick_info import Selection, compute_pick, get_ann_text

    fallback = compute_pick.dispatch(object)
    if compute_pick.dispatch(FancyArrowPatch) is fallback:
        compute_pick.register(FancyArrowPatch, compute_pick.dispatch(PathPatch))
    if compute_pick.dispatch(PolyCollection) is not fallback:
        return
    # the default text is replaced by the datum's; a collection's will do
    get_ann_text.register(PolyCollection, get_ann_text.dispatch(PathCollection))

    @compute_pick.register(PolyCollection)
    def _(artist, event):
        contains, info = artist.contains(event)
        if not contains:
            return None
        polygon = int(info["ind"][-1])
        paths, offsets = artist.get_paths(), artist.get_offsets()
        screen = artist.get_transform().transform_path(paths[polygon % len(paths)])
        vertices = screen.vertices
        if len(offsets):
            offset = offsets[polygon % len(offsets)]
            vertices = vertices + artist.get_offset_transform().transform(offset)
        distances = np.hypot(*(vertices - [event.x, event.y]).T)
        vertex = int(np.nanargmin(distances))
        # the distance to the outline, so a point or line drawn over the
        # polygon still wins the pick when the pointer is on it
        return Selection(
            artist,
            (event.xdata, event.ydata),
            (polygon, vertex),
            distances[vertex],
            None,
            None,
        )


def anchor_title(text, alignment: str, axes) -> None:
    """Keep `text` on the plot area of `axes`, re-placed after every layout.

    The plot area is known only once the layout has run, so the text keeps
    its own vertical position and takes its horizontal one then: the left
    edge of the leftmost axes, or the centre of the axes' span together.

    Args:
        text: The title or heading to place.
        alignment: `"left"` or `"center"`.
        axes: The axes whose plot areas the text aligns on; with none drawn,
            the text keeps its own place.

    """

    anchors = text.figure.__dict__.setdefault("_title_anchors", [])
    anchors.append((text, alignment, list(axes)))


def _align_titles(figure: Figure) -> None:
    """Place every anchored title on its axes' plot area, as laid out now."""

    for text, alignment, axes in figure.__dict__.get("_title_anchors", ()):
        boxes = [ax.get_position() for ax in axes if ax.figure is figure]
        if not boxes:
            continue
        left = min(box.x0 for box in boxes)
        right = max(box.x1 for box in boxes)
        x = left if alignment == TITLE_ALIGN.LEFT else (left + right) / 2
        # the text's own coordinates: the figure's, or a heading axes'
        display_x = figure.transSubfigure.transform((x, 0))[0]
        transform = text.get_transform()
        display_y = transform.transform(text.get_position())[1]
        text.set_x(transform.inverted().transform((display_x, display_y))[0])
        # a retitle through matplotlib resets the alignment to its own default
        text.set_horizontalalignment(alignment)


# the space between a figure text line and the title or x label beside it
FIGURE_TEXT_GAP_PT = 4
# the space above the caption: it closes the figure, apart from the chart
CAPTION_GAP_PT = 12
# layouts rerun after a re-wrap: a fixed-aspect plot settles within these
WRAP_RELAYOUTS = 3


def reserve_figure_texts(figure, lines: dict, labels: dict) -> None:
    """Have every layout of the figure leave room for its text lines.

    The layout lays the plot out in a band between the lines, so the plot
    area shrinks and nothing overlaps. The description then sits under the
    title, or in its place when there is none (#387); the caption sits at
    the foot, below the x label (#388).

    Args:
        figure: The figure the lines are drawn on.
        lines: The `"description"` and `"caption"` text artists; None for a
            line not drawn.
        labels: The figure title and x label artists, by `"title"` and
            `"xlabel"`; None or an empty one for a label the figure lacks.

    """

    kept = {
        key: text
        for key, text in {**labels, **lines}.items()
        if text is not None and text.get_text()
    }
    if "description" in kept:
        kept["description"].set_verticalalignment("top")
    if "caption" in kept:
        kept["caption"].set_verticalalignment("bottom")
    figure.__dict__["_figure_texts"] = kept


def _measured(text, fig):
    """The text's box at the figure's dpi now, in display units.

    A text keeps the renderer of its last draw, which may hold another
    save's dpi; a fresh renderer at the figure's dpi measures it as laid out.
    """

    return text.get_window_extent(RendererAgg(1, 1, fig.dpi))


def text_height_points(text) -> float:
    """The text's height in points, whatever renderer drew it last."""

    figure = text.figure
    return _measured(text, figure).height * 72 / figure.dpi


def _figure_text_spacing(engine, fig) -> tuple:
    """The layout pad, the line gap and the caption gap, as figure height fractions."""

    height = fig.get_figheight()
    return (
        engine.get()["h_pad"] / height,
        FIGURE_TEXT_GAP_PT / 72 / height,
        CAPTION_GAP_PT / 72 / height,
    )


def wrap_text(text, axes) -> None:
    """Wrap `text` to the width the layout gives `axes`, again at every layout.

    The text's own line breaks are kept; each line then breaks between words
    so that it fits the span of the axes' layout slots together, from where
    the aligned text starts. The slot is the plot area, except for a
    fixed-aspect plot, which is drawn narrower than its slot: its text may
    run past the drawn plot but stays in the slot. A word longer than the
    span keeps a line of its own.

    Args:
        text: The text to wrap, as written.
        axes: The axes whose plot areas give the width; with none drawn, the
            text keeps its own lines.

    """

    wraps = text.figure.__dict__.setdefault("_text_wraps", [])
    wraps.append((text, text.get_text(), list(axes)))


# a word of a math line: a run of characters or a whole math span; an escaped
# dollar sign never opens or closes a span
_MATH_WORD = re.compile(r"(?:\\\$|\$(?:\\.|[^$\\])*\$|\S)+")
# a dollar sign not escaped by a backslash
_DOLLAR = re.compile(r"(?<!\\)\$")


def _wrapped(source: str, width: float, text, renderer) -> str:
    """`source` with each of its lines broken between words to fit `width` pixels.

    Each line of `source` is math or plain text as matplotlib reads it: a
    line with an even number of unescaped dollar signs is math, and its math
    spans stay whole. A plain line splits at spaces, and a wrapped line that
    matplotlib would read as math gets its dollar signs escaped, so it stays
    plain. Each candidate line is measured the way the text renders it.
    """

    prop = text.get_fontproperties()
    usetex = text.get_usetex()
    lines = []
    for paragraph in source.split("\n"):
        is_math = usetex or cbook.is_math_text(paragraph)
        words = _MATH_WORD.findall(paragraph) if is_math else paragraph.split()
        broken, line = [], ""
        for word in words:
            candidate = f"{line} {word}" if line else word
            math = "TeX" if usetex else is_math and cbook.is_math_text(candidate)
            # outside math, matplotlib draws an escaped dollar sign as a plain one
            drawn = candidate if math else candidate.replace("\\$", "$")
            fits = renderer.get_text_width_height_descent(drawn, prop, math)[0]
            if line and fits > width:
                broken.append(line)
                line = word
            else:
                line = candidate
        broken.append(line)
        if not is_math:
            broken = [
                _DOLLAR.sub(r"\\$", part) if cbook.is_math_text(part) else part
                for part in broken
            ]
        lines += broken
    return "\n".join(lines)


def _wrap_texts(figure: Figure) -> bool:
    """Re-wrap every wrapped text to its plot area as laid out now.

    Returns whether any text changed its lines.
    """

    renderer = RendererAgg(1, 1, figure.dpi)
    alignments = {
        id(text): alignment
        for text, alignment, _ in figure.__dict__.get("_title_anchors", ())
    }
    changed = False
    for text, source, axes in figure.__dict__.get("_text_wraps", ()):
        axes = [ax for ax in axes if ax.figure is figure]
        if not axes:
            continue
        # the layout's slot: a fixed aspect narrows the plot with the text height
        slots = [ax.get_position(original=True) for ax in axes]
        plots = [ax.get_position() for ax in axes]
        left, right = min(b.x0 for b in slots), max(b.x1 for b in slots)
        start, end = min(b.x0 for b in plots), max(b.x1 for b in plots)
        if alignments.get(id(text), TITLE_ALIGN.LEFT) == TITLE_ALIGN.LEFT:
            span = right - start
        else:
            centre = (start + end) / 2
            span = 2 * min(centre - left, right - centre)
        wrapped = _wrapped(source, span * figure.bbox.width, text, renderer)
        if wrapped != text.get_text():
            text.set_text(wrapped)
            changed = True
    if changed:
        for ax, entries, edge in figure.__dict__.get("_text_stacks", ()):
            _place_stack(ax, entries, edge)
    return changed


def stack_texts(ax, entries: list, edge: str) -> None:
    """Stack texts outward from one edge of `ax`, again after every re-wrap.

    Args:
        ax: The axes whose `"bottom"` or `"top"` edge the stack starts from.
        entries: The (text, gap) pairs from the edge outward; the gap, in
            points, is the space before the text: from the edge for the
            first, from the text before it for the rest.
        edge: The axes edge the stack starts from.

    """

    ax.figure.__dict__.setdefault("_text_stacks", []).append((ax, entries, edge))
    _place_stack(ax, entries, edge)


def _place_stack(ax, entries: list, edge: str) -> None:
    """Shift each stacked text past the gaps and the texts before it."""

    outward = 1 if edge == "bottom" else -1
    shift = 0.0
    for text, gap in entries:
        shift += gap
        transform = ax.transAxes
        if shift:
            transform = transform + ScaledTranslation(
                0, outward * shift / 72, ax.figure.dpi_scale_trans
            )
        text.set_transform(transform)
        shift += text_height_points(text)


def _figure_text_band(engine, fig) -> tuple:
    """The figure fractions the figure text lines take at the top and bottom."""

    lines = fig.__dict__.get("_figure_texts", {})
    h_pad, gap, caption_gap = _figure_text_spacing(engine, fig)
    top = bottom = 0.0
    if "description" in lines:
        height = _measured(lines["description"], fig).height / fig.bbox.height
        # under a title the layout's own title margin pads below the line
        top = height + (gap if "title" in lines else h_pad)
    if "caption" in lines:
        # the layout's own margin pads the x label or the axes above the line
        bottom = _measured(lines["caption"], fig).height / fig.bbox.height
        bottom += caption_gap
    return top, bottom


def _place_figure_texts(engine, fig) -> None:
    """Put the figure text lines beside the title and x label, as laid out now."""

    lines = fig.__dict__.get("_figure_texts", {})
    h_pad, gap, caption_gap = _figure_text_spacing(engine, fig)
    if "description" in lines:
        y = 1 - h_pad
        if "title" in lines:
            y = _measured(lines["title"], fig).y0 / fig.bbox.height - gap
        lines["description"].set_y(y)
    if "caption" in lines:
        lines["caption"].set_y(h_pad)
        if "xlabel" in lines:
            height = _measured(lines["caption"], fig).height / fig.bbox.height
            # the layout puts the x label at the foot; it rises above the line
            lines["xlabel"].set_y(h_pad + height + caption_gap)


def _overprint_off(figure: Figure) -> None:
    """Draw the overprinted fills of `figure` plainly on screen, warning once (ADR 0102)."""

    # the layers import this module, so the composite is read at call time
    from .layers.base import Overprint

    composites = [
        artist
        for ax in figure.axes
        for artist in ax.artists
        if isinstance(artist, Overprint) and artist.on_screen
    ]
    if not composites:
        return
    for composite in composites:
        composite.screen_off()
    warnings.warn(
        "`plot_overprint` renders off on screen with show(interactive=True): "
        "the overlapping fills blend as without it. A saved figure stays "
        "overprinted."
    )


class DatachartFigure(Figure):
    """A figure owned by the caller, never registered with pyplot.

    Creating a chart never displays it and never accumulates global state;
    call `show()` to display the figure — inline in notebooks, in a GUI
    window in scripts.
    """

    def draw(self, renderer):
        # a frozen layout never re-runs the engine that places the titles
        _align_titles(self)
        # the deferred fits run once per figure, against the laid-out axes
        fits = self.__dict__.pop("_deferred_fits", None)
        if fits:
            engine = self.get_layout_engine()
            if engine is not None:
                engine.execute(self)
            for fit in fits:
                fit(renderer)
        super().draw(renderer)

    def show(self, warn: bool = True, interactive: bool = False):
        """Display the figure.

        Showing is the only way a figure appears: in notebooks the figure is
        displayed inline as a PNG payload; elsewhere it is adopted into
        pyplot's figure manager and shown via `plt.show()`, so a GUI window
        opens where a backend supports one.

        With `interactive=True` the figure becomes zoomable and pannable and
        hovering a mark shows its data: in notebooks the figure is displayed
        on an `ipympl` widget canvas with the matplotlib toolbar, in scripts
        the GUI window's toolbar already provides zoom and pan. Hovering a
        mark of any chart type annotates it with the series' legend label
        and one `name: value` line per field of the mark: its axis
        coordinates, named after the axis labels when set, or the summary
        an aggregate mark stands for — a box its quartiles, a histogram bin
        its range and count, a sankey link its endpoints and flow. The
        annotation wears the theme's text annotation style. The optional
        dependencies come with the `interactive` extra:
        `pip install "datachart[interactive]"`.

        Args:
            warn: If True, warn when the backend cannot open a window.
            interactive: If True, display the figure with zoom, pan, and
                hover-to-inspect annotations.

        Raises:
            ImportError: If `interactive` is True and `ipympl` or
                `mplcursors` is not installed.
        """
        if _in_notebook_kernel():
            if interactive:
                self._show_widget()
                return

            from IPython.display import display

            # a raw payload needs no repr hook, pyplot, or IPython
            # matplotlib integration — and therefore cannot display twice
            buffer = io.BytesIO()
            self.savefig(buffer, format="png", bbox_inches="tight")
            display(
                {"image/png": buffer.getvalue(), "text/plain": repr(self)},
                raw=True,
            )
            return

        if interactive:
            # fail before any pyplot state changes
            _import_interactive("mplcursors")

        import matplotlib.pyplot as plt

        if self.canvas is None or self.canvas.manager is None:
            # adopt into pyplot: steal a fresh manager and point it at us
            dummy = plt.figure(figsize=self.get_size_inches())
            manager = dummy.canvas.manager
            manager.canvas.figure = self
            self.set_canvas(manager.canvas)
        if interactive:
            self._attach_hover()
        with warnings.catch_warnings():
            if not warn:
                warnings.simplefilter("ignore")
            plt.show()

    def _show_widget(self) -> None:
        """Display the figure on an ipympl widget canvas, with hover attached.

        The canvas and manager are built directly rather than through the
        backend's factory, so the figure stays unmanaged (ADR 0008): nothing
        lands in pyplot's registry or in ipympl's post-cell display queue.
        """

        nbagg = _import_interactive("ipympl.backend_nbagg")
        _import_interactive("mplcursors")
        if not isinstance(self.canvas, nbagg.Canvas):
            with warnings.catch_warnings():
                # ipympl's toolbar trips a traitlets deprecation on init, on
                # `%matplotlib widget` too (matplotlib/ipympl#488)
                warnings.filterwarnings(
                    "ignore", category=DeprecationWarning, module="traitlets"
                )
                manager = nbagg.FigureManager(nbagg.Canvas(self), next(_widget_numbers))
        else:
            manager = self.canvas.manager
        self._attach_hover()
        manager.show()

    def _attach_hover(self) -> None:
        """Attach one hover cursor to the current canvas over the registered targets."""

        import mplcursors

        # a hovered mark redraws alone, which an overprint composite cannot follow
        _overprint_off(self)
        if getattr(self, "_hover_canvas", None) is self.canvas:
            return
        _extend_pickers()
        previous = getattr(self, "_hover_cursor", None)
        if previous is not None:
            # bound to the canvas a previous show() swapped out
            previous.remove()
        targets = getattr(self, "_hover_targets", [])
        resolvers = {id(artist): resolver for artist, resolver in targets}

        def annotate(selection):
            resolver = resolvers.get(id(selection.artist))
            if resolver is None:
                return
            index = _selection_index(selection.index)
            selection.annotation.set_text(
                _hover_text(selection.artist, resolver(index))
            )
            # a pick between two line points snaps to the one it reports
            if isinstance(selection.artist, Line2D):
                selection.annotation.xy = selection.artist.get_xydata()[index]

        cursor = mplcursors.cursor(
            [artist for artist, _ in targets],
            hover=True,
            annotation_kwargs=getattr(self, "_hover_style", None),
        )
        cursor.connect("add", annotate)
        self._hover_cursor = cursor
        self._hover_canvas = self.canvas


def subgridspec(owner: Figure, subplot_spec, nrows: int, ncols: int, **kwargs):
    """Split a cell into a nested gridspec, recording the cell as its parent.

    The owner figure maps every nested gridspec it holds to its parent cell,
    so layout code walks the nesting without asking matplotlib for it.
    """
    gs = subplot_spec.subgridspec(nrows, ncols, **kwargs)
    owner.__dict__.setdefault("_parent_cells", {})[gs] = subplot_spec
    return gs


def parent_cell(figure: Figure, gridspec):
    """The cell `gridspec` was split from, or None for an outermost gridspec."""
    return getattr(figure, "_parent_cells", {}).get(gridspec)


def _propagate_nested_margins(layoutgrids, fig) -> None:
    """Lift each nested gridspec's outer margins onto its parent cell.

    Constrained layout equalises the *inner* height of a gridspec's rows, and
    a row whose only content is a nested gridspec has no margins of its own,
    so it shrinks by its siblings' margins — a nested Grid alone in a host
    row collapses. Deepest nesting first, so margins reach the outermost grid.
    """
    nested = [gs for gs in layoutgrids if parent_cell(fig, gs) is not None]

    def depth(gs):
        d = 0
        while (cell := parent_cell(fig, gs)) is not None:
            gs = cell.get_gridspec()
            d += 1
        return d

    for gs in sorted(nested, key=depth, reverse=True):
        lg = layoutgrids[gs]
        vals = lg.margin_vals
        subplot_spec = parent_cell(fig, gs)
        parent = layoutgrids.get(subplot_spec.get_gridspec())
        if parent is None:
            continue
        margin = {
            "left": vals["left"][0],
            "leftcb": vals["leftcb"][0],
            "right": vals["right"][-1],
            "rightcb": vals["rightcb"][-1],
            "top": vals["top"][0],
            "topcb": vals["topcb"][0],
            "bottom": vals["bottom"][-1],
            "bottomcb": vals["bottomcb"][-1],
        }
        parent.edit_outer_margin_mins(margin, subplot_spec)


def _margin_hook_available() -> bool:
    """Whether constrained layout's margin step has the signature the lift wraps."""
    hook = getattr(_constrained_layout, "make_layout_margins", None)
    if hook is None:
        return False
    try:
        params = inspect.signature(hook).parameters.values()
    except (TypeError, ValueError):
        return False
    positional = inspect.Parameter.POSITIONAL_OR_KEYWORD
    keyword = inspect.Parameter.KEYWORD_ONLY
    return [(p.name, p.kind) for p in params] == [
        ("layoutgrids", positional),
        ("fig", positional),
        ("renderer", positional),
        ("w_pad", keyword),
        ("h_pad", keyword),
        ("hspace", keyword),
        ("wspace", keyword),
    ]


_MARGIN_HOOK = _margin_hook_available()
# the swap replaces a module attribute, so layouts take turns
_margin_hook_lock = threading.Lock()
_fallback_warned = False


class TitleAlignedLayoutEngine(ConstrainedLayoutEngine):
    """Constrained layout that places the anchored titles once it has solved.

    The figure text lines take a band of the figure the layout leaves free,
    for this layout only: the engine keeps the rect it was given. Wrapped
    texts break to the width the layout gives the plot before the layout; when the solved width
    breaks them into other lines, the layout runs again, a few times at most.
    """

    def execute(self, fig):
        _wrap_texts(fig)
        result = self._execute_in_band(fig)
        for _ in range(WRAP_RELAYOUTS):
            if not _wrap_texts(fig):
                break
            result = self._execute_in_band(fig)
        _place_figure_texts(self, fig)
        _align_titles(fig)
        return result

    def _execute_in_band(self, fig):
        top, bottom = _figure_text_band(self, fig)
        rect = self.get()["rect"]
        if top or bottom:
            x, y, width, height = rect
            # text taller than the figure collapses the plot, as matplotlib warns
            self.set(rect=(x, y + bottom, width, max(height - top - bottom, 0)))
        try:
            return super().execute(fig)
        finally:
            self.set(rect=rect)


class NestedGridLayoutEngine(TitleAlignedLayoutEngine):
    """Constrained layout whose nested gridspecs size their parent cell."""

    def execute(self, fig):
        with _margin_hook_lock:
            original = _constrained_layout.make_layout_margins

            def make_layout_margins(layoutgrids, figure, *args, **kwargs):
                original(layoutgrids, figure, *args, **kwargs)
                _propagate_nested_margins(layoutgrids, figure)

            _constrained_layout.make_layout_margins = make_layout_margins
            try:
                return super().execute(fig)
            finally:
                _constrained_layout.make_layout_margins = original


def _layout_engine() -> ConstrainedLayoutEngine:
    """The nested-grid engine, or the title-aligning one without its margin hook."""
    global _fallback_warned
    if _MARGIN_HOOK:
        return NestedGridLayoutEngine()
    if not _fallback_warned:
        _fallback_warned = True
        warnings.warn(
            "this matplotlib version lacks the constrained-layout hook datachart "
            "uses to size nested grids; a nested grid alone in a row may shrink",
            UserWarning,
            stacklevel=3,
        )
    return TitleAlignedLayoutEngine()


def new_figure(figsize=None) -> DatachartFigure:
    """Create an unmanaged, constrained-layout figure.

    An Agg canvas is attached so `figure.canvas.draw()` and pixel-buffer
    access work without pyplot; `show()` swaps in an interactive canvas.

    Args:
        figsize: The figure size in inches; `None` uses the matplotlib default.

    Returns:
        The unmanaged figure.

    """
    figure = DatachartFigure(figsize=figsize, layout=_layout_engine())
    FigureCanvasAgg(figure)
    return figure
