---
status: accepted
---

# A highlight is bolder only where muting does not single it out

A highlighted mark drew at twice its stroke, with a dark outline on markers,
cells and tiles (ADR 0009), whatever stood beside it. Next to muted siblings
that says the same thing twice and reads as heavy. A highlight now draws in
its normal style when every other mark is muted, and takes a light cue
otherwise.

## Commitments

- **The cue draws unless every other mark is muted.** With nothing muted, or
  with any unset mark beside it, a highlight in the normal style could not be
  told from its siblings. A record without a value draws no mark, so it does
  not count. Front z-order holds in both cases.
- **The cue is light.** A stroked mark draws at 1.4 times its width. A filled
  mark takes a thin outline in the theme's text color; a thicker white edge
  only shrank a bar. The factor is fixed, not a theme attribute.
- **An outline is 1.4 times the mark's own edge, above a floor.** The floor is
  0.7 pt, so a theme that draws marks edgeless still shows it. On treemap tiles
  and network nodes the floor is the theme's highlight edge width (1 pt in the
  base theme) instead of the fixed width ADRs 0028 and 0029 gave it: a theme
  with dark borders would draw a fixed 1 pt outline no wider than a plain one.
- **A halo stands in for an outline that would not show.** When the outline's
  contrast with the mark's fill, or with the edge the mark has anyway, is under
  2 to 1, the mark keeps its edge and glows instead: a pale band of its own
  color, 4.5 pt wide. A box always does, as its edge is close to the outline's
  color in every theme. The halo is one flat tint under every mark of the
  layer, so crowded halos neither add up nor cover other data.
- **One chart shows one look.** Once a highlight takes the halo, every highlight
  of the chart with room for it does, its subplots included, so two highlights
  never read as two kinds. A raincloud's cloud and rain glow with its box.
- **Marks that touch keep the outline.** Treemap tiles, histogram bins, stacked
  bars and areas, and ridges have no free space around them to glow in.
- **Heatmap cells and hexbin bins always keep the thin outline.** A muted cell
  fades but stays on the colormap, and its color is its value, so a fade
  alone does not say which middling cells were picked.
- **One chart call decides once.** Its subplots share the answer, so a subplot
  that holds no muted mark draws as its neighbours do. `Panel` decides over
  all its figures; each `Grid` cell decides for itself.

## Considered options

- *Always the normal style.* Rejected: a highlight with nothing muted would be
  invisible.
- *A softer stroke and outline everywhere.* Rejected: a chart that mutes its
  context would still carry an outline it does not need.
- *Heavier strokes, or a ring set off by a gap, where the outline is hidden.*
  Rejected for the halo: strokes at twice the width bring the old weight back
  and only enlarge a dark node, and a ring adds a second frame around a box.
- *The normal style as soon as any mark is muted.* Rejected: a highlight beside
  both muted and unset series would look the same as the unset ones.
