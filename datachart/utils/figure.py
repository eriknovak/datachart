"""The module containing the commone `figure` utilites.

The `figure` module provides a set of utilities for manipulating the images.

Methods:
    save_figure(figure, path, dpi, fmt, transparent):
        Saves the figure into one file per provided format.

"""

import copy
import math
import os
from typing import FrozenSet, List, Mapping, Optional, Tuple, Union, Dict, Any

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec, SubplotSpec
from matplotlib.text import Text

from ..constants import FIG_FORMAT, FIG_SIZE
from ._internal.config_helpers import (
    configure_labels as _configure_labels,
    get_legend_style as _get_legend_style,
    get_text_style as _get_text_style,
    get_title_alignment as _get_title_alignment,
    resolve_font_family as _resolve_font_family,
)
from ._internal.figures import (
    anchor_title as _anchor_title,
    new_figure as _new_figure,
    parent_cell as _parent_cell,
    stack_texts as _stack_texts,
    subgridspec as _subgridspec,
    wrap_text as _wrap_text,
    CAPTION_GAP_PT as _CAPTION_GAP_PT,
    FIGURE_TEXT_GAP_PT as _FIGURE_TEXT_GAP_PT,
)
from ._internal.layers import grid_label_colors as _grid_label_colors
from ._internal.layers.panel import LEGEND_HANDLER_MAP as _LEGEND_HANDLER_MAP
from ._internal.layers.panel import Panel as _Panel
from ._internal.layers.ticks import fit_ticks as _fit_ticks
from ._internal.plot_engine import (
    FIGURE_TEXT_KEYS as _FIGURE_TEXT_KEYS,
    SUBPLOT_FURNITURE_KEYS as _SUBPLOT_FURNITURE_KEYS,
    draw_figure_texts as _draw_figure_texts,
)
from ._internal.validate import (
    validate_layout_specs as _validate_layout_specs,
)

__all__ = ["save_figure"]

# =====================================
# Helper functions
# =====================================

# a grid legend column, as a fraction of a cell; layout widens it to fit
LEGEND_COLUMN_WIDTH = 0.3
# a thin grid row, roughly one text line, as a fraction of a cell (ADR 0007)
LABEL_ROW_HEIGHT = 0.12
# a row the layout sizes to its text line alone, as a fraction of a cell
TEXT_LINE_ROW_HEIGHT = 0.01
# per grid legend edge: the legend's anchor point in its axes and its `loc`
LEGEND_ANCHORS = {
    "right": ((0.0, 0.5), "center left"),
    "left": ((1.0, 0.5), "center right"),
    "top": ((0.5, 0.0), "lower center"),
    "bottom": ((0.5, 1.0), "upper center"),
}


_FORMAT_EXTENSIONS: FrozenSet[str] = frozenset(
    value.lower()
    for name, value in vars(FIG_FORMAT).items()
    if not name.startswith("_") and isinstance(value, str)
)


def _figure_stem(path: str) -> str:
    """The path without its trailing format extension (ADR 0039).

    Only a suffix naming a supported format is stripped, so a dotted file
    name like `fig.v2` keeps every part of itself.
    """
    stem, extension = os.path.splitext(path)
    return stem if extension[1:].lower() in _FORMAT_EXTENSIONS else path


def _cell_content(figure: plt.Figure, idx: int) -> Dict[str, Any]:
    """Build one transport cell's content from a figure's metadata.

    Returns `{"grid": node}` for a nested grid figure or a multi-subplot
    figure, whose subplots rebuild as a grid node with the figure's title,
    axis labels, and sharing, or `{"panel": Panel}` for everything else.
    """
    if not hasattr(figure, "_chart_metadata"):
        raise ValueError(
            f"Figure at index {idx} is missing chart metadata. "
            "This figure was likely not created by a datachart chart function."
        )

    metadata = figure._chart_metadata
    if metadata.get("type") is None:
        raise ValueError(f"Figure at index {idx} has invalid metadata: missing 'type'")
    if metadata.get("type") == "grid":
        if "cells" not in metadata:
            raise ValueError(
                f"Figure at index {idx} is a Grid figure without a cell tree; "
                "it cannot be nested"
            )
        return {"grid": metadata}
    panel = metadata.get("panel")
    if panel is None:
        raise ValueError(f"Figure at index {idx} has invalid metadata: missing 'panel'")

    subplot_panels = metadata.get("panels")
    if panel.layers and subplot_panels and len(subplot_panels) > 1:
        return {"grid": _subplot_node(metadata, subplot_panels)}
    return {"panel": panel}


def _subplot_node(metadata: Dict[str, Any], panels: List[Any]) -> Dict[str, Any]:
    """A multi-subplot figure's metadata as a grid node, one cell per subplot."""
    shape = metadata.get("shape", (1, len(panels)))
    ncols = shape[1]
    cells = [
        {
            "panel": panel,
            "spec": {"row": i // ncols, "col": i % ncols, "rowspan": 1, "colspan": 1},
        }
        for i, panel in enumerate(panels)
    ]
    return {
        "type": "grid",
        "cells": cells,
        "shape": shape,
        **{key: metadata.get(key) for key in _SUBPLOT_FURNITURE_KEYS},
    }


def _cell_panels(cells: List[Dict[str, Any]]) -> List[Any]:
    """The panels of a cell tree, depth first: nested grids and subplot figures."""
    panels = []
    for cell in cells:
        if "grid" in cell:
            panels.extend(_cell_panels(cell["grid"]["cells"]))
        else:
            panels.append(cell["panel"])
    return panels


def _render_cell(
    owner: plt.Figure,
    cell: Dict[str, Any],
    target_ax: plt.Axes,
    overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[plt.Axes, Any]:
    """Draw one panel cell into its pre-created axes.

    `overrides` are the enclosing grids' furniture, laid over the cell
    panel's own settings for this draw only; the stored panel keeps its own.
    Returns the axes the panel drew into and the panel drawn.
    """
    # each cell's axes carries its panel's projection; polar cells swap
    # the pre-created rectilinear axes for a polar one in the same slot
    if cell["panel"].layers and cell["panel"].projection == "polar":
        subplot_spec = target_ax.get_subplotspec()
        target_ax.remove()
        target_ax = owner.add_subplot(subplot_spec, projection="polar")

    target_ax.axis("off")
    panel = cell["panel"]
    if panel.layers:
        if overrides:
            panel = copy.copy(panel)
            panel.settings = {**panel.settings, **overrides}
        panel.render(target_ax)
    return target_ax, panel


def _render_subplot_panels(
    owner: plt.Figure,
    panels: List[Any],
    shape: Tuple[int, int],
    subplot_spec: SubplotSpec,
) -> List[plt.Axes]:
    """Draw a multi-subplot figure's per-subplot panels into `subplot_spec`.

    The panels fill a `shape` subgrid of the spec in render order, each on
    its own axes with its own projection; `Annotate` redraws a subplot
    figure this way, while a `Grid` cell rebuilds it as a grid node.
    Returns the axes drawn, in render order.
    """
    nrows, ncols = shape
    sub_gs = _subgridspec(owner, subplot_spec, nrows, ncols)
    axes = []
    for idx, panel in enumerate(panels):
        ax = owner.add_subplot(
            sub_gs[idx // ncols, idx % ncols],
            projection=("polar" if panel.projection == "polar" else None),
        )
        ax.axis("off")
        panel.render(ax)
        axes.append(ax)
    return axes


def _apply_figure_labels(
    figure: plt.Figure,
    title: Optional[str],
    xlabel: Optional[str],
    ylabel: Optional[str],
    plot_axes: List[plt.Axes],
    texts: Optional[Dict[str, Optional[str]]] = None,
) -> None:
    """Set the figure-level title, axis labels and text lines that are given, themed.

    The title and the lines in `texts` align on the plot areas of
    `plot_axes`, as the theme says.
    """
    labels = {"title": title, "xlabel": xlabel, "ylabel": ylabel}
    drawn = _configure_labels(
        {key: text for key, text in labels.items() if text},
        [
            ("title", figure.suptitle),
            ("xlabel", figure.supxlabel),
            ("ylabel", figure.supylabel),
        ],
    )
    if "title" in drawn:
        _anchor_title(drawn["title"], _get_title_alignment(), plot_axes)
    _draw_figure_texts(figure, texts or {}, drawn, plot_axes)


def _render_grid_node(
    owner: plt.Figure,
    node: Dict[str, Any],
    subplot_spec: Optional[SubplotSpec],
    overrides: Optional[Dict[str, Any]] = None,
) -> List[plt.Axes]:
    """Rebuild a nested grid inside one parent cell, or fill the owner figure.

    The node is the nested grid figure's own metadata: its cell tree, layout
    shape, title, description, caption, axis labels, and sharex/sharey. The
    subgrid nests in the owner figure's gridspec so one constrained-layout
    pass aligns its axes envelope with sibling cells. A title reserves a thin
    heading row rendered in the subtitle style — a section heading, not the
    figure's title — with the description under it, and the axis labels a
    footer row and a left column. The caption hangs under the x label, or
    takes a last thin row of its own when there is no x label or a bottom
    legend comes after it. A panel cell whose figure carries lines gives
    them thin rows of the cell: its description, with its title above it,
    over the plot, and its caption under it. Sharing stays local to
    the node, anchored on its first shareable axes — or, for a `"col"` x or
    `"row"` y share, on the first one in the cell's column or row. A node
    `legend` — one legend for the whole grid — takes the outermost column or
    row on its `edge` (default right), inside the title; its `cell` lends that
    cell's entries, and with no `cell` every drawn cell lends its entries, each
    label once. The
    node's `overrides` — and, over them, an enclosing grid's — are laid over
    every cell's panel settings, to any depth. A node with `fit_ticks` gives
    every drawn cell short tick labels, only as many as stay apart. The
    title aligns on the node's drawn cells as the theme aligns titles.
    Returns the axes of every drawn chart cell, nested ones included.
    """
    overrides = {**node.get("overrides", {}), **(overrides or {})}
    nrows, ncols = node["shape"]
    title, xlabel, ylabel = node.get("title"), node.get("xlabel"), node.get("ylabel")
    description, caption = node.get("description"), node.get("caption")
    legend = node.get("legend")
    edge = legend.get("edge", "right") if legend else None
    # the caption hangs under the x label, else takes a row of its own last
    caption_row = caption and (not xlabel or edge == "bottom")
    heights = (
        ([LABEL_ROW_HEIGHT] if title or description else [])
        + ([LABEL_ROW_HEIGHT] if edge == "top" else [])
        + [1] * nrows
        + ([LABEL_ROW_HEIGHT] if xlabel else [])
        + ([LABEL_ROW_HEIGHT] if edge == "bottom" else [])
    )
    widths = (
        ([LEGEND_COLUMN_WIDTH] if edge == "left" else [])
        + ([LABEL_ROW_HEIGHT] if ylabel else [])
        + [1] * ncols
        + ([LEGEND_COLUMN_WIDTH] if edge == "right" else [])
    )
    if caption_row:
        # the caption's row sits in a gridspec of its own with no row spacing,
        # so its gap from the cells above is the same at any grid height
        split = {"height_ratios": [sum(heights), TEXT_LINE_ROW_HEIGHT], "hspace": 0}
        # a grid's own caption is drawn as figure text, so a caption row has a cell
        outer = _subgridspec(owner, subplot_spec, 2, 1, **split)
        subplot_spec, caption_spec = outer[0, 0], outer[1, 0]
    ratios = {"height_ratios": heights, "width_ratios": widths}
    # with no parent cell the grid lays out on the figure's own gridspec
    sub_gs = (
        GridSpec(len(heights), len(widths), figure=owner, **ratios)
        if subplot_spec is None
        else _subgridspec(owner, subplot_spec, len(heights), len(widths), **ratios)
    )
    row_offset = (1 if title or description else 0) + (1 if edge == "top" else 0)
    col_offset = (1 if edge == "left" else 0) + (1 if ylabel else 0)
    body_rows = slice(row_offset, row_offset + nrows)
    body_cols = slice(col_offset, col_offset + ncols)
    # the bottom legend's row is the last
    legend_row = len(heights) - 1
    # the texts that align on the drawn cells, as titles do
    anchored = []
    wrapped = None
    if title or description:
        heading = _heading_axes(
            owner,
            sub_gs[0, body_cols],
            description,
            _get_text_style("description"),
            title,
            _get_text_style("subtitle"),
        )
        wrapped = heading[0] if description else None
        anchored += heading
    if caption_row:
        anchored += _stacked_axes(
            owner,
            caption_spec,
            [(caption, _get_text_style("caption"), _own_row_caption_gap(owner))],
            "top",
        )
    if xlabel:
        footer = _stacked_axes(
            owner,
            sub_gs[row_offset + nrows, body_cols],
            [
                (xlabel, _get_text_style("xlabel"), 0),
                (
                    None if caption_row else caption,
                    _get_text_style("caption"),
                    _CAPTION_GAP_PT,
                ),
            ],
            "top",
        )
        # the x label centres on its row; the caption aligns as titles do
        anchored += footer[1:]
    if ylabel:
        _label_axes(
            owner,
            sub_gs[body_rows, col_offset - 1],
            ylabel,
            (1.0, 0.5),
            "right",
            "center",
            "ylabel",
            90,
        )

    anchors: Dict[Tuple[str, Any], plt.Axes] = {}

    def share_key(mode, layout):
        if mode == "col":
            return ("col", layout["col"])
        if mode == "row":
            return ("row", layout["row"])
        return ("all", None) if mode else None

    # every cell's axes exists before any draws: a cell that measures its
    # text against the layout sees the whole grid
    placed = []
    line_specs = {}
    for cell in node["cells"]:
        layout = cell["spec"]
        row = layout["row"] + row_offset
        col = layout["col"] + col_offset
        cell_spec = sub_gs[
            row : row + layout["rowspan"],
            col : col + layout["colspan"],
        ]
        lines = _cell_lines(cell)
        if lines:
            # the cell's own lines take rows of the cell, its plot the rest
            line_heights = (
                [TEXT_LINE_ROW_HEIGHT] * ("description" in lines)
                + [1]
                + [TEXT_LINE_ROW_HEIGHT] * ("caption" in lines)
            )
            # no row spacing, so the lines keep their gaps at any grid height
            line_gs = _subgridspec(
                owner,
                cell_spec,
                len(line_heights),
                1,
                height_ratios=line_heights,
                hspace=0,
            )
            cell_spec = line_gs[int("description" in lines), 0]
            line_specs[len(placed)] = line_gs
        # grid and polar cells swap their axes and share no cartesian limits
        shareable = "panel" in cell and (
            not cell["panel"].layers or cell["panel"].projection != "polar"
        )
        keys = {
            axis: share_key(node[f"share{axis}"], layout) if shareable else None
            for axis in ("x", "y")
        }
        ax = owner.add_subplot(
            cell_spec,
            sharex=anchors.get(keys["x"]),
            sharey=anchors.get(keys["y"]),
        )
        for key in keys.values():
            if key is not None:
                anchors.setdefault(key, ax)
        placed.append(ax)

    cell_axes = {}
    plot_axes = []
    for index, (cell, ax) in enumerate(zip(node["cells"], placed)):
        if "grid" in cell:
            nested_spec = ax.get_subplotspec()
            ax.remove()
            plot_axes += _render_grid_node(owner, cell["grid"], nested_spec, overrides)
            continue
        lines = _cell_lines(cell)
        # a cell's description sits under its title: both move above the plot
        cell_overrides = (
            {**overrides, "title": None} if "description" in lines else overrides
        )
        drawn = _render_cell(owner, cell, ax, cell_overrides)
        if drawn[1].layers:
            plot_axes.append(drawn[0])
        if lines:
            _draw_cell_lines(owner, line_specs[index], lines, cell, drawn[0])
        if node.get("box_aspect"):
            drawn[0].set_box_aspect(node["box_aspect"])
        if node.get("fit_ticks") and drawn[0].axison:
            _fit_ticks(drawn[0])
        cell_axes[index] = drawn

    entries = None
    if legend and legend.get("cell") is not None:
        drawn = cell_axes.get(legend["cell"])
        entries = drawn[1].legend_entries(drawn[0]) if drawn else None
    elif legend:
        # each label once, with the handle of its first appearance (ADR 0090)
        first = {}
        for ax, panel in cell_axes.values():
            for handle, label in zip(*panel.legend_entries(ax)):
                # a label drawn unmuted in any cell keys in colour (ADR 0104)
                kept = first.get(label)
                if kept is None or (
                    _Panel.is_muted_handle(kept) and not _Panel.is_muted_handle(handle)
                ):
                    first[label] = handle
        # muted entries follow every other cell's, as in one panel (ADR 0104)
        entries = (
            _Panel.muted_last(list(first.values()), list(first)) if first else None
        )
    if entries is not None:
        spec = {
            "right": sub_gs[body_rows, -1],
            "left": sub_gs[body_rows, 0],
            "top": sub_gs[row_offset - 1, body_cols],
            "bottom": sub_gs[legend_row, body_cols],
        }[edge]
        _legend_axes(owner, spec, entries, legend)

    for text in anchored:
        _anchor_title(text, _get_title_alignment(), plot_axes)
    if wrapped is not None:
        _wrap_text(wrapped, plot_axes)
    return plot_axes


def _cell_lines(cell: Dict[str, Any]) -> Dict[str, str]:
    """The text lines a panel cell's own figure carries, by key; empty for none."""
    settings = cell["panel"].settings if "panel" in cell else {}
    return {key: settings[key] for key in _FIGURE_TEXT_KEYS if settings.get(key)}


def _draw_cell_lines(
    owner: plt.Figure,
    line_gs: Any,
    lines: Dict[str, str],
    cell: Dict[str, Any],
    ax: plt.Axes,
) -> None:
    """Draw a cell's title over its description, and its caption, in the cell's rows.

    The texts take the styles the cell's panel snapshotted when its figure
    was built, and align on the cell's plot area as its title does.
    """
    settings = cell["panel"].settings
    styles = settings["label_styles"]
    # the title style without its axes placement, which the row replaces
    title_style = dict(styles["title"])
    alignment = title_style.pop("horizontalalignment")
    title_style.pop("x")
    texts = []
    if "description" in lines:
        texts += _heading_axes(
            owner,
            line_gs[0, 0],
            lines["description"],
            styles["description"],
            settings.get("title"),
            title_style,
        )
        _wrap_text(texts[0], [ax])
    if "caption" in lines:
        texts += _stacked_axes(
            owner,
            line_gs[-1, 0],
            [(lines["caption"], styles["caption"], _own_row_caption_gap(owner))],
            "top",
        )
    for text in texts:
        _anchor_title(text, alignment, [ax])


def _own_row_caption_gap(owner: plt.Figure) -> float:
    """The caption's gap in a row of its own, in points.

    The row sits in a gridspec with no row spacing, where the layout pads
    each side of the row boundary by its pad; the gap gives that padding back
    and the caption sits as far below the chart as in a single figure.
    """
    pad = owner.get_layout_engine().get()["h_pad"] * 72
    return max(_CAPTION_GAP_PT - 2 * pad, 0.0)


def _heading_axes(
    owner: plt.Figure,
    spec: SubplotSpec,
    description: Optional[str],
    description_style: Dict[str, Any],
    title: Optional[str],
    title_style: Dict[str, Any],
) -> List[Text]:
    """A heading row: the title over the description, the description first."""
    return _stacked_axes(
        owner,
        spec,
        [
            (description, description_style, 0),
            (title, title_style, _FIGURE_TEXT_GAP_PT if description else 0),
        ],
        "bottom",
    )


def _stacked_axes(
    owner: plt.Figure,
    spec: SubplotSpec,
    texts: List[Tuple[Optional[str], Dict[str, Any], float]],
    edge: str,
) -> List[Text]:
    """An invisible axes in `spec` carrying texts stacked from one edge of its row.

    The texts start at the `edge` of the row, `"bottom"` or `"top"`, and
    each sits past the one before it, away from the plot. The stack is
    re-placed when a wrapped text in it takes other lines. A text given as
    None is left out. Returns the texts drawn, in order.

    Args:
        owner: The figure the axes is added to.
        spec: The row the axes fills.
        texts: The (text, style, gap) triples, from the row edge outward;
            the gap, in points, is the space before the text.
        edge: The row edge the stack starts from.

    """
    ax = owner.add_subplot(spec)
    ax.axis("off")
    y, va = (0.0, "bottom") if edge == "bottom" else (1.0, "top")
    entries = [
        (
            ax.text(0.5, y, text, ha="center", va=va, transform=ax.transAxes, **style),
            gap,
        )
        for text, style, gap in texts
        if text
    ]
    _stack_texts(ax, entries, edge)
    return [text for text, _ in entries]


def _label_axes(
    owner: plt.Figure,
    spec: SubplotSpec,
    text: str,
    xy: Tuple[float, float],
    ha: str,
    va: str,
    text_type: str,
    rotation: int = 0,
) -> Text:
    """An invisible axes in `spec` carrying one label of a nested grid; returns the label."""
    ax = owner.add_subplot(spec)
    ax.axis("off")
    return ax.text(
        *xy,
        text,
        ha=ha,
        va=va,
        rotation=rotation,
        transform=ax.transAxes,
        **_get_text_style(text_type),
    )


def _legend_axes(
    owner: plt.Figure,
    spec: SubplotSpec,
    entries: Tuple[list, list],
    legend: Dict[str, Any],
) -> None:
    """An invisible axes in `spec` carrying the legend of a cell's `entries`.

    A row legend with no column count lays its entries side by side.
    """
    handles, labels = entries
    if not labels:
        return
    ax = owner.add_subplot(spec)
    ax.axis("off")
    edge = legend.get("edge", "right")
    anchor, loc = LEGEND_ANCHORS[edge]
    style = legend["style"]
    if edge in ("top", "bottom"):
        style = {"ncols": len(labels), **style}
    # the keys draw as the cells' own legends draw them
    drawn = ax.legend(
        handles,
        labels,
        **style,
        loc=loc,
        bbox_to_anchor=anchor,
        handler_map=_LEGEND_HANDLER_MAP,
    )
    if legend.get("family"):
        for text in drawn.get_texts() + [drawn.get_title()]:
            text.set_fontfamily(legend["family"])


def node_legend(
    legend: Optional[Mapping[str, Any]], edge: str, cell: Optional[int] = None, **style
) -> Dict[str, Any]:
    """A grid node's `legend`: the themed legend style on one `edge`.

    `style` entries override the resolved legend style; `cell` names the cell
    lending its entries, or None to gather every drawn cell's, each label once.
    """
    resolved = {
        k: v
        for k, v in _get_legend_style(legend).items()
        if k not in ("loc", "bbox_to_anchor")
    }
    return {
        "cell": cell,
        "edge": edge,
        "style": {**resolved, **style},
        "family": _resolve_font_family(),
    }


def _column_window(
    figure: plt.Figure, subplot_spec: SubplotSpec
) -> Tuple[float, float]:
    """The horizontal span of a gridspec cell as fractions of the figure width."""
    chain = []
    ss = subplot_spec
    while ss is not None:
        chain.append(ss)
        # None once the outermost gridspec is reached
        ss = _parent_cell(figure, ss.get_gridspec())
    x0, x1 = 0.0, 1.0
    for ss in reversed(chain):
        gs = ss.get_gridspec()
        # a legend column is narrower: edges follow the width ratios
        ratios = gs.get_width_ratios() or [1] * gs.ncols
        edges = np.concatenate([[0.0], np.cumsum(ratios)]) / sum(ratios)
        cols = ss.colspan
        width = x1 - x0
        x0, x1 = (
            x0 + width * edges[cols.start],
            x0 + width * edges[cols.stop],
        )
    return (x0, x1)


def _align_axes_columns(figure: plt.Figure) -> None:
    """Align axes columns across gridspec nesting levels.

    Constrained layout aligns margins only within one gridspec level, so axes
    inside a nested grid or a multi-subplot cell drift horizontally from the
    host grid's columns. After the layout solves, axes whose cells start (or
    end) on the same fractional column edge are pinned to a shared spine
    position; when that moves anything, the layout is frozen so the alignment
    survives later draws.
    """
    figure.canvas.draw()

    lefts: Dict[float, List[plt.Axes]] = {}
    rights: Dict[float, List[plt.Axes]] = {}
    for ax in figure.axes:
        get_ss = getattr(ax, "get_subplotspec", None)
        ss = get_ss() if get_ss is not None else None
        # fixed-aspect axes (polar, heatmaps, square matrix cells) re-inset
        # their box at draw time, so their edges neither anchor nor follow a column
        if ss is None or ax.get_aspect() != "auto" or ax.get_box_aspect():
            continue
        x0f, x1f = _column_window(figure, ss)
        lefts.setdefault(round(x0f, 6), []).append(ax)
        rights.setdefault(round(x1f, 6), []).append(ax)

    moved = False
    for group in lefts.values():
        target = max(ax.get_position().x0 for ax in group)
        for ax in group:
            pos = ax.get_position()
            if abs(pos.x0 - target) > 1e-9 and pos.x1 - target > 0.01:
                ax.set_position([target, pos.y0, pos.x1 - target, pos.height])
                moved = True
    for group in rights.values():
        target = min(ax.get_position().x1 for ax in group)
        for ax in group:
            pos = ax.get_position()
            if abs(pos.x1 - target) > 1e-9 and target - pos.x0 > 0.01:
                ax.set_position([pos.x0, pos.y0, target - pos.x0, pos.height])
                moved = True
    if _pack_square_cells(figure) or moved:
        figure.set_layout_engine("none")


def _pack_square_cells(figure: plt.Figure) -> bool:
    """Close the slack around fixed-aspect cells so a matrix reads as a block.

    A square cell sits centred in its layout slot, and a slot wider than tall
    leaves its slack as a horizontal gap far wider than the vertical one. The
    cells of one nested grid are re-laid at the smaller of the two gaps in
    both directions, centred where the grid was; the layout is then frozen
    by the caller. Returns whether anything moved.
    """

    groups: Dict[Any, Dict[Tuple[int, int], List[plt.Axes]]] = {}
    for ax in figure.axes:
        get_ss = getattr(ax, "get_subplotspec", None)
        ss = get_ss() if get_ss is not None else None
        if ss is None or not ax.get_box_aspect():
            continue
        cell = (ss.rowspan.start, ss.colspan.start)
        groups.setdefault(ss.get_gridspec(), {}).setdefault(cell, []).append(ax)

    moved = False
    for cells in groups.values():
        rows = sorted({r for r, _ in cells})
        cols = sorted({c for _, c in cells})
        if len(rows) < 2 and len(cols) < 2:
            continue
        pos = {cell: axes[0].get_position() for cell, axes in cells.items()}
        side_w = min(p.width for p in pos.values())
        side_h = min(p.height for p in pos.values())
        x0 = {c: min(p.x0 for (_, cc), p in pos.items() if cc == c) for c in cols}
        y0 = {r: min(p.y0 for (rr, _), p in pos.items() if rr == r) for r in rows}
        gaps = [x0[b] - x0[a] - side_w for a, b in zip(cols, cols[1:])]
        gaps += [y0[a] - y0[b] - side_h for a, b in zip(rows, rows[1:])]
        gap = max(min(gaps), 0.0)
        # centre the packed block over the grid's current extent
        left = min(x0.values())
        right = max(x0.values()) + side_w
        top = max(y0.values()) + side_h
        bottom = min(y0.values())
        width = len(cols) * side_w + (len(cols) - 1) * gap
        height = len(rows) * side_h + (len(rows) - 1) * gap
        start_x = left + (right - left - width) / 2
        start_y = bottom + (top - bottom - height) / 2
        for (r, c), axes in cells.items():
            new_x = start_x + cols.index(c) * (side_w + gap)
            new_y = start_y + (len(rows) - 1 - rows.index(r)) * (side_h + gap)
            for ax in axes:
                p = ax.get_position()
                if abs(p.x0 - new_x) > 1e-9 or abs(p.y0 - new_y) > 1e-9:
                    ax.set_position([new_x, new_y, side_w, side_h])
                    moved = True
    return moved


# the grid legend edge each legend location selects; any other takes the right
GRID_LEGEND_EDGES = {
    "outside left": "left",
    "center left": "left",
    "outside top": "top",
    "upper center": "top",
    "outside bottom": "bottom",
    "lower center": "bottom",
}
# a grid's labels and lines: figure-level on the grid, rows of a nested grid
FIGURE_LABEL_KEYS = ("title", "xlabel", "ylabel") + _FIGURE_TEXT_KEYS

# the grid furniture laid over every cell's own panel settings
CELL_OVERRIDE_KEYS = (
    "show_grid",
    "xmin",
    "xmax",
    "ymin",
    "ymax",
    "aspect_ratio",
    "scalex",
    "scaley",
)


def _figure_grid_layout_impl(
    figures: List[plt.Figure],
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    layout_specs: Optional[List[Dict[str, int]]] = None,
    max_cols: Optional[int] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    sharex: Optional[bool] = None,
    sharey: Optional[bool] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[Dict[str, Any]] = None,
    show_grid: Optional[Any] = None,
    xmin: Optional[float] = None,
    xmax: Optional[float] = None,
    ymin: Optional[float] = None,
    ymax: Optional[float] = None,
    aspect_ratio: Optional[str] = None,
    scalex: Optional[str] = None,
    scaley: Optional[str] = None,
) -> plt.Figure:
    """Internal implementation for figure grid layout.

    The core implementation behind every grid front: `Grid` (nested rows and
    flat form via `_grid_from_dicts`). The grid renders as one node, like a
    nested grid; its title and axis labels stay figure-level.

    Args:
        figures: List of matplotlib Figure objects to combine.
        title: Optional title for the combined figure.
        description: Optional line under the title.
        caption: Optional line at the foot of the figure.
        xlabel: Optional x-axis label for the whole grid.
        ylabel: Optional y-axis label for the whole grid.
        layout_specs: Optional list of layout specifications for custom grid layouts.
        max_cols: Maximum number of columns in the grid layout; default 4.
        figsize: Size of the combined figure (width, height) in inches.
        sharex: Whether to share the x-axis across all subplots.
        sharey: Whether to share the y-axis across all subplots.
        show_legend: Whether to draw one legend for the whole grid.
        legend: The legend setting; its location picks the grid edge.
        show_grid, xmin, xmax, ymin, ymax, aspect_ratio, scalex, scaley: Laid
            over every cell's own setting when given.

    Returns:
        A new matplotlib Figure containing all charts in a grid layout.
    """
    if not figures:
        raise ValueError("At least one figure is required")

    n_figures = len(figures)

    if layout_specs is not None:
        if len(layout_specs) != n_figures:
            raise ValueError(
                f"layout_specs length ({len(layout_specs)}) must match "
                f"figures length ({n_figures})"
            )
        for idx, spec in enumerate(layout_specs):
            required_keys = {"row", "col", "rowspan", "colspan"}
            if not required_keys.issubset(spec.keys()):
                missing = required_keys - set(spec.keys())
                raise ValueError(
                    f"layout_specs[{idx}] missing required keys: {missing}"
                )

    if layout_specs:
        specs = [dict(spec) for spec in layout_specs]
        nrows = max(spec["row"] + spec["rowspan"] for spec in specs)
        ncols = max(spec["col"] + spec["colspan"] for spec in specs)
    else:
        max_cols = 4 if max_cols is None else max_cols
        nrows = math.ceil(n_figures / max_cols)
        ncols = min(max_cols, n_figures)
        specs = [
            {"row": idx // ncols, "col": idx % ncols, "rowspan": 1, "colspan": 1}
            for idx in range(n_figures)
        ]

    if figsize is None:
        base_size = figures[0].get_size_inches()
        figsize = (base_size[0] * ncols, base_size[1] * nrows)

    # every figure's metadata carries a Panel that redraws the chart into any
    # axes (ADR 0001), or — for a nested grid figure — a cell tree (ADR 0006)
    cells = []
    for idx, (fig, spec) in enumerate(zip(figures, specs)):
        cell = _cell_content(fig, idx)
        cell["spec"] = spec
        cells.append(cell)

    grid_legend = None
    if show_legend:
        location = (legend or {}).get("location")
        grid_legend = node_legend(legend, GRID_LEGEND_EDGES.get(location, "right"))
    given = dict(
        zip(
            CELL_OVERRIDE_KEYS,
            (show_grid, xmin, xmax, ymin, ymax, aspect_ratio, scalex, scaley),
        )
    )
    overrides = {key: value for key, value in given.items() if value is not None}
    if "show_grid" in overrides:
        # an explicit value, as a front's: a polar cell draws only what it names
        overrides["show_grid_explicit"] = True
    if "scalex" in overrides or "scaley" in overrides:
        # the grid's scales name literal axes, so a log error names them so
        overrides["literal_scale_keys"] = True
    if (legend or {}).get("show_muted") is not None:
        # a set value decides for every cell, as a Panel's does (ADR 0104)
        overrides["legend_show_muted"] = bool(legend["show_muted"])

    # the recursive cell tree lets this grid nest inside another Grid (ADR 0006)
    node = {
        "type": "grid",
        "cells": cells,
        "shape": (nrows, ncols),
        "title": title,
        "description": description,
        "caption": caption,
        "xlabel": xlabel,
        "ylabel": ylabel,
        "sharex": bool(sharex),
        "sharey": bool(sharey),
        "legend": grid_legend,
        "overrides": overrides,
    }

    # one color per series label across the whole cell tree, for this draw
    # only: a grid nested later gets its outer grid's map (ADR 0090)
    label_colors = _grid_label_colors(_cell_panels(cells))

    combined_fig = _new_figure(figsize=figsize)
    # the labels are the figure's; nested, the node renders them in its cell
    plot_axes = _render_grid_node(
        combined_fig,
        {**node, **dict.fromkeys(FIGURE_LABEL_KEYS)},
        None,
        {"label_colors": label_colors} if label_colors else None,
    )
    _apply_figure_labels(combined_fig, title, xlabel, ylabel, plot_axes, node)
    _align_axes_columns(combined_fig)

    combined_fig._chart_metadata = node
    return combined_fig


# =====================================
# Main functions
# =====================================


def save_figure(
    figure: plt.Figure,
    path: Union[str, os.PathLike],
    dpi: int = 300,
    fmt: Optional[Union[FIG_FORMAT, str, List[Union[FIG_FORMAT, str]]]] = None,
    transparent: bool = False,
) -> List[str]:
    """Save the figure to one or more files.

    Writes the rendered figure to disk in the format given by `fmt` or,
    when omitted, by the file extension. Use a vector format (PDF, SVG) for
    print and papers, PNG with `dpi` >= 300 for raster deliverables, and
    `transparent=True` to drop the figure background for slides and web
    pages. The theme is already baked into the figure, so saving never
    consults the global config.

    Pass a list of formats to write the same figure several times in one
    call. `path` is then a stem: its extension is dropped when it names a
    supported format, and one file per format is written next to it.
    `dpi` and `transparent` apply to every file.

    Examples:
        >>> # 1. create the figure
        >>> from datachart.charts import LineChart
        >>> figure = LineChart({...})

        >>> # 2. save the figure
        >>> from datachart.utils.figure import save_figure
        >>> from datachart.constants import FIG_FORMAT
        >>> path = "/path/to/save/chart.png"
        >>> save_figure(figure, path, dpi=300, fmt=FIG_FORMAT.PNG, transparent=True)

        >>> # 3. save the same figure as a PDF and a PNG
        >>> save_figure(figure, "/path/to/save/chart", fmt=[FIG_FORMAT.PDF, FIG_FORMAT.PNG])
        ['/path/to/save/chart.pdf', '/path/to/save/chart.png']

    Args:
        figure: The figure to save.
        path: The path where the figure is saved. A stem when `fmt` is a list.
        dpi: The DPI of the figure.
        fmt: The format of the figure, or a list of formats to write. If `None`, the format will be determined from the file extension.
        transparent: Whether to make the background transparent.

    Returns:
        The paths written, in the order the formats were given.

    Raises:
        ValueError: If `fmt` is an empty list.
    """

    if isinstance(fmt, list):
        if not fmt:
            raise ValueError("The `fmt` list is empty: name at least one format")
        formats = fmt
        stem = _figure_stem(os.fspath(path))
        paths = [f"{stem}.{extension}" for extension in formats]
    else:
        formats, paths = [fmt], [os.fspath(path)]

    # save the figure to one file per format
    for out_path, out_format in zip(paths, formats):
        figure.savefig(out_path, dpi=dpi, format=out_format, transparent=transparent)
    return paths


def _grid_from_dicts(
    charts: List[Dict[str, Any]],
    *,
    title: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    max_cols: Optional[int] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    **furniture: Any,
) -> plt.Figure:
    """Render chart dicts into a grid figure.

    Implementation behind `Grid`'s flat form; see `datachart.utils.Grid` for the full parameter
    documentation. Each chart dict must contain a "figure" key and may
    carry a "layout_spec" dict — all charts or none.
    """
    if not charts:
        raise ValueError("At least one chart is required")

    n_charts = len(charts)

    # Validate and extract figures and layout_specs
    figures = []
    layout_specs = []
    has_custom_layout = False

    for idx, chart_config in enumerate(charts):
        if "figure" not in chart_config:
            raise ValueError(f"Chart at index {idx} is missing 'figure' key")

        figures.append(chart_config["figure"])

        # Check if custom layout_spec is provided
        if "layout_spec" in chart_config:
            has_custom_layout = True
            layout_specs.append(chart_config["layout_spec"])
        else:
            layout_specs.append(None)

    # Determine if we're using custom or automatic layout
    if has_custom_layout:
        # If any chart has custom layout, all must have custom layout
        if any(spec is None for spec in layout_specs):
            raise ValueError(
                "When using custom layout, all charts must have 'layout_spec'. "
                "Mix of custom and automatic layout is not supported."
            )
        _validate_layout_specs(layout_specs)
    else:
        layout_specs = None

    # Call the underlying implementation
    return _figure_grid_layout_impl(
        figures=figures,
        title=title,
        xlabel=xlabel,
        ylabel=ylabel,
        layout_specs=layout_specs,
        max_cols=max_cols,
        figsize=figsize,
        **furniture,
    )
