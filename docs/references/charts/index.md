---
title: Charts Module
---

# Charts Module

::: datachart.charts
    options:
        members: False
        heading_level: 2

## Charts by Family

One page per chart: the function and its parameters, the shape of its data, the keys `style` takes, and the constant each parameter accepts. Pick the chart by the question it answers; the [chart guides](../../how-to-guides/charts/index.md) show each one on real data.

### Trends and Comparisons

| Chart | Shows | Data | Style | Guide |
| :-- | :-- | :-- | :-- | :-- |
| [LineChart](linechart.md) | A value along an ordered axis, one line per series. | [`LineRecordAttrs`](linechart.md#datachart.typings.LineRecordAttrs) | [`LineStyleAttrs`](linechart.md#datachart.typings.LineStyleAttrs) | [Line Chart](../../how-to-guides/charts/linechart.ipynb) |
| [StackedAreaChart](stackedareachart.md) | Parts of a total along an ordered axis, filled on top of each other. | [`StackedAreaRecordAttrs`](stackedareachart.md#datachart.typings.StackedAreaRecordAttrs) | [`StackedAreaStyleAttrs`](stackedareachart.md#datachart.typings.StackedAreaStyleAttrs) | [Stacked Area Chart](../../how-to-guides/charts/stackedareachart.ipynb) |
| [BumpChart](bumpchart.md) | Rank over time, one line per series. | [`BumpRecordAttrs`](bumpchart.md#datachart.typings.BumpRecordAttrs) | [`BumpStyleAttrs`](bumpchart.md#datachart.typings.BumpStyleAttrs) | [Bump Chart](../../how-to-guides/charts/bumpchart.ipynb) |
| [BarChart](barchart.md) | A value per category as bars; series grouped, stacked, or overlaid. | [`BarRecordAttrs`](barchart.md#datachart.typings.BarRecordAttrs) | [`BarStyleAttrs`](barchart.md#datachart.typings.BarStyleAttrs) | [Bar Chart](../../how-to-guides/charts/barchart.ipynb) |
| [PyramidChart](pyramidchart.md) | Two series as horizontal bars mirrored around a shared category axis. | [`BarRecordAttrs`](barchart.md#datachart.typings.BarRecordAttrs) | [`BarStyleAttrs`](barchart.md#datachart.typings.BarStyleAttrs) | [Pyramid Chart](../../how-to-guides/charts/pyramidchart.ipynb) |
| [RadialChart](radialchart.md) | Series on polar axes, as a radar line, an area, bars, or a histogram. | [`RadialRecordAttrs`](radialchart.md#datachart.typings.RadialRecordAttrs) | [`LineStyleAttrs`](linechart.md#datachart.typings.LineStyleAttrs), [`BarStyleAttrs`](barchart.md#datachart.typings.BarStyleAttrs), [`HistStyleAttrs`](histogram.md#datachart.typings.HistStyleAttrs), [`ScatterStyleAttrs`](scatterchart.md#datachart.typings.ScatterStyleAttrs) | [Radial Chart](../../how-to-guides/charts/radialchart.ipynb) |
| [CalendarHeatmap](calendarheatmap.md) | One colored cell per day, weeks as columns and weekdays as rows. | [`CalendarHeatmapDataAttrs`](calendarheatmap.md#datachart.typings.CalendarHeatmapDataAttrs) | [`CalendarHeatmapStyleAttrs`](calendarheatmap.md#datachart.typings.CalendarHeatmapStyleAttrs) | [Calendar Heatmap](../../how-to-guides/charts/calendarheatmap.ipynb) |
| [GanttChart](ganttchart.md) | A schedule: one bar per task from its start to its end over a date axis. | [`GanttTaskRecordAttrs`](ganttchart.md#datachart.typings.GanttTaskRecordAttrs) | [`GanttStyleAttrs`](ganttchart.md#datachart.typings.GanttStyleAttrs) | [Gantt Chart](../../how-to-guides/charts/ganttchart.ipynb) |
| [DumbbellChart](dumbbellchart.md) | Two values per category, a dot at each and a connector between them. | [`DumbbellRecordAttrs`](dumbbellchart.md#datachart.typings.DumbbellRecordAttrs) | [`DumbbellStyleAttrs`](dumbbellchart.md#datachart.typings.DumbbellStyleAttrs) | [Dumbbell Chart](../../how-to-guides/charts/dumbbellchart.ipynb) |
| [ForestChart](forestchart.md) | An estimate and its interval per row, judged against a reference band or line. | [`ForestRecordAttrs`](forestchart.md#datachart.typings.ForestRecordAttrs) | [`ForestStyleAttrs`](forestchart.md#datachart.typings.ForestStyleAttrs) | [Forest Chart](../../how-to-guides/charts/forestchart.ipynb) |
| [CriticalDifferenceDiagram](criticaldifferencediagram.md) | Each model's average rank across many datasets, with a bar joining the models whose differences are not significant. | [`CriticalDifferenceRecordAttrs`](criticaldifferencediagram.md#datachart.typings.CriticalDifferenceRecordAttrs) | [`CriticalDifferenceStyleAttrs`](criticaldifferencediagram.md#datachart.typings.CriticalDifferenceStyleAttrs) | [Critical Difference Diagram](../../how-to-guides/charts/criticaldifferencediagram.ipynb) |

### Distributions

| Chart | Shows | Data | Style | Guide |
| :-- | :-- | :-- | :-- | :-- |
| [Histogram](histogram.md) | The distribution of one numeric variable, binned. | [`HistRecordAttrs`](histogram.md#datachart.typings.HistRecordAttrs) | [`HistStyleAttrs`](histogram.md#datachart.typings.HistStyleAttrs) | [Histogram](../../how-to-guides/charts/histogram.ipynb) |
| [BoxPlot](boxplot.md) | Median, quartiles, whiskers, and outliers per group. | [`BoxRecordAttrs`](boxplot.md#datachart.typings.BoxRecordAttrs) | [`BoxStyleAttrs`](boxplot.md#datachart.typings.BoxStyleAttrs) | [Box Plot](../../how-to-guides/charts/boxplot.ipynb) |
| [ViolinPlot](violinplot.md) | The density profile of each group's distribution. | [`ViolinRecordAttrs`](violinplot.md#datachart.typings.ViolinRecordAttrs) | [`ViolinStyleAttrs`](violinplot.md#datachart.typings.ViolinStyleAttrs) | [Violin Plot](../../how-to-guides/charts/violinplot.ipynb) |
| [SwarmPlot](swarmplot.md) | Every observation as a point, spread within its group. | [`SwarmRecordAttrs`](swarmplot.md#datachart.typings.SwarmRecordAttrs) | [`SwarmStyleAttrs`](swarmplot.md#datachart.typings.SwarmStyleAttrs) | [Swarm Plot](../../how-to-guides/charts/swarmplot.ipynb) |
| [RaincloudPlot](raincloudplot.md) | A half violin, the raw points, and a box per group. | [`RaincloudRecordAttrs`](raincloudplot.md#datachart.typings.RaincloudRecordAttrs) | [`RaincloudStyleAttrs`](raincloudplot.md#datachart.typings.RaincloudStyleAttrs) | [Raincloud Plot](../../how-to-guides/charts/raincloudplot.ipynb) |
| [RidgelinePlot](ridgelineplot.md) | One density ridge per group, stacked and partly overlapping. | [`RidgelineRecordAttrs`](ridgelineplot.md#datachart.typings.RidgelineRecordAttrs) | [`RidgelineStyleAttrs`](ridgelineplot.md#datachart.typings.RidgelineStyleAttrs) | [Ridgeline Plot](../../how-to-guides/charts/ridgelineplot.ipynb) |

### Relationships

| Chart | Shows | Data | Style | Guide |
| :-- | :-- | :-- | :-- | :-- |
| [ScatterChart](scatterchart.md) | One point per observation, placed by two numeric variables. | [`ScatterRecordAttrs`](scatterchart.md#datachart.typings.ScatterRecordAttrs) | [`ScatterStyleAttrs`](scatterchart.md#datachart.typings.ScatterStyleAttrs) | [Scatter Chart](../../how-to-guides/charts/scatterchart.ipynb) |
| [Heatmap](heatmap.md) | A two-dimensional matrix as colored cells. | [`HeatmapDataAttrs`](heatmap.md#datachart.typings.HeatmapDataAttrs) | [`HeatmapStyleAttrs`](heatmap.md#datachart.typings.HeatmapStyleAttrs) | [Heatmap](../../how-to-guides/charts/heatmap.ipynb) |
| [ContourChart](contourchart.md) | A surface sampled on a grid, as iso-lines or filled bands. | [`ContourDataAttrs`](contourchart.md#datachart.typings.ContourDataAttrs) | [`ContourStyleAttrs`](contourchart.md#datachart.typings.ContourStyleAttrs) | [Contour Chart](../../how-to-guides/charts/contourchart.ipynb) |
| [HexbinChart](hexbinchart.md) | Point density on the plane, as colored hexagons. | [`HexbinDataAttrs`](hexbinchart.md#datachart.typings.HexbinDataAttrs) | [`HexbinStyleAttrs`](hexbinchart.md#datachart.typings.HexbinStyleAttrs) | [Hexbin Chart](../../how-to-guides/charts/hexbinchart.ipynb) |
| [ParallelCoords](parallelcoords.md) | Each record as a polyline across one axis per dimension. | [`ParallelCoordsRecordAttrs`](parallelcoords.md#datachart.typings.ParallelCoordsRecordAttrs) | [`ParallelCoordsStyleAttrs`](parallelcoords.md#datachart.typings.ParallelCoordsStyleAttrs) | [Parallel Coordinates](../../how-to-guides/charts/parallelcoords.ipynb) |
| [NetworkChart](networkchart.md) | Nodes joined by edges, placed by a layout. | [`NetworkSingleChartAttrs`](networkchart.md#datachart.typings.NetworkSingleChartAttrs) | [`NetworkStyleAttrs`](networkchart.md#datachart.typings.NetworkStyleAttrs) | [Network Chart](../../how-to-guides/charts/networkchart.ipynb) |
| [ScatterMatrix](scattermatrix.md) | A scatter chart for every pair of dimensions, distributions on the diagonal. | [`ScatterMatrixRecordAttrs`](scattermatrix.md#datachart.typings.ScatterMatrixRecordAttrs) | [`StyleAttrs`](../typings.md#datachart.typings.StyleAttrs) | [Scatter Matrix](../../how-to-guides/charts/scattermatrix.ipynb) |
| [ImageChart](imagechart.md) | A picture in data coordinates, under or over the other charts. | [`ImageDataAttrs`](imagechart.md#datachart.typings.ImageDataAttrs) | [`ImageStyleAttrs`](imagechart.md#datachart.typings.ImageStyleAttrs) | [Image Chart](../../how-to-guides/charts/imagechart.ipynb) |
| [BasemapChart](basemapchart.md) | Coastlines, land, borders, lakes, rivers and roads under a chart of longitude and latitude. | [`BasemapDataAttrs`](basemapchart.md#datachart.typings.BasemapDataAttrs) | [`BasemapStyleAttrs`](basemapchart.md#datachart.typings.BasemapStyleAttrs) | [Basemap Chart](../../how-to-guides/charts/basemapchart.ipynb) |

### Flows

| Chart | Shows | Data | Style | Guide |
| :-- | :-- | :-- | :-- | :-- |
| [SankeyChart](sankeychart.md) | Weighted flows between categories, as ribbons between node columns. | [`SankeySingleChartAttrs`](sankeychart.md#datachart.typings.SankeySingleChartAttrs) | [`SankeyStyleAttrs`](sankeychart.md#datachart.typings.SankeyStyleAttrs) | [Sankey Chart](../../how-to-guides/charts/sankeychart.ipynb) |

### Part of a Whole

| Chart | Shows | Data | Style | Guide |
| :-- | :-- | :-- | :-- | :-- |
| [Treemap](treemap.md) | Part-of-whole data as nested rectangles sized by value. | [`TreemapSingleChartAttrs`](treemap.md#datachart.typings.TreemapSingleChartAttrs) | [`TreemapStyleAttrs`](treemap.md#datachart.typings.TreemapStyleAttrs) | [Treemap](../../how-to-guides/charts/treemap.ipynb) |
