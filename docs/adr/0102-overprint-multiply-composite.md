---
status: accepted
---

# Overprinted fills multiply through one rasterized composite per panel

A two-ink print look, such as a risograph's blue and red, darkens where two
inks cross: the overlap shows the inks multiplied. Matplotlib composites every
artist with alpha over what lies beneath it. Where a red fill crosses a blue
one, the overlap is a mix lighter than either fill, and it changes with the
draw order. A theme could only lower alpha, which washes out every fill
(issue #390).

## Commitments

- **One theme key, one constant class.** `plot_overprint` takes an
  `OVERPRINT` member. `MULTIPLY` is the only one; another overprint mode is
  added only when a theme needs it. The class is checked through the shared
  `check` (ADR 0068), and `None` means off. The base theme sets `None`, so
  every built-in theme is off. There is no front parameter.
- **Overprinted marks are fills that overlap by design.** Area fills and a
  line's error band, stacked-area bands, regression confidence bands, overlay
  bars and histograms, ridgeline bodies, the density fills on a scatter
  matrix's diagonal and scatter points, on cartesian and radial axes. A
  layer declares it with `OverprintMixin`, so `Panel` never names a layer
  class (ADR 0086). The panel withholds it where nothing overlaps: stacked
  and grouped bars, slotted histograms and pyramid sides.
  Lines, error bars, text, value labels and furniture never overprint.
- **A mark is the unit that multiplies.** One series' bars, one scatter
  collection, one area or band, each ridge body and each density fill are
  one mark each. Points of one series that overlap still blend with alpha
  among themselves.
- **The exact multiply, in numpy.** A fill of colour S and alpha a over a
  backdrop B gives (1 − a)·B + a·B·S. Each mark renders into its own
  offscreen Agg buffer at the target renderer's size and dpi. The marks
  multiply into one factor F = Π(1 − aᵢ + aᵢ·Sᵢ), which no draw order changes.
  The result is one straight-alpha image with coverage 1 − Π(1 − aᵢ) whose
  colour is chosen so that, laid over the backdrop, it gives B·F. The
  backdrop is the axes face rendered offscreen over the figure face, so a
  round polar face stays round.
- **One composite per panel, in the host axes.** The `Overprint` artist
  takes every overprinted mark of a panel, twin-axis fills included, so they
  multiply with each other over the host face. Its zorder is a hair under the
  lowest mark's, and it draws in place of the marks.
- **The marks stay in the axes, drawing nothing themselves.** Legend handles,
  data limits and emphasis read them as with overprint off. Their `draw` is
  replaced on the instance, and a composed copy of the panel builds its own
  composite on the copies.
- **The composite is rebuilt on every draw, once per save.** Matplotlib runs
  a layout pass before it renders. That pass swaps the renderer's draw
  methods for plain-function no-ops, while every real renderer draws through
  a method. The composite reads that before rasterizing starts and skips the
  pass. This reads no private matplotlib name (ADR 0085), and it holds from
  matplotlib 3.10, whose no-ops are bare lambdas, to 3.11, whose wrap the base
  methods.
- **Raster output is exact; vector output embeds one image.** The Agg
  canvas, PNG and the inline notebook figure get the exact multiply. The
  composite reports itself rasterized, so PDF and SVG embed it as one image
  at the save dpi, while text, lines and furniture stay vector.
- **Under the hover extra, overprint is off on screen only.**
  `show(interactive=True)` warns once per figure. After it, each on-screen
  draw hands every mark its own draw back, so the screen equals overprint
  off, twin axes included. A save still multiplies, so a figure saved after
  an interactive show stays overprinted. The user chose this over turning
  overprint off for good.
- **The cost bound covers raster saves.** Saving a 6 × 4 inch chart of two
  overlapping areas as a PNG at 150 dpi takes at most twice as long with
  overprint on, with the chart built outside the clock (about 1.6 times when
  measured). PDF and SVG saves are not bound: without overprint they are
  cheap, so the composite's 20 to 30 ms make them about 2.4 to 2.7 times
  slower. The user accepted this.

## Considered options

- **Lowering alpha.** Rejected: it is what a theme can do today. The overlap
  stays lighter than either fill and still depends on the draw order, and every
  fill washes out.
- **Overlap polygons filled with the multiplied colour.** Rejected:
  matplotlib has no boolean path operations, and shapely would be a new
  dependency for one look. Alpha-graded fills and antialiased edges would
  still need a raster step.
- **Native PDF or SVG blend modes.** Rejected: neither matplotlib backend can
  emit one, and Agg has none, so the raster output would still need this
  composite.
- **A per-artist `agg_filter`.** Rejected: a filter sees only its artist's
  own pixels, never the backdrop, so it cannot multiply.
- **One composite per zorder stratum.** Rejected: the multiply between
  strata would no longer be exact.

## Consequences

- **The lowest mark sets the stacking.** When a scatter's confidence band
  overprints, the composite takes the band's zorder, so the scatter points
  draw under the regression line, its error arrows and spans. On a twin
  axis, the twin's fills draw under the host's lines. The draw-order ladder
  of ADR 0054 still holds for every mark that does not overprint, and with
  the key off for every mark.
- **The composite is a raster in every format.** Zooming a PDF shows its
  pixels at the save dpi, unlike the vector text and lines around it.
- **Overprint costs one offscreen render per mark per draw.** A figure with
  many overprinted marks draws more slowly in proportion. A pyramid,
  stacked bars and grouped bars pay nothing, since none of their marks
  overprint.
