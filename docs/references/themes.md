---
title: Themes Module
---

# Themes Module

::: datachart.themes
    options:
        members: False
        heading_level: 2
        annotations_path: brief

## Choosing a Theme

Every theme is a complete [`StyleAttrs`](typings.md#datachart.typings.StyleAttrs) dictionary, named for its look and listed here by where it works best. Apply one with [`config.set_theme`](config.md#datachart.config.Config.set_theme) and the member of [`THEME`](constants.md#datachart.constants.THEME) in the last column; the [Theme Gallery](../how-to-guides/styling/theme-gallery.ipynb) shows each on six charts, and the [Themes guide](../how-to-guides/styling/themes.ipynb) shows how to adjust one or build your own. [`derive_theme`](#datachart.themes.derive_theme) rebuilds any theme's palettes from a lead, keeps its furniture, and composes [`TRAIT`](constants.md#datachart.constants.TRAIT) members on top; the harbor, muted, contrast, hatch, muted-hatch and slate-hatch themes are built that way from the default theme, a named `COLORS` lead and one or two traits. [`score_palette`](#datachart.themes.score_palette) reports how a series palette holds up for colour-blind readers; every predefined theme passes its gate.

| Theme                                                | Look                                                                  | Apply with |
| :--------------------------------------------------- | :-------------------------------------------------------------------- | :--------- |
| **Screen and presentations**                         |                                                                       |            |
| [`DEFAULT_THEME`](#datachart.themes.DEFAULT_THEME)     | softened Okabe–Ito palette, colour-blind safe, baseline furniture     | `THEME.DEFAULT` |
| [`MATERIAL_THEME`](#datachart.themes.MATERIAL_THEME)   | the Google hues re-stepped for deutan readers, light grid             | `THEME.MATERIAL` |
| [`MINIMAL_THEME`](#datachart.themes.MINIMAL_THEME)     | accent violet and five stepped greys, no spines, flat bars            | `THEME.MINIMAL` |
| [`HARBOR_THEME`](#datachart.themes.HARBOR_THEME)       | navy and amber in lightness steps, colour-blind safe                  | `THEME.HARBOR` |
| [`DARK_THEME`](#datachart.themes.DARK_THEME)           | bright marks on a near-black page, light furniture, Viridis value scale | `THEME.DARK` |
| **Print and black-and-white**                        |                                                                       |            |
| [`GREYSCALE_THEME`](#datachart.themes.GREYSCALE_THEME) | five greys with hatch, dash and marker cycles, for print without color | `THEME.GREYSCALE` |
| [`INK_THEME`](#datachart.themes.INK_THEME)             | lightness-stepped blues and greens, navy ink edges, print-ready       | `THEME.INK` |
| [`HATCH_THEME`](#datachart.themes.HATCH_THEME)         | a six-entry hatch cycle, black edges, light grid                      | `THEME.HATCH` |
| [`MUTED_THEME`](#datachart.themes.MUTED_THEME)         | Tol's muted colours, dash and marker cycles, colour-blind safe        | `THEME.MUTED` |
| [`CONTRAST_THEME`](#datachart.themes.CONTRAST_THEME)   | lightness-stepped colours plus hatches, print-safe                    | `THEME.CONTRAST` |
| [`MUTEDHATCH_THEME`](#datachart.themes.MUTEDHATCH_THEME) | Tol's muted colours under hatches, BuPu value scale | `THEME.MUTEDHATCH` |
| [`SLATEHATCH_THEME`](#datachart.themes.SLATEHATCH_THEME) | the hatch theme without rust, slate blue first, PuBu value scale | `THEME.SLATEHATCH` |
| **Illustrative**                                     |                                                                       |            |
| [`SKETCH_THEME`](#datachart.themes.SKETCH_THEME)       | hand-drawn: xkcd-style wobble and halo, Comic Neue font               | `THEME.SKETCH` |
| [`QUILL_THEME`](#datachart.themes.QUILL_THEME)         | black ink on white paper, pen-stroked lines, etched fills, IM Fell English font | `THEME.QUILL` |

## Rounded Corners

Two style keys round the corners of the marks, a look common in infographics and slides. Both take a radius in points, so it holds at any figure size and resolution, and both are `None` in every predefined theme; set them with [`config.update`](config.md#datachart.config.Config.update) or in your own theme. The [Themes guide](../how-to-guides/styling/themes.ipynb#rounding-bars-and-heatmap-tiles) shows them on a chart.

| Key | Typing | What it rounds |
| :-- | :----- | :------------- |
| `plot_bar_corner_radius` | [`BarStyleAttrs`](charts/barchart.md#datachart.typings.BarStyleAttrs) | the data end of every bar of [`BarChart`](charts/barchart.md) and [`PyramidChart`](charts/pyramidchart.md), the end away from the baseline; in a stack only the outer segment |
| `plot_heatmap_corner_radius` | [`HeatmapStyleAttrs`](charts/heatmap.md#datachart.typings.HeatmapStyleAttrs) | each [`Heatmap`](charts/heatmap.md) cell, drawn as a tile; the tiles sit `plot_heatmap_edge_width` apart, in place of the cell borders |

A radius larger than the mark shrinks to fit it: half a bar's width or its length, half a tile's shorter side. Lollipop bars, histograms, gantt bars and calendar heatmaps keep square corners, and legend swatches stay square.

## Overprint

The `plot_overprint` style key makes overlapping fills combine as printed inks do: set to [`OVERPRINT.MULTIPLY`](constants.md#datachart.constants.OVERPRINT), the overlap of two fills shows their colors multiplied, darker than either and the same whichever is drawn first. It is `None` in every predefined theme; set it with [`config.update`](config.md#datachart.config.Config.update), `config.override`, or in your own theme. Its typing is [`OverprintStyleAttrs`](typings.md#datachart.typings.OverprintStyleAttrs), and the [Themes guide](../how-to-guides/styling/themes.ipynb#overprinting-fills) shows it on a chart.

It applies to area fills and error bands, regression confidence bands, stacked areas, bars in overlay mode, histograms that are not stacked, ridgeline fills, and the density fills and points of a scatter matrix. Lines, error bars, text and the axes furniture draw as usual, above the fills. A PDF or SVG embeds each panel's overprinted fills as one image at the save dpi, while text and lines stay vector.

## Deriving a Theme

::: datachart.themes.derive_theme

## Scoring a Palette

::: datachart.themes.score_palette

::: datachart.themes.PaletteScore

## Themes

::: datachart.themes.DEFAULT_THEME
::: datachart.themes.MATERIAL_THEME
::: datachart.themes.MINIMAL_THEME
::: datachart.themes.HARBOR_THEME
::: datachart.themes.DARK_THEME
::: datachart.themes.GREYSCALE_THEME
::: datachart.themes.INK_THEME
::: datachart.themes.HATCH_THEME
::: datachart.themes.MUTED_THEME
::: datachart.themes.CONTRAST_THEME
::: datachart.themes.MUTEDHATCH_THEME
::: datachart.themes.SLATEHATCH_THEME
::: datachart.themes.SKETCH_THEME
::: datachart.themes.QUILL_THEME
