"""The shared base for the predefined themes.

`BASE_THEME` holds the complete modern default style; every theme is built by
overriding just the attributes that define its identity via `make_theme`.
"""

import copy
from typing import Dict

from ..typings import StyleAttrs
from ..constants import (
    ARROW_STYLE,
    CALENDAR_WEEKDAY,
    COLORS,
    FONT_STYLE,
    FONT_WEIGHT,
    LEGEND_LOCATION,
    LINE_DRAW_STYLE,
    LINE_STYLE,
    SHOW_GRID,
    TITLE_ALIGN,
    TRAIT,
    VIOLIN_INNER,
)

# the numeric hue ramp parallel coords and the scatter chart share
NUMERIC_HUE_RAMP = ["#C6DBEF", "#6BAED6", "#2171B5", "#08306B"]

BASE_THEME: StyleAttrs = {
    # general color style
    "color_general_singular": COLORS.Blues,
    # Okabe–Ito tones softened and closed with charcoal; every pair stays
    # apart for deutan, protan and tritan readers (OKLab ΔE ≥ 10.8)
    "color_general_multiple": [
        "#3B76B0",
        "#E8A63E",
        "#2F9E82",
        "#C24E2A",
        "#7CBCE4",
        "#444444",
    ],
    # None: parallel coords hue categories take color_general_multiple
    "color_parallel_hue": None,
    "color_parallel_hue_continuous": NUMERIC_HUE_RAMP,
    # a numeric scatter hue takes the parallel coords ramp (issue #352)
    "color_scatter_hue_continuous": list(NUMERIC_HUE_RAMP),
    # muted style, applied to background-emphasis layers (ADR 0009)
    "muted_color": "#CFCFCF",
    "muted_alpha": 0.5,
    # general font style
    "font_general_family": "sans-serif",
    "font_general_sansserif": ["Helvetica", "Arial", "Liberation Sans"],
    "font_general_serif": None,
    "font_general_color": "#000000",
    "font_general_size": 11,
    "font_general_style": FONT_STYLE.NORMAL,
    "font_general_weight": FONT_WEIGHT.NORMAL,
    # title size style
    "font_title_size": 14,
    "font_title_color": "#000000",
    "font_title_style": FONT_STYLE.NORMAL,
    "font_title_weight": FONT_WEIGHT.NORMAL,
    # on the plot area, never the figure (ADR 0099)
    "font_title_alignment": TITLE_ALIGN.LEFT,
    # description style: the quieter line under the title (#387)
    "font_description_size": 11,
    "font_description_color": "#555555",
    "font_description_style": FONT_STYLE.NORMAL,
    "font_description_weight": FONT_WEIGHT.NORMAL,
    # caption style: the quiet line at the foot of the figure (#388)
    "font_caption_size": 10.5,
    "font_caption_color": "#555555",
    "font_caption_style": FONT_STYLE.NORMAL,
    "font_caption_weight": FONT_WEIGHT.NORMAL,
    # subtitle size style
    "font_subtitle_size": 11,
    "font_subtitle_color": "#000000",
    "font_subtitle_style": FONT_STYLE.NORMAL,
    "font_subtitle_weight": FONT_WEIGHT.NORMAL,
    # xlabel size style
    "font_xlabel_size": 11,
    "font_xlabel_color": "#000000",
    "font_xlabel_style": FONT_STYLE.NORMAL,
    "font_xlabel_weight": FONT_WEIGHT.NORMAL,
    # ylabel size style
    "font_ylabel_size": 11,
    "font_ylabel_color": "#000000",
    "font_ylabel_style": FONT_STYLE.NORMAL,
    "font_ylabel_weight": FONT_WEIGHT.NORMAL,
    # plot axes style
    "axes_spines_top_visible": False,
    "axes_spines_right_visible": False,
    "axes_spines_bottom_visible": True,
    "axes_spines_left_visible": True,
    "axes_spines_width": 0.8,
    "axes_spines_zorder": 100,
    "axes_ticks_length": 3,
    "axes_ticks_label_size": 10.5,
    # ground and furniture colors (ADR 0048); None keeps matplotlib's
    "figure_facecolor": None,
    "axes_facecolor": None,
    "axes_spines_color": None,
    "axes_ticks_color": None,
    "axes_xticks_label_rotate": None,
    "axes_yticks_label_rotate": None,
    # theme-level chart-setting defaults (ADR 0004)
    "chart_default_show_grid": SHOW_GRID.Y,
    "chart_default_show_values": None,
    "chart_default_calendar_heatmap_week_start": CALENDAR_WEEKDAY.MONDAY,
    "chart_default_ridgeline_overlap": 0.5,
    "chart_default_ridgeline_fill": True,
    "chart_default_ridgeline_show_outline": True,
    "chart_default_violin_inner": VIOLIN_INNER.BOX,
    "chart_default_jitter": 0.4,
    "chart_default_network_label_position": None,
    "plot_hatch_cycle": None,
    "plot_linestyle_cycle": None,
    "plot_marker_cycle": None,
    # render-scoped rc attributes (ADR 0027); None means off
    "plot_sketch_params": None,
    "plot_sketch_halo_width": None,
    # ink rendering attributes (ADR 0048); None means off
    "plot_ink_stroke": None,
    "plot_etch": None,
    "plot_value_etch": None,
    # overprinted fills multiply where they overlap (ADR 0102); None means off
    "plot_overprint": None,
    # plot legend style
    "plot_legend_shadow": False,
    "plot_legend_frameon": True,
    "plot_legend_alignment": "left",
    "plot_legend_location": LEGEND_LOCATION.BEST,
    "plot_legend_font_size": 10.5,
    "plot_legend_title_size": 11,
    "plot_legend_label_color": "#000000",
    # None: a legend needs no title unless the caller names one (ADR 0075)
    "plot_legend_title": None,
    "plot_legend_ncols": 1,
    "plot_legend_edge_color": None,
    "plot_legend_face_color": None,
    # muted series stay out of the legend unless asked (ADR 0104)
    "plot_legend_show_muted": False,
    # plot area style
    "plot_area_alpha": 0.25,
    "plot_area_color": None,
    "plot_area_linewidth": 0,
    "plot_area_hatch": None,
    "plot_area_zorder": 3,
    # plot stackedarea style; the fill reuses the area keys and the band
    # stroke mirrors plot_bar_edge_* (ADR 0025)
    "plot_stackedarea_alpha": 0.8,
    "plot_stackedarea_outline": False,
    "plot_stackedarea_edge_color": "#FFFFFF",
    "plot_stackedarea_edge_width": 0.6,
    # plot sankey style; the node stroke mirrors plot_bar_edge_* (ADR 0026)
    "plot_sankey_node_width": 0.04,
    "plot_sankey_node_pad": 0.10,
    "plot_sankey_node_edge_color": "#FFFFFF",
    "plot_sankey_node_edge_width": 0.6,
    "plot_sankey_link_color": "source",
    "plot_sankey_link_alpha": 0.4,
    "plot_sankey_label_halo_width": 2,
    "plot_sankey_node_fill": True,
    # plot treemap style; the leaf stroke mirrors plot_bar_edge_* (ADR 0028)
    "plot_treemap_edge_color": "#FFFFFF",
    "plot_treemap_edge_width": 0.6,
    "plot_treemap_group_edge_width": 1.0,
    "plot_treemap_group_pad": 0.01,
    "plot_treemap_level_shade": 0.35,
    "plot_treemap_level_font_scale": 0.85,
    "plot_treemap_min_fontsize": 6,
    "plot_treemap_highlight_edge_width": 2.0,
    "plot_treemap_label_halo_width": 2,
    "plot_treemap_etch_density": None,
    # plot network style; nodes mirror plot_scatter_*, edges take the Sankey
    # grey (ADR 0029)
    "plot_network_node_color": None,
    "plot_network_node_alpha": 0.95,
    "plot_network_node_marker": "o",
    "plot_network_label_family": None,
    "plot_network_node_size": 200,
    "plot_network_node_size_min": 80,
    "plot_network_node_size_max": 900,
    "plot_network_node_edge_color": "#FFFFFF",
    "plot_network_node_edge_width": 0.8,
    "plot_network_edge_style": ARROW_STYLE.CURVE,
    "plot_network_edge_curve": 0.2,
    "plot_network_edge_color": "#9E9E9E",
    "plot_network_edge_alpha": 0.6,
    "plot_network_edge_width_min": 0.8,
    "plot_network_edge_width_max": 4.0,
    "plot_network_highlight_edge_width": 2.0,
    "plot_network_label_halo_width": 2,
    "plot_network_group_alpha": 0.12,
    "plot_network_group_linestyle": None,
    "plot_network_edge_ink_stroke": None,
    # plot grid style
    "plot_grid_alpha": 0.5,
    "plot_grid_color": "#EAEAEA",
    "plot_grid_linewidth": 0.5,
    "plot_grid_linestyle": LINE_STYLE.SOLID,
    "plot_grid_zorder": 0,
    # plot line style
    "plot_line_color": None,
    "plot_line_style": LINE_STYLE.SOLID,
    "plot_line_marker": None,
    "plot_line_width": 1.5,
    "plot_line_alpha": 1.0,
    "plot_line_drawstyle": LINE_DRAW_STYLE.DEFAULT,
    "plot_line_zorder": 3,
    # plot bump style; the line takes the plot_line_* keys besides these (ADR 0046)
    "plot_bump_line_width": 2.5,
    "plot_bump_marker": "o",
    "plot_bump_marker_size": 7,
    "plot_bump_label_padding": 6,
    # plot bar style
    "plot_bar_color": None,
    "plot_bar_alpha": 0.9,
    "plot_bar_width": 0.8,
    "plot_bar_zorder": 3,
    "plot_bar_hatch": None,
    "plot_bar_edge_width": 0.6,
    "plot_bar_edge_color": "#FFFFFF",
    # the radius of a bar's data-end corners, in points; None draws square ends
    "plot_bar_corner_radius": None,
    "plot_bar_error_color": "#000000",
    # the lollipop mark: a stem from zero and a dot at the value
    "plot_bar_stem_width": 1.6,
    "plot_bar_dot_size": 8,
    "plot_bar_dot_edge_width": 1.6,
    # plot gantt style; the task bars take the plot_bar_* keys (ADR 0049)
    "plot_gantt_bar_height": 0.6,
    "plot_gantt_progress_color": None,
    "plot_gantt_progress_alpha": 1.0,
    "plot_gantt_progress_height": 0.4,
    "plot_gantt_dependency_color": "#555555",
    "plot_gantt_dependency_width": 1.0,
    "plot_gantt_dependency_style": "-|>",
    "plot_gantt_dependency_zorder": 4,
    "plot_gantt_dependency_entry": "top",
    "plot_gantt_summary_height": 0.3,
    "plot_gantt_summary_color": None,
    "plot_gantt_group_gap": 0.5,
    "plot_gantt_milestone_marker": "D",
    "plot_gantt_milestone_size": 9,
    "plot_gantt_today_color": "#C0392B",
    "plot_gantt_today_style": LINE_STYLE.DASHED,
    "plot_gantt_today_width": 1.2,
    "plot_gantt_today_alpha": 0.9,
    # plot dumbbell style; None end colors take PaperAccent (ADR 0050)
    "plot_dumbbell_start_color": None,
    "plot_dumbbell_end_color": None,
    "plot_dumbbell_alpha": 1.0,
    "plot_dumbbell_size": 64,
    "plot_dumbbell_start_marker": "o",
    "plot_dumbbell_end_marker": "o",
    "plot_dumbbell_edge_width": 0.5,
    "plot_dumbbell_edge_color": "#FFFFFF",
    "plot_dumbbell_zorder": 3,
    "plot_dumbbell_connector_color": "#B0B0B0",
    "plot_dumbbell_connector_width": 2.5,
    "plot_dumbbell_connector_style": LINE_STYLE.SOLID,
    "plot_dumbbell_connector_zorder": 2.5,
    "plot_dumbbell_arrow_color": "#8C8C8C",
    "plot_dumbbell_arrow_width": 0.6,
    "plot_dumbbell_arrow_style": "-|>,head_length=0.3,head_width=0.15",
    "plot_dumbbell_arrow_gap": 3,
    "plot_dumbbell_grid_minor": 2,
    "plot_dumbbell_error_color": None,
    "plot_dumbbell_error_width": 1.0,
    "plot_dumbbell_error_capsize": 2,
    # plot forest style (ADR 0092); marks sit above the 3.5 reference lines,
    # and the interval keys copy the scatter error bars
    "plot_forest_color": None,
    "plot_forest_alpha": 1.0,
    "plot_forest_size": 36,
    "plot_forest_marker": "o",
    "plot_forest_edge_width": None,
    "plot_forest_edge_color": None,
    "plot_forest_zorder": 4,
    "plot_forest_interval_color": None,
    "plot_forest_interval_width": 1.0,
    "plot_forest_cap_size": 2,
    "plot_forest_header_weight": FONT_WEIGHT.BOLD,
    "plot_forest_indent": 12,
    "plot_forest_rule_color": "#BDBDBD",
    "plot_forest_rule_width": 0.6,
    "plot_forest_value_gap": 10,
    # plot critical difference style (ADR 0103); None colors follow the
    # theme: the axis its spines, the names its text, the tie groups its
    # first series color, the dot edges its ground
    "plot_cd_axis_color": None,
    "plot_cd_axis_width": 1.0,
    "plot_cd_tick_length": 5,
    "plot_cd_name_size": None,
    "plot_cd_name_color": None,
    "plot_cd_line_color": None,
    "plot_cd_line_width": 0.8,
    "plot_cd_group_color": None,
    "plot_cd_group_width": 4,
    "plot_cd_dot_size": 6,
    "plot_cd_dot_edge_color": None,
    "plot_cd_dot_edge_width": 1.0,
    "plot_cd_distance_color": None,
    "plot_cd_distance_width": 1.2,
    # value label style, shared by every chart that prints values (ADR 0033)
    "plot_value_fontsize": 10.5,
    "plot_value_color": "#000000",
    "plot_value_padding": 3,
    "plot_value_halo_width": 2,
    "plot_value_tab": None,
    # plot hist style
    "plot_hist_color": None,
    "plot_hist_alpha": 0.9,
    "plot_hist_zorder": 3,
    "plot_hist_fill": None,
    "plot_hist_hatch": None,
    "plot_hist_type": "bar",
    "plot_hist_align": "mid",
    "plot_hist_edge_width": 0.8,
    "plot_hist_edge_color": "#FFFFFF",
    # plot vline style; None color: the general font color; the width is the
    # spine's, so a reference line weighs as the frame does
    "plot_vline_color": None,
    "plot_vline_style": LINE_STYLE.SOLID,
    "plot_vline_width": 0.8,
    "plot_vline_alpha": 0.7,
    # plot hline style; None color: the general font color
    "plot_hline_color": None,
    "plot_hline_style": LINE_STYLE.SOLID,
    "plot_hline_width": 0.8,
    "plot_hline_alpha": 0.7,
    # plot dline style; None color: the general font color
    "plot_dline_color": None,
    "plot_dline_style": LINE_STYLE.SOLID,
    "plot_dline_width": 0.8,
    "plot_dline_alpha": 0.7,
    # plot bracket (pairwise comparison) style, as the hline; the tick length
    # is in points
    "plot_bracket_color": None,
    "plot_bracket_width": 0.8,
    "plot_bracket_tick": 4,
    "plot_bracket_alpha": 0.7,
    # plot vspan (vertical reference band) style; None color: the muted color
    "plot_vspan_color": None,
    "plot_vspan_alpha": 0.25,
    "plot_vspan_hatch": None,
    "plot_vspan_edge_color": None,
    "plot_vspan_edge_width": 0.8,
    "plot_vspan_zorder": 1.75,
    # plot hspan (horizontal reference band) style
    "plot_hspan_color": None,
    "plot_hspan_alpha": 0.25,
    "plot_hspan_hatch": None,
    "plot_hspan_edge_color": None,
    "plot_hspan_edge_width": 0.8,
    "plot_hspan_zorder": 1.75,
    # plot text (annotation) style
    "plot_text_color": None,
    "plot_text_size": 10.5,
    "plot_text_weight": FONT_WEIGHT.NORMAL,
    "plot_text_halign": "left",
    "plot_text_valign": "center",
    "plot_text_alpha": 1.0,
    "plot_text_box_visible": True,
    "plot_text_box_style": "round,pad=0.4",
    "plot_text_box_facecolor": "#FFFFFF",
    "plot_text_box_edgecolor": "#B4BCC4",
    "plot_text_box_edge_width": 0.8,
    "plot_text_box_alpha": 0.92,
    "plot_text_arrow_style": ARROW_STYLE.CURVE,
    "plot_text_arrow_curve": None,
    "plot_text_arrow_color": "#7F8C8D",
    "plot_text_arrow_width": 1.0,
    # plot heatmap style; a centred norm takes the diverging cmap (ADR 0056)
    "plot_heatmap_cmap": COLORS.Blues,
    "plot_heatmap_cmap_diverging": COLORS.PuOr,
    "plot_heatmap_alpha": 0.95,
    "plot_heatmap_font_size": 10.5,
    "plot_heatmap_font_color": "#000000",
    "plot_heatmap_font_style": FONT_STYLE.NORMAL,
    "plot_heatmap_font_weight": FONT_WEIGHT.NORMAL,
    "plot_heatmap_frame_color": "#333333",
    "plot_heatmap_edge_width": 0,
    "plot_heatmap_edge_color": "#FFFFFF",
    # the radius of a cell's corners, in points; None draws one square image
    "plot_heatmap_corner_radius": None,
    # the muted grey; the hatch draws in the cell border color
    "plot_heatmap_missing_color": "#CFCFCF",
    "plot_heatmap_missing_hatch": "//",
    # plot calendar heatmap style (ADR 0044); a None cmap derives from the
    # heatmap cmap, a None month line color from the heatmap frame color
    "plot_calendar_heatmap_cmap": None,
    "plot_calendar_heatmap_cmap_diverging": None,
    "plot_calendar_heatmap_alpha": 0.95,
    "plot_calendar_heatmap_font_size": 10.5,
    "plot_calendar_heatmap_font_color": "#000000",
    "plot_calendar_heatmap_font_style": FONT_STYLE.NORMAL,
    "plot_calendar_heatmap_font_weight": FONT_WEIGHT.NORMAL,
    "plot_calendar_heatmap_edge_width": 1.0,
    "plot_calendar_heatmap_edge_color": "#FFFFFF",
    "plot_calendar_heatmap_month_line_width": 1.0,
    "plot_calendar_heatmap_month_line_color": "#000000",
    # plot contour style; None derives from the line/heatmap/font keys (ADR 0022)
    "plot_contour_color": None,
    "plot_contour_cmap": None,
    "plot_contour_line_width": None,
    "plot_contour_line_style": LINE_STYLE.SOLID,
    "plot_contour_alpha": 1.0,
    "plot_contour_zorder": 3,
    "plot_contour_label_font_size": 10.5,
    "plot_contour_label_font_color": None,
    # plot hexbin style; None cmap derives from the heatmap cmap (ADR 0024)
    "plot_hexbin_cmap": None,
    "plot_hexbin_alpha": 1.0,
    "plot_hexbin_edge_width": 0,
    "plot_hexbin_edge_color": "#FFFFFF",
    "plot_hexbin_gridsize": 30,
    # plot image style; "auto" fills the extent, keeps the axes (ADR 0060)
    "plot_image_alpha": 1.0,
    "plot_image_cmap": "gray",
    "plot_image_interpolation": "antialiased",
    "plot_image_aspect": "auto",
    # plot basemap style; muted greys, the map is furniture (ADR 0062)
    "plot_basemap_land_color": "#EDEDED",
    "plot_basemap_highlight_color": "#C8C8C8",
    # the outline of the highlighted countries; a width of 0 draws none
    "plot_basemap_highlight_edge_color": "#1A1A1A",
    "plot_basemap_highlight_edge_width": 0,
    "plot_basemap_coastline_color": "#A6A6A6",
    "plot_basemap_coastline_width": 0.6,
    "plot_basemap_border_color": "#BDBDBD",
    "plot_basemap_border_width": 0.5,
    "plot_basemap_border_style": "-",
    # None takes the axes background, so a lake reads as the sea does
    "plot_basemap_lake_color": None,
    # a blue-grey river and a warm-grey road, both under the coastline's weight
    "plot_basemap_river_color": "#8AABC8",
    "plot_basemap_river_width": 0.5,
    "plot_basemap_road_color": "#C9BEB1",
    "plot_basemap_road_width": 0.4,
    # plot scatter style
    "plot_scatter_color": None,
    "plot_scatter_alpha": 0.75,
    "plot_scatter_size": 36,
    "plot_scatter_marker": "o",
    "plot_scatter_zorder": 3,
    "plot_scatter_edge_width": 0.5,
    "plot_scatter_edge_color": "#FFFFFF",
    # a grey outline keeps the pale end of a numeric hue visible on the page
    "plot_scatter_hue_edge_color": "#8C8C8C",
    # a None error color follows the point it belongs to (ADR 0057)
    "plot_scatter_error_color": None,
    "plot_scatter_error_width": 1.0,
    "plot_scatter_error_capsize": 2,
    # plot regression style
    "plot_regression_color": None,
    "plot_regression_alpha": 0.9,
    "plot_regression_width": 2,
    "plot_regression_style": LINE_STYLE.SOLID,
    "plot_regression_ci_alpha": 0.15,
    # plot scatter matrix style (ADR 0051); a None color follows the hue group
    "plot_scatter_matrix_regression_color": None,
    "plot_scatter_matrix_regression_width": 1.5,
    "plot_scatter_matrix_regression_style": LINE_STYLE.SOLID,
    "plot_scatter_matrix_correlation_size": 11,
    "plot_scatter_matrix_correlation_weight": FONT_WEIGHT.NORMAL,
    "plot_scatter_matrix_kde_width": 1.5,
    "plot_scatter_matrix_kde_alpha": 0.25,
    "plot_scatter_matrix_diagonal_alpha": 0.6,
    # plot parallel coords style
    "plot_parallel_color": None,
    "plot_parallel_alpha": 0.6,
    "plot_parallel_width": 1.2,
    "plot_parallel_style": LINE_STYLE.SOLID,
    "plot_parallel_marker": None,
    "plot_parallel_zorder": 1,
    "plot_parallel_axis_color": "#000000",
    "plot_parallel_axis_width": 1.5,
    "plot_parallel_axis_zorder": 2,
    "plot_parallel_tick_color": "#000000",
    "plot_parallel_tick_width": 1.5,
    "plot_parallel_tick_length": 0.02,
    "plot_parallel_tick_label_size": 10.5,
    "plot_parallel_tick_label_color": "#000000",
    "plot_parallel_tick_label_bg_color": "#FFFFFF",
    "plot_parallel_tick_label_bg_alpha": 0.8,
    "plot_parallel_dim_label_size": 11,
    "plot_parallel_dim_label_color": "#000000",
    "plot_parallel_dim_label_rotation": 0,
    "plot_parallel_dim_label_pad": 8,
    # plot box style
    "plot_box_color": None,
    "plot_box_alpha": 0.85,
    "plot_box_linewidth": 0.8,
    "plot_box_edgecolor": "#000000",
    "plot_box_hatch": None,
    "plot_box_outlier_marker": "o",
    "plot_box_outlier_size": 5,
    "plot_box_outlier_color": "#FFFFFF",
    "plot_box_outlier_edge_color": "#000000",
    "plot_box_median_color": "#2C3E50",
    "plot_box_median_linewidth": 2,
    "plot_box_whisker_color": "#000000",
    "plot_box_whisker_linewidth": 0.8,
    "plot_box_cap_color": "#000000",
    "plot_box_cap_linewidth": 0.8,
    # plot swarm style; zorder sits above the box patches and strokes
    "plot_swarm_color": None,
    "plot_swarm_size": 18,
    "plot_swarm_alpha": 0.85,
    "plot_swarm_marker": "o",
    "plot_swarm_edge_width": 0.5,
    "plot_swarm_edge_color": "#FFFFFF",
    "plot_swarm_zorder": 3,
    # plot violin style
    "plot_violin_color": None,
    "plot_violin_alpha": 1.0,
    "plot_violin_linewidth": 1.0,
    "plot_violin_edgecolor": None,
    "plot_violin_hatch": None,
    "plot_violin_width": 0.8,
    "plot_violin_inner_color": None,
    "plot_violin_inner_linewidth": 1.0,
    "plot_violin_median_color": "#FFFFFF",
    "plot_violin_median_size": 4,
    # plot ridgeline style; the fill alpha lets overlapped rows show through
    "plot_ridgeline_color": None,
    "plot_ridgeline_alpha": 0.8,
    "plot_ridgeline_linewidth": 1.0,
    "plot_ridgeline_edgecolor": None,
    "plot_ridgeline_hatch": None,
    "plot_ridgeline_inner_color": None,
    "plot_ridgeline_inner_linewidth": 1.0,
    # overlay chart style
    "overlay_auto_threshold": 3.0,
    "overlay_bar_alpha": 0.7,
    "overlay_hist_alpha": 0.6,
    "overlay_default_zorder_bar": 1,
    "overlay_default_zorder_line": 2,
    "overlay_default_zorder_scatter": 2,
    "overlay_default_zorder_hist": 1,
    "overlay_bar_mode": "group",
    "overlay_warn_thin_bars": True,
    "overlay_warn_scale_groups": True,
    "overlay_warn_scale_conflict": True,
}


# black edges on bars and histograms, opaque bars
_EDGED: StyleAttrs = {
    "plot_bar_alpha": 1.0,
    "plot_bar_edge_color": "#000000",
    "plot_hist_edge_color": "#000000",
}

# the traits a derivation composes: mark keys only, never furniture (ADR 0074)
TRAITS: Dict[str, StyleAttrs] = {
    TRAIT.FLAT: {
        "plot_bar_alpha": 1.0,
        "plot_bar_edge_width": 0,
        "plot_hist_edge_width": 0,
        "plot_stackedarea_edge_width": 0,
        "plot_line_width": 2.0,
    },
    TRAIT.EDGED: _EDGED,
    TRAIT.HATCHED: {
        **_EDGED,
        "plot_bar_edge_width": 0.8,
        "plot_hatch_cycle": ["", "//", "..", "xx", "\\", "--"],
    },
    TRAIT.OUTLINED: {
        "plot_stackedarea_edge_color": "#000000",
        "plot_sankey_node_edge_color": "#000000",
        "plot_treemap_edge_color": "#000000",
        "plot_network_node_edge_color": "#000000",
        "plot_gantt_dependency_color": "#000000",
        "plot_gantt_today_color": "#000000",
        "plot_dumbbell_edge_color": "#000000",
        "plot_dumbbell_connector_color": "#8C8C8C",
        "plot_dumbbell_arrow_color": "#000000",
        "plot_text_box_edgecolor": "#000000",
        "plot_text_arrow_color": "#000000",
        "plot_heatmap_frame_color": "#000000",
        "plot_scatter_edge_width": 0.6,
        "plot_scatter_edge_color": "#000000",
        "plot_scatter_hue_edge_color": "#000000",
        "plot_swarm_edge_width": 0.6,
        "plot_swarm_edge_color": "#000000",
        "plot_violin_edgecolor": "#000000",
        "plot_ridgeline_edgecolor": "#000000",
    },
    TRAIT.PATTERNED: {
        "plot_linestyle_cycle": ["-", "--", "-.", ":", "-"],
        "plot_marker_cycle": ["o", "s", "^", "D", "v"],
    },
}


def make_theme(overrides: StyleAttrs) -> StyleAttrs:
    """Build a complete theme: the base with the theme's own attributes applied."""

    theme = copy.deepcopy(BASE_THEME)
    theme.update(copy.deepcopy(overrides))
    return theme


def complete_theme(theme: dict) -> StyleAttrs:
    """A complete theme from a partial one, filled from the default theme.

    An unknown key raises `ValueError`.
    """

    unknown = set(theme) - set(BASE_THEME)
    if unknown:
        raise ValueError(f"Unknown theme attributes: {sorted(unknown)}")
    return make_theme(theme)
