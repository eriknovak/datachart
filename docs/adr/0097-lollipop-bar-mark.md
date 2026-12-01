---
status: accepted
---

# A lollipop is a bar layer that draws a stem and a dot

Many long, similar bars form dense stripes and heavy ink for little
information (issue #361, data-to-viz caveat 12). A lollipop, a thin stem
from zero with a dot at the value, shows the same ranking cleanly.
`BarChart(bar_mark="lollipop")` draws it. The name follows ADR 0083:
`mark` is taken on `RadialChart` with another domain, so the bar front owns
`bar_mark` and the `BAR_MARK` constant (ADR 0052).

## Commitments

- **The lollipop is a bar layer that changes only its drawing.**
  `LollipopLayer` subclasses `BarLayer`, so it keeps the category slots,
  the sort, emphasis and emphasis rules, hover, and the length-from-zero
  capability. The cut-value-axis warning (ADR 0095) therefore applies, since
  a stem encodes length. The bar chart row builds it when `bar_mark` asks;
  `bar_mark="bar"` builds `BarLayer` and draws exactly as before.
- **The stem and the dot draw opaque.** Both take the series colour laid
  over the axes background at the bar alpha, so the dot shows no darker rim
  where it meets its stem. Stem width, dot size and dot edge width are the
  theme keys `plot_bar_stem_width`, `plot_bar_dot_size` and
  `plot_bar_dot_edge_width`. The stems claim the data limits a bar in the
  same slot would, so a lollipop chart frames its axes like the bar chart.
- **Error bars hollow every dot.** With error bars drawn, each dot is a ring
  filled with the axes background, and the error bar draws above it. A short
  error bar then stays visible inside the ring, where a filled dot would hide
  it. Without error bars the dot is filled. The ring is behaviour, not a
  theme key.
- **Grouped stems sit at half a bar slot's offset.** In group mode each stem
  sits half as far from the category centre as its bar would, so the stems
  of one category read as a group; error bars move with them. This tightens
  requirement 4 of #361, which placed lollipops in the bar slots as they are.
- **Stacked lollipops raise.** `bar_mode="stack"` with a lollipop raises a
  `ValueError` naming both values, from the bar front and from a `Panel` that
  stacks a lollipop figure: a stem stacked on another hides where it starts.
- **The panel marks zero when the stems cross it.** When the values of the
  zero-marking layers on a value axis, pooled, reach both above and below
  zero, the panel draws one line at zero in the neutral reference-line style
  (ADR 0093). Without a bar's edge, nothing else shows where the stems
  pointing up meet those pointing down. A length-from-zero layer (ADR 0095)
  opts in through its zero-line style, resolved at build, so `Panel` names
  no layer class (ADR 0086).
- **The zero line sits just under the lowest stem drawn,** on whatever rung
  the stems take: rung 3 in a bar chart, rung 1 in a `Panel` overlay. It is
  not a reference line on rung 3.5 (ADR 0054, ADR 0093), since it must
  never strike through a dot at zero.
- **The theme's grid drops its category-axis lines.** A thin stem along a
  grid line vanishes into it. The bar front reads the rule from its row
  given `bar_mark`; `Panel` reads it from the lollipop layer, since it
  resolves the theme grid itself. An explicit `show_grid` is kept as given.
- **Value labels sit past the dot,** on the side the stem points to, or past
  the error bar's end when that reaches farther. A muted lollipop prints no
  value, as a muted bar does.
- **The legend key is a short stem with the dot at its end,** hollow when
  the series draws error bars. A dot in the middle of a line would read as a
  line chart's key. `Grid`'s shared legend draws its keys with the same
  handler map as chart legends.

## Considered options

- **A separate `LollipopChart` front.** Rejected in #361: the lollipop is a
  bar chart drawn differently, and a second front would duplicate every bar
  parameter.
- **Lollipops in the bar slots as they are.** Rejected after the mockup
  review: the stems of a pair sat as far apart as bars of full width, and
  the pairs no longer read as groups.
- **A filled dot under error bars.** Rejected: an error bar shorter than the
  dot's radius disappears under it.
- **A dot shape per series for themes without colour.** Out of scope; every
  series keeps a round dot.
