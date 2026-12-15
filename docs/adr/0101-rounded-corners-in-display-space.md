---
status: accepted
amended-by: [0106]
---

# Rounded corners are built in display space, and a rounded heatmap draws tiles

Infographic and slide themes draw bars with rounded data ends and heatmaps
as rounded tiles with gaps between them (issue #389). Two theme keys turn
this on: `plot_bar_corner_radius` and `plot_heatmap_corner_radius`, a
radius in points, `None` in every predefined theme. Both are mark keys, so
a `derive_theme` trait may set them (ADR 0074).

## Commitments

- **The outline is built in display space whenever it is read.** A rounded
  bar is the `Rectangle` that `bar` or `barh` drew, re-classed in place, so
  it keeps its colour, edge, hatch, alpha, emphasis, hover registration and
  container. Its path is rebuilt from the bar's corners in display pixels,
  then carried back through the inverted patch transform. Drawing, hit
  tests and data limits therefore read one consistent outline, and the
  radius holds in points at any figure size, zoom and save dpi.
- **Only the data end rounds.** The rectangle's start is the baseline and
  stays square, so a bar sits flat on its axis whatever its sign or
  orientation. In a stack only the outer segment rounds: the panel marks,
  per bar, whether a later layer adds length at its category, and a
  missing or zero bar adds none.
- **The radius clamps at every read** to half the bar's width and to its
  length, so a thin bar ends in a half-round, a short bar rounds to its
  length, a resize that thins a bar reclamps it, and a zero-length or
  missing bar draws as before.
- **Legend swatches stay square,** and the lollipop mark (ADR 0097),
  histogram, gantt and calendar-heatmap cells keep square corners. The
  lollipop and gantt layers draw their own marks and never round them,
  though the lollipop still validates the bar key it inherits. The calendar
  heatmap opts out by a class flag, not by its key prefix, so a per-chart
  style cannot round it.
- **A heatmap keeps two drawing paths, on purpose.** With the radius unset,
  `imshow` draws the matrix as one image, as before. With it set, each cell
  is a rounded tile in one collection, inset by half
  `plot_heatmap_edge_width` on every side, so the axes face shows between
  neighbours in place of the cell borders. This goes against the rule that
  a job has one code path, not a fast path beside a slow one: `imshow`
  draws a large matrix in one image, and drawing thousands of patches for
  every heatmap would slow the default case for a look only some themes
  want.
- **The image stays the colour source and the hover target.** On the tile
  path it is drawn clear, as the etched value steps already do, so the
  colourbar, `norm`, hover, cell value labels and clustered order read the
  same mappable either way. The image goes clear after the colourbar is
  built, since the colourbar copies its alpha. Each tile takes its cell's
  colour and fade from the image. Missing cells (ADR 0089), etched value
  steps and highlighted cells take the same tile shape.

## Considered options

- **A radius in data units, through `FancyBboxPatch`.** Rejected: the
  corners would stretch with the axes and change with the figure size, so
  a theme could not promise a look.
- **An outline computed once, at draw.** Rejected: a later resize or a
  save at another dpi would keep the old radius and the old clamp.
- **New bar patches in place of the drawn ones.** Rejected: the hover
  registration, the container, the emphasis and the value labels all hold
  the drawn rectangles; re-classing keeps them.
- **Rounded patches for every heatmap.** Rejected for the default path, as
  above: a large matrix draws far slower as patches than as one image.
