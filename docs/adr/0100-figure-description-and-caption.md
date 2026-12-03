---
status: accepted
---

# A figure carries a description under its title and a caption at its foot

A report chart states its finding in the title, gives the measure and unit in a
quieter line beneath it, and closes with a line at its foot that names the
source. datachart had no slot for either line (issues #387 and #388). Users
folded the unit into the title with a newline, where it took the title's size
and weight, or added a raw `fig.text` that ignored the theme and collided with
the x label, because constrained layout reserved no room for it.

## Commitments

- **Two shared parameters, named after ggplot's roles.** `description` is the
  line under the title and `caption` the line at the foot. `subtitle` was no
  option: it already names the series on every front. Both are
  `Optional[str] = None` rows of the shared-parameter table (ADR 0067), so
  every chart front, `Panel` and `Grid` declare them alike. A value that is not
  a string raises `TypeError` naming the parameter and the value's type; an
  empty string draws no line. A line may hold `"\n"` breaks.
- **The description wraps to the space the layout gives its plot.** It breaks
  between words at the width of the layout slot of the axes it aligns on: the
  figure's axes, a grid cell's own axes, or a nested grid's drawn cells,
  measured from where the aligned text starts. The slot is the plot area,
  except for a fixed-aspect plot such as an equal-aspect heatmap or a radial
  chart, which is drawn narrower than its slot; there the text may run past the
  drawn plot but stays in the slot. The slot's width does not follow the text's
  height, so a long description cannot shrink a fixed-aspect plot away (decided
  by the user on 2026-12-03). Its own `"\n"` breaks are kept, and a word wider
  than the slot keeps a line of its own. The layout engine re-wraps it before
  each layout and reruns the layout, three times at most, while the solved
  width breaks it into other lines, so the reserved height fits the lines
  drawn. A source line matplotlib reads as math, with an even number of
  unescaped dollar signs, keeps each math span whole; a plain line splits at
  spaces, and a wrapped piece that would read as math gets its dollar signs
  escaped, so wrapping never turns plain text into math (decided by the user on
  2026-12-03). A grid row's title is re-stacked above its re-wrapped
  description. The caption does not wrap: a source line is short, and the user
  asked for wrapping on the description only (2026-12-03).
- **Eight theme keys beside the title's.** `font_description_*` and
  `font_caption_*` (size, colour, style, weight) follow the `font_title_*`
  block in the base theme, and a theme that owns its title keys sets its own.
  Every predefined theme keeps both lines at 10.5 pt or more (ADR 0091), weight
  `normal`, the description smaller than the title, and a colour one step
  quieter than the title that keeps 4.5:1 text contrast on the figure face; a
  dark theme carries a light grey (ADR 0058). Both lines share one grey per
  theme, as the infographic theme mockup approved on 2026-12-02 draws them. The
  words are content, never a theme default.
- **The lines align as titles do.** Both follow `font_title_alignment` and
  anchor on the drawn plot area through the title anchoring of ADR 0099: under
  `left` their left edge is the title's, under `center` all three centre on the
  plot area.
- **Constrained layout reserves their height through its public `rect`.** The
  layout engine measures each line, lays the plot out in a band that leaves
  room for it, then places the description under the title (or in the title's
  place when there is none) and the caption at the figure foot, with the figure
  x label lifted above it. The caption keeps 12 pt from the chart above it,
  three times the 4 pt gap between the title and the description, so the source
  reads apart from the plot; the same gap separates it from the x label or the
  plot in a grid footer or cell, where a caption row of its own gives back the
  layout's padding on both sides of the row (asked by the user on 2026-12-03).
  An outside-top legend sits between the description and the axes; the caption
  sits below every tick label, x label, bottom legend and bottom colourbar. The
  band is set for one layout and the caller's own `rect` restored after it, and
  a figure without either line keeps the whole figure, so its axes positions
  equal those of the release before. The lines are measured with a fresh Agg
  renderer at the figure's dpi now, since a text keeps the renderer of its last
  draw, which may hold another save's dpi. No private matplotlib name is added
  (ADR 0085).
- **In a `Grid`, the grid's own lines are figure-level** and a cell keeps its
  figure's lines inside its cell. A cell whose figure carries a line splits its
  slot into thin rows: its title over its description above the plot, its
  caption below it. The title moves into that row only when there is a
  description, so it can sit above it; a caption-only cell keeps its axes
  title. This amends ADR 0099, whose cell titles always stayed in the axes'
  main title: a described cell's `ax.get_title()` now reads `""`. The cell
  stays a panel cell, so axis sharing, the grid legend and its legend cell
  index are untouched. The cell's lines take the label styles its panel
  snapshotted at build time, as its title does. A cell with lines may be
  shorter than a row neighbour without them; a row stays level only when its
  cells carry the same lines, as a nested grid beside a plain cell already
  behaves (decided by the user).
- **A nested grid stacks its lines in its own rows** (ADR 0007). Its
  description sits under its heading in the heading row; its caption hangs
  under its x label in the footer row, or takes a thin last row of its own when
  it has no x label or a bottom legend comes after it. Both align on the nested
  grid's own drawn cells. Subplot figures and the scatter matrix carry their
  lines into a grid cell through their grid node.

## Considered options

- **Folding the description into the suptitle.** Rejected: one text artist
  has one style, so the line could not be quieter than the title.
- **Lifting the figure margins through constrained layout's private margin
  step.** Rejected: ADR 0085 keeps one guarded private touchpoint, and the
  public `rect` gives the same band with no new private name.
- **Drawing a cell's lines as axes children, padding the axes title.**
  Rejected: the caption would have to clear a colourbar that constrained
  layout places outside the axes, the outside-legend fit would need to know
  the description, and an axes child that reaches past a colourbar is
  counted twice by the layout.
- **Reserving the line bands per grid row, so every cell of a row gives up
  the same height.** Rejected by the user on 2026-12-03: more layout code
  and a rule for row-spanning cells, for a level row the tickets do not ask
  for.
- **A tight option on `save_figure`.** Out of scope: a tight save through
  `savefig(bbox_inches="tight")`, as the notebook display saves, keeps the
  caption, and neither ticket asks for a new parameter.
