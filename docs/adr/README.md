# Architecture decision records

Every design decision in `datachart` that was hard to reverse, surprising
without context, or the result of a real trade-off. These are internal records:
`docs/adr/` is excluded from the built site, and nothing mkdocs renders may
reference them. Code comments cite them freely.

## How to read an entry

An ADR keeps its number for good. Code comments, issue threads and merged pull
requests cite by number, so a record is never renumbered, and it is never
deleted to resolve a disagreement with a later one. Two frontmatter fields tell
you whether what you are reading still holds (ADR 0064):

| Frontmatter | What it means |
|---|---|
| `status: accepted` | The record governs as written. |
| `amended-by: [0045]` | Still governs, except where the listed later ADRs changed it. Read both. |
| `status: superseded by ADR 0045` | Nothing of it stands. Read the successor instead. No ADR carries this today. |

An amendment is a *changed* commitment. An ADR that builds on an earlier one,
extends it consistently, or fulfils a follow-up the earlier one already named
adds no tag; one that reverses, narrows, widens or replaces a commitment does.

### Numbering gaps

- **0061** — the bundled basemap, folded into
  [0062](0062-basemap.md) before its first release. The outlines it committed to
  the wheel never shipped, so there was no history to keep and only two records
  contradicting each other. Its citations moved to 0062. See 0064 for why this
  is the only fold.
- **0093** — three parallel branches each took this number on 2026-11-30.
  Before any release, the later two moved in merge order: the sample-size
  record (PR #374) to [0094](0094-sample-size-on-category-labels.md) and the
  cut-axis warning (PR #375) to [0095](0095-cut-value-axis-warning.md). Those
  PRs and their commits still say 0093; read them as 0094 and 0095.

## Drawing seam and figure lifecycle

- [0001](0001-layer-panel-drawing-seam.md) — One Layer/Panel drawing seam; style resolved at construction (amended by [0086](0086-layers-package-and-two-check-mechanisms.md), [0090](0090-grid-series-label-colours.md))
- [0086](0086-layers-package-and-two-check-mechanisms.md) — The drawing seam is a package; a capability is a mixin, a group policy is a row field
- [0003](0003-explicit-settings-seam.md) — Chart fronts pass explicit settings; the attrs dict is retired (amended by [0066](0066-front-body-one-call.md))
- [0008](0008-unmanaged-figures.md) — Figures are unmanaged; showing is explicit via `Figure.show()` (amended by [0031](0031-interactive-show-hover-seam.md))
- [0031](0031-interactive-show-hover-seam.md) — `show(interactive=True)` is the single interactive opt-in, fed by a per-layer hover seam
- [0054](0054-draw-order-ladder.md) — Draw order is a fixed ladder: surfaces at the bottom, reference lines near the top (amended by [0060](0060-image-chart.md), [0097](0097-lollipop-bar-mark.md))
- [0065](0065-chart-kind-descriptor.md) — A chart front's identity is one `ChartKind` row, not eight registries (amended by [0069](0069-record-reading-seam.md))
- [0066](0066-front-body-one-call.md) — A chart front's body is one engine call; the row declares the key split (amended by [0067](0067-shared-parameter-table.md), [0069](0069-record-reading-seam.md))
- [0067](0067-shared-parameter-table.md) — A shared parameter has one name, type and default; a table enforces it (amended by [0069](0069-record-reading-seam.md), [0083](0083-front-parameter-naming-rule.md))
- [0083](0083-front-parameter-naming-rule.md) — A front parameter is snake_case, a mode is named for what it modes, and a toggle is `show_<singular>`
- [0084](0084-public-names-outside-the-fronts.md) — Public names outside the fronts follow the front rule, and a stats helper returns columns
- [0069](0069-record-reading-seam.md) — The builder is the one record-reading seam; the row declares the record shape and the dataset policy (amended by [0082](0082-missing-values-not-drawn.md))
- [0082](0082-missing-values-not-drawn.md) — A missing value is not drawn; the builder normalises it once (amended by [0089](0089-heatmap-missing-cells-drawn-as-no-data.md))

## Composition: Panel and Grid

- [0002](0002-panel-grid-composition-fronts.md) — Public Panel/Grid composition fronts over the drawing seam (amended by [0006](0006-grid-in-grid-nesting.md), [0070](0070-composition-furniture-vocabulary.md))
- [0005](0005-nested-panel-flattening.md) — Nested Panel figures flatten losslessly into the outer Panel
- [0006](0006-grid-in-grid-nesting.md) — Grid figures nest inside Grid via a recursive cell-tree transport (amended by [0007](0007-nested-grid-alignment.md))
- [0007](0007-nested-grid-alignment.md) — Nested grids render in the parent gridspec, with a reserved heading row (amended by [0085](0085-one-private-matplotlib-touchpoint.md))
- [0085](0085-one-private-matplotlib-touchpoint.md) — One private matplotlib touchpoint, guarded and locked, never a version cap (amended by [0099](0099-titles-align-on-the-plot-area.md))
- [0012](0012-orientation-aware-panel.md) — A Panel has an orientation, inferred from its layers, and its value axis follows it (amended by [0017](0017-pyramid-chart.md))
- [0041](0041-panel-axis-scales.md) — Panel takes axis scales, and a layer group carries its source figure's scale
- [0070](0070-composition-furniture-vocabulary.md) — Panel and Grid take the chart fronts' furniture vocabulary; one grid layout path (amended by [0090](0090-grid-series-label-colours.md))
- [0080](0080-per-axis-stacking.md) — Each value axis of a Panel stacks only its own layers (amended by [0106](0106-bar-stack-groups.md))
- [0087](0087-py-typed-and-public-figure-type.md) — The package ships `py.typed`, the figure type is public, and composition items are settings
- [0090](0090-grid-series-label-colours.md) — A grid gives each series label one colour across its cells (amended by [0104](0104-legend-entries-for-muted-series.md))

## Emphasis and category order

- [0009](0009-emphasis-over-background-theme.md) — Emphasis replaces the background theme; themes are named for their look (amended by [0042](0042-category-sort-and-emphasis-rules.md), [0104](0104-legend-entries-for-muted-series.md), [0109](0109-highlight-cue-only-when-needed.md))
- [0042](0042-category-sort-and-emphasis-rules.md) — Bar-type fronts sort their categories, and a rule fills in per-record emphasis (amended by [0045](0045-emphasis-rules-on-every-front.md), [0079](0079-one-category-index-per-panel.md))
- [0045](0045-emphasis-rules-on-every-front.md) — Emphasis rules reach every front, each selecting its own unit
- [0079](0079-one-category-index-per-panel.md) — One category index per panel places bars, stacks, radial and group layers by label
- [0094](0094-sample-size-on-category-labels.md) — Sample size is a second line of the category tick label, written by the panel
- [0104](0104-legend-entries-for-muted-series.md) — Muted series may opt into the legend, drawn muted and listed last
- [0109](0109-highlight-cue-only-when-needed.md) — A highlight is bolder only where muting does not single it out

## Themes and styling

- [0004](0004-theme-driven-defaults-and-cycles.md) — Themes may supply defaults for chart settings and per-series hatch cycles (amended by [0033](0033-value-labels-across-charts.md), [0048](0048-ink-rendering-attributes-in-themes.md), [0071](0071-theme-default-naming-and-resolver.md), [0081](0081-violin-and-ridge-theme-defaults.md))
- [0027](0027-render-scoped-rc-attributes-in-themes.md) — Render-scoped rc attributes in themes (amended by [0048](0048-ink-rendering-attributes-in-themes.md))
- [0040](0040-json-theme-files-and-config-scopes.md) — Themes travel as JSON diff files, and temporary style changes are context-managed scopes
- [0048](0048-ink-rendering-attributes-in-themes.md) — Ink rendering attributes in themes (amended by [0096](0096-numeric-scatter-hue.md))
- [0058](0058-dark-theme.md) — A dark theme inverts the furniture, not the marks
- [0071](0071-theme-default-naming-and-resolver.md) — A theme default is named for its parameter and read through one resolver (amended by [0081](0081-violin-and-ridge-theme-defaults.md))
- [0072](0072-typing-roles-and-theme-conformance.md) — Every public typing carries one of four role suffixes, and the theme keys are the style types (amended by [0087](0087-py-typed-and-public-figure-type.md))
- [0073](0073-palette-score-gate.md) — A palette is scored by one function, and every predefined theme passes its gate (amended by [0078](0078-palette-gate-warns-at-registration.md))
- [0074](0074-theme-traits-and-palette-leads.md) — A look owns its furniture, a trait composes, a palette is a lead (amended by [0075](0075-furniture-defaults-follow-the-guidelines.md))
- [0075](0075-furniture-defaults-follow-the-guidelines.md) — Furniture defaults follow the guidelines: no legend title, solid grids, and a warning when series outrun the palette (amended by [0077](0077-own-colored-series-take-no-palette-slot.md), [0090](0090-grid-series-label-colours.md))
- [0077](0077-own-colored-series-take-no-palette-slot.md) — A series with its own colour draws none from the palette
- [0078](0078-palette-gate-warns-at-registration.md) — The palette gate warns when a theme is registered, not when one is derived
- [0081](0081-violin-and-ridge-theme-defaults.md) — Themes set the violin inner, the strip jitter and the ridge marks
- [0088](0088-installed-themes-through-entry-points.md) — An installed package registers its themes and names the startup theme through entry points
- [0091](0091-readable-text-floor.md) — Readable text has a 10.5 pt floor in every predefined theme, and text that does not fit is left out
- [0099](0099-titles-align-on-the-plot-area.md) — Titles align on the plot area, left by default, through one theme key (amended by [0100](0100-figure-description-and-caption.md))
- [0100](0100-figure-description-and-caption.md) — A figure carries a description under its title and a caption at its foot, through two shared parameters and eight theme keys
- [0101](0101-rounded-corners-in-display-space.md) — Rounded corners are built in display space, and a rounded heatmap draws tiles (amended by [0106](0106-bar-stack-groups.md))
- [0102](0102-overprint-multiply-composite.md) — Overprinted fills multiply through one rasterized composite per panel

See also 0009, which names the themes for their look, and 0063, which moves the
theme faces out of the wheel.

## Settings and constants

- [0010](0010-fig-size-grid-and-constants-audit.md) — FIG_SIZE becomes a small A4-anchored grid; constants audit fixes (amended by [0068](0068-constants-self-validating-domains.md))
- [0068](0068-constants-self-validating-domains.md) — A constant class is a self-validating domain, checked once at the front
- [0034](0034-per-figure-legend-settings.md) — The legend is a per-figure setting, and outside locations expand to two matplotlib arguments
- [0035](0035-colorbar-setting.md) — The colorbar is a per-figure setting located by edge, and its type takes the setting suffix (amended by [0043](0043-setting-payloads-take-the-setting-suffix.md))
- [0043](0043-setting-payloads-take-the-setting-suffix.md) — Every setting payload takes the `*SettingAttrs` suffix, old names warn for one release (amended by [0067](0067-shared-parameter-table.md), [0072](0072-typing-roles-and-theme-conformance.md), [0087](0087-py-typed-and-public-figure-type.md))
- [0052](0052-chart-prefixed-constants.md) — A constant one chart owns carries that chart's prefix (amended by [0076](0076-line-end-labels.md))

## Axes, scales, and colormaps

- [0037](0037-temporal-axis.md) — The axis kind is a panel snapshot, and date strings are never parsed (amended by [0082](0082-missing-values-not-drawn.md), [0108](0108-date-value-axis.md))
- [0108](0108-date-value-axis.md) — A date value axis reads like a date category axis
- [0056](0056-centred-norm-and-diverging-colormap.md) — A centred norm selects the theme's diverging colormap
- [0095](0095-cut-value-axis-warning.md) — A user limit that cuts length-from-zero marks off from zero warns
- [0096](0096-numeric-scatter-hue.md) — A numeric scatter hue is one panel-wide colour scale with one colorbar
- [0098](0098-overlapping-category-tick-labels.md) — Overlapping category tick labels thin when ordinal and warn when names

## Annotations and reference marks

- [0018](0018-text-annotations.md) — Text annotations ride the layer, with a post-hoc Annotate front (amended by [0043](0043-setting-payloads-take-the-setting-suffix.md))
- [0033](0033-value-labels-across-charts.md) — Value labels are a cross-chart feature with per-geometry placement
- [0036](0036-reference-bands.md) — A reference band is a span type per axis, drawn over the grid and under the marks (amended by [0043](0043-setting-payloads-take-the-setting-suffix.md))
- [0038](0038-stats-annotation-helpers.md) — Annotation statistics degrade to nan, and every rule delegates to a library
- [0055](0055-diagonal-reference-lines.md) — A diagonal reference line is a third line family, defined by slope and intercept in data space (amended by [0093](0093-neutral-reference-lines.md))
- [0059](0059-pairwise-brackets.md) — A pairwise bracket is a fourth reference-mark family, placed on the category axis and stacked automatically
- [0093](0093-neutral-reference-lines.md) — An unstyled reference line draws in the theme's general font color

## Chart fronts

- [0014](0014-histogram-stacking-and-step-defaults.md) — Histogram stacking moves to bar_mode; step edges follow the series (amended by [0080](0080-per-axis-stacking.md))
- [0015](0015-radial-chart.md) — RadialChart is one front with a visual switch, on a projection-aware Panel (amended by [0052](0052-chart-prefixed-constants.md))
- [0017](0017-pyramid-chart.md) — PyramidChart is a mirrored two-series bar front speaking spatial axes (amended by [0107](0107-uneven-error-values.md))
- [0019](0019-violin-plot.md) — ViolinPlot mirrors BoxPlot and draws its inner marks itself (amended by [0081](0081-violin-and-ridge-theme-defaults.md), [0109](0109-highlight-cue-only-when-needed.md))
- [0020](0020-swarm-plot-category-index.md) — SwarmPlot aligns with boxes through a panel category index, not bar slots (amended by [0079](0079-one-category-index-per-panel.md))
- [0021](0021-raincloud-plot.md) — RaincloudPlot assembles the violin, swarm, and box layers with per-layer offsets (amended by [0081](0081-violin-and-ridge-theme-defaults.md))
- [0022](0022-contour-chart.md) — ContourChart draws a gridded surface as lines or fills through one layer
- [0023](0023-heatmap-chart-dicts.md) — Heatmap takes `{x, y, z}` chart dicts; `x` and `y` are labels, not coordinates
- [0024](0024-hexbin-chart.md) — HexbinChart bins dense scatter data into colormapped hexagons (amended by [0035](0035-colorbar-setting.md))
- [0025](0025-stacked-area-chart.md) — StackedAreaChart stacks series over an ordered axis with a panel-computed baseline (amended by [0052](0052-chart-prefixed-constants.md), [0080](0080-per-axis-stacking.md))
- [0026](0026-sankey-chart.md) — SankeyChart draws weighted flows between column-ordered nodes through one layer
- [0028](0028-treemap-chart.md) — Treemap tiles one level of nested part-of-whole data through one layer (amended by [0032](0032-treemap-nesting-depth.md), [0109](0109-highlight-cue-only-when-needed.md))
- [0029](0029-network-chart.md) — NetworkChart draws node-link diagrams from a nodes/edges dict through one layer (amended by [0030](0030-network-weighted-and-grouped-layouts.md), [0109](0109-highlight-cue-only-when-needed.md))
- [0030](0030-network-weighted-and-grouped-layouts.md) — NetworkChart gains the WEIGHTED and GROUPED layouts
- [0032](0032-treemap-nesting-depth.md) — Treemap nests to four levels through the same group rules
- [0044](0044-calendar-heatmap.md) — A calendar heatmap draws one panel per year through the heatmap's cell seam (amended by [0052](0052-chart-prefixed-constants.md), [0091](0091-readable-text-floor.md))
- [0046](0046-bump-chart.md) — A bump chart ranks per period and draws through the line layer (amended by [0052](0052-chart-prefixed-constants.md), [0076](0076-line-end-labels.md))
- [0047](0047-ridgeline-plot.md) — RidgelinePlot stacks per-label density ridges on the category index (amended by [0109](0109-highlight-cue-only-when-needed.md))
- [0049](0049-gantt-chart.md) — A gantt chart puts time on the value axis and stays a bare figure (amended by [0052](0052-chart-prefixed-constants.md))
- [0050](0050-dumbbell-chart.md) — A dumbbell chart is a group layer on the category index, not a bar (amended by [0105](0105-dumbbell-error-bars.md))
- [0105](0105-dumbbell-error-bars.md) — Dumbbell endpoints carry error bars on the row's own line
- [0092](0092-forest-chart.md) — A forest chart is a group layer of bounded intervals with a value column outside the frame
- [0051](0051-scatter-matrix.md) — A scatter matrix is a grid figure composed from scatter and histogram cells (amended by [0052](0052-chart-prefixed-constants.md), [0091](0091-readable-text-floor.md))
- [0057](0057-scatter-error-bars.md) — Scatter error bars are distances drawn in the point's colour (amended by [0105](0105-dumbbell-error-bars.md), [0107](0107-uneven-error-values.md))
- [0060](0060-image-chart.md) — An image is a chart front anchored by an extent, not a setting on other charts (amended by [0062](0062-basemap.md))
- [0062](0062-basemap.md) — The basemap draws unprojected outlines fetched into a cache (amended by [0063](0063-downloaded-theme-fonts.md))
- [0076](0076-line-end-labels.md) — End labels are the line family's direct-label mode
- [0089](0089-heatmap-missing-cells-drawn-as-no-data.md) — A missing heatmap cell is drawn as a hatched "No data" cell, named beside the colorbar (amended by [0101](0101-rounded-corners-in-display-space.md))
- [0097](0097-lollipop-bar-mark.md) — A lollipop is a bar layer that draws a stem and a dot
- [0107](0107-uneven-error-values.md) — An error value is one distance or two, and a record without one draws none
- [0106](0106-bar-stack-groups.md) — A stack group stacks bar series in one slot, and every bar stack splits by sign
- [0103](0103-critical-difference-diagram.md) — A critical difference diagram is a bare figure drawn from a public statistics result

## Distribution and packaging

- [0063](0063-downloaded-theme-fonts.md) — The wheel ships no data: the theme faces download too

See also 0062, which set the principle on the basemap outlines and holds the
cache's own commitments.

## Docs and tooling

- [0011](0011-chart-guide-structure.md) — Chart how-to guides share one structure with real-world data
- [0013](0013-constant-figures-via-chart-fronts.md) — Constant at-a-glance figures render through the chart fronts
- [0016](0016-llms-txt-generation.md) — llms.txt is generated at docs build, with hand-written descriptions guarded by the nav
- [0053](0053-per-chart-reference-pages.md) — The API reference is organized per chart, with clickable signatures
- [0064](0064-adr-supersession-signal.md) — A superseded ADR says so in its frontmatter; the records are not merged
- [0110](0110-shrink-built-docs-site.md) — The built docs site is shrunk after each build; the notebooks stay

## Utilities

- [0039](0039-multi-format-save-figure.md) — `save_figure` takes a list of formats, treats the path as a stem, and always returns the written paths
