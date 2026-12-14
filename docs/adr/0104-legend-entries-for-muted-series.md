---
status: accepted
---

# Muted series may opt into the legend, drawn muted and listed last

Emphasis keeps background series out of the legend (ADR 0009). That suits
context the reader need not name, but fails when the muted series carry a
meaning of their own, such as "squares: models served in a slower mode".
Callers then rebuilt the legend in matplotlib after the chart call, and that
legend drifted from the theme's legend style (issue #405).

## Commitments

- **An opt-in key on the per-figure legend setting.** `legend` takes
  `show_muted: bool`; `None` falls back to the theme attribute
  `plot_legend_show_muted`, which every predefined theme leaves `False`. No
  new front parameter: the key rides the setting of ADR 0034.
- **Only a series muted as a whole gets an entry.** A layer that draws all
  muted passes its legend label when the key is on. Muted records or groups
  inside one series (per-record emphasis, a muted hue, box, Gantt or treemap
  group) still add no entry.
- **The handle is the series' own key.** It is the drawn artist, or the key
  the layer already builds from the drawn look (a contour's stand-in line or
  swatch, a box or violin body copy), so it carries the muted color, alpha
  and stroke the series draws with. No muted look is defined for the legend
  alone.
- **Muted entries come last.** The panel marks the artists its muted layers
  drew, a layer marks the key it builds, and the legend moves marked entries
  after every other entry, keeping their relative order. A grid-wide legend applies the same order across its cells.
  There a label keys in colour when any cell draws it unmuted, rather than as
  its first cell draws it (ADR 0090); only labels muted in every cell are
  listed last.
- **The outer call decides.** In a `Panel` the outer `legend` setting decides
  for every composed figure. In a `Grid` a set value decides for every cell;
  an unset one leaves each cell its own figure's setting.

## Considered options

- **A separate legend block or title for muted entries.** Rejected for now:
  ordering alone reads as highlighted first, context after, and a block adds
  layout to every legend location.
- **Fully muted groups inside a series.** Deferred: each group-colored layer
  builds its own legend keys, so covering them touches every such layer for
  no figure that needs it yet.
