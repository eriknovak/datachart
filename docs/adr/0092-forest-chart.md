---
status: accepted
---

# A forest chart is a group layer of bounded intervals with a value column outside the frame

A forest chart (issue #364) compares point estimates with their confidence
intervals across named rows, judged against a reference band or line. The
closest fronts each miss a part: the dumbbell chart (ADR 0050) has no
interval, the bar chart with error bars stresses the distance from zero, and
the scatter chart's error bars sit on a numeric axis. The SLM4IE
equivalence-test figure had to place rows by hand on a scatter chart and add
a twin axis for its value column.

## Commitments

- **A `GroupLayer` on the category index**, like the dumbbell chart (ADR
  0050), so sort, emphasis and the shared category order come for free and
  `orientation` (default horizontal) sets the category axis.
- **Records hold bounds, not distances.** `{label, estimate, low, high,
  group?, text?, emphasis?}`, with `low ≤ estimate ≤ high`. Intervals are
  routinely asymmetric and reported as bounds, so the scatter chart's
  distance form (ADR 0057) would make every caller subtract. A missing
  estimate keeps its row and draws no mark (ADR 0082).
- **Groups are blocks, not series.** Records with a `group` are drawn in
  first-seen group order; each block opens with a header row — the group
  name as a bold tick label with no mark — and blocks are separated by that
  row. All rows share one colour: the headers already name the groups, so a
  colour and legend entry per group would say it twice. A group takes its
  own colour or marker only through a per-group style.
- **The value column sits outside the frame.** `show_values` prints one
  cell per row past the far spine, aligned to its row, in axes coordinates
  with layout participation, so the layout shrinks the plot area to fit it.
  Grid lines and reference bands never run under it. No twin axis: layout,
  saving and composition treat it like other value labels. The cell reads
  `estimate [low, high]` in `value_format` unless a record gives `text`.
- **Table-like layout.** Header rows sit flush left and row names are
  indented under them, left-aligned, so group membership reads at a glance.
  A thin rule separates blocks across names, plot and value column; rules
  are the one line allowed under the column. The value column has a heading
  (`values_title`) level with the top of the frame. Each cell splits into a
  right-aligned estimate and a left-aligned `[low, high]` bracket, so the
  column scans as numbers; a `text` cell or a missing estimate (`n/a`)
  starts at the column's left edge. Intervals draw end caps by default, so
  an end that lands on a band edge stays visible. An interval past the axis
  limit ends in an arrowhead at the frame.
- **Vertical orientation** puts the cells above the frame as two lines
  (estimate, then bracket), ties each group name to its block with a short
  bracket line under the tick labels, and wraps or rotates names that do
  not fit flat. Two-line cells crowd past about seven rows; that is the
  documented cost.
- **Marks draw above reference lines.** Reference lines sit at zorder 3.5
  (ADR 0054) and a user style cannot move them, so the forest marks default
  to zorder 4: a zero line never cuts a marker. The rung table of ADR 0054
  is unchanged; this is the chart's own theme default.
- **Own style family.** `plot_forest_*` theme keys (marker, size, colour,
  zorder, interval width, cap size, header weight, indent, rule colour,
  value-column gap), with interval defaults copied from the scatter
  error-bar keys so the two read alike across charts (ADR 0071 naming).
- **No margin option.** An equivalence margin is a reference band and a
  zero line a reference line (ADR 0036); the front adds nothing for them.

## Considered options

- **Value column inside the frame**, by stretching the value axis to leave
  a strip. Rejected: grid lines and bands would run under the text, and the
  stretch distorts the axis the reader judges intervals on.
- **Names right-aligned against the axis.** Rejected: headers would differ
  from names by position and weight alone, and a row with a missing
  estimate would look like a header.
- **Estimate-only cells in the vertical form.** Rejected in favour of the
  same content in both orientations; the crowding cost is documented.
- **A colour per group by default.** Rejected as redundant with the header
  rows; it also forces a legend that a single-colour forest plot does not
  need.
