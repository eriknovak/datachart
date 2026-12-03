---
status: accepted
amended-by: [0100]
---

# Titles align on the plot area, left by default

A figure title was a suptitle centred on the whole figure, while a subplot's
subtitle, a `Grid` cell's title and a nested grid's heading were centred on
their own axes. With a y-axis label or a colourbar beside the plot, the two
centre lines drifted apart, and neither lined up with anything the reader
sees (issue #359, data-to-viz caveats 28 "Align everything with something"
and 33 "Make the title say something").

## Commitments

- **One theme key, one constant class.** `font_title_alignment` sits beside
  the other `font_title_*` keys and takes a `TITLE_ALIGN` member, `LEFT` or
  `CENTER`. The class is checked through the shared `check` (ADR 0068): any
  other value raises its one `ValueError` shape, and `None` means the
  default, `LEFT`. There is no front parameter: a figure's titles align the
  way its theme says.
- **`left` is the default, for every built-in theme.** The title, the
  subtitles and the plot then share one left edge, and a block with one
  edge reads as one unit (caveat 28). The base theme sets the key, so every
  theme made from it, derived ones included, inherits `left`; a theme opts
  out by setting `"center"`.
- **The edge is the drawn plot area, never the figure.** A figure title
  aligns on the axes that hold a chart: the left edge of the leftmost, or
  the centre of their span together. A legend, a colourbar, a grid's label
  row and an empty cell never move it. A fixed-aspect plot (a polar chart,
  an equal-aspect map) aligns on its drawn box, not its layout slot.
- **Figure titles are placed after layout.** The plot area is known only
  once constrained layout has solved, so `anchor_title` records the text and
  its axes, and the layout engine places every recorded title after each
  solve. A figure whose layout is frozen (a `Grid` after column alignment, a
  tight save) places them when it draws. The title keeps the vertical
  position constrained layout gives it, so the space reserved above the
  plot is unchanged. The fallback engine without the margin hook (ADR 0085)
  is this title-placing engine too, no longer a plain
  `ConstrainedLayoutEngine`; it still reads no private name.
- **Axes titles stay in the main title.** A subplot subtitle and a `Grid`
  cell title are written to the axes' main title, moved to `x=0` with left
  alignment under `left`, so `ax.get_title()` keeps reading them. Cell
  titles take the alignment through the label styles a panel snapshots at
  build time, like the rest of their style.
- **A nested grid's heading follows the same rule inside its cell**
  (ADR 0007): it aligns on the drawn chart cells of its own grid, nested
  ones included.

## Considered options

- **Keep `center` as the default, now centred on the plot area.** Rejected
  by the user on 2026-11-30: it fixes the drift but still leaves the title
  aligned with nothing a reader scans from, and caveats 28 and 33 both
  left-align. It changes every titled figure either way.
- **Matplotlib's separate left-title slot (`loc="left"`).** Rejected: the
  centre title then stays empty, so `ax.get_title()` returns `""` for every
  subplot figure under the default theme, and code reading `ax.title` would
  have to reach the private left title.
- **Placing the figure title at build time, from the gridspec.** Rejected:
  the gridspec slot is not the plot area; tick labels, a y-axis label and a
  fixed aspect all move the drawn edge after layout.
- **A hand-written check with `None` raising.** Rejected by the user at the
  branch review: ADR 0068 makes every closed vocabulary a constant class,
  and `plot_gantt_dependency_entry` already reads `GANTT_ARROW_ENTRY` that
  way.
  Reusing `LEGEND_ALIGN` was no option, since it has `RIGHT`.
- **Right alignment.** Out of scope for issue #359.
