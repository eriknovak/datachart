---
status: accepted
---

# A date value axis reads like a date category axis

Line and scatter charts take dates as `y`, and the points landed in the right
places. The rest of the chart did not follow. The axis kept matplotlib's full
dates and refused a date format; value labels, the trend line and the Pareto
front raised (#404).

## Commitments

- **The layer reports it.** `value_kind()` is temporal when a layer's values are
  dates, read from the data. ADR 0037 gave each layer's `x` the same role.
- **One look for both axes.** `AUTO` gives a date value axis the concise labels
  of a date category axis, on either side of a panel. Existing line charts of
  dates change their tick labels.
- **One value axis never holds both dates and numbers.** A panel gives each kind
  its own side: the side a figure of that kind is pinned to, else the first
  figure's kind goes left. A mix that remains raises, as it does on `x`
  (ADR 0037). Such an axis would run from 1970, so it showed neither. Cells that
  share an axis count as one, for `x` as well.
- **A figure's tick format follows it to its value axis.** Each axis takes the
  format of the first of its own figures that set one, as scales follow their
  figure (ADR 0041). ADR 0037 took one format for the whole panel, which dropped
  the second and could not tell whose axis `"%g"` was for.
- **A format given to the panel lands on the value axis it fits.** A date pattern
  formats the dates and a value format the numbers, whichever side they are on.
  When both axes fit, the primary one takes it. `"%d"` fits both kinds, and reads
  as a date pattern beside dates.
- **A value label prints the date.** The default is the full date, not the
  concise one: a label stands alone, with no neighbour to complete it.
  `value_format` takes a date pattern there and refuses a number's.
- **Fits and fronts run on date numbers.** A later date is the higher value, so
  "max y" on a Pareto front means the latest date.

## Considered options

**Full dates on the value axis** would have kept the look of existing charts.
They were rejected: the same data would read differently on each axis.

**A separate format setting for the secondary axis** was rejected: the figure
drawn there already carries its own format.
