from typing import Union, List, Optional, Tuple


from ..utils._internal.plot_engine import render
from ..utils._internal.figures import DatachartFigure
from ..typings import (
    EmphasisRuleAttrs,
    LegendSettingAttrs,
    HeatmapDataAttrs,
    HeatmapStyleAttrs,
    ColorbarSettingAttrs,
    TextSettingAttrs,
)
from ..constants import (
    ASPECT_RATIO,
    COLOR_NORM,
    FIG_SIZE,
    SHOW_GRID,
    VALUE_FORMAT,
    DATE_FORMAT,
    HEATMAP_ORDER,
)

# ================================================
# Main Chart Definition
# ================================================


def Heatmap(
    data: Union[HeatmapDataAttrs, List[HeatmapDataAttrs]],
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    caption: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None,
    subtitle: Optional[Union[str, List[Optional[str]]]] = None,
    emphasis: None = None,
    emphasis_rule: Optional[EmphasisRuleAttrs] = None,
    figsize: Optional[Union[FIG_SIZE, Tuple[float, float]]] = None,
    xmin: Optional[Union[int, float]] = None,
    xmax: Optional[Union[int, float]] = None,
    ymin: Optional[Union[int, float]] = None,
    ymax: Optional[Union[int, float]] = None,
    show_legend: Optional[bool] = None,
    legend: Optional[LegendSettingAttrs] = None,
    show_grid: Optional[Union[SHOW_GRID, str, bool]] = None,
    show_colorbar: Optional[bool] = None,
    show_values: Optional[bool] = None,
    order: Optional[Union[HEATMAP_ORDER, str]] = None,
    aspect_ratio: Optional[Union[ASPECT_RATIO, str]] = None,
    subplots: Optional[bool] = None,
    max_cols: Optional[int] = None,
    sharex: Optional[bool] = None,
    sharey: Optional[bool] = None,
    style: Optional[Union[HeatmapStyleAttrs, List[Optional[HeatmapStyleAttrs]]]] = None,
    norm: Optional[Union[COLOR_NORM, str, List[Optional[str]]]] = None,
    vmin: Optional[Union[float, List[Optional[float]]]] = None,
    vmax: Optional[Union[float, List[Optional[float]]]] = None,
    vcenter: Optional[Union[float, List[Optional[float]]]] = None,
    value_format: Optional[Union[VALUE_FORMAT, str, List[Optional[str]]]] = None,
    xticks: Optional[
        Union[List[Union[int, float]], List[List[Union[int, float]]]]
    ] = None,
    xticklabels: Optional[Union[List[str], List[List[str]]]] = None,
    xtickrotate: Optional[Union[int, List[Optional[int]]]] = None,
    yticks: Optional[
        Union[List[Union[int, float]], List[List[Union[int, float]]]]
    ] = None,
    yticklabels: Optional[Union[List[str], List[List[str]]]] = None,
    ytickrotate: Optional[Union[int, List[Optional[int]]]] = None,
    xticks_format: Optional[Union[VALUE_FORMAT, DATE_FORMAT, str]] = None,
    yticks_format: Optional[Union[VALUE_FORMAT, DATE_FORMAT, str]] = None,
    colorbar: Optional[
        Union[ColorbarSettingAttrs, List[Optional[ColorbarSettingAttrs]]]
    ] = None,
    texts: Optional[
        Union[
            TextSettingAttrs,
            List[TextSettingAttrs],
            List[Union[TextSettingAttrs, List[TextSettingAttrs], None]],
        ]
    ] = None,
) -> DatachartFigure:
    """Creates the heatmap.

    A heatmap maps every cell of a 2-D matrix to a color, so structure in a
    grid of numbers (correlations, confusion matrices, feature-by-time tables)
    reads at a glance. Use it when both axes are categorical or gridded and
    the value is what matters; the color scale, colorbar, and cell value labels
    are all configurable.

    Examples:
        >>> from datachart.charts import Heatmap
        >>> figure = Heatmap(
        ...     data={
        ...         "x": ["a", "b", "c"],
        ...         "y": ["p", "q", "r"],
        ...         "z": [
        ...             [1, 2, 3],
        ...             [4, 5, 6],
        ...             [7, 8, 9],
        ...         ],
        ...     },
        ...     title="Basic Heatmap",
        ...     xlabel="X",
        ...     ylabel="Y"
        ... )

    Args:
        data: The labelled grid(s) for the heatmap(s): one `{x, y, z}` dict,
            or a list of them for multiple heatmaps/subplots. `z` is the 2-D
            matrix of cell values (rows along `y`, columns along `x`; `None`
            cells draw as no-data cells); `x` and `y` are optional tick labels for its
            columns and rows (any values, the indices by default). Numbers
            or dates too many to label apart keep every k-th label, the
            smallest k that clears them; names keep every label and warn. An
            explicit `xticks`/`xticklabels` (`yticks`/`yticklabels`)
            overrides them, and they and an explicit rotation keep every label
            as set. An optional `emphasis` grid aligned with `z`
            gives a cell its own role: "background" fades it to the theme's
            muted alpha, "highlight" outlines it, None leaves it unchanged.
        title: The title of the chart.
        description: Quieter text under the title, for the measure and
            unit, wrapped to the width the layout gives the plot; it takes
            the title's place when there is no title.
        caption: One quiet line at the foot of the figure, for the source
            and notes.
        xlabel: The x-axis label.
        ylabel: The y-axis label.
        subtitle: The subtitle(s) for individual charts.
        emphasis: Not supported: a heatmap has no series to mute or
            highlight; set per-cell roles through the `emphasis` grid of
            `data`. Passing a value raises `ValueError`.
        emphasis_rule: A rule that highlights the cells matching it and mutes the rest:
            `{"above": v}` or `{"below": v}` (strict), `{"between": (lo, hi)}`
            (inclusive), `{"top": n}` or `{"bottom": n}`, read against each cell's
            value; a missing cell never matches. A cell's role in the `emphasis` grid of
            `data` wins. The rule takes no `by`. See
            [`EmphasisRuleAttrs`][datachart.typings.EmphasisRuleAttrs].
        figsize: The size of the figure.
        xmin: The minimum x-axis value.
        xmax: The maximum x-axis value.
        ymin: The minimum y-axis value.
        ymax: The maximum y-axis value.
        show_legend: Whether to show the legend (not typical for heatmaps).
        legend: The per-figure legend setting: title, location, column count,
            alignment and `show_muted`; each field falls back to the theme. See
            [`LegendSettingAttrs`][datachart.typings.LegendSettingAttrs].
        show_grid: Which grid lines to show (e.g., "both", "x", "y");
            `False` draws none.
        show_colorbar: Whether to show the colorbar(s).
        show_values: Whether to write each cell's value in the cell. When the
            widest value does not fit a cell at the theme's font size, no value
            is written and a warning suggests a larger figure or a shorter
            `value_format`.
        order: Whether rows and columns keep the input order or are
            reordered so that similar ones sit together, one of
            [`HEATMAP_ORDER`][datachart.constants.HEATMAP_ORDER] (the input
            order by default). A clustered axis follows a hierarchical
            clustering (average linkage on Euclidean distance) of its rows or
            columns; the `x` and `y` labels, the `emphasis` grid, and
            `xticklabels` or `yticklabels` given without positions move with
            their cells. Each subplot's grid is ordered on its own. A
            clustered axis that the subplots share (`sharey` with clustered
            rows, `sharex` with clustered columns), has `xticks` or `yticks`
            positions, or has tick labels that are not one per cell, raises
            `ValueError`, since its names could not follow their cells.
        aspect_ratio: The aspect ratio of the axes ("auto" or "equal"). See
            [`ASPECT_RATIO`][datachart.constants.ASPECT_RATIO].
        subplots: Whether to create separate subplots for each heatmap.
        max_cols: Maximum number of columns in subplots (when subplots=True).
        sharex: Whether to share the x-axis in subplots.
        sharey: Whether to share the y-axis in subplots.
        style: Style configuration(s) for the heatmap(s).
        norm: Value normalization method(s). `"centered"` and `"twoslope"`
            hold `vcenter` in the middle of the theme's diverging colormap;
            see [`COLOR_NORM`][datachart.constants.COLOR_NORM].
        vmin: Minimum value(s) for normalization.
        vmax: Maximum value(s) for normalization.
        vcenter: The value(s) a centred normalization holds in the middle of
            the colormap (0 by default); ignored by every other norm.
        value_format: Format string(s) for cell values, with the value named `x`
            (e.g., `"{x:.1f}"`). See [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT].
            By default a value keeps three significant figures, so 12.3456
            prints as `12.3`.
        xticks: Custom x-axis tick positions.
        xticklabels: Custom x-axis tick labels.
        xtickrotate: Rotation angle for x-axis tick labels.
        yticks: Custom y-axis tick positions.
        yticklabels: Custom y-axis tick labels.
        ytickrotate: Rotation angle for y-axis tick labels.
        xticks_format: The x-axis tick label format: a
            [`DATE_FORMAT`][datachart.constants.DATE_FORMAT] member or `strftime`
            pattern on a datetime axis, else a
            [`VALUE_FORMAT`][datachart.constants.VALUE_FORMAT] member or `"{x:.1f}"`
            style string.
        yticks_format: The y-axis tick label format, as `xticks_format`.
        colorbar: The colorbar setting(s): label, location, tick format, and tick
            positions. See
            [`ColorbarSettingAttrs`][datachart.typings.ColorbarSettingAttrs].
        texts: Text annotation(s) to draw.

    Returns:
        The figure containing the heatmap.

    """
    params = dict(locals())
    return render("heatmap", params)
