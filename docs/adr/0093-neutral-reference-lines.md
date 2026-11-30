---
status: accepted
---

# An unstyled reference line draws in the theme's general font color

A `vlines`, `hlines` or `dlines` entry with no colour fell back to
matplotlib's first cycle colour (ADR 0055). On the default theme that is the
blue of the first series, at 0.7 alpha and drawn above the marks (ADR 0054),
so a zero line read as a data series and cut through the markers it crossed
(issue #370). The ink, quill and grayscale themes set their own neutral
colours; the default theme and the six derived from it (ADR 0074) did not.

## Commitments

- **An unset colour is the general font colour.** It is the one theme key
  every predefined theme sets: the six derivations inherit the default's
  black, dark sets its light text colour, minimal, sketch and quill their own.
  At the line's 0.7 alpha, black draws as dark grey on a white page. The
  annotation arrow colour was the other candidate; it is not consistent
  across derivations, since the outlined trait sets it black.
- **The theme keys stay `None`.** A theme that sets `plot_vline_color`,
  `plot_hline_color` or `plot_dline_color` keeps its colour, and a colour in
  the line's `style` still wins. Setting the colour in the base theme instead
  would hand black to every theme built from it, dark included.
- **Resolved when the layer is built.** The layer's reference-line resolver
  fills the colour after the style getter, so composition copies a concrete
  colour and the panel draws no default of its own. A theme with no font
  colour falls back to black, as the other readers of that key do.
- **Brackets follow the horizontal line**, as ADR 0059 commits them to, in
  colour and width; their text keeps sharing the line's colour.
- **The default width is 0.8 pt**, down from 1 pt, for every line family and
  the bracket. It is the base theme's spine width, so a reference line weighs
  as the frame does. At the 100 dpi figures render at, that is about 1.1 px,
  close to the stem of the 10.5 pt floor text (ADR 0091), so the line stays
  visible beside it. A theme or a line's `style` may still set its own width.
- **Out of scope.** Bands keep the muted grey (ADR 0036), the gantt today
  line its `today_color`, width and alpha, and the draw order its 3.5 rung
  (ADR 0054).

This amends ADR 0055, whose diagonal line followed the horizontal line in
resolving `None` to the first cycle colour.
