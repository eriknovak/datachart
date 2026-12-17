# datachart

A Python data visualization package built on matplotlib: a simple chart API over a
global style configuration, with composition of charts into overlays and grids.

## Language

### Composition

**Layer**:
One drawable unit — a single line, bar series, scatter series, histogram, box group,
heatmap matrix, or parallel-coords set — that knows how to put its marks on a
matplotlib Axes. Owns its resolved style, z-order, and legend label; knows nothing
about sibling layers.
_Avoid_: plotter, series (for the drawable), plot function

**Panel**:
A group of layers sharing one coordinate space. Owns everything cross-layer: color
assignment, bar slotting, shared parallel-coords normalization, axis scale and
limits, grid, ticks, legend assembly, and twin-axis assignment. Also the public composition front
(`datachart.utils.Panel`) that overlays rendered figures into one panel.
Panel figures nest: a nested panel flattens into the outer one, keeping its
per-figure prefs while the outermost call supplies all panel-level furniture.
Axis scale, value tick format and bar mode are the exceptions: axis scale and
value tick format are stamped onto each layer group as prefs rather than held
as furniture, so they survive nesting and follow their group to whichever axis
twin assignment sends it to (ADR 0041, ADR 0108), and a source figure's own `bar_mode` is adopted by a panel that
sets none (ADR 0005). A dropped scale renders a clean but misleading chart
where a dropped label or limit is visible.
A panel has an orientation, inferred from its orientable layers (horizontal
only when all of them are); its value axis follows it.
_Avoid_: overlay (for the concept), subplot, axes group

**Value axis / category axis**:
The two axes of a panel named by role, not by letter: the value axis carries
the quantities (y in a vertical panel, x in a horizontal one), the category
axis the positions or labels. The secondary axis is always a second value axis
(`twinx` vertical, `twiny` horizontal); the `y_axis`, `ylabel_*`, `ymin*`/`ymax*`,
`scaley`/`scaley_right` and `ytick*` parameters address the value axis in either
orientation, `xlabel`/`xmin`/`xmax`/`scalex`/`xtick*` the category axis. The two
value axes scale independently; the category axis has no twin, so it has no
`scalex_right`. A date value axis holds the dates a line or scatter chart plots
as values; one value axis never holds both dates and numbers (ADR 0108).
_Avoid_: left/right axis (for the concept — those are the vertical spellings)

**Grid**:
An arrangement of figures in rows and columns — the public front
(`datachart.utils.Grid`) takes nested rows (the layout you can see; `None` for a
blank cell) or a flat list with `max_cols`/`layout_spec`, and redraws each
figure's panel into its cell. Grid figures nest inside Grid (never inside
Panel): a nested grid occupies one cell and rebuilds its own layout there in
the parent's gridspec, so its axes envelope aligns with sibling cells; its
title becomes a subtitle-sized heading row, its `xlabel`/`ylabel` a footer row
and a left column (figure-level `supxlabel`/`supylabel` at the top level), and
its axis sharing stays local. The front takes the shared figure-level
parameters of the chart fronts (ADR 0070): title, labels and one grid legend
apply to the figure; `show_grid`, limits and `aspect_ratio` override every
cell only when given. A series label draws in one colour across all cells
(ADR 0090), and the grid legend lists each label once.
_Avoid_: grid layout (for the front), figure grid

**Projection**:
The coordinate space kind of a panel — cartesian or polar. Inferred from the
panel's layers, carried on the metadata transport, and honored when composition
recreates axes: `Panel` merges like with like (mixed projections are an error,
as with orientations), `Grid` gives each cell its own projection.
_Avoid_: polar mode, chart geometry

**Radial visual**:
The mark family a `RadialChart` draws — line, bar, scatter, or histogram —
selected by its `mark` parameter for the whole figure. Mixing visuals in one
radial panel is `Panel`'s job.
_Avoid_: radial chart type, type (for the parameter), sub-chart

**Bar mark**:
How a `BarChart` draws each value, selected by its `bar_mark` parameter for the
whole figure: a filled bar, or a lollipop — a thin stem from zero with a dot at
the value. A lollipop keeps every bar capability (slots, sort, emphasis) and
changes only the drawing; it takes no stack mode and no stack group.
_Avoid_: mark (that is the radial visual), marker, pin

**Bar slot**:
A bar layer's assigned lane within a category's group of bars. Slots divide the
bar width of a category evenly, and the group is centered on the
category position — so numeric-x layers and ticks line up with group centers.
A lollipop sits at half its slot's offset, so a category's stems read as one
group. Bars of one stack group share a slot.
_Avoid_: bar offset (for the concept), dodge

**Stack group**:
Bar series that stack in one bar slot of a grouped bar chart, named by
`stack_group`. A panel stacks the series of one name on one value axis, across
the figures it composes; a series without a stack group keeps a slot of its
own. Positive bars rise from zero and negative ones fall from it, as in the
stack mode (ADR 0106).
_Avoid_: stack (for the group), bar group (the bars of one category), stack mode

**Category index**:
A panel's shared map from category label to position on the category axis,
built as the first-seen union of labels across every category layer — bars,
radial layers, and the group-oriented layers (box, swarm, violin) — and handed
to each through the `DrawContext`. Positions are 0-based. Each layer places a
value at its label's position; a series missing a label leaves that slot
empty. The panel sets the category ticks (or radial spokes) from it once;
layers never place their own categories.
_Avoid_: box positions, group order (for the map)

**Swarm**:
A `SwarmPlot` layer — every raw observation of a group drawn as a point at
that group's category-index position, spread across the category width in
one of two modes: `swarm` (beeswarm — non-overlapping offsets computed from
the marker size) or `strip` (seeded uniform jitter). Overlaid on a box of the
same groups it shares the center; several swarm layers overlay at the same
position in distinct colors rather than dodging, and pack as one cloud so no
point covers another.
_Avoid_: beeswarm (for the chart), strip plot (for the chart), dot plot

**DrawContext**:
The frozen per-layer instructions a panel hands to a layer at draw time — z-order,
legend label, assigned color, and bar slot placement.
_Avoid_: settings (for this), kwargs

**Surface**:
A filled layer that reads as background — stacked area bands, a filled contour,
hexbin tiles. In a `Panel` overlay it draws under the marks, and reference lines
always draw over it.
_Avoid_: raster (for this), fill layer

**Chart front**:
A public chart function (`LineChart`, `BarChart`, …) — its signature is the
allowlist of what the chart supports, its body is any check on what it names
and one engine call with its arguments; it builds no charts structure, no
settings dict, and does not draw.
_Avoid_: chart class, chart type (for the function), attrs dict, forwarding dict

**Key split**:
How the engine sorts a front's arguments: sixteen shared per-chart keys plus
the row's `chart_keys` are indexed against the charts; a row's `figure_keys`
pulls a shared key back to the figure (the pyramid's mirrored `xticks`); every
other argument is a figure setting by complement. Declared on the chart kind,
performed once in the engine, never re-decided in a front.
_Avoid_: forwarding, per-chart dict / settings dict (for the mechanism)

**Chart kind**:
The one record of what a chart front *is* — its layer class, record shape,
projection, group / bare / gridless flags, emphasis unit, dataset policy and subplot
rules, rejected parameters, key split, legend default — held as a frozen
`ChartKind` row in one table and read through one accessor. The engine,
builder, and composition branch on the row, never on the chart-type string;
a front with no row fails before drawing.
_Avoid_: chart config, chart registry, chart-type table

**Record shape**:
What one chart's `data` is, declared on the chart kind: a list of records
carrying named keys, or one dict (a grid, links, a tree). For a record front
the row names its canonical keys and which are required; a grid front names
none.
_Avoid_: data format, input shape, 2D data

**Canonical key**:
The name a record's field has once the builder has read it — `x`, `y`,
`label`, `value`, `start`, `end`, `source`, … — as the row declares it. A
caller may store a field under any name and say so through the key's remap
parameter (`label="name"`); every layer reads the canonical key and never a
user's name.
_Avoid_: attr name, data key (for the canonical side), column

**Dataset policy**:
What a front does when given several datasets, one declared value per chart
kind: overlay them on one axes, split them into subplots, or raise unless
`subplots=True`. Read in one place; a front never decides it.
_Avoid_: multiplot flag, single-dataset check

**Setting payload**:
A dict a caller passes to a chart front to configure one per-figure element —
a reference line, band, text, legend, or colorbar — as opposed to the chart
dicts (data) or the theme's `plot_*` keys (style). Typed by a
`*SettingAttrs` TypedDict.
_Avoid_: plot attrs, style (for this)

**Datachart figure**:
The figure every front returns: `datachart.utils.DatachartFigure`, a
matplotlib `Figure` the caller owns, never registered with pyplot, shown by
`show()` (ADR 0008, 0031). Fronts annotate it as their return type; `Panel`
and `Grid` accept any matplotlib figure carrying the transport. A composition
item (`PanelItemSettingAttrs`, `GridItemSettingAttrs`, `LayoutSpecSettingAttrs`)
is a setting payload. A public typing's optional field is `NotRequired`, so a
partial literal type-checks; only the style types are total (ADR 0087).
_Avoid_: chart figure, plt figure (for the returned object)

**Typing role**:
What a public TypedDict in `datachart.typings` describes, said by its suffix:
`*RecordAttrs` one input record of a record front, `*DataAttrs` one
non-record dataset (a grid, an image, a feature set), `*StyleAttrs` one group
of theme keys, `*SettingAttrs` one setting payload. The record suffix follows
the chart kind's record shape. Only the one-chart dict of the Sankey, Treemap
and Network fronts keeps `*SingleChartAttrs` (ADR 0072).
_Avoid_: data point attrs, single chart attrs (for a record)

**Pyramid**:
A back-to-back horizontal bar figure (`PyramidChart`): exactly two sides sharing
one category axis, drawn in opposite horizontal directions from a common zero
line. Always horizontal; one call makes one pyramid, small multiples come from
`Grid`, and `Panel` rejects pyramid figures.
_Avoid_: population pyramid (for the front), tornado chart, butterfly chart

**Side**:
One of a pyramid's two bar series — the first is the left side, the second the
right. Sides are supplied and displayed as positive quantities; users never
write or see a signed value.
_Avoid_: wing, half, direction

**Mirror**:
The pyramid's furniture treatment of the value axis: symmetric limits around
zero and absolute-value display on ticks and value labels, so both sides read
as positive magnitudes.
_Avoid_: negative axis, diverging axis

**Violin**:
A per-label kernel-density body (`ViolinPlot`) drawn at the same positions
and with the same API as a box group, so violin and box figures over the same
labels line up in `Panel`. Multiple datasets raise unless `subplots=True`, as
for boxes.
_Avoid_: density plot, bean plot

**Inner**:
The summary marks a violin draws inside its body from the data: `"box"` (thin
quartile bar, 1.5·IQR whisker, median dot), `"quartiles"` (dashed/dotted lines
clipped to the body), `"median"` (one line), or `"none"` (the body alone);
`None` takes the theme's default. One enum, never
matplotlib's `showmeans`/`showextrema`/`quantiles` switches.
_Avoid_: inner box flag, show_median

**Split**:
A violin's two halves, one per distinct value of a named point key, colored
from the multiple palette and listed in the legend. Exactly two values;
otherwise an error. Declared by key name like `label`/`value`, never as
nested data.
_Avoid_: hue, half violin, paired violin

**Raincloud**:
A `RaincloudPlot` group — a cloud, a box, and its rain read together at one
category position: the box on the position, the cloud past it on the high
side, and the rain past it on the low side, so nothing overlaps. Assembled
from the violin, swarm, and box layers by the front; nothing new is drawn.
Each group takes its own palette color, shared by cloud, box, and rain.
_Avoid_: raincloud chart (for the front), half-violin plot, rain plot

**Cloud**:
The half of a raincloud's violin body kept on the high side — right in a
vertical plot, above in a horizontal one — with no inner marks; the box is
the summary.
_Avoid_: half violin (for the concept), density half

**Rain**:
A raincloud's swarm, starting just past the box on the side opposite the
cloud and packed one-sided away from it, over a band narrower than a
standalone swarm so it stays inside the category cell.
_Avoid_: strip (for the concept), drops

**Ridge**:
A per-label kernel-density curve of a `RidgelinePlot`, drawn from its row's
baseline on the category index and stacked with the other rows, first row
at the top, later rows above earlier ones. Evaluated through `kde1d` on one
grid shared by every ridge of the panel (ADR 0047).
_Avoid_: joy plot (for the front), density row, layer (for the curve)

**Row overlap**:
How far a ridge rises into its neighbour's row: a peak stands `1 + overlap`
slots above its baseline, so `0` makes rows touch and `0.5` sends each peak
half a row into the next. A front parameter in `[0, 1]` with a theme
default.
_Avoid_: scale (for this), spacing, height

**Ridge scale**:
Whether ridges share one density scale (`RIDGELINE_SCALE.COMMON`: the
tallest ridge reaches the peak height, the rest in proportion) or each is
scaled to the same peak (`PER_ROW`, the default: shapes compare). Passed
as `ridge_scale`; distinct from the heatmap's `COLOR_NORM` colormap norm.
_Avoid_: normalization, normalize (for the parameter), common scale (for
the enum)

**Reference line**:
A straight line drawn against the data as a marker, not a series — a threshold,
a date, a parity or chance line. Declared with the chart in three families by
what fixes the line: `vlines=` (an x position), `hlines=` (a y position), and
`dlines=` (a slope and an intercept, defaulting to the parity line `y = x`).
Stored on the layer, drawn by the panel after limits are set — so it survives
composition — and never takes a cycle color, a bar slot, or a legend entry
unless labelled. A diagonal line lives in data space: straight on linear axes
only.
_Avoid_: guide line, abline, parity line (for the setting; it is one value of it)

**Bracket**:
A pairwise-comparison mark on the category axis: a line spanning two
categories with a tick at each end pointing toward the data and an optional
text (a p-value, a star) centred beyond it. Declared with the chart
(`brackets=`) as a fourth reference-mark family; `from` and `to` name the
categories by label (or a numeric position), `y` optionally pins the
value-axis position. Unpinned brackets stack above the data in their span
without overlapping and grow the value axis to fit. Follows the panel
orientation. Stored on the layer, drawn by the panel after limits are set —
so it survives composition — and never takes a cycle color, a bar slot, or a
legend entry.
_Avoid_: significance bar, annotation bracket, hline pair (for the workaround)

**Text**:
A per-chart annotation — a string placed at a position (data coordinates by
default, axes-fraction on request) with an optional arrow to a target point,
a styleable font, background box, and connector. Declared with the chart
(`texts=`) like reference lines, stored on the layer, drawn by the panel after
limits are set — so it survives composition.
_Avoid_: annotation (for the API name), callout, note

**Annotate**:
The post-hoc front (`datachart.utils.Annotate`) that adds texts to an already
rendered figure by appending a carrier text layer (no data, no legend or color
participation) to its panel and re-rendering. On a multi-subplot figure each
text names its target with a `subplot` index (0-based, render order) and the
carrier rides that per-subplot panel only, never the combined panel; the
figure is rebuilt the way a grid cell rebuilds it. Rejects grid figures —
annotate the sources before composing.
_Avoid_: overlay text, label function, axes index (for `subplot`)

**Band**:
A shaded region behind the data marking an interval — a confidence range, a
recession period, an acceptable range. Declared with the chart (`vspans=` for
a band bounded on the x axis, `hspans=` for one bounded on the y axis) like
reference lines, stored on the layer, drawn by the panel over the grid and
under the marks — so it survives composition. An omitted bound runs to the
axis limit. On a polar axes a `vspan` is a wedge bounded in degrees and an
`hspan` an annulus bounded in radius.
_Avoid_: span (for the concept), region, shading, highlight

**Annotation**:
A scatter point's name, read from the data key the `annotation` parameter
names (`annotation="name"`, off when unset) and drawn beside its marker in
the text font. The panel places all of a coordinate space's annotations at once,
after limits are final: each takes the spot around its marker with the least
overlap against every marker in the panel, the labels already placed, the
correlation box, and the axes edge. A crowded label is placed at its
least-overlap spot, never dropped; a background layer's labels take the muted
color. `label` on every other front is a category key, never this.
_Avoid_: point label, label (for the parameter), tag, name label, adjusted text

**Pareto front**:
The points of a scatter chart no other point beats: none is at least as good
on both axes and strictly better on one, under the direction `pareto_front`
names per axis. Drawn as one step line under the markers with one legend
entry, over every hue group and every series on the axes asking for the same
direction, muted points included. It looks like a reference line but is
computed from the data.
_Avoid_: frontier, skyline, efficient front, non-dominated set (for the line)

**Error value**:
How far a value's uncertainty reaches, read from a record's `yerr`, a scatter
point's `xerr`, or a dumbbell endpoint's `start_err` and `end_err`. It is a
distance from the value: one number reaches the same distance both ways, a
`[low, high]` pair reaches `low` below and `high` above. Line and radial line
charts draw it as an error band, the other charts as an error bar. A record
without one draws none, and a band breaks there. Hover on a bar, line or radial
mark reports the two ends as `interval`. On a date value axis the distances count
in days, and a line's hover reports no interval.
_Avoid_: bounds, interval (for the distances)

**Error bar**:
The drawn error value of a scatter point, in either variable, or of a dumbbell
endpoint; bars, lollipops, pyramids and radial bars carry one on the value axis,
in a fixed colour. On scatter and dumbbell charts each side runs from the edge of its
marker outward, in the point's own colour — so a hue group's bars match its
markers — and dims with it under emphasis; hover
reports the distances beside the point's values. A bubble's size widens the
gap the bar starts at, never the bar. A dumbbell's two bars share the row's
line, and both draw when its endpoints coincide. Scatter matrices, hexbins,
and contours have no error bars.
_Avoid_: error band (that is a line or radial line chart's `yerr`), confidence
interval (for the value), whisker, uncertainty range

**Bump chart**:
Rank over time (`BumpChart`: an `{x, y}` point list per series, one line
each) drawn with rank 1 at the top of an integer y-axis. `rank_by` (a `BUMP_RANK`
member) says whether `y` is already a rank (`GIVEN`) or a value ranked per
period (`VALUE_DESCENDING`, the default, highest first; `VALUE_ASCENDING`,
lowest first). A series absent at a period leaves a gap and is not ranked
there. Overlayable in `Panel` like a line chart.
_Avoid_: rank chart, slope chart (two periods only), ranking line chart

**Gantt chart**:
A schedule (`GanttChart`): one horizontal range bar per task from its `start`
to its `end` on a temporal value axis, one row per task on the category axis.
Always horizontal; a bare figure — `Grid` yes, `Panel` rejects it.
_Avoid_: timeline chart, schedule chart, range bar chart

**Task**:
One record of a gantt chart: a `task` name (its row label), a `start` and an
`end` (real temporal objects, never strings), and optionally a `group`, a
`progress` fraction, and the names it `depends_on`.
_Avoid_: activity, job, bar (for the record)

**Task group**:
The `group` a task belongs to: tasks of one group share a colour and a legend
entry, and `sort_by="group"` clusters their rows together, groups ordered by
their earliest start.
_Avoid_: resource, category (for the key), swimlane

**Dependency**:
A task named in another task's `depends_on`, drawn under `show_dependencies`
as an arrow from the dependency's end to the dependent's start.
_Avoid_: predecessor, link, edge (for the arrow)

**Today line**:
The vertical reference line a gantt chart draws at `today` (the current date
by default) under `show_today`, labelled by `today_label`.
_Avoid_: now line, current-date marker

**Milestone**:
A task whose `end` equals its `start`, drawn as a marker instead of a bar.
_Avoid_: event, zero-duration task

**Group header**:
Under `show_group_headers`, the row above a task group's rows naming the group,
with its summary bar from the group's first start to its last end.
_Avoid_: swimlane header, parent task

**Date period**:
The calendar unit (`period`: day, week, month, quarter, year) a date axis is
divided into: edge lines, a label centred in each period, and a row naming the
enclosing month or year.
_Avoid_: time bucket, date bin

**Dumbbell chart**:
A comparison (`DumbbellChart`): per category, a dot at `start` and a dot at
`end` joined by a connector, showing a change between two states or a range.
A group layer on the category index — it overlays other dumbbells and the
group fronts, not bars; `orientation` picks the category axis.
_Avoid_: range chart, connected dot plot, Cleveland dot plot (for the chart)

**Scatter matrix**:
A relationship view (`ScatterMatrix`): an n × n grid figure with a scatter
chart for every pair of numeric `dimensions` and each dimension's
distribution on the diagonal (histogram, KDE curve, or blank), optionally
coloured by a categorical `hue` with one figure-level legend on one of the
four outside edges, titled by the hue column. Composed from scatter and
histogram cells through the grid transport, so it nests in `Grid` and never
in `Panel`; by default it is at most a full page width wide (ADR 0051).
_Avoid_: pair plot, pairs plot, SPLOM (for the chart name)

**Upper triangle**:
The cells of a scatter matrix above the diagonal; they mirror the lower
triangle, so `show_correlation` replaces them with the Pearson r per hue
group and `lower_only` blanks them.
_Avoid_: mirror cells

**Endpoint**:
One of a dumbbell's two dots — the `start` or the `end` of every record.
The two endpoints share one colour and one legend entry each, named by the
chart's `start_name` / `end_name`; the legend is on by default only when a
name is given.
_Avoid_: state, side, series (for an endpoint)

**Connector**:
The line a dumbbell draws between a record's two endpoints; absent when they
coincide.
_Avoid_: link, bar (for the line), range line

**Direction arrow**:
The thin, optional arrow (`show_direction`) drawn beside a dumbbell's
connector, pointing from `start` to `end`; absent when the endpoints coincide.
_Avoid_: trend arrow, arrowhead (for the whole mark)

**Delta**:
`end - start` of one dumbbell record: a sort key (`sort_by="delta"`) and a
value label (`show_values="delta"`) printed at the connector midpoint.
_Avoid_: change, difference, gap

**Forest chart**:
A comparison (`ForestChart`): per row, a marker at `estimate` and an interval
from `low` to `high`, judged against reference bands and lines. A group layer on
the category index; rows may be split into group blocks (ADR 0092).
_Avoid_: forest plot (for the front name), coefficient plot, CI plot

**Interval**:
The line a forest chart draws from a record's `low` to its `high` bound; may be
asymmetric around the estimate. Bounds, never distances (contrast scatter error
bars, ADR 0057).
_Avoid_: error bar, whisker, range (for the forest mark)

**Group block**:
The rows of a forest chart that share a `group`, drawn together in first-seen
order under a header row naming the group (a bold tick label with no mark).
Blocks share one colour; a group is not a series.
_Avoid_: group header (that is the gantt term), section, cluster

**Value column**:
Under `show_values` on a forest chart, the column of text cells outside the far
spine, one per row, under an optional `values_title` heading: a right-aligned
estimate and a left-aligned `[low, high]` bracket, or the record's `text`.
_Avoid_: table column, annotation column, side labels

**Critical difference diagram**:
A ranking (`CriticalDifferenceDiagram`): each model's average rank across
datasets on one axis, 1 = best, with a tie group bar under it. Drawn from the
result of a public statistics function, as a bare figure (ADR 0103).
_Avoid_: CD plot, rank plot, Demšar plot

**Tie group**:
In a critical difference diagram, a maximal set of models in which no pair
differs significantly under the post-hoc test. Its members need not be
neighbours in rank; the bar marks each member with a dot.
_Avoid_: clique (for the user-facing term), cluster, group block

**End label**:
A series' label (its `subtitle`) printed beside its first and/or last point in the
text color with the value-label halo (`show_labels`, with `label_position` a
`LINE_LABEL_POSITION` member), so the line is named where it ends. Labels that would
overlap spread apart along the value axis and never leave the end they name. On by
default on a bump chart, where they replace the legend; off on a line or stacked area
chart, where they supplement it (ADR 0076).
_Avoid_: direct label (for this), line label, legend label

**Heatmap**:
A per-cell matrix (`Heatmap`: a 2-D `z` grid per chart with optional `x`, `y`
labels for its columns and rows) drawn as one colored cell per value at
integer positions. `x`/`y` are tick labels, not coordinates — uneven spacing
never changes cell size; that is the contour's job. `order` (a
`HEATMAP_ORDER`) keeps the input order or reorders rows, columns or both by
hierarchical clustering, each chart on its own. A bare figure: rejected
in `Panel`, a cell in `Grid`. With `plot_heatmap_corner_radius` set, each
cell draws as a rounded tile and the tiles sit `plot_heatmap_edge_width`
apart (ADR 0101).
_Avoid_: matrix plot, image plot, colormesh

**No-data cell**:
A heatmap cell whose value is missing (`None`, `NaN` or `±inf`), drawn as a
neutral hatched square, or a rounded tile when the cells round, under the value image so it cannot be read as a low
value (`plot_heatmap_missing_color`, `plot_heatmap_missing_hatch`). With a
colorbar, a "No data" swatch beside it names the style. Both keys `None` turn
the cell and the swatch off, for a matrix whose blank half is redundant. The
calendar heatmap draws none (ADR 0089).
_Avoid_: blank cell, empty cell, NaN cell

**Calendar heatmap**:
A daily series (`CalendarHeatmap`: a `{date, value}` dict per dataset,
temporal dates only, each once) drawn as one cell per day, weeks as
columns and weekdays as rows from `week_start` (a `CALENDAR_WEEKDAY` member), with
stepped month separators and month/weekday labels. Data spanning several
years draws one panel per year sharing one value range; `year` keeps one.
The heatmap's cells, value labels, and colorbar, under
`plot_calendar_heatmap_*` keys. A bare figure: rejected in `Panel`, a cell
in `Grid`.
_Avoid_: contributions graph, GitHub calendar, date heatmap

**Centred norm**:
A heatmap value norm that fixes one value (`vcenter`, default `0`) to the
middle of the colormap: `COLOR_NORM.CENTERED` spans the same distance to each
side of it, `COLOR_NORM.TWOSLOPE` lets `vmin` and `vmax` sit at unequal
distances. Both draw with the theme's diverging colormap, so the sign of a
correlation or a difference reads as a hue and the centre as its neutral.
_Avoid_: diverging norm, symmetric norm, midpoint norm

**Diverging colormap**:
A theme's second heatmap colormap (`plot_heatmap_cmap_diverging`; the
calendar heatmap's derives from it): two hues meeting at a neutral middle,
taken by a centred norm in place of the sequential `plot_heatmap_cmap`. A
chart-level `plot_heatmap_cmap` still wins.
_Avoid_: bipolar colormap, signed colormap

**Contour**:
A gridded surface (`ContourChart`: 1-D `x`, `y` axes and a 2-D `z` grid per
chart) drawn as iso-lines in the chart's cycle color or, when `filled`, as
colormapped bands between levels. Lists overlay on one axes like histograms
do; `subplots=True` grids them. Also the 2-D density chart: `stats.kde2d`
estimates the grid, `ContourChart` draws it — there is no `KDEChart`.
_Avoid_: isoline chart, contourf chart, surface plot, KDE chart

**Hexbin**:
A hexagonal tiling of the plane (`HexbinChart`: 1-D `x`, `y` columns per
chart, optional `c`) colored per tile by point count or, with `c`, by a
`HEXBIN_REDUCE` aggregate. The dense-scatter alternative; shares the raster
color attrs (`norm`, `vmin`, `vmax`, `colorbar`) and furniture (grid off,
colorbar inset) with Heatmap and filled Contour.
_Avoid_: hex density plot, hexagonal heatmap, 2-D histogram

**Image**:
A picture placed in the data's coordinate space (`ImageChart`: a file path, a
PIL image, an RGB(A) array, or a 2-D array read through a colormap), anchored
by an `extent` (`xmin`, `xmax`, `ymin`, `ymax`) that its pixels stretch to
fill. Carries no series, so it takes no cycle color, no legend entry and no
emphasis. `position` (a `DRAW_POSITION` constant) picks its rung on the
draw-order ladder, `BELOW` every mark by default. Composed under or over
another chart with `Panel`, never declared on one.
_Avoid_: underlay, background, raster, watermark (that is one use of
`position=ABOVE`)

**Basemap**:
The land under a geographic chart (`BasemapChart`: coastlines, land fill,
country areas, country borders, lakes, rivers and roads, picked with
`BASEMAP_FEATURE`; `highlight` picks countries out by code), drawn from
Natural Earth outlines rather than computed. No outlines ship with the
package: every `BASEMAP_RESOLUTION` scale is downloaded on first use and kept
in the cache (ADR 0062).
Shares `DRAW_POSITION` with the image, `BELOW` by default. Composed under a chart
whose x and y are already longitude and latitude — it transforms nothing, so
the marks it sits under need no transform either.
_Avoid_: map, coastline chart, shapefile, geometry (for the front), tile layer

**Cache**:
The folder holding every asset the package downloads rather than ships: the
basemap outlines and the theme faces (ADR 0062, 0063). Located by
`DATACHART_CACHE_DIR`, else `datachart` under `XDG_CACHE_HOME` or `~/.cache`.
It is the user's to manage, and seedable in one command for a machine with no
network at render time. Nothing in the wheel is data; everything data is here.
_Avoid_: bundle, package data, assets folder, vendored data

**Geographic aspect**:
The axes shape that keeps a small region's proportions right when longitude
and latitude are plotted straight: one degree of longitude is narrowed by the
cosine of the mid latitude. Requested with `aspect_ratio="geographic"`, off
by default, and available to every chart rather than only the basemap.
_Avoid_: projection (it is not one), equal aspect, scale factor

**Extent**:
The data-space rectangle an image's pixels are stretched to fill, given as
`(xmin, xmax, ymin, ymax)`. Participates in the panel's data limits like any
other layer's span, so an image wider than the data widens the axes; `xmin`
and the other limit settings narrow it back.
_Avoid_: bounds, bbox, footprint, georeference

**Stacked area**:
Series filled on top of one another along an ordered axis
(`StackedAreaChart`: `LineChart`'s multi-series `{x, y}` input, identical
`x` across series). The stack offsets are a panel concern like bar slotting;
`baseline` (a `STACKED_AREA_BASELINE` constant: `ZERO`, `PERCENT`, `SYM`, `WIGGLE`,
`WEIGHTED_WIGGLE`) picks where the first series starts, with `PERCENT`
normalising each `x` to 100 %.
_Avoid_: stackplot, streamgraph (only the wiggle baselines), 100 % chart,
area chart (that is `LineChart(show_area=True)`)

**Sankey**:
Weighted flows between nodes laid out in columns (`SankeyChart`: a `links`
list of `{source, target, value}` records; a node is its name). Columns are
the longest path from a source unless `nodes=[[...], ...]` sets them; ribbons
are Bézier patches whose height is the value, coloured by source. One layer
per chart, no furniture; rejected in `Panel`, a cell in `Grid`.
_Avoid_: flow chart, alluvial (that implies time-ordered axes), network graph

**Network**:
Relational data as a node-link diagram (`NetworkChart`: a `{nodes, edges}`
dict, a node `{id, label?, size?, group?, emphasis?}`, an edge `{source,
target, weight?}`; nodes may be inferred from edges). `layout` takes a
`NETWORK_LAYOUT` constant (`SPRING`, seeded in-package Fruchterman–Reingold;
`WEIGHTED`, the spring with each edge's pull set by its weight; `GROUPED`,
a plain spring inside each group and a weighted one between the groups;
`CIRCULAR`; `FIXED` from per-node `x`/`y` in 0–1, inset by the layout
margin like the others); `directed` adds arrowheads.
Weight maps to edge width, and to pull only under the two layouts named for
it; size by square root to marker area; `group` to the multiple color cycle,
an ungrouped node beside groups taking the edge color. A **cluster** is the
nodes of one group as `GROUPED` places them: a compact patch arranged by the
group's own edges, marked by a translucent disc in the group color (the
**halo**, `plot_network_group_alpha`). A **component** is a set of nodes
joined by edges to each other and to no other node; an **isolate** is a
component of one. Under `SPRING` and `WEIGHTED` a disconnected graph lays out
each component on its own, packs them like clusters, and rings the isolates
around them. One layer per chart, no furniture; rejected in `Panel`, a
cell in `Grid`. Scale: one patch per edge and an O(n²) spring layout —
comfortable up to ~1k nodes / 3k edges (spring, weighted, grouped) or ~5k /
15k (circular, fixed); documented as the practical ceiling, not enforced.
_Avoid_: graph (a synonym for chart), node-link diagram, force graph

**Connector style**:
The one constant for every drawn connector, `ARROW_STYLE`: geometry
(`CURVE`, `STRAIGHT`) crossed with an arrowhead (`CURVE_ARROW`, `ARROW`),
plus `TOUCHING` (straight, flush at the text box). Text annotations accept
every member; network edges accept only the headless two, since `directed`
owns the arrowhead. Each chart's docs say which members it takes.
_Avoid_: edge style (as a separate constant), line style (that is `LINE_STYLE`)

**Treemap**:
Part-of-whole data tiled as rectangles whose area is the value (`Treemap`: a
`data` list of `{label, value}` records, a record's `children` nesting to
four levels). Every level is sorted descending and squarified in the axes'
pixel aspect; a group at any level is a box filled in its color with a
header band that degrades to a border alone when short, its children inset
by a gutter of that color and sharing one tint a level lighter. Labels wrap, then shrink to
a minimum size, then drop. One layer per chart, no furniture; rejected in `Panel`, a cell in
`Grid`.
_Avoid_: tree map, tile chart, mosaic plot (that is a different encoding)

**Per-record emphasis**:
An `emphasis` key on a treemap record (group or leaf, leaf wins) or a network
node carrying an `EMPHASIS` role. Roles stay explicit per item: `highlight` gives the
tile or node the highlight cue where one is needed, `background` mutes it (a node's edges with it), neither changes its
siblings. The front's per-chart `emphasis` argument is rejected for treemaps
and networks.
_Avoid_: focus, selected group

**Density estimate**:
A Gaussian kernel density (`stats.kde1d` → an `{x, y}` dict for `LineChart`,
`stats.kde2d` → an `{x, y, z}` dict for `ContourChart`) on a grid that extends
`cut` bandwidths past the data so the estimate tails off instead of being
clipped. `bandwidth` takes a `BANDWIDTH` rule or a scalar factor, as violins do.
_Avoid_: KDE plot, density chart (as a chart type)

**Smoother**:
A stats helper that turns a noisy series into a readable one — `rolling_mean`
and `ewma` return a `List[float]` aligned to the input index (`nan` until the
window fills), `loess` returns `{x, y}` points sorted by `x` for `LineChart`.
Shapes follow each function's arity, not the chart that draws
them (ADR 0038).
_Avoid_: trend line (that is the drawn mark), moving average (for the group)

**Bin rule**:
A named rule that picks histogram bin edges from the data — `stats.histogram`
passes `bins` straight to `numpy.histogram_bin_edges`, so `"auto"`, `"fd"`,
`"rice"`, an integer, and an explicit edge list all work. Unrelated to the
`CONTOUR_LEVELS` rules of the same name, which count contour levels from grid
resolution. `num_bins` of `Histogram` and `RadialChart` takes a `HISTOGRAM_BINS`
rule or an integer, and a rule that gives more than 1000 bins raises.
_Avoid_: binning strategy, bin count (for the rule)

**Level**:
One `z` value at which a contour line is drawn or a band boundary falls.
Defaults to matplotlib's auto count; a `CONTOUR_LEVELS` rule (`AUTO`, `RICE`,
`FD`), an int, or an explicit list overrides it. Rules are evaluated on the
per-axis grid resolution, never on the raw cell count.
_Avoid_: iso value, threshold, bin (for contours)

**Category sort**:
The order the categories of a bar-type front are drawn in — input order by
default, ascending or descending by value under `sort`. One order serves every
series in the chart, keyed by the total across them or by the one series
`sort_by` names; a category that series does not carry sorts last, and ties
keep input order (ADR 0042). Box, violin and ridgeline fronts sort their
groups by median instead. Never a sort by label.
_Avoid_: ordering, rank, bar order

**Metadata transport**:
The chart spec riding on a rendered figure (`figure._chart_metadata`) so composition
functions (`Panel`, `Grid`) can rebuild it. Carries layers and panel settings, not
raw attribute dicts; grid figures carry a recursive cell tree instead of a panel.
_Avoid_: snapshot (for this), chart data

### Figure lifecycle

**Unmanaged figure**:
A figure datachart returns: owned by the caller and garbage-collected like any
object, never registered in pyplot's global figure manager. Creating one never
displays it and never accumulates global state; `plt.close` on it is a no-op.
_Avoid_: pyplot figure, open figure

**Show**:
The explicit act of displaying an unmanaged figure, via its `show()` method —
inline display in notebooks, a GUI window in scripts, and the only way a
figure appears in either. Defining a figure and showing it are separate
decisions; a figure left as a cell's last expression renders only its text
repr.
_Avoid_: plot (for the act), display (for the method name)

**Interactive figure**:
A figure shown with `show(interactive=True)`: zoomable and pannable — on an
`ipympl` widget canvas in notebooks, in the GUI window's toolbar in scripts —
with hover-to-inspect annotations on its hover targets. The flag on `show()`
is the only opt-in; chart fronts, `Panel`, `Grid`, and the config carry none,
and the default show is unchanged. Needs the `interactive` extra (`ipympl`,
`mplcursors`); a missing package raises, never falls back to static.
_Avoid_: widget mode, live figure, interactive backend (for the concept)

**Hover target**:
An `(artist, resolver)` pair a layer registers while drawing — a line, a
scatter collection, a bar container, a heatmap image, a box — where
`resolver(i)` returns the datum behind the artist's i-th element as an
ordered dict: the legend `label`, then the fields the mark stands for. The
`x` and `y` fields are named after the axes they are drawn on; every other
field (`value`, `median`, `count`, `angle`, …) is shown under its own key,
in insertion order. Aggregate marks report their summary — a box its
quartiles, a histogram bin its range and count, a sankey link its endpoints
and flow. The panel collects the pairs onto the figure it draws into, so
`show()` attaches hover cursors without knowing chart types; a layer that
registers nothing has no hover. Every data layer registers; text layers and
reference lines do not.
_Avoid_: pickable, tooltip source, hover artist

### Styling

**Theme**:
A complete, named set of style attributes (`DEFAULT`, `GREYSCALE`, `MINIMAL`,
`MATERIAL`, `INK`, `HATCH`, `SKETCH`, `QUILL`, `HARBOR`, `MUTED`, `CONTRAST`,
`MUTEDHATCH`, `SLATEHATCH`, `DARK`). Applying one replaces the whole global
configuration. Themes are named for their visual trait, never for a use case
or audience. A theme is complete on its own: every furniture colour matches
its face, so a dark theme carries light furniture (ADR 0058).
_Avoid_: publication, academic, background (former role-based theme names),
dark mode (a flag; `DARK` is a theme)

**Numeric hue**:
A `hue` column whose values that are not missing are all numbers, bools
excluded. It colors each point or line on one sequential colormap spanning
its range, keyed by a colorbar, instead of one palette color per value; the
theme keys that name its ramp end in `_continuous`.
_Avoid_: continuous hue, colour ramp hue

**Lead**:
The colour source a theme's palettes descend from: a sequential colormap
(the value scale is the lead itself, the series palette and the numeric
hue ramps of parallel coords and the scatter chart are sampled from it) or
a categorical palette (the series
palette is the lead, the value scale is the base's). A lead is sequential
when its lightness runs one way; a diverging map is never a lead.
_Avoid_: primary colour, accent, brand colour

**Palette score**:
How far apart a series palette's two closest colours are, as a colour-blind
reader sees them: the worst pair under deuteranopia, protanopia, tritanopia
and normal vision, the smallest lightness step between two colours (the
greyscale gap), how many colours sit under 3:1 contrast on the face, and a
verdict. A palette passes when its worst deutan and protan pair is at least
ΔE 8 and its worst normal-vision pair at least 15; it is weak between 6 and 8
and fails below (ADR 0073). Every predefined theme passes; a registered or
derived theme that fails is drawn, with a warning.
_Avoid_: CVD score, accessibility score, colour distance (for the result)

**Trait**:
A named partial style that changes how marks are drawn and nothing about the
furniture: `FLAT` (no edges, opaque bars), `EDGED` (black edges on bars and
histograms), `HATCHED` (edged plus the hatch cycle), `OUTLINED` (black
outlines on every other mark) and `PATTERNED` (dash and marker cycles). A
derivation applies traits in the order given, after the lead and before the
overrides; a trait never sets a palette, a colormap or a font (ADR 0074).
_Avoid_: modifier, preset (for a trait), style mixin

**Look**:
A predefined theme that owns its furniture and serves as the base of a
derivation: default, minimal, material, dark, ink, greyscale, sketch, quill.
The other six predefined themes are derivations of a look, a lead and traits,
kept under their own names (ADR 0074).
_Avoid_: base theme (for the concept), root theme

**Derived theme**:
A theme built from a base theme, a lead and any traits: the base's furniture,
fonts and rendering unchanged, its lead-dependent palettes rebuilt from the
new lead, the traits' mark keys applied. It is a plain theme dictionary,
applied like any hand-written one.
_Avoid_: theme variant, recoloured theme, sub-theme

**Font stack**:
The ordered face names a theme offers for a generic family, resolved to the
ones this machine can actually use and closed with the generic family itself.
A face a theme calls its own is downloaded into the cache the first time a
stack naming it is resolved; one that cannot be fetched warns and drops out,
leaving the next name in the stack to carry the text (ADR 0063).
_Avoid_: font family (the generic one), typeface list, bundled font

**Furniture**:
Everything the panel dresses an axes with around the marks: spines, ticks,
axis and tick fonts, grid, limits, legend, value labels, annotation text,
heatmap frame and edges, colorbar labels. Its colours contrast with the face
rather than carry data; marks and their colour cycles are not furniture. It
stays recessive: the grid is a solid hairline one step off the face and a
legend carries no title unless the caller names one (ADR 0075).
_Avoid_: chrome, decorations

**Description**:
The quieter text under a figure's title that gives the measure and unit, set by the
shared `description` parameter and styled by the theme's `font_description_*` keys.
It aligns on the plot area as the title does, wraps to the width the layout gives
that plot, which on a fixed-aspect chart is wider than the drawn plot, takes the
title's place when there is none, and the layout reserves its height. In a `Grid`
cell it sits under the cell title, and in a nested grid under its heading (ADR
0100).
_Avoid_: subtitle, deck, standfirst

**Caption**:
The quiet line of text at the foot of a figure that names the source and any
note on the data, set by the shared `caption` parameter and styled by the
theme's `font_caption_*` keys. It is the lowest text of the figure, below the
x label, a bottom legend and a bottom colorbar, aligns on the plot area as the
title does, and the layout reserves its height (ADR 0100).
_Avoid_: footnote, source line

**Palette overflow**:
More series, hue levels or groups than a cycling palette has colours, so the
colours repeat and two units read as one. The panel warns once per palette
when it pools its series, naming both counts; a pypalettes name interpolates
instead of cycling and never overflows, and a one-colour palette is
monochrome by design (ADR 0075). Only series that draw from the palette
count: a background series and an own-coloured series take no slot.
_Avoid_: colour wrap, cycle exhaustion

**Own colour**:
The colour a layer's style sets for its primary mark (`plot_line_color` on a
line, `plot_area_color` on a stacked band, `plot_bar_color` on a bar). A
layer with one draws none from the palette: it takes no cycle slot, the
series after it keep their palette order, and it does not count toward
palette overflow. Named per layer through `color_style`; layers that colour
by group or colormap have none (ADR 0077).
_Avoid_: pinned colour, explicit colour, style colour

**Active theme**:
The name of the theme last applied, held on the configuration as `theme` and
kept in step with the style dictionary — `set_theme`, `reset`, and a
theme scope all move the two together.
_Avoid_: current theme, selected theme

**Theme file**:
A JSON document carrying a theme's name, a format version, and only the style
attributes that differ from the base theme (ADR 0040). It is a portable theme,
not a dump of the live configuration, and loading one registers it without
applying it.
_Avoid_: config file, theme export, style sheet

**Scope**:
A context-managed temporary style change — `override` for attributes,
`using_theme` for a whole theme — that restores the state that entered it when
the block ends, exceptions included. Changes made inside the block are
discarded at exit (ADR 0040).
_Avoid_: temporary config, config stack, style context

**Emphasis**:
A role — `"background"`, `"highlight"`, or unset — deciding how something
reads relative to its siblings: background is muted and dropped from the
legend unless the legend setting's `show_muted` asks for an entry (ADR 0104),
highlight moves to the front and takes a highlight cue where one is needed.
Styling, not data. Set per chart, per figure in `Panel`, per group label on the group
fronts, per record on the fronts whose records carry an `emphasis` key
(treemap, network, bar, scatter, swarm), or per cell on a heatmap. A scatter or
swarm record's own role wins over its series or group role.
_Avoid_: background theme, de-emphasis flag

**Emphasis rule**:
A dict with one comparison — `above`, `below`, `between`, `top`, or `bottom` —
that reads a value for each emphasis unit of a front (record, cell, group
label, or series) and assigns it `"highlight"` when it matches and
`"background"` when it does not. Groups and series are reduced to one value by
a summary, chosen with an optional `by`. Sugar over the explicit roles, which
win wherever one is set (ADR 0042, ADR 0045).
_Avoid_: threshold, emphasis filter, highlight rule

**Highlight cue**:
The light mark of a highlight: a slightly wider stroke, or a thin outline in
the theme's text color on a filled mark. A box, and a mark whose own color or
edge would hide the outline, takes a halo instead: a soft glow behind it in its
own color; the other highlights of that chart then take one too. The cue draws
unless every other mark of the chart is muted, as the muting then singles the
highlight out; heatmap cells and hexbin bins always keep it (ADR 0109).
_Avoid_: bold style, highlight style, focus ring

**Muted**:
The style transform emphasis applies to a background layer: theme's muted color,
lowered alpha, thinner strokes, pushed-back z-order, no legend entry unless
the legend setting's `show_muted` asks for one (ADR 0104). Defined
once, derived from the active theme's `muted_*` attributes — never a separate
theme.
_Avoid_: greyed-out, background style

**Marker edge rule**:
A filled marker (scatter, bubble, swarm, radial scatter, network node) keeps
its theme edge only while the stroke stays under a sixth of the marker
diameter; a smaller marker draws with no edge, per marker for data-sized
ones. An edge drawn as the highlight cue always stays. Hollow markers
(box outliers) and unfilled ones (`"x"`, `"+"`) are exempt — their edge is
the marker, drawn in the series color.
_Avoid_: edge threshold, min marker size

**Value label**:
The number a chart prints beside a mark it has already drawn, turned on with
`show_values` and rendered through `value_format`. It is derived from the
data, unlike a text annotation, which the caller writes and positions. A
distribution chart's value label is its median. `show_values` only says
whether; a front with more than one candidate number (the gantt's duration
or end, the dumbbell's endpoints or delta) picks which through `value_kind`.
A value that is a date prints as one, through a date format.
_Avoid_: data label, annotation, callout

**Shared parameter**:
A front parameter that means the same thing on every front that has it —
`show_values`, `value_format`, `orientation`, `figsize`, `texts`, the
colormap `norm` and `vcenter`, and their peers. It carries one name, one
type and one signature default everywhere; a front that needs its own
default (the dumbbell's horizontal orientation) supplies it behind the
signature, never in it. A parameter that selects something only one front
has — the network's `layout`, the swarm's `mode`, the scatter matrix's
`diagonal`, the bump's `rank_by`, the radial's `mark` — is not shared and
keeps its own noun.
_Avoid_: common parameter, variant (for the per-front selectors)

**Theme-level default**:
A nullable theme attribute that supplies the default for a per-chart setting
(grid visibility, value labels) when the chart call leaves it unset. An
explicit chart setting always wins.
_Avoid_: forced setting, theme override

**Sketch attributes**:
The theme's hand-drawn look: the path wobble, snapshotted by the panel and
applied inside a scoped rc context, and the halo, a layer style stroked under
series lines only; `None` means off. The set is exactly those two attributes;
nothing global changes.
_Avoid_: xkcd mode, rc theme

**Ink attributes**:
The theme's quill-and-ink look (ADR 0048): the ink stroke (a series
line drawn as a broad-nib ribbon), the etch (a hatched fill drawn as
hand-etched lines over a wash), and the value etch (a value scale drawn as
wash-and-etch steps with a step legend in place of the colorbar). Each rides
on its artists; `None` means off.
_Avoid_: fantasy mode, rc path effects

**Overprint**:
The theme's two-colour print look (ADR 0102): where overprinted fills cross,
the overlap shows their colours multiplied over the axes face, whatever the
draw order. Fills that overlap by design overprint (areas, bands, overlay
bars and histograms, ridge bodies, density fills, scatter points); lines,
text and furniture never do. The panel draws them as one composite image;
`None` means off.
_Avoid_: ink, blend mode

**Hatch cycle**:
A theme-defined sequence of hatch patterns the panel assigns per bar/histogram
series, the same way it assigns colors; etched areas take it too (ADR 0048).
Off (`None`) in every theme but `HATCH` and `QUILL`; an explicit per-chart
hatch style wins.
_Avoid_: hatch palette

**Figure size grid**:
The `FIG_SIZE` vocabulary: a width axis (`FULL_*` the A4 text block at
standard print margins, `HALF_*` one of its two columns, gap included; in/cm
stated in the docstring) crossed with a height axis (`SHORT`, `MEDIUM`,
`TALL`, `SQUARE`), plus the A4 printable area in both orientations, one
free-standing square, and slide frames (`SLIDE_*` PowerPoint-scale,
`BEAMER_*` LaTeX-scale). Height words describe heights; width words widths.
_Avoid_: narrow/regular/wide (former height suffixes), Letter sizes

**Legend setting**:
The per-figure legend controls — title, location, column count, alignment —
passed to a front as `legend` and falling back to the theme's `plot_legend_*`
attributes field by field. An outside location is not a matplotlib location:
it expands, once, into a location plus an anchor that no public surface names
(ADR 0034). An outside-top legend sits between a title and the axes.
_Avoid_: legend style (that is the theme-key family), bbox anchor

**Colorbar setting**:
The per-figure colorbar controls — label, location, tick format, tick
positions — passed to a front as `colorbar` on Heatmap, filled Contour, and
Hexbin. `location` is a `COLORBAR_LOCATION` edge and is what the bar follows;
`orientation` stays accepted and derives the edge when no location is given
(ADR 0035). A left or bottom bar on a single-axes figure moves that axis label
onto the axes, beside its ticks; tick positions outside the mapped value range
are not drawn.
_Avoid_: color legend, colorbar style, scale bar

**Style resolution**:
Collapsing `global config → theme → chart-specific style` into one concrete style,
performed once when a layer is built — never at draw time.
_Avoid_: config snapshot
