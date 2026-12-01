---
status: accepted
---

# A numeric scatter hue is one panel-wide colour scale with one colorbar

`ScatterChart` read every `hue` column as categories, so a numeric hue cycled
its values through the series palette and no colour read as more than
another, while `ParallelCoords` already mapped a numeric hue onto a
sequential ramp (#352). The scatter now takes the same decision through one
shared helper, and several choices beyond the issue had to be made once the
hue became a scale rather than a set of groups.

## Commitments

- **One rule decides "numeric", in one helper.** A hue is numeric when every
  value that is not missing is a number, bools excluded; the helper in
  `colors.py` makes that call and resolves the colormap for both the scatter
  and parallel layers, so the two fronts cannot drift. Missing means None,
  NaN or an infinity, through the library's one missing-value check. The
  scatter decides per series and parallel coordinates per call, since a
  scatter series that is not numeric keeps its own palette colors beside a
  numeric one.
- **The panel owns the scale, over every numeric hue it holds.** A colour
  scale is a cross-layer concern like bubble sizes and shared bins: the panel
  pools the hue values of every scatter in it, on either y-axis, and builds
  one scale in the first such layer's colormap and norm. That layer draws the
  one colorbar, with its own colorbar setting. One colour then means one
  value across series, composed figures and a twin axis; subplots keep a
  scale each because each is its own panel. The scale spans every record, so
  an emphasis role mutes a point and never rescales the rest (as #210 fixed
  for parallel coordinates).
- **Colour carries the value, so the series take a marker and a neutral
  swatch.** A numeric-hue series keeps one legend entry, drawn in the muted
  colour (or outlined in it, for a hollow marker), because a swatch in the
  series' first point colour would claim a series colour that does not
  exist. Numeric-hue series sharing the scale take distinct markers when the
  theme cycles none, so the marker tells them apart; this narrows ADR 0048,
  where an unset marker cycle meant every series kept the theme's marker.
  The five markers repeat past five such series. A numeric-hue series takes
  no slot of the series palette, so it neither shifts a composed series'
  color nor counts toward the palette's overflow warning.
- **A thin outline keeps the pale end visible.** Numeric points draw an edge
  in `plot_scatter_hue_edge_color`: a mid grey by default, and the theme's
  own ink in themes whose scatter points carry an ink outline (ink, hatch,
  slatehatch, sketch, quill and the outlined trait), so numeric points match
  every other mark there.
- **The colorbar takes the points' opacity.** The scale is a matplotlib
  colorizing artist with the scatter alpha, so a colour reads the same on the
  bar and on a point.
- **A centred norm takes the diverging colormap**, the heatmap's
  `plot_heatmap_cmap_diverging` (ADR 0056), with no scatter key of its own,
  and a range holding one value is widened once at build, so the
  points and the bar agree on where it sits.

## Considered options

**One scale and one colorbar per series** was rejected: two bars stacked on
the right edge, and one colour meant two values.

**Rejecting several numeric-hue series on one axes** was rejected: it breaks
composing two numeric-hue scatters with `Panel`, which is the library's main
promise.

**A scale per y-axis on a twin panel** was rejected: a hue value does not
depend on the y-axis a point uses, and two bars would need their own layout.

**Dropping the series' legend entries under a numeric hue** was rejected:
the series could no longer be told apart at all.
