# Figure Text

A chart in a report reads from top to bottom. The title states the finding, a quieter line under it says what is measured and in which unit, and a line at the foot names where the data comes from. Every chart function of the [datachart.charts](https://eriknovak.github.io/datachart/1.2.0/references/charts/index.md) module, [Panel](https://eriknovak.github.io/datachart/1.2.0/references/utils/#datachart.utils.Panel) and [Grid](https://eriknovak.github.io/datachart/1.2.0/references/utils/#datachart.utils.Grid) take the three lines as parameters: `title`, `description` and `caption`. The layout makes room for each line, so none of them overlaps the axes, the axis labels or the legend. This guide shows each line on its own, how the theme styles and aligns them, and how they behave when figures are composed.

```
from datachart.charts import BarChart, LineChart
from datachart.config import config
from datachart.constants import LEGEND_LOCATION, TITLE_ALIGN
from datachart.utils import Grid, Panel
```

## Basics

The examples in this guide share one dataset: the climate of Ljubljana, rounded from the published 1991–2020 normals of its weather station, the same values as in the [Panel](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/panel/index.md) and [Grid](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/grid/index.md) guides. `temperature_data` holds the mean temperature (in °C) and `precipitation_data` the total precipitation (in mm) of each month, and `city_data` holds the mean monthly temperature of three other European cities. The data lives in a hidden cell.

Each precipitation data point is a dictionary with the month as `label` and the value as `y`:

```
precipitation_data[:3]
```

A title alone has to carry both the finding and the measure, so it either grows long or leaves the unit out. The `description` takes the measure and the `caption` the source, and the title is left to say what the reader should see:

```
figure = BarChart(
    precipitation_data,
    title="Autumn is the wettest season in Ljubljana",
    description="Total precipitation per month (mm), 1991–2020 normals",
    caption="Source: Slovenian Environment Agency (ARSO), climate normals 1991–2020",
)
figure.show()
```

## The Description

Where does the unit go, so that the title can say what the chart shows? The description sits under the title, smaller and in a quieter grey, and the plot moves down to make room for it. A long description wraps onto several lines, at the width the layout gives the plot, and a `"\n"` in the text starts a new line where you want one:

```
figure = LineChart(
    temperature_data,
    title="July is the warmest month",
    description="Mean air temperature (°C) per month at the Ljubljana–Bežigrad weather station, averaged over the 1991–2020 climate normals period",
    xlabel="Month",
    xticks=list(range(12)),
    xticklabels=MONTHS,
)
figure.show()
```

A figure may carry a description without a title, for instance when the surrounding text already states the finding. The description then takes the title's place at the top of the figure:

```
figure = LineChart(
    temperature_data,
    description="Mean air temperature (°C) per month",
    xticks=list(range(12)),
    xticklabels=MONTHS,
)
figure.show()
```

## The Caption

Where does the source go, so that it stays with the chart when the figure is copied into a slide? The caption is the lowest text of the figure: it sits under the x-axis label, under a legend placed below the plot, and under a colorbar at the bottom. Here the legend sits outside, below the plot, and the caption still ends the figure:

```
figure = LineChart(
    [city_data["Helsinki"], temperature_data, city_data["Athens"]],
    subtitle=["Helsinki", "Ljubljana", "Athens"],
    title="Ljubljana's July is as warm as Athens' May",
    description="Mean air temperature (°C) per month",
    caption="Source: published climate normals of each city, rounded to whole degrees",
    xlabel="Month",
    xticks=list(range(12)),
    xticklabels=MONTHS,
    show_legend=True,
    legend={"location": LEGEND_LOCATION.OUTSIDE_BOTTOM},
)
figure.show()
```

## Alignment

Should the three lines start at the plot's left edge, or be centred over it? Both lines follow the theme's title alignment, so the title, the description and the caption always line up with each other. They align on the drawn plot area, never on the whole figure, so a y-axis label or a colorbar does not shift them. Left is the default; a theme or a `config.override` block switches to centred with the `font_title_alignment` key and a member of [TITLE_ALIGN](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.TITLE_ALIGN):

```
with config.override(font_title_alignment=TITLE_ALIGN.CENTER):
    figure = BarChart(
        precipitation_data,
        title="Autumn is the wettest season in Ljubljana",
        description="Total precipitation per month (mm)",
        caption="Source: ARSO, climate normals 1991–2020",
    )
figure.show()
```

## Styling the Lines

How do the lines look in another theme? Their size, colour, style and weight come from the theme, through the keys that start with `font_description_` and `font_caption_`, next to the title's own keys. Every predefined theme keeps both lines readable: at least 10.5 pt and in a grey with enough contrast against the page. The keys of the active theme can be listed from the config:

```
{
    key: value
    for key, value in config.config.items()
    if key.startswith(("font_description_", "font_caption_"))
}
```

The keys change like any other style key, for all figures with `config.update` or for one figure with `config.override`. The [Themes](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/themes/index.md) guide shows how to put them in a theme of your own:

```
with config.override(font_description_color="#1F5F8B", font_description_size=12):
    figure = BarChart(
        precipitation_data,
        title="Autumn is the wettest season in Ljubljana",
        description="Total precipitation per month (mm)",
    )
figure.show()
```

## In Composed Figures

What happens to the lines when figures are composed? A [Panel](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/panel/index.md) or a [Grid](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/grid/index.md) takes its own `description` and `caption`, which describe the whole composed figure, exactly as on a single chart. In a grid, each cell also keeps the lines of the figure it was drawn from: a cell's description sits under its title, and its caption at the foot of its cell. A cell with lines gives up some of its height to them, so it ends up shorter than a cell without, as the precipitation cell below shows:

```
figure = Grid(
    [
        [
            LineChart(
                temperature_data,
                title="Temperature",
                description="Mean per month (°C)",
                xticks=[0, 3, 6, 9],
                xticklabels=["Jan", "Apr", "Jul", "Oct"],
            ),
            BarChart(precipitation_data, title="Precipitation (mm)"),
        ]
    ],
    title="Ljubljana is warmest in July and wettest in autumn",
    caption="Source: ARSO, climate normals 1991–2020",
)
figure.show()
```

## Real-World Examples

The three examples below put the lines to work on the same climate data: a grid that names its measure once, a panel whose description carries two units, and a caption that holds a note on the data as well as its source.

### Example 1: How Much Warmer Is Athens Than Helsinki? (Description, Caption, Grid)

Three climates are compared month by month. Each cell names its city, the grid's description carries the measure once for all of them, and the caption names the sources. The cells share the y-axis, so the heights compare directly:

```
cities = ["Helsinki", "London", "Athens"]
figure = Grid(
    [
        [
            LineChart(
                city_data[city],
                title=city,
                xticks=[0, 3, 6, 9],
                xticklabels=["Jan", "Apr", "Jul", "Oct"],
            )
            for city in cities
        ]
    ],
    sharey=True,
    title="Athens in January is as warm as Helsinki in May",
    description="Mean air temperature (°C) per month",
    caption="Source: published climate normals of each city, rounded to whole degrees",
)
figure.show()
```

### Example 2: When Does Rain Follow Warmth in Ljubljana? (Description With Two Units, Caption, Panel)

A climograph overlays the monthly temperature on the monthly precipitation. The two series have two units, and the description names both, so the two y-axes need no long labels:

```
temperature_by_month = [
    {"x": month, "y": value} for month, value in zip(MONTHS, TEMPERATURE)
]
figure = Panel(
    [
        BarChart(precipitation_data, subtitle="Precipitation"),
        {"figure": LineChart(temperature_by_month, subtitle="Temperature"), "y_axis": "right"},
    ],
    title="Rain peaks after the summer heat",
    description="Precipitation (mm, bars) and mean temperature (°C, line) per month",
    caption="Source: ARSO, Ljubljana–Bežigrad, climate normals 1991–2020",
    ylabel_left="mm",
    ylabel_right="°C",
    show_legend=True,
)
figure.show()
```

### Example 3: Which Months Bring More Than 130 mm of Rain? (Caption With a Note, Reference Line)

A caption may hold a note on the data as well as the source. Here a reference line marks the threshold, and the caption's second line says how the values were rounded:

```
figure = BarChart(
    precipitation_data,
    title="Four months bring more than 130 mm of rain",
    description="Total precipitation per month (mm)",
    caption="Source: ARSO, climate normals 1991–2020\nValues rounded to whole millimetres",
    hlines={"y": 130},
)
figure.show()
```
