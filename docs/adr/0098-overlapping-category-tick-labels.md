---
status: accepted
---

# Overlapping category tick labels thin when ordinal and warn when names

A category axis labelled every category, whatever the space. A 60-column
heatmap printed 60 labels on top of each other, and a vertical bar chart with
25-character names ran its labels together with no hint how to fix it (issue
#358, data-to-viz caveats 40 and 45). Value axes never had the problem:
matplotlib's locators thin them.

## Commitments

- **The panel answers for its category axes.** `Panel` checks the axis its
  category index labels (ADR 0079), and every axis a layer labels with its
  own categories, read through `Layer.own_category_ticks()`. The heatmap
  names its column and row axes there. `Panel` never names a layer class
  (ADR 0086).
- **Rows a layer places itself are left alone.** Pyramid bands thin their
  own labels and Gantt task rows skip their header and gap rows, both
  through `apply_row_ticks`. The check skips an axis so placed, so a band
  the pyramid cleared is never thinned again or warned about.
- **A polar panel is not checked.** A radial chart's spoke labels sit
  around a circle, where none of the three fixes the warning names applies.
- **The check runs at the figure's first draw**, queued from `Panel.render`
  like the legend fit, once constrained layout has sized the axes. The axes
  grow by 10 to 20% in that layout, so a check at render would thin labels
  that fit and warn on names that fit. It runs once per figure, so later
  draws keep what the first one decided. A composition is a new figure and
  checks again. A queued check makes the figure run its layout once before
  the draw, as a queued legend fit already does; on a heatmap with a
  colourbar that second pass moves the axes by under a pixel.
- **A `Grid` checks at its own first draw.** `Grid` draws once while it is
  built, to align its columns, so its labels are checked and its warning
  fires at the `Grid(...)` line. The alignment then narrows some axes, and
  the check does not run again: in nested grids and multi-subplot cells,
  labels that just fit at the check can overlap in the final figure. The
  legend fit, queued the same way, shares this limit.
- **Overlap is measured on the drawn labels.** Each label is a box of its
  unrotated size, centred where the canvas renderer draws it and turned by
  its rotation. Two neighbours clash when their boxes come within 1.5
  points along the text and across it. The gap is in points, so the result
  holds at any dpi.
- **Ordinal labels thin.** When every category value is a number or a date
  as stored, the axis keeps the first label and every k-th after it, with k
  the smallest step that clears every kept pair. Every category keeps its
  tick mark. Strings that look like numbers are names (ADR 0037).
- **Names are never dropped.** Overlapping names keep every label and warn.
  The warning names the axis and the fixes: horizontal orientation where
  the chart offers it, the axis's tick rotation, or a larger figure.
- **One message warns once per figure.** The figure keeps the messages it
  warned, as the cut-axis warning does (ADR 0095). Subplots or grid cells
  with the same axis and advice warn once; a cell whose advice differs
  warns too.
- **The warning names the caller's line.** At draw time the stack holds
  matplotlib's frames above the package's, so the stack walk skips both.
- **The user's ticks win.** An axis the user gave ticks, tick labels or a
  rotation is left exactly as set, thinned by nothing and warned about by
  nothing.

## Considered options

- **Check at render, inside `Panel.render`.** The warning would name the
  line that creates the chart, but the axes are not yet laid out. Rejected
  by the user for the inexact sizes.
- **Rotate the labels or turn the chart automatically.** Out of scope in
  #358: either changes a chart the user asked for. The warning names both.
- **Wrap long names onto several lines.** Out of scope in #358.
