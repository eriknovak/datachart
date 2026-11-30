---
status: accepted
---

# Sample size is a second line of the category tick label

A box of 8 values looked as solid as a box of 1,000: `BoxPlot`,
`ViolinPlot` and `RaincloudPlot` never said how many values stood behind
each summary (issue #360). `show_count` (ADR 0083) now adds `n = <count>`
under each category label.

## Commitments

- **The count is the summarised values.** A layer counts the finite
  values it draws per label, at build time, from the same grouping it
  summarises; a missing value (ADR 0082) is not counted.
- **The panel writes it, through the category index (ADR 0079).** Each
  counting layer hands the panel its counts per label; the panel appends
  them as a second tick-label line after every other tick setting, the
  caller's own `xticklabels` included, so the label keeps its font and
  size and survives `Panel` and `Grid`. Rejected: a text artist under each
  body, which needs its own spacing and clipping.
- **One count per body.** A split violin gives one per half, in split
  order (left or lower half first), joined as `n = a | n = b`. Layers at
  one label add theirs in layer order, but a layer whose counts repeat the
  previous ones there adds nothing, so a box over a violin of the same
  values reads `n = 151` once. A raincloud counts through its box only.
- **A shared category axis draws no counts.** Subplots and grid cells
  sharing the category axis share one tick formatter, so one axes' counts
  would print on all of them; they warn and draw none. A panel's own twin
  value axis does not count as sharing. Rejected: unsharing the formatter,
  which brings back the inner labels sharing hides.
- **Horizontal keeps the second line.** The count sits under the name on
  the y tick label, right-aligned beside the axis like the name.
