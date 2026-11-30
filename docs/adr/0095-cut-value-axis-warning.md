---
status: accepted
---

# A user limit that cuts length-from-zero marks off from zero warns

A bar shows its value as its length from zero. `BarChart(..., ymin=50)` drew
cut bars where 99 looked five times as long as 80, and nothing told the author
(issue #350, data-to-viz caveat 01). The chart is still a legitimate request,
for a zoom the author wants, so the library draws it and says what it costs.

## Commitments

- **A capability marks the marks.** `LengthFromZeroMixin` in the layers base
  module marks layers whose value is their length from zero. Its
  `length_signs()` says whether some mark reaches above zero and whether some
  reaches below it, read from `y_range()`. Bars (pyramid sides included),
  histograms and stacked areas carry it. `Panel` checks the mixin and never
  names a layer class (ADR 0086).
- **A layer that inherits the capability but draws no length opts out** by
  returning `(False, False)`: a Gantt task bar spans its dates, and a
  cumulative outline histogram reads as an empirical cumulative curve, by
  position, unless the panel stacks it, which draws it filled from zero
  (ADR 0014); `length_signs(stacked=...)` carries that. A stack counts only
  when the panel's baseline is zero or percent; a centred stream draws no
  length from zero.
- **Only the panel's own user limits are checked**, after they are applied
  in `Panel._finalize`: the front's, the `Panel` front's or a `Grid`
  override, all of which reach the panel settings. A limit a cell inherits
  through a shared `Grid` axis from another cell is not checked, nor is the
  automatic range. Positive marks warn under a lower limit above zero,
  negative marks under an upper limit below zero. A reversed pair of limits
  spans from its smaller value to its larger, so `ymin=110, ymax=0` keeps
  zero and stays silent.
- **Only a linear value axis is checked.** Log, symlog and asinh axes draw
  no length from zero to cut. A polar panel and a bare layer are skipped.
- **Twin axes are checked per value axis** (ADR 0080), the secondary one
  against `ymin_right` and `ymax_right`.
- **The message names the axis by role and by letter**, the side and the
  value as the user gave it: "The value axis (y) lower limit is 50, above
  zero, …", then the fix, dropping the limit or using a line or dumbbell
  chart. The role
  matches the composition fronts, whose `ymin` addresses the value axis in
  either orientation; the letter matches the chart fronts.
- **One message warns once per figure.** The figure keeps the messages it
  warned in `_warned_value_axis_cuts`, so several bar layers or subplots
  under one limit warn once. A composition is a new figure and warns again.
  Python's default filter shows a message once per calling line, so a
  composition on a line of its own shows it a second time.
- **The warning names the caller's line.** A stack walk finds the first
  frame outside the package, since the package's Python 3.10 floor lacks
  `warnings.warn(skip_file_prefixes=...)`. A fixed `stacklevel` would name
  a library line, and the rendered guide would show an internal path.
- **The figure renders exactly as before.** Only the warning is new.

## Considered options

- **Refuse the limit, or clamp it to zero.** Rejected: a zoom can be
  deliberate, and the standard `warnings` filters silence the warning.
- **Check the final axis range instead of the user limits.** Rejected: the
  automatic range of a bar axis always reaches zero, so only a user limit
  can cut it, and comparing against the settings names the value the user
  typed. The shared-axis case it would add needs a figure-level pass after
  every `Grid` cell renders, for a rare layout.
- **Have `Panel` list the bar-family layer classes.** Rejected by ADR 0086:
  a capability is a mixin, so a new chart family opts in where it is defined.
