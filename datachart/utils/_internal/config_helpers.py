import math
import warnings
from functools import lru_cache
from typing import Union, Tuple, Dict, List, Optional

import matplotlib.font_manager as font_manager
import matplotlib.pyplot as plt

from ...config import config, Config
from ...constants import (
    ARROW_STYLE,
    COLORBAR_LOCATION,
    LEGEND_LOCATION,
    ORIENTATION,
    TITLE_ALIGN,
)
from .colors import create_color_cycle
from .fonts import FACES, ensure_face, font_available
from .validate import validate_corner_radius, validate_title_alignment

# ================================================
# Helper Functions
# ================================================


def get_attr_value(
    attr: str, obj: dict, default: Union[Config, dict, bool, int, float, str, None]
):
    """Retrieves the value of the specified attribute from the given object.

    Args:
        attr: The name of the attribute.
        obj: The object.
        default: The default value to return if the attribute is not found.

    Returns:
        The value of the attribute, or the default value if the attribute is not found.

    """
    if isinstance(default, Config) or isinstance(default, dict):
        return obj.get(attr, default[attr])
    return obj.get(attr, default)


def create_config_dict(
    styles: Dict[str, str], attrs: List[Tuple[str, str]]
) -> Dict[str, str]:
    """Create a configuration dictionary based on the given styles and attributes.

    Args:
        styles: A dictionary containing the styles.
        attrs: A list of tuples representing the attributes.

    Returns:
        The configuration dictionary.

    """

    # Create a dictionary comprehension that maps each key to the attribute value
    return {
        key: get_attr_value(attr, styles, config)
        for key, attr in attrs
        if get_attr_value(attr, styles, config) is not None
    }


# ================================================
# Configuration Constructors
# ================================================


# -------------------------------------
# Subplot Configuration
# -------------------------------------


def get_subplot_config(
    split: bool, n_charts: int = 1, max_cols: int = 1
) -> Dict[str, int]:
    """Calculate the configuration for subplots in a figure.

    Args:
        split: Whether the charts draw one subplot each.
        n_charts: The number of charts.
        max_cols: The maximum number of columns.

    Returns:
        The configuration for subplots, including the number of rows (nrows) and
        the number of columns (ncols).
    """

    nrows = 1
    ncols = 1

    if split:
        if not isinstance(n_charts, int):
            raise TypeError("The number of charts is not an integer.")
        if n_charts <= 0:
            raise ValueError("The number of charts must be greater than 0.")
        if not isinstance(max_cols, int):
            raise TypeError("The maximum number of columns is not an integer.")
        if max_cols <= 0:
            raise ValueError("The maximum number of columns must be greater than 0.")
        # there are more subplots
        nrows = math.ceil(n_charts / max_cols)
        ncols = max_cols if n_charts >= max_cols else n_charts % max_cols

    return {"nrows": nrows, "ncols": ncols}


# -------------------------------------
# Text Style
# -------------------------------------


# missing names would make matplotlib warn, so the stack drops them first
_font_available = lru_cache(maxsize=None)(font_available)


def resolve_font_family(family: Union[str, None] = None) -> Union[str, List[str]]:
    """Resolve a generic font family into the theme's concrete font stack.

    Args:
        family: The font family; falls back to `font_general_family`.

    Returns:
        The theme's font stack (ending in the generic family as a fallback),
        or the family itself when the theme defines no stack for it.

    """

    family = family if family is not None else config.get("font_general_family")
    family = family or "sans-serif"
    if family in FACES and not ensure_face(family):
        # an unreachable face named directly falls back to the theme's family
        general = config.get("font_general_family")
        return resolve_font_family(general if general != family else "sans-serif")
    if family == "serif":
        stack = config.get("font_general_serif")
    elif family == "sans-serif":
        stack = config.get("font_general_sansserif")
    else:
        stack = None
    if stack:
        # drop fonts not installed here; they would only trigger findfont warnings
        stack = [
            name
            for name in stack
            if (name not in FACES or ensure_face(name)) and _font_available(name)
        ]
    return list(stack) + [family] if stack else family


def get_text_style(text_type: str = "") -> dict:
    """Get the text style.

    Args:
        text_type: The text type.

    Returns:
        The text style setting.

    """

    config_attrs = [
        ("fontsize", "font_{type}_size"),
        ("fontweight", "font_{type}_weight"),
        ("color", "font_{type}_color"),
        ("style", "font_{type}_style"),
        ("family", "font_{type}_family"),
    ]

    style = {
        key: config.get(
            attr.format(type=text_type),
            config.get(attr.format(type="general")),
        )
        for key, attr in config_attrs
    }
    style["family"] = resolve_font_family(style.get("family"))
    return style


def get_title_alignment() -> str:
    """How titles and subtitles align on the plot area, from the theme.

    Returns:
        A `TITLE_ALIGN` member; an unset key aligns left.

    Raises:
        ValueError: If the theme sets a value that is not a member.

    """

    return validate_title_alignment(config.get("font_title_alignment"))


def axes_title_position(alignment: str) -> dict:
    """The `set_title` arguments that place an axes title on its plot area.

    The title stays in the axes' main title, so `get_title()` reads it.

    Args:
        alignment: `"left"` or `"center"`.

    Returns:
        The horizontal position and alignment, in axes coordinates.

    """

    x = 0.0 if alignment == TITLE_ALIGN.LEFT else 0.5
    return {"x": x, "horizontalalignment": alignment}


# -------------------------------------
# Line Style
# -------------------------------------


def get_line_style(chart_style: dict) -> dict:
    """Get the line chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The line style setting.

    """

    config_attrs = [
        ("color", "plot_line_color"),
        ("alpha", "plot_line_alpha"),
        ("linewidth", "plot_line_width"),
        ("linestyle", "plot_line_style"),
        ("marker", "plot_line_marker"),
        ("drawstyle", "plot_line_drawstyle"),
        ("zorder", "plot_line_zorder"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Bar Style
# -------------------------------------


def get_bar_style(chart_style: dict, is_horizontal: bool = False) -> dict:
    """Get the bar chart style.

    Args:
        chart_style: The chart style dictionary.
        is_horizontal: Whether the bar is horizontal or not.

    Returns:
        The bar style setting.

    """

    config_attrs = [
        ("color", "plot_bar_color"),
        ("alpha", "plot_bar_alpha"),
        ("height" if is_horizontal else "width", "plot_bar_width"),
        ("hatch", "plot_bar_hatch"),
        ("linewidth", "plot_bar_edge_width"),
        ("edgecolor", "plot_bar_edge_color"),
        ("ecolor", "plot_bar_error_color"),
        ("zorder", "plot_bar_zorder"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_lollipop_style(chart_style: dict) -> dict:
    """Get the lollipop mark style: the stem width and the dot's size and edge.

    The stem and dot take their color and alpha from the bar style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The lollipop style setting.

    """

    config_attrs = [
        ("stem_width", "plot_bar_stem_width"),
        ("dot_size", "plot_bar_dot_size"),
        ("dot_edge_width", "plot_bar_dot_edge_width"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_corner_radius(chart_style: dict, key: str) -> float:
    """The corner radius a mark style asks for, in points.

    Args:
        chart_style: The chart style dictionary.
        key: The theme key holding the radius.

    Returns:
        The radius; 0 when the key is unset or None.

    Raises:
        ValueError: If the radius is negative or not a number.

    """

    return validate_corner_radius(chart_style.get(key, config.get(key)), key)


# -------------------------------------
# Gantt Style
# -------------------------------------


def get_gantt_style(chart_style: dict) -> dict:
    """Get the gantt chart style.

    The task bars reuse the bar color, alpha, edge, hatch and zorder with the
    gantt's own height; the other keys style the progress bar, dependency
    arrows, today line, group summary bars and milestones.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The gantt style setting.

    """

    config_attrs = [
        ("color", "plot_bar_color"),
        ("alpha", "plot_bar_alpha"),
        ("height", "plot_gantt_bar_height"),
        ("hatch", "plot_bar_hatch"),
        ("linewidth", "plot_bar_edge_width"),
        ("edgecolor", "plot_bar_edge_color"),
        ("zorder", "plot_bar_zorder"),
        ("progress_color", "plot_gantt_progress_color"),
        ("progress_alpha", "plot_gantt_progress_alpha"),
        ("progress_height", "plot_gantt_progress_height"),
        ("dependency_color", "plot_gantt_dependency_color"),
        ("dependency_width", "plot_gantt_dependency_width"),
        ("dependency_style", "plot_gantt_dependency_style"),
        ("dependency_zorder", "plot_gantt_dependency_zorder"),
        ("dependency_entry", "plot_gantt_dependency_entry"),
        ("summary_height", "plot_gantt_summary_height"),
        ("summary_color", "plot_gantt_summary_color"),
        ("group_gap", "plot_gantt_group_gap"),
        ("milestone_marker", "plot_gantt_milestone_marker"),
        ("milestone_size", "plot_gantt_milestone_size"),
        ("today_color", "plot_gantt_today_color"),
        ("today_style", "plot_gantt_today_style"),
        ("today_width", "plot_gantt_today_width"),
        ("today_alpha", "plot_gantt_today_alpha"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_dumbbell_style(chart_style: dict) -> dict:
    """Get the dumbbell chart style.

    The dots take matplotlib scatter keys, one color and marker per endpoint;
    the `connector_*` keys style the line between them and the `arrow_*` keys
    the optional direction arrow beside it.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The dumbbell style setting.

    """

    config_attrs = [
        ("start_color", "plot_dumbbell_start_color"),
        ("end_color", "plot_dumbbell_end_color"),
        ("alpha", "plot_dumbbell_alpha"),
        ("s", "plot_dumbbell_size"),
        ("start_marker", "plot_dumbbell_start_marker"),
        ("end_marker", "plot_dumbbell_end_marker"),
        ("linewidths", "plot_dumbbell_edge_width"),
        ("edgecolors", "plot_dumbbell_edge_color"),
        ("zorder", "plot_dumbbell_zorder"),
        ("connector_color", "plot_dumbbell_connector_color"),
        ("connector_width", "plot_dumbbell_connector_width"),
        ("connector_style", "plot_dumbbell_connector_style"),
        ("connector_zorder", "plot_dumbbell_connector_zorder"),
        ("arrow_color", "plot_dumbbell_arrow_color"),
        ("arrow_width", "plot_dumbbell_arrow_width"),
        ("arrow_style", "plot_dumbbell_arrow_style"),
        ("arrow_gap", "plot_dumbbell_arrow_gap"),
        ("grid_minor", "plot_dumbbell_grid_minor"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_dumbbell_error_style(chart_style: dict) -> dict:
    """Get the dumbbell error bar style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The dumbbell error bar setting; without `ecolor` when the color follows
        the endpoint (ADR 0105).

    """

    config_attrs = [
        ("ecolor", "plot_dumbbell_error_color"),
        ("elinewidth", "plot_dumbbell_error_width"),
        ("capsize", "plot_dumbbell_error_capsize"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_forest_style(chart_style: dict) -> dict:
    """Get the forest chart style (ADR 0092).

    The estimates take matplotlib scatter keys; an unset edge falls back to
    the scatter's. The `interval_*` and `cap_size` keys style the intervals,
    the rest the group blocks and the value column.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The forest style setting.

    """

    config_attrs = [
        ("color", "plot_forest_color"),
        ("alpha", "plot_forest_alpha"),
        ("s", "plot_forest_size"),
        ("marker", "plot_forest_marker"),
        ("linewidths", "plot_forest_edge_width"),
        ("edgecolors", "plot_forest_edge_color"),
        ("zorder", "plot_forest_zorder"),
        ("interval_color", "plot_forest_interval_color"),
        ("interval_width", "plot_forest_interval_width"),
        ("cap_size", "plot_forest_cap_size"),
        ("header_weight", "plot_forest_header_weight"),
        ("indent", "plot_forest_indent"),
        ("rule_color", "plot_forest_rule_color"),
        ("rule_width", "plot_forest_rule_width"),
        ("value_gap", "plot_forest_value_gap"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    # an unset edge reads like the scatter marks
    for key, fallback in (
        ("linewidths", "plot_scatter_edge_width"),
        ("edgecolors", "plot_scatter_edge_color"),
    ):
        if style.get(key) is None:
            style[key] = config.get(fallback)
    return style


def get_critical_difference_style(chart_style: dict) -> dict:
    """Get the critical difference diagram style (ADR 0103).

    Every color comes back concrete: an unset one follows the theme's
    spines, text, first series color, or ground.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The critical difference style setting.

    """

    config_attrs = [
        ("axis_color", "plot_cd_axis_color"),
        ("axis_width", "plot_cd_axis_width"),
        ("tick_length", "plot_cd_tick_length"),
        ("name_size", "plot_cd_name_size"),
        ("name_color", "plot_cd_name_color"),
        ("line_color", "plot_cd_line_color"),
        ("line_width", "plot_cd_line_width"),
        ("group_color", "plot_cd_group_color"),
        ("group_width", "plot_cd_group_width"),
        ("dot_size", "plot_cd_dot_size"),
        ("dot_edge_color", "plot_cd_dot_edge_color"),
        ("dot_edge_width", "plot_cd_dot_edge_width"),
        ("distance_color", "plot_cd_distance_color"),
        ("distance_width", "plot_cd_distance_width"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    text = get_text_style("general")
    axis = style.get("axis_color") or config.get("axes_spines_color") or text["color"]
    style["axis_color"] = axis
    style.setdefault("name_size", text["fontsize"])
    style.setdefault("name_color", text["color"])
    style.setdefault("line_color", axis)
    style.setdefault("distance_color", axis)
    if "group_color" not in style:
        cycle = create_color_cycle(config["color_general_multiple"], 1)
        style["group_color"] = cycle[0]["color"]
    style.setdefault("dot_edge_color", config.get("figure_facecolor") or "#FFFFFF")

    # the rank axis takes the theme's tick label and axis title sizes
    style["tick_size"] = config.get("axes_ticks_label_size") or text["fontsize"]
    style["title_size"] = get_text_style("xlabel")["fontsize"]
    return style


# -------------------------------------
# Value Label Style
# -------------------------------------


def get_value_label_style(chart_style: dict) -> dict:
    """Get the value label style shared by every chart that prints values.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The value label style setting: `fontsize`, `color`, `padding`, and
        `halo_width`.

    """

    config_attrs = [
        ("fontsize", "plot_value_fontsize"),
        ("color", "plot_value_color"),
        ("padding", "plot_value_padding"),
        ("halo_width", "plot_value_halo_width"),
        ("tab", "plot_value_tab"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Hist Style
# -------------------------------------


def get_hist_style(chart_style: dict) -> dict:
    """Get the histogram chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The histogram style setting.

    """

    config_attrs = [
        ("color", "plot_hist_color"),
        ("alpha", "plot_hist_alpha"),
        ("fill", "plot_hist_fill"),
        ("hatch", "plot_hist_hatch"),
        ("zorder", "plot_hist_zorder"),
        ("histtype", "plot_hist_type"),
        ("align", "plot_hist_align"),
        ("linewidth", "plot_hist_edge_width"),
        ("edgecolor", "plot_hist_edge_color"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Area Style
# -------------------------------------


def get_area_style(chart_style: dict) -> dict:
    """Get the area chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The area style setting.

    """

    config_attrs = [
        ("alpha", "plot_area_alpha"),
        ("color", "plot_area_color"),
        ("linewidth", "plot_area_linewidth"),
        ("hatch", "plot_area_hatch"),
        ("zorder", "plot_area_zorder"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Sketch Halo
# -------------------------------------


def get_sketch_halo(chart_style: dict):
    """The extra width of the white halo stroked around a series line.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The width in points added to the line width, or None when off.

    """

    halo = get_attr_value("plot_sketch_halo_width", chart_style, config)
    return halo if halo else None


def get_ink_stroke(chart_style: dict) -> Optional[dict]:
    """The ink stroke parameters of a series line (ADR 0048).

    Args:
        chart_style: The chart style dictionary.

    Returns:
        A copy of the `InkStroke` keyword arguments, or None when off.

    """

    stroke = get_attr_value("plot_ink_stroke", chart_style, config)
    return dict(stroke) if stroke else None


def get_etch(chart_style: dict) -> Optional[dict]:
    """The etch parameters of a chart's hatched fills (ADR 0048).

    Args:
        chart_style: The chart style dictionary.

    Returns:
        A copy of the `Etch` keyword arguments, or None when off.

    """

    etch = get_attr_value("plot_etch", chart_style, config)
    return dict(etch) if etch else None


def get_value_etch(chart_style: dict) -> Optional[list]:
    """The `(wash, hatch)` steps a value scale draws in (ADR 0048).

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The steps, lightest first, or None when off.

    """

    steps = get_attr_value("plot_value_etch", chart_style, config)
    if not steps:
        return None
    return list(zip(steps["washes"], steps["hatches"]))


# -------------------------------------
# Stacked Area Style
# -------------------------------------


def get_stackedarea_style(chart_style: dict) -> dict:
    """Get the stacked area chart style.

    The fill reuses the area color, hatch and zorder with the stack's own
    alpha and edge stroke; `outline` says whether the line style draws each
    band's top edge.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The stacked area style setting.

    """

    config_attrs = [
        ("alpha", "plot_stackedarea_alpha"),
        ("color", "plot_area_color"),
        ("hatch", "plot_area_hatch"),
        ("zorder", "plot_area_zorder"),
        ("edgecolor", "plot_stackedarea_edge_color"),
        ("linewidth", "plot_stackedarea_edge_width"),
        ("outline", "plot_stackedarea_outline"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Sankey Style
# -------------------------------------


def get_sankey_style(chart_style: dict) -> dict:
    """Get the Sankey chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The Sankey style setting.

    """

    config_attrs = [
        ("node_width", "plot_sankey_node_width"),
        ("node_pad", "plot_sankey_node_pad"),
        ("edgecolor", "plot_sankey_node_edge_color"),
        ("linewidth", "plot_sankey_node_edge_width"),
        ("link_color", "plot_sankey_link_color"),
        ("link_alpha", "plot_sankey_link_alpha"),
        ("halo_width", "plot_sankey_label_halo_width"),
        ("node_fill", "plot_sankey_node_fill"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Treemap Style
# -------------------------------------


def get_treemap_style(chart_style: dict) -> dict:
    """Get the treemap style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The treemap style setting.

    """

    config_attrs = [
        ("edgecolor", "plot_treemap_edge_color"),
        ("linewidth", "plot_treemap_edge_width"),
        ("group_linewidth", "plot_treemap_group_edge_width"),
        ("group_pad", "plot_treemap_group_pad"),
        ("level_shade", "plot_treemap_level_shade"),
        ("level_font_scale", "plot_treemap_level_font_scale"),
        ("min_fontsize", "plot_treemap_min_fontsize"),
        ("highlight_linewidth", "plot_treemap_highlight_edge_width"),
        ("halo_width", "plot_treemap_label_halo_width"),
        ("etch_density", "plot_treemap_etch_density"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Network Style
# -------------------------------------


def get_network_style(chart_style: dict) -> dict:
    """Get the network chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The network style setting.

    """

    config_attrs = [
        ("node_color", "plot_network_node_color"),
        ("node_alpha", "plot_network_node_alpha"),
        ("node_marker", "plot_network_node_marker"),
        ("node_size", "plot_network_node_size"),
        ("node_size_min", "plot_network_node_size_min"),
        ("node_size_max", "plot_network_node_size_max"),
        ("edgecolor", "plot_network_node_edge_color"),
        ("linewidth", "plot_network_node_edge_width"),
        ("edge_style", "plot_network_edge_style"),
        ("edge_curve", "plot_network_edge_curve"),
        ("edge_color", "plot_network_edge_color"),
        ("edge_alpha", "plot_network_edge_alpha"),
        ("edge_width_min", "plot_network_edge_width_min"),
        ("edge_width_max", "plot_network_edge_width_max"),
        ("highlight_linewidth", "plot_network_highlight_edge_width"),
        ("halo_width", "plot_network_label_halo_width"),
        ("label_family", "plot_network_label_family"),
        ("group_alpha", "plot_network_group_alpha"),
        ("group_linestyle", "plot_network_group_linestyle"),
        ("edge_ink_stroke", "plot_network_edge_ink_stroke"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Bump Style
# -------------------------------------


def get_bump_style(chart_style: dict) -> dict:
    """Get the bump chart style.

    The line reuses the line color, alpha, style and zorder with the bump's
    own width and markers; `label_padding` is the end label gap in points.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The bump style setting.

    """

    config_attrs = [
        ("color", "plot_line_color"),
        ("alpha", "plot_line_alpha"),
        ("linestyle", "plot_line_style"),
        ("zorder", "plot_line_zorder"),
        ("linewidth", "plot_bump_line_width"),
        ("marker", "plot_bump_marker"),
        ("markersize", "plot_bump_marker_size"),
        ("label_padding", "plot_bump_label_padding"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Grid Style
# -------------------------------------


def get_grid_style(chart_style: dict) -> dict:
    """Get the grid chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The grid style setting.

    """

    config_attrs = [
        ("alpha", "plot_grid_alpha"),
        ("color", "plot_grid_color"),
        ("linewidth", "plot_grid_linewidth"),
        ("linestyle", "plot_grid_linestyle"),
        ("zorder", "plot_grid_zorder"),
    ]
    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Vertical Line Style
# -------------------------------------


def get_vline_style(vline_style: dict) -> dict:
    """Get the vertical line chart style.

    Args:
        vline_style: The vertical line style dictionary.

    Returns:
        The vertical line style setting.

    """

    config_attrs = [
        ("color", "plot_vline_color"),
        ("linestyle", "plot_vline_style"),
        ("linewidth", "plot_vline_width"),
        ("alpha", "plot_vline_alpha"),
    ]

    return create_config_dict(vline_style, config_attrs)


# -------------------------------------
# Horizontal Line Style
# -------------------------------------


def get_hline_style(hline_style: dict) -> dict:
    """Get the horizontal line chart style.

    Args:
        hline_style: The horizontal line style dictionary.

    Returns:
        The horizontal line style setting.

    """

    config_attrs = [
        ("color", "plot_hline_color"),
        ("linestyle", "plot_hline_style"),
        ("linewidth", "plot_hline_width"),
        ("alpha", "plot_hline_alpha"),
    ]

    return create_config_dict(hline_style, config_attrs)


# -------------------------------------
# Diagonal Line Style
# -------------------------------------


def get_dline_style(dline_style: dict) -> dict:
    """Get the diagonal line chart style.

    Args:
        dline_style: The diagonal line style dictionary.

    Returns:
        The diagonal line style setting.

    """

    config_attrs = [
        ("color", "plot_dline_color"),
        ("linestyle", "plot_dline_style"),
        ("linewidth", "plot_dline_width"),
        ("alpha", "plot_dline_alpha"),
    ]

    return create_config_dict(dline_style, config_attrs)


# -------------------------------------
# Pairwise Bracket Style
# -------------------------------------


def get_bracket_style(bracket_style: dict) -> dict:
    """Get the pairwise comparison bracket line style.

    Args:
        bracket_style: The bracket style dictionary.

    Returns:
        The bracket line style setting.

    """

    config_attrs = [
        ("color", "plot_bracket_color"),
        ("linewidth", "plot_bracket_width"),
        ("alpha", "plot_bracket_alpha"),
    ]

    return create_config_dict(bracket_style, config_attrs)


def get_bracket_tick(bracket_style: dict) -> float:
    """Get the length of a bracket's end ticks, in points.

    Args:
        bracket_style: The bracket style dictionary.

    Returns:
        The tick length in points.

    """

    return get_attr_value("plot_bracket_tick", bracket_style, config)


# -------------------------------------
# Vertical Band Style
# -------------------------------------


def get_vspan_style(vspan_style: dict) -> dict:
    """Get the vertical reference band style.

    Args:
        vspan_style: The vertical band style dictionary.

    Returns:
        The vertical band style setting.

    """

    config_attrs = [
        ("facecolor", "plot_vspan_color"),
        ("alpha", "plot_vspan_alpha"),
        ("hatch", "plot_vspan_hatch"),
        ("edgecolor", "plot_vspan_edge_color"),
        ("linewidth", "plot_vspan_edge_width"),
        ("zorder", "plot_vspan_zorder"),
    ]

    return create_config_dict(vspan_style, config_attrs)


# -------------------------------------
# Horizontal Band Style
# -------------------------------------


def get_hspan_style(hspan_style: dict) -> dict:
    """Get the horizontal reference band style.

    Args:
        hspan_style: The horizontal band style dictionary.

    Returns:
        The horizontal band style setting.

    """

    config_attrs = [
        ("facecolor", "plot_hspan_color"),
        ("alpha", "plot_hspan_alpha"),
        ("hatch", "plot_hspan_hatch"),
        ("edgecolor", "plot_hspan_edge_color"),
        ("linewidth", "plot_hspan_edge_width"),
        ("zorder", "plot_hspan_zorder"),
    ]

    return create_config_dict(hspan_style, config_attrs)


# -------------------------------------
# Text Annotation Style
# -------------------------------------


# each connector look expands to (arrow style, curvature, text-side gap in points)
TEXT_ARROW_TEXT_GAP = 6.0
ARROW_STYLE_PRESETS = {
    ARROW_STYLE.CURVE: ("-", 0.2, TEXT_ARROW_TEXT_GAP),
    ARROW_STYLE.CURVE_ARROW: ("->", 0.2, TEXT_ARROW_TEXT_GAP),
    ARROW_STYLE.STRAIGHT: ("-", 0.0, TEXT_ARROW_TEXT_GAP),
    ARROW_STYLE.TOUCHING: ("-", 0.0, 0.0),
    ARROW_STYLE.ARROW: ("->", 0.0, TEXT_ARROW_TEXT_GAP),
}
# the connector always stops short of the target point (points)
TEXT_ARROW_TARGET_GAP = 5.0


def get_plot_text_style(text_style: dict) -> dict:
    """Get the text annotation font style.

    Args:
        text_style: The text style dictionary.

    Returns:
        The text font style setting, as `ax.annotate` keyword arguments.

    """

    config_attrs = [
        ("fontsize", "plot_text_size"),
        ("fontweight", "plot_text_weight"),
        ("color", "plot_text_color"),
        ("ha", "plot_text_halign"),
        ("va", "plot_text_valign"),
        ("alpha", "plot_text_alpha"),
    ]

    style = create_config_dict(text_style, config_attrs)
    if "color" not in style:
        style["color"] = config.get("font_general_color")
    style["family"] = resolve_font_family()
    return style


def get_plot_text_box_style(text_style: dict) -> Union[dict, None]:
    """Get the text annotation background box style.

    Args:
        text_style: The text style dictionary.

    Returns:
        The box style setting for the annotation `bbox`, or `None` when the
        box is hidden.

    """

    visible = get_attr_value("plot_text_box_visible", text_style, config)
    if not visible:
        return None

    config_attrs = [
        ("boxstyle", "plot_text_box_style"),
        ("facecolor", "plot_text_box_facecolor"),
        ("edgecolor", "plot_text_box_edgecolor"),
        ("linewidth", "plot_text_box_edge_width"),
        ("alpha", "plot_text_box_alpha"),
    ]

    return create_config_dict(text_style, config_attrs)


def get_plot_text_arrow_style(text_style: dict) -> dict:
    """Get the text annotation connector style.

    The `plot_text_arrow_style` look (see `ARROW_STYLE`) expands to the arrow
    style, curvature, and text-side gap; individual `plot_text_arrow_*` keys
    override single properties. A raw matplotlib arrow style passes through.

    The curvature is returned as `curve` with a `curve_pinned` flag rather
    than a finished `connectionstyle`: for a curved look left on its default,
    the panel picks the bow side and depth against the data at draw time,
    while an explicit `plot_text_arrow_curve` pins the bow exactly.

    Args:
        text_style: The text style dictionary.

    Returns:
        The connector style setting; `curve`/`curve_pinned` plus annotation
        `arrowprops` entries.

    """

    look = get_attr_value("plot_text_arrow_style", text_style, config)
    arrowstyle, curve, text_gap = ARROW_STYLE_PRESETS.get(
        look, (look, 0.0, TEXT_ARROW_TEXT_GAP)
    )
    curve_override = get_attr_value("plot_text_arrow_curve", text_style, config)
    pinned = curve_override is not None
    if pinned:
        curve = curve_override

    return {
        "arrowstyle": arrowstyle,
        "curve": curve,
        "curve_pinned": pinned,
        "color": get_attr_value("plot_text_arrow_color", text_style, config),
        "linewidth": get_attr_value("plot_text_arrow_width", text_style, config),
        "shrinkA": text_gap,
        "shrinkB": TEXT_ARROW_TARGET_GAP,
    }


# -------------------------------------
# Heatmap Style
# -------------------------------------


def get_heatmap_style(
    heatmap_style: dict, prefix: str = "plot_heatmap", diverging: bool = False
) -> dict:
    """Get the heatmap style.

    The calendar heatmap reads the same keys under its own prefix; its `None`
    colormap derives from the heatmap colormap (ADR 0044). `diverging` says
    the chart draws under a centred norm, which takes the diverging colormap.

    Args:
        heatmap_style: The heatmap style dictionary.
        prefix: The style key prefix of the chart reading the style.
        diverging: Whether the chart's norm is a centred one.

    Returns:
        The heatmap style setting.

    """

    style = create_config_dict(heatmap_style, [("alpha", f"{prefix}_alpha")])
    style["cmap"] = get_heatmap_cmap(heatmap_style, prefix, diverging)
    return style


def get_heatmap_cmap(heatmap_style: dict, prefix: str, diverging: bool):
    """The colormap a heatmap draws its cells in.

    Under a centred norm the theme's diverging colormap replaces its
    sequential one, but a colormap named in the chart's own style still wins
    (ADR 0056); a config with no diverging map left falls back to the
    sequential one rather than drawing without a colormap. A `None` key under
    the calendar prefix derives from the heatmap key, as the sequential pair
    does (ADR 0044).

    Args:
        heatmap_style: The heatmap style dictionary.
        prefix: The style key prefix of the chart reading the style.
        diverging: Whether the chart's norm is a centred one.

    Returns:
        The colormap name, colors, or instance; None when none is set.

    """

    def first_set(keys, chart_only=False):
        """The first key holding a colormap; `chart_only` skips the theme."""
        for key in keys:
            value = (
                heatmap_style.get(key)
                if chart_only
                else get_attr_value(key, heatmap_style, config)
            )
            if value is not None:
                return value
        return None

    sequential = [f"{prefix}_cmap", "plot_heatmap_cmap"]
    if diverging:
        diverging_keys = [f"{prefix}_cmap_diverging", "plot_heatmap_cmap_diverging"]
        return (
            first_set(sequential, chart_only=True)
            or first_set(diverging_keys)
            or first_set(sequential)
        )
    return first_set(sequential)


def get_heatmap_font_style(heatmap_style: dict, prefix: str = "plot_heatmap") -> dict:
    """Get the heatmap font style.

    Args:
        heatmap_style: The heatmap font style dictionary.
        prefix: The style key prefix of the chart reading the style.

    Returns:
        The heatmap font style setting.

    """

    config_attrs = [
        ("size", f"{prefix}_font_size"),
        ("color", f"{prefix}_font_color"),
        ("style", f"{prefix}_font_style"),
        ("weight", f"{prefix}_font_weight"),
    ]

    style = create_config_dict(heatmap_style, config_attrs)
    style["family"] = resolve_font_family()
    return style


def get_heatmap_edge_style(heatmap_style: dict, prefix: str = "plot_heatmap") -> dict:
    """Get the style of the borders drawn between heatmap cells.

    Args:
        heatmap_style: The heatmap style dictionary.
        prefix: The style key prefix of the chart reading the style.

    Returns:
        The cell border style setting.

    """

    config_attrs = [
        ("linewidth", f"{prefix}_edge_width"),
        ("color", f"{prefix}_edge_color"),
    ]

    return create_config_dict(heatmap_style, config_attrs)


def get_heatmap_missing_style(heatmap_style: dict) -> dict:
    """Get the style of the cells a heatmap draws for missing values.

    Always read under the heatmap prefix: the calendar heatmap draws no
    missing cells. An empty hatch counts as none.

    Args:
        heatmap_style: The heatmap style dictionary.

    Returns:
        The missing-cell style setting; a key set to `None` is left out.

    """

    config_attrs = [
        ("color", "plot_heatmap_missing_color"),
        ("hatch", "plot_heatmap_missing_hatch"),
    ]

    style = create_config_dict(heatmap_style, config_attrs)
    if not style.get("hatch"):
        style.pop("hatch", None)
    return style


def get_calendar_month_line_style(calendar_style: dict) -> dict:
    """Get the style of the separators drawn between the months of a calendar heatmap.

    A `None` color derives from the heatmap frame color (ADR 0044).

    Args:
        calendar_style: The calendar heatmap style dictionary.

    Returns:
        The month separator style setting.

    """

    config_attrs = [
        ("linewidth", "plot_calendar_heatmap_month_line_width"),
        ("color", "plot_calendar_heatmap_month_line_color"),
    ]

    style = create_config_dict(calendar_style, config_attrs)
    # the theme's heatmap frame color is its line color for rasters
    style.setdefault(
        "color", get_attr_value("plot_heatmap_frame_color", calendar_style, config)
    )
    return style


# -------------------------------------
# Contour Style
# -------------------------------------

# inline level labels sit this much below the general font size
CONTOUR_LABEL_SIZE_STEP = 2


def get_contour_style(chart_style: dict) -> dict:
    """Get the contour chart style.

    The `cmap` falls back to the heatmap colormap and the `linewidths` to the
    line chart width when the contour keys leave them unset.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The contour style setting.

    """

    config_attrs = [
        ("color", "plot_contour_color"),
        ("cmap", "plot_contour_cmap"),
        ("linewidths", "plot_contour_line_width"),
        ("linestyles", "plot_contour_line_style"),
        ("alpha", "plot_contour_alpha"),
        ("zorder", "plot_contour_zorder"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    style.setdefault("cmap", get_attr_value("plot_heatmap_cmap", chart_style, config))
    style.setdefault(
        "linewidths", get_attr_value("plot_line_width", chart_style, config)
    )
    return style


def get_contour_label_style(chart_style: dict) -> dict:
    """Get the style of the inline contour level labels.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The label style setting; `colors` is absent when the labels follow
        the line color.

    """

    config_attrs = [
        ("fontsize", "plot_contour_label_font_size"),
        ("colors", "plot_contour_label_font_color"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    style.setdefault("fontsize", config["font_general_size"] - CONTOUR_LABEL_SIZE_STEP)
    return style


# -------------------------------------
# Hexbin Style
# -------------------------------------


def get_hexbin_style(chart_style: dict) -> dict:
    """Get the hexbin chart style.

    The `cmap` falls back to the heatmap colormap when the hexbin key leaves
    it unset.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The hexbin style setting.

    """

    config_attrs = [
        ("cmap", "plot_hexbin_cmap"),
        ("alpha", "plot_hexbin_alpha"),
        ("linewidths", "plot_hexbin_edge_width"),
        ("edgecolors", "plot_hexbin_edge_color"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    style.setdefault("cmap", get_attr_value("plot_heatmap_cmap", chart_style, config))
    return style


# -------------------------------------
# Image Style
# -------------------------------------


def get_image_style(chart_style: dict) -> dict:
    """Get the image chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The image style setting, keyed as `imshow` takes it.

    """

    config_attrs = [
        ("alpha", "plot_image_alpha"),
        ("cmap", "plot_image_cmap"),
        ("interpolation", "plot_image_interpolation"),
        ("aspect", "plot_image_aspect"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Basemap Style
# -------------------------------------


def get_basemap_style(chart_style: dict) -> dict:
    """Get the basemap chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The style of each feature: a line feature keyed as `LineCollection`
        takes it, a filled one as `PathPatch` does; the countries add the
        `highlight` face and its outline's `edge_color` and `edge_width`.

    """

    config_attrs = {
        "coastline": [
            ("colors", "plot_basemap_coastline_color"),
            ("linewidths", "plot_basemap_coastline_width"),
        ],
        "borders": [
            ("colors", "plot_basemap_border_color"),
            ("linewidths", "plot_basemap_border_width"),
            ("linestyles", "plot_basemap_border_style"),
        ],
        "land": [("facecolor", "plot_basemap_land_color")],
        "countries": [
            ("facecolor", "plot_basemap_land_color"),
            ("highlight", "plot_basemap_highlight_color"),
            ("edge_color", "plot_basemap_highlight_edge_color"),
            ("edge_width", "plot_basemap_highlight_edge_width"),
        ],
        "lakes": [("facecolor", "plot_basemap_lake_color")],
        "rivers": [
            ("colors", "plot_basemap_river_color"),
            ("linewidths", "plot_basemap_river_width"),
        ],
        "roads": [
            ("colors", "plot_basemap_road_color"),
            ("linewidths", "plot_basemap_road_width"),
        ],
    }

    return {
        feature: create_config_dict(chart_style, attrs)
        for feature, attrs in config_attrs.items()
    }


# -------------------------------------
# Scatter Style
# -------------------------------------


def get_scatter_style(chart_style: dict) -> dict:
    """Get the scatter chart style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The scatter style setting.

    """

    config_attrs = [
        ("c", "plot_scatter_color"),
        ("alpha", "plot_scatter_alpha"),
        ("s", "plot_scatter_size"),
        ("marker", "plot_scatter_marker"),
        ("zorder", "plot_scatter_zorder"),
        ("linewidths", "plot_scatter_edge_width"),
        ("edgecolors", "plot_scatter_edge_color"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_scatter_error_style(chart_style: dict) -> dict:
    """Get the scatter error bar style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The scatter error bar setting; without `ecolor` when the color follows
        the point (ADR 0057).

    """

    config_attrs = [
        ("ecolor", "plot_scatter_error_color"),
        ("elinewidth", "plot_scatter_error_width"),
        ("capsize", "plot_scatter_error_capsize"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_swarm_style(chart_style: dict) -> dict:
    """Get the swarm plot style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The swarm style setting.

    """

    config_attrs = [
        ("c", "plot_swarm_color"),
        ("alpha", "plot_swarm_alpha"),
        ("s", "plot_swarm_size"),
        ("marker", "plot_swarm_marker"),
        ("zorder", "plot_swarm_zorder"),
        ("linewidths", "plot_swarm_edge_width"),
        ("edgecolors", "plot_swarm_edge_color"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Regression Style
# -------------------------------------


def get_regression_style(chart_style: dict) -> dict:
    """Get the regression line style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The regression line style setting.

    """

    config_attrs = [
        ("color", "plot_regression_color"),
        ("alpha", "plot_regression_alpha"),
        ("linewidth", "plot_regression_width"),
        ("linestyle", "plot_regression_style"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_kde_style(chart_style: dict) -> dict:
    """Get the scatter matrix density curve style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The curve `linewidth` and the `alpha` of the fill beneath it.

    """

    return {
        "linewidth": get_attr_value(
            "plot_scatter_matrix_kde_width", chart_style, config
        ),
        "alpha": get_attr_value("plot_scatter_matrix_kde_alpha", chart_style, config),
    }


def get_scatter_matrix_style(chart_style: dict) -> dict:
    """Get the scatter matrix additions, in the families of the cells they style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The `regression`, `correlation` and `diagonal` style dictionaries,
        keyed as the regression, plot text and histogram attributes.

    """

    def pick(pairs):
        return {key: get_attr_value(attr, chart_style, config) for key, attr in pairs}

    return {
        "regression": pick(
            [
                ("plot_regression_color", "plot_scatter_matrix_regression_color"),
                ("plot_regression_width", "plot_scatter_matrix_regression_width"),
                ("plot_regression_style", "plot_scatter_matrix_regression_style"),
            ]
        ),
        "correlation": pick(
            [
                ("plot_text_size", "plot_scatter_matrix_correlation_size"),
                ("plot_text_weight", "plot_scatter_matrix_correlation_weight"),
            ]
        ),
        "diagonal": pick([("plot_hist_alpha", "plot_scatter_matrix_diagonal_alpha")]),
    }


# -------------------------------------
# Box Plot Style
# -------------------------------------


def get_box_style(chart_style: dict) -> dict:
    """Get the box plot style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The box plot style setting.

    """

    config_attrs = [
        ("facecolor", "plot_box_color"),
        ("alpha", "plot_box_alpha"),
        ("linewidth", "plot_box_linewidth"),
        ("edgecolor", "plot_box_edgecolor"),
        ("hatch", "plot_box_hatch"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_box_outlier_style(chart_style: dict) -> dict:
    """Get the box plot outlier style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The outlier style setting.

    """

    config_attrs = [
        ("marker", "plot_box_outlier_marker"),
        ("markersize", "plot_box_outlier_size"),
        ("markerfacecolor", "plot_box_outlier_color"),
        ("markeredgecolor", "plot_box_outlier_edge_color"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_box_median_style(chart_style: dict) -> dict:
    """Get the box plot median line style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The median line style setting.

    """

    config_attrs = [
        ("color", "plot_box_median_color"),
        ("linewidth", "plot_box_median_linewidth"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_box_whisker_style(chart_style: dict) -> dict:
    """Get the box plot whisker style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The whisker style setting.

    """

    config_attrs = [
        ("color", "plot_box_whisker_color"),
        ("linewidth", "plot_box_whisker_linewidth"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_box_cap_style(chart_style: dict) -> dict:
    """Get the box plot cap style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The cap style setting.

    """

    config_attrs = [
        ("color", "plot_box_cap_color"),
        ("linewidth", "plot_box_cap_linewidth"),
    ]

    return create_config_dict(chart_style, config_attrs)


# -------------------------------------
# Violin Plot Style
# -------------------------------------


def get_violin_style(chart_style: dict) -> dict:
    """Get the violin body style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The violin body style setting.

    """

    config_attrs = [
        ("facecolor", "plot_violin_color"),
        ("alpha", "plot_violin_alpha"),
        ("linewidth", "plot_violin_linewidth"),
        ("edgecolor", "plot_violin_edgecolor"),
        ("width", "plot_violin_width"),
        ("hatch", "plot_violin_hatch"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_violin_inner_style(chart_style: dict) -> dict:
    """Get the violin inner marks style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The inner marks style setting; `color` falls back to the font color.

    """

    config_attrs = [
        ("color", "plot_violin_inner_color"),
        ("linewidth", "plot_violin_inner_linewidth"),
        ("median_color", "plot_violin_median_color"),
        ("median_size", "plot_violin_median_size"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    if style.get("color") is None:
        style["color"] = get_attr_value("font_general_color", chart_style, config)
    return style


# -------------------------------------
# Ridgeline Plot Style
# -------------------------------------


def get_ridgeline_style(chart_style: dict) -> dict:
    """Get the ridgeline style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The ridge and inner marks style setting; `inner_color` falls back to
        the font color.

    """

    config_attrs = [
        ("facecolor", "plot_ridgeline_color"),
        ("alpha", "plot_ridgeline_alpha"),
        ("linewidth", "plot_ridgeline_linewidth"),
        ("edgecolor", "plot_ridgeline_edgecolor"),
        ("inner_color", "plot_ridgeline_inner_color"),
        ("inner_linewidth", "plot_ridgeline_inner_linewidth"),
        ("hatch", "plot_ridgeline_hatch"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    if style.get("inner_color") is None:
        style["inner_color"] = get_attr_value("font_general_color", chart_style, config)
    return style


# -------------------------------------
# Parallel Coordinates Style
# -------------------------------------


def get_parallel_coords_style(chart_style: dict) -> dict:
    """Get the parallel coordinates chart style for data lines.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The parallel coordinates style setting.

    """

    config_attrs = [
        ("color", "plot_parallel_color"),
        ("alpha", "plot_parallel_alpha"),
        ("linewidth", "plot_parallel_width"),
        ("linestyle", "plot_parallel_style"),
        ("marker", "plot_parallel_marker"),
        ("zorder", "plot_parallel_zorder"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_parallel_axis_style(chart_style: dict) -> dict:
    """Get the parallel coordinates vertical axis line style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The vertical axis line style setting.

    """

    config_attrs = [
        ("color", "plot_parallel_axis_color"),
        ("linewidth", "plot_parallel_axis_width"),
        ("zorder", "plot_parallel_axis_zorder"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_parallel_tick_style(chart_style: dict) -> dict:
    """Get the parallel coordinates tick mark style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The tick mark style setting.

    """

    config_attrs = [
        ("color", "plot_parallel_tick_color"),
        ("linewidth", "plot_parallel_tick_width"),
    ]

    return create_config_dict(chart_style, config_attrs)


def get_parallel_tick_length(chart_style: dict) -> float:
    """Get the parallel coordinates tick mark length.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The tick mark length.

    """

    return chart_style.get(
        "plot_parallel_tick_length", config["plot_parallel_tick_length"]
    )


def get_parallel_tick_label_style(chart_style: dict) -> dict:
    """Get the parallel coordinates tick label style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The tick label style setting.

    """

    config_attrs = [
        ("fontsize", "plot_parallel_tick_label_size"),
        ("color", "plot_parallel_tick_label_color"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    style["family"] = resolve_font_family()
    return style


def get_parallel_tick_label_bbox(chart_style: dict) -> dict:
    """Get the parallel coordinates tick label background box style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The tick label background box style setting; None without a
        background color, when the label takes the value halo instead.

    """

    bg_color = chart_style.get(
        "plot_parallel_tick_label_bg_color", config["plot_parallel_tick_label_bg_color"]
    )
    bg_alpha = chart_style.get(
        "plot_parallel_tick_label_bg_alpha", config["plot_parallel_tick_label_bg_alpha"]
    )

    if bg_color is None:
        return None
    return dict(
        boxstyle="round,pad=0.15",
        facecolor=bg_color,
        alpha=bg_alpha,
        edgecolor="none",
    )


def get_parallel_dim_label_style(chart_style: dict) -> dict:
    """Get the parallel coordinates dimension label style.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The dimension label style setting.

    """

    config_attrs = [
        ("fontsize", "plot_parallel_dim_label_size"),
        ("color", "plot_parallel_dim_label_color"),
    ]

    style = create_config_dict(chart_style, config_attrs)
    style["family"] = resolve_font_family()
    return style


def get_parallel_dim_label_rotation(chart_style: dict) -> float:
    """Get the parallel coordinates dimension label rotation.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The dimension label rotation.

    """

    return chart_style.get(
        "plot_parallel_dim_label_rotation", config["plot_parallel_dim_label_rotation"]
    )


def get_parallel_dim_label_pad(chart_style: dict) -> float:
    """Get the parallel coordinates dimension label padding.

    Args:
        chart_style: The chart style dictionary.

    Returns:
        The dimension label padding.

    """

    return chart_style.get(
        "plot_parallel_dim_label_pad", config["plot_parallel_dim_label_pad"]
    )


# -------------------------------------
# Colorbar Setting
# -------------------------------------


# the edge each orientation derives when the setting names no location
COLORBAR_DERIVED_LOCATIONS = {
    ORIENTATION.VERTICAL: COLORBAR_LOCATION.RIGHT,
    ORIENTATION.HORIZONTAL: COLORBAR_LOCATION.TOP,
}
COLORBAR_ORIENTATIONS = {
    COLORBAR_LOCATION.RIGHT: ORIENTATION.VERTICAL,
    COLORBAR_LOCATION.LEFT: ORIENTATION.VERTICAL,
    COLORBAR_LOCATION.TOP: ORIENTATION.HORIZONTAL,
    COLORBAR_LOCATION.BOTTOM: ORIENTATION.HORIZONTAL,
}


def get_colorbar_setting(
    colorbar: Optional[dict], valfmt: Optional[str] = None
) -> dict:
    """Resolve the per-figure colorbar setting (ADR 0035).

    `location` is the control and `orientation` follows it; with no location
    the orientation derives the edge (vertical: right, horizontal: top). The
    label wears the `font_ylabel_*` theme font.

    Args:
        colorbar: The colorbar setting; `None` fields take the defaults.
        valfmt: The tick format to fall back on when `format` is unset.

    Returns:
        The resolved setting: `location`, `orientation`, `label`, `format`,
        `ticks`, the `label_style`, and the `furniture` colors the bar's own
        ticks, tick labels and outline take.

    """

    colorbar = colorbar or {}
    location = colorbar.get("location")
    if location is None:
        orientation = colorbar.get("orientation") or ORIENTATION.VERTICAL
        if orientation not in COLORBAR_DERIVED_LOCATIONS:
            raise ValueError(
                f"Invalid colorbar `orientation` value {orientation!r}. "
                f"Must be one of {tuple(COLORBAR_DERIVED_LOCATIONS)}."
            )
        location = COLORBAR_DERIVED_LOCATIONS[orientation]
    if location not in COLORBAR_ORIENTATIONS:
        raise ValueError(
            f"Invalid colorbar `location` value {location!r}. "
            f"Must be one of {tuple(COLORBAR_ORIENTATIONS)}."
        )
    fmt = colorbar.get("format")
    return {
        "location": location,
        "orientation": COLORBAR_ORIENTATIONS[location],
        "label": colorbar.get("label"),
        "format": valfmt if fmt is None else fmt,
        "ticks": colorbar.get("ticks"),
        "label_style": get_text_style("ylabel"),
        # the bar wears the axes furniture, so it inverts with the theme
        "furniture": {
            "labelcolor": config["font_general_color"],
            "color": config.get("axes_ticks_color"),
            "outline": config.get("axes_spines_color"),
        },
    }


# -------------------------------------
# Legend Style
# -------------------------------------


# an outside member is a matplotlib location plus an anchor (ADR 0034); the
# side placements hang from the top edge, like the bare-panel pin
OUTSIDE_LEGEND_LOCATIONS = {
    LEGEND_LOCATION.OUTSIDE_RIGHT: ("upper left", (1.0, 1.0)),
    LEGEND_LOCATION.OUTSIDE_LEFT: ("upper right", (0.0, 1.0)),
    LEGEND_LOCATION.OUTSIDE_TOP: ("lower center", (0.5, 1.0)),
    LEGEND_LOCATION.OUTSIDE_BOTTOM: ("upper center", (0.5, 0.0)),
}

# legend setting field -> matplotlib legend keyword
LEGEND_SETTING_KEYS = [
    ("title", "title"),
    ("loc", "location"),
    ("ncols", "ncols"),
    ("alignment", "alignment"),
]


def expand_legend_location(location: str) -> dict:
    """The matplotlib legend keywords for a `LEGEND_LOCATION` member.

    In-axes members pass through as `loc`; outside members expand into a
    `loc` and a `bbox_to_anchor`.
    """

    if location in OUTSIDE_LEGEND_LOCATIONS:
        loc, anchor = OUTSIDE_LEGEND_LOCATIONS[location]
        return {"loc": loc, "bbox_to_anchor": anchor}
    return {"loc": location}


def get_legend_style(legend: Optional[dict] = None) -> dict:
    """Get the legend style.

    Args:
        legend: The per-figure legend setting; each non-None field overrides
            the theme's matching `plot_legend_*` attribute.

    Returns:
        The legend style setting.

    """

    config_attrs = [
        ("shadow", "plot_legend_shadow"),
        ("frameon", "plot_legend_frameon"),
        ("fontsize", "plot_legend_font_size"),
        ("alignment", "plot_legend_alignment"),
        ("loc", "plot_legend_location"),
        ("title_fontsize", "plot_legend_title_size"),
        ("labelcolor", "plot_legend_label_color"),
        ("title", "plot_legend_title"),
        ("ncols", "plot_legend_ncols"),
        ("edgecolor", "plot_legend_edge_color"),
        ("facecolor", "plot_legend_face_color"),
    ]
    style = create_config_dict({}, config_attrs)
    for key, field in LEGEND_SETTING_KEYS:
        if (legend or {}).get(field) is not None:
            style[key] = legend[field]
    if "loc" in style:
        style.update(expand_legend_location(style.pop("loc")))
    return style


def get_legend_panel_settings(legend: Optional[dict] = None) -> dict:
    """The panel settings a per-figure legend setting resolves to.

    The resolved style, whether the caller named a location (on a bare panel
    that beats the built-in outside pin, ADR 0034), and whether fully muted
    series get entries (ADR 0104).
    """

    return {
        "legend_style": get_legend_style(legend),
        "legend_loc_explicit": (legend or {}).get("location") is not None,
        "legend_show_muted": get_legend_show_muted(legend),
    }


def get_legend_show_muted(legend: Optional[dict] = None) -> bool:
    """Whether fully muted series get legend entries (ADR 0104).

    The setting's `show_muted`, else the theme's `plot_legend_show_muted`.
    """

    value = (legend or {}).get("show_muted")
    if value is None:
        value = config.get("plot_legend_show_muted")
    return bool(value)


# ================================================
# Chart Configurations
# ================================================


def configure_axis_ticks_position(
    ax: plt.Axes, chart: dict, labelers: Optional[dict] = None
):
    """Configure axis ticks position.

    Args:
        ax: The axes.
        chart: The chart style.
        labelers: Per axis (`"xaxis"`, `"yaxis"`), a callable turning tick
            positions into their labels when the chart gives none.

    """

    labelers = labelers or {}

    tick_attrs = [
        ("xticks", "xticklabels", "xtickrotate", "xaxis"),
        ("yticks", "yticklabels", "ytickrotate", "yaxis"),
    ]
    for attrs in tick_attrs:
        ticks = chart.get(attrs[0], None)
        labels = chart.get(attrs[1], None)
        given_rotation = chart.get(attrs[2])
        rotation = given_rotation or 0

        # labels grow away from the axes box, so a twin's side mirrors them
        side = getattr(ax, attrs[3]).get_ticks_position()
        outward = "left" if side in ("top", "right") else "right"
        if attrs[3] == "xaxis":
            ha = outward if rotation else "center"
            va = "bottom" if side == "top" else "top"
            va = "center" if rotation else va
        if attrs[3] == "yaxis":
            ha = outward
            va = "center"

        set_ticks = getattr(ax, attrs[3]).set_ticks
        labeler = labelers.get(attrs[3], list)

        if ticks is None:
            if labels is not None:
                warnings.warn(
                    f"Please provide the `{attrs[0]}` values. Ignoring `{attrs[1]}` values..."
                )
            # the axis keeps its own ticks, turned as asked
            if given_rotation is not None:
                getattr(ax, attrs[3]).set_tick_params(labelrotation=rotation)
            continue
        if labels is None:
            set_ticks(
                ticks,
                labels=labeler(ticks),
                rotation=rotation,
                rotation_mode="anchor",
                ha=ha,
                va=va,
            )
        else:
            if len(ticks) != len(labels):
                warnings.warn(
                    f"The values of `{attrs[0]}` and `{attrs[1]}` are of different lengths. "
                    + f"Please provide the same number of values. Ignoring `{attrs[1]}` values..."
                )
                # draw only the ticks
                set_ticks(
                    ticks,
                    labels=labeler(ticks),
                    rotation=rotation,
                    rotation_mode="anchor",
                    ha=ha,
                    va=va,
                )
            else:
                # draw both the ticks and the labels
                set_ticks(
                    ticks,
                    labels=labels,
                    rotation=rotation,
                    rotation_mode="anchor",
                    ha=ha,
                    va=va,
                )


def configure_axis_limits(ax: plt.Axes, settings: dict):
    """Configure axis limits.

    Args:
        ax: The axes.
        settings: The settings.

    """

    if settings["xmin"] is not None or settings["xmax"] is not None:
        xmin, xmax = ax.get_xlim()
        xmin = settings["xmin"] if settings["xmin"] is not None else xmin
        xmax = settings["xmax"] if settings["xmax"] is not None else xmax
        ax.set_xlim(xmin=xmin, xmax=xmax)

    if settings["ymin"] is not None or settings["ymax"] is not None:
        ymin, ymax = ax.get_ylim()
        ymin = settings["ymin"] if settings["ymin"] is not None else ymin
        ymax = settings["ymax"] if settings["ymax"] is not None else ymax
        ax.set_ylim(ymin=ymin, ymax=ymax)


def configure_labels(settings: dict, actions: List[Tuple[str, callable]]) -> dict:
    """Configure chart labels.

    Args:
        settings: The chart settings.
        actions: The actions.

    Returns:
        What each action returned, by the label it set.

    """

    drawn = {}
    for label, action in actions:
        if label in settings:
            drawn[label] = action(settings[label], **get_text_style(label))
    return drawn
