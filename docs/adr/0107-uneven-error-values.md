---
status: accepted
---

# An error value is one distance or two, and a record without one draws none

A bar, line, pyramid or radial record's `yerr` took one number, while a scatter
point's could also be a `[low, high]` pair (ADR 0057). An interval that is not
symmetric, such as a Wilson interval near zero, could not be drawn on a bar
(#404).

## Commitments

- **One reading of `yerr`.** Bar, lollipop, pyramid, line and radial charts take
  the scatter form: a number, or a `[low, high]` pair of non-negative distances
  below and above the value. The shared validator checks both forms.
- **A record without an error draws none.** The bar keeps its place and its
  value label, and a line's band breaks there. A lollipop chart used to raise,
  and a line used to drop its whole band.
- **A pyramid's high points away from the centre on both sides.** The left side
  draws leftwards, so its two distances swap. ADR 0017 kept `yerr` because a
  mirrored error was symmetric. That no longer holds, so the left chart carries
  its side as a mark: the sign of a zero value cannot tell it.
- **Hover states the interval's two ends**, not the distances. On a stacked bar
  they are the segment's own, as its value line is.
- **On a date value axis the distances count in days.** A line's hover states no
  interval there.

## Considered options

**Interval ends instead of distances** were rejected: `[low, high]` would then
mean one thing on a bar and another on a scatter chart.

**Separate low and high keys** were rejected for the same reason, and a column
of pairs already passes through the `yerr` key remap.
