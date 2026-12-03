# Themes

A theme is the complete set of style attributes the charts read when they are built: the palettes, the fonts, the axes furniture, and the per-chart defaults, one value per key of [StyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.StyleAttrs). The package ships fourteen predefined themes, each named for its visual trait; the [Theme Gallery](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/theme-gallery/index.md) shows their color swatches and signature charts, grouped by use. Themes are applied and built through the global [config](https://eriknovak.github.io/datachart/1.2.0/references/config/index.md) instance:

| Task                                     | Method                                                 | Section                                                               |
| ---------------------------------------- | ------------------------------------------------------ | --------------------------------------------------------------------- |
| Switch the look of every chart           | `set_theme`, `list_themes`                             | [Applying a Theme](#applying-a-theme)                                 |
| Switch it for one block only             | `using_theme`                                          | [Applying a Theme](#applying-a-theme)                                 |
| Read and change single attributes        | `config[...]`, `update`, `override`                    | [What a Theme Controls](#what-a-theme-controls)                       |
| Round bar ends and heatmap cells         | `plot_bar_corner_radius`, `plot_heatmap_corner_radius` | [Rounding Bars and Heatmap Tiles](#rounding-bars-and-heatmap-tiles)   |
| Make overlapping fills multiply          | `plot_overprint`                                       | [Overprinting Fills](#overprinting-fills)                             |
| Make your own theme switchable by name   | `register_theme`                                       | [Building Your Own Theme](#building-your-own-theme)                   |
| Recolour a theme from a colormap         | `derive_theme`                                         | [Deriving a Theme from a Colormap](#deriving-a-theme-from-a-colormap) |
| Share a theme as a file and load it back | `save_theme`, `load_theme`                             | [Sharing a Theme](#sharing-a-theme)                                   |
| Return to the default theme              | `reset`                                                | [Applying a Theme](#applying-a-theme)                                 |

```
from datachart.config import config
from datachart.constants import FONT_WEIGHT, THEME
```

The examples render one figure throughout, a grouped bar chart beside a line chart, so the theme is the only thing that changes between renders; [Overprinting Fills](#overprinting-fills) draws a chart of its own instead, since it needs fills that cross. The chart code is left out of this page; see the [chart guides](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/charts/index.md) for it.

## Applying a Theme

`list_themes` returns every name `set_theme` accepts: the predefined themes from [THEME](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.THEME) plus any theme registered in this process.

```
config.list_themes()
```

Applying a theme replaces the whole configuration. Charts read the configuration when they are built, so set the theme before building the charts it should style; the active theme's name is in `config.theme`.

```
config.set_theme(THEME.MINIMAL)
demo().show()
```

`using_theme` applies a theme for one `with` block and restores the configuration that entered the block when it ends, also when the block raises. The scopes are plain save-and-restore on the global configuration, so they are neither thread-safe nor async-safe.

```
with config.using_theme(THEME.INK):
    demo().show()

config.theme
```

`reset` returns to the default theme, discarding every change made since:

```
config.reset()
config.theme
```

Beyond style, a theme carries defaults for chart settings ([ThemeDefaultAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.ThemeDefaultAttrs)): `chart_default_show_grid` supplies the grid when a chart call leaves `show_grid` unset (every predefined theme but [`SKETCH`](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/theme-gallery/#sketch) and [`QUILL`](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/theme-gallery/#quill) ships a muted `"y"` grid), `chart_default_show_values` does the same for value labels (no predefined theme turns them on), `chart_default_jitter` sets the strip width of swarm and raincloud points, a setting one chart owns takes that chart's name (`chart_default_calendar_heatmap_week_start`, `chart_default_violin_inner`, `chart_default_ridgeline_overlap`, `chart_default_ridgeline_fill`, `chart_default_ridgeline_show_outline`, `chart_default_network_label_position`), and the `plot_hatch_cycle`, `plot_linestyle_cycle`, and `plot_marker_cycle` attributes tell series apart by pattern where a theme ships them ([`HATCH`](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/theme-gallery/#hatch) and [`QUILL`](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/theme-gallery/#quill)). A setting given in the chart call always wins over the theme default.

## What a Theme Controls

The attribute names are the keys of the live configuration, grouped by prefix; the [typings reference](https://eriknovak.github.io/datachart/1.2.0/references/typings/index.md) documents each one.

| Prefix                                                        | Controls                                                                                                                                                          | Reference                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `color_*`, `muted_*`                                          | The palettes: `multiple` for series sharing one axes and for subplots, `singular` where one color is needed; the muted color of de-emphasized series              | [ColorStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.ColorStyleAttrs)                                                                                                                                                                                                                                                                                                                                                                           |
| `font_*`                                                      | The font family and its stacks, and the size, color, style, and weight of each text role: general, title, subtitle, axis labels                                   | [FontStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.FontStyleAttrs)                                                                                                                                                                                                                                                                                                                                                                             |
| `axes_*`, `figure_*`                                          | The spines, the ticks, and the face colors of the figure and the axes                                                                                             | [AxesStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.AxesStyleAttrs)                                                                                                                                                                                                                                                                                                                                                                             |
| `plot_grid_*`, `plot_legend_*`, `plot_text_*`, `plot_value_*` | The furniture every chart shares: grid lines, legend, annotations, value labels                                                                                   | [GridStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.GridStyleAttrs), [LegendStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.LegendStyleAttrs), [TextStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.TextStyleAttrs), [ValueLabelStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.ValueLabelStyleAttrs) |
| `plot_<chart>_*`                                              | One group per chart type: `plot_line_*`, `plot_bar_*`, `plot_heatmap_*`, and so on                                                                                | The chart's guide, under "Customize"                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `overlay_*`                                                   | How a [Panel](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/panel/index.md) combines charts: the twin-axis threshold, drawing order, bar mode | [Panel](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/panel/#panel-configuration)                                                                                                                                                                                                                                                                                                                                                                                          |
| `chart_default_*`, `plot_*_cycle`                             | The chart-setting defaults above: `chart_default_<setting>`, or `chart_default_<chart>_<setting>` for a setting one chart owns                                    | [ThemeDefaultAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.ThemeDefaultAttrs)                                                                                                                                                                                                                                                                                                                                                                       |

Two themes add groups of their own: [`SKETCH`](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/theme-gallery/#sketch) the path wobble and halo of its hand-drawn look ([SketchStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.SketchStyleAttrs)), [`QUILL`](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/theme-gallery/#quill) the pen strokes and etched fills of its ink look ([InkStyleAttrs](https://eriknovak.github.io/datachart/1.2.0/references/typings/#datachart.typings.InkStyleAttrs)). One more key, `plot_overprint`, is off in every predefined theme; [Overprinting Fills](#overprinting-fills) below turns it on.

Read an attribute by indexing `config` or with `config.get`; the live dictionary is `config.config`, so a prefix lists a whole group:

```
config["color_general_multiple"], config.get("font_general_family")
```

```
{key: value for key, value in config.config.items() if key.startswith("axes_")}
```

`update` changes attributes on top of the active theme; the change persists until the next `set_theme` or `reset`, and unknown attribute names are skipped with a warning. `override` does the same for one `with` block, taking a dictionary or keyword arguments. Palette attributes also accept a single color, used for every series that asks for one.

```
config.update({"font_general_family": "serif", "plot_line_width": 3})
demo().show()
```

```
with config.override(color_general_multiple=["#0B3954", "#FF6663", "#E0FF4F"]):
    demo().show()

config.reset()
```

The titles follow the theme too. Every predefined theme aligns the figure title, the subplot subtitles and the [Grid](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/utility/grid/index.md) cell titles on the left edge of the plot area, so the title, the subtitles and the plot share one edge. A figure's description and caption take the same edge, as the [Figure Text](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/styling/figure-text/index.md) guide shows; a y-axis label, a legend or a colorbar beside the plot never moves it. `font_title_alignment` sets the edge with a [TITLE_ALIGN](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.TITLE_ALIGN) member: `LEFT` (the default) or `CENTER`, which centres each title over the plot area instead. There is no chart parameter for it, and a title takes the alignment of the theme it was built under, so set it before the charts are made, here with `override`:

```
from datachart.constants import TITLE_ALIGN

with config.override(font_title_alignment=TITLE_ALIGN.CENTER):
    demo().show()
```

### Overprinting Fills

Where two translucent fills cross, matplotlib lays the later one over the earlier, so the overlap is a mix lighter than either fill and it changes with the draw order. `plot_overprint` set to [OVERPRINT](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.OVERPRINT)`.MULTIPLY` makes the fills that overlap by design combine as printed colors do on paper: the overlap shows their colors multiplied, darker than either and the same whichever is drawn first. It applies to area fills and error bands, confidence bands, bars in overlay mode, histograms that are not stacked, ridgeline fills, the density fills on a scatter matrix's diagonal and scatter points; lines, error bars, text and the axes furniture are drawn as usual, above the fills. Each panel draws its overprinted fills as one image, so a PDF or SVG embeds them as one picture at the save dpi while the text and lines stay vector. With `show(interactive=True)` the screen shows the fills without overprint, with a warning, and a saved figure stays overprinted. The key is off (`None`) in every predefined theme:

```
from datachart.constants import OVERPRINT

with config.override(
    plot_overprint=OVERPRINT.MULTIPLY,
    color_general_multiple=["#2B59C3", "#E8463A"],
    plot_area_alpha=0.7,
):
    LineChart(
        data=[
            [{"x": m, "y": 50 + 30 * ((m - 4) / 4) ** 2} for m in range(1, 13)],
            [{"x": m, "y": 90 - 30 * ((m - 8) / 4) ** 2} for m in range(1, 13)],
        ],
        subtitle=["Blue", "Red"],
        title="Two colors, multiplied where they cross",
        show_area=True,
        ymin=0,
        show_legend=True,
        figsize=(6, 3.2),
    ).show()
```

## Rounding Bars and Heatmap Tiles

Infographics and slides often draw bars with rounded ends and heatmaps as rounded tiles with gaps between them. Two attributes give a theme that look; both are `None` in every predefined theme, which draws square corners. `plot_bar_corner_radius` rounds the data end of every bar of a [Bar Chart](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/charts/barchart/index.md) or a [Pyramid Chart](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/charts/pyramidchart/index.md), the end away from the baseline, so the bars still sit flat on the axis; in a stack only the outer segment rounds. `plot_heatmap_corner_radius` draws each [Heatmap](https://eriknovak.github.io/datachart/1.2.0/how-to-guides/charts/heatmap/index.md) cell as a rounded tile, and `plot_heatmap_edge_width` then sets the gap between the tiles in place of the cell borders.

Both radii are in points, so the corners keep their size at any figure size or resolution. A radius larger than the mark shrinks to fit it: a thin bar ends in a half-round, and a short bar rounds to its length. Legend swatches stay square. The three keys below make a theme of their own, registered as [Building Your Own Theme](#building-your-own-theme) explains, so every chart drawn under it takes the look. This figure swaps the line chart for a heatmap, so its chart code is shown:

```
from datachart.charts import Heatmap

ROUNDED = {
    "plot_bar_corner_radius": 6,
    "plot_heatmap_corner_radius": 5,
    "plot_heatmap_edge_width": 3,
}

config.register_theme("rounded", ROUNDED)

with config.using_theme("rounded"):
    bars = BarChart(
        data=REVENUE,
        subtitle=REGIONS,
        title="Revenue by quarter",
        ylabel="M€",
        show_legend=True,
    )
    tiles = Heatmap(
        data={
            "z": [[round(record["y"]) for record in region] for region in REVENUE],
            "x": QUARTERS,
            "y": REGIONS,
        },
        title="Revenue by region and quarter",
        show_values=True,
    )
    Grid([[bars, tiles]], figsize=(9, 3.2)).show()
```

## Building Your Own Theme

A custom theme is a dictionary of the attributes that differ from the default theme. `register_theme` fills the rest from the default theme and rejects unknown names, so a theme can be as short as one palette. To build on another predefined theme instead, spread it first: `{**MINIMAL_THEME, ...}` with the dictionaries of the [themes](https://eriknovak.github.io/datachart/1.2.0/references/themes/index.md) module.

The theme built here is a neon noir look: a near-black ground, a cyan, magenta, and amber palette, monospaced type, and the furniture dimmed so the series carry the light. It starts with the palette:

```
NEON_COLORS = ["#00E5FF", "#FF2D95", "#FFB000", "#7DFF5A", "#B26BFF"]
swatches(NEON_COLORS)
```

Score the palette before building on it: [`score_palette`](https://eriknovak.github.io/datachart/1.2.0/references/themes/#datachart.themes.score_palette) compares every pair of colours as deutan, protan and tritan readers see them and reports the closest pair with a verdict, the same check `register_theme` warns through when a palette fails. Neon colours sit close in lightness, so amber and green come within ΔE 8 for deutan readers and the verdict is `weak`, a palette to pair with a dash or marker cycle; a `fail` would warn when the theme is registered:

```
from datachart.themes import score_palette

score_palette(NEON_COLORS, face="#0B0F19")
```

The rest of the dictionary sets the ground, the type, and the furniture. `font_general_family` takes `serif` or `sans-serif` to use the theme's font stacks, or any family matplotlib resolves, here the generic `monospace`; a `None` in a color attribute keeps matplotlib's own color, so every color a dark ground needs is set explicitly:

```
NEON = {
    # ground
    "figure_facecolor": "#0B0F19",
    "axes_facecolor": "#0B0F19",
    # palettes: the series colors, and a two-stop ramp for value scales
    "color_general_multiple": NEON_COLORS,
    "color_general_singular": ["#1B2A4A", "#00E5FF"],
    "muted_color": "#3A4656",
    # type
    "font_general_family": "monospace",
    "font_general_color": "#E6EDF3",
    "font_title_color": "#00E5FF",
    "font_title_weight": FONT_WEIGHT.BOLD,
    "font_subtitle_color": "#9AA5B1",
    "font_xlabel_color": "#9AA5B1",
    "font_ylabel_color": "#9AA5B1",
    # furniture: open top and right, dim spines, dotted grid, dark legend
    "axes_spines_top_visible": False,
    "axes_spines_right_visible": False,
    "axes_spines_color": "#2A3548",
    "axes_ticks_color": "#9AA5B1",
    "plot_grid_color": "#222D40",
    "plot_grid_alpha": 1.0,
    "plot_grid_linestyle": ":",
    "plot_legend_face_color": "#111827",
    "plot_legend_edge_color": "#2A3548",
    "plot_legend_label_color": "#E6EDF3",
    "plot_value_color": "#E6EDF3",
    # marks: heavier strokes, no bar outlines
    "plot_line_width": 2.2,
    "plot_bar_edge_width": 0,
}
```

Try it before registering: `override` renders the figure under the dictionary and leaves the configuration untouched.

```
with config.override(NEON):
    demo().show()

config.theme
```

Register the dictionary under a name and it behaves like a predefined theme: it appears in `list_themes`, `set_theme` and `using_theme` apply it, and `update` tweaks on top of it, here lifting the axes off the ground with a lighter face:

```
config.register_theme("neon", NEON)
config.set_theme("neon")
config.list_themes()
```

```
config.update({"axes_facecolor": "#131A2A"})
demo().show()
```

Adding the theme to the `datachart` package

If you think the theme would be useful to others, open a pull request that adds it to the `datachart.themes` module.

## Deriving a Theme from a Colormap

Every predefined theme is a *lead* colormap plus the palettes sampled from it, and most of the colormaps in [COLORS](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.COLORS) back no theme. `derive_theme` takes a base theme and a lead and rebuilds only the lead-dependent attributes, so a theme with a different hue is one call rather than a copied dictionary. The base is a [THEME](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.THEME) constant, a registered name, or a theme dictionary; the lead is a `COLORS` constant, any pypalettes name, or a list of colors. Fonts, spines, hatches, and sketch or ink rendering stay as the base sets them.

A **sequential** lead (its lightness runs one way, like `Greens` or `Viridis`) becomes the value scale, `color_general_singular` and `plot_heatmap_cmap`; the series palette is six of its colors in lightness steps, interleaved dark and light so neighbouring series stay apart, the numeric hue ramps of parallel coords and the scatter chart are four of them, and the dumbbell pair its lightest and darkest sample. The result is a plain dictionary, so `override` tries it out:

```
from datachart.constants import COLORS
from datachart.themes import derive_theme

forest = derive_theme(THEME.MINIMAL, lead=COLORS.Greens)
swatches(forest["color_general_multiple"])
with config.override(forest):
    demo().show()
```

A **categorical** lead (`Tab10`, `Set2`, `Dark2`, or your own list of swatches) becomes the series palette, its first color the singular one, and the base keeps its value scale, ramps, and dumbbell pair. A diverging map is neither: its lightness turns in the middle, so it reads as categorical and is not a lead.

```
with config.override(derive_theme(THEME.MINIMAL, lead=COLORS.Dark2)):
    demo().show()
```

Keyword arguments set any other attribute on the result, an unknown name raises, and `register_theme` makes the variant switchable by name like any theme; a dark base keeps the samples off its page:

```
ember = derive_theme(THEME.INK, lead=COLORS.Rust, font_general_family="serif")
config.register_theme("ember", ember)
with config.using_theme("ember"):
    demo().show()

with config.override(derive_theme(THEME.DARK, lead=COLORS.Oranges)):
    demo().show()
```

Traits are the third ingredient. A [`TRAIT`](https://eriknovak.github.io/datachart/1.2.0/references/constants/#datachart.constants.TRAIT) is a named set of mark keys and nothing else: `FLAT` (no edges, opaque bars, 2 pt lines), `EDGED` (black bar and histogram edges), `HATCHED` (edged plus one hatch per bar series), `OUTLINED` (black outlines on every other mark) and `PATTERNED` (dash and marker cycles). `derive_theme` applies them in the order given, after the lead and before the keyword overrides, so a later trait wins a shared key. The harbor, muted, contrast, hatch, muted-hatch and slate-hatch themes are built exactly this way from the default theme, a named `COLORS` lead and one or two traits; here is the muted-hatch recipe with its value scale, the grid and line width left to the default theme, and a print variant of the minimal look:

```
from datachart.constants import TRAIT

mutedhatch = derive_theme(
    THEME.DEFAULT,
    lead=COLORS.TolMuted,
    traits=[TRAIT.PATTERNED, TRAIT.HATCHED],
    plot_heatmap_cmap=COLORS.BuPu,
)
with config.override(mutedhatch):
    demo().show()

with config.override(derive_theme(THEME.MINIMAL, lead=COLORS.Contrast, traits=[TRAIT.PATTERNED, TRAIT.HATCHED])):
    demo().show()
```

## Sharing a Theme

`save_theme` writes a theme file: a JSON document carrying a name, a format version, and only the attributes that differ from the default theme, so the file stays short and reviewable. A registered theme is saved by name; with no name the live configuration is saved, so a look assembled with `update` leaves the process too.

```
import tempfile
from pathlib import Path

folder = Path(tempfile.mkdtemp())
config.save_theme(folder / "neon.json", name="neon")
print((folder / "neon.json").read_text())
```

`load_theme` registers the theme in a file and returns the name it registered under: the `name` argument, else the name in the file, else the file's stem. Loading only registers; apply the theme with `set_theme` or `using_theme`. The file is validated the way `register_theme` validates a dictionary, so a hand-edited file cannot register a broken theme.

```
name = config.load_theme(folder / "neon.json", name="neon-shared")
config.set_theme(name)
config.theme
```

## Installing a Theme as a Package

A team look belongs in one place. Put the theme in a small package that depends on `datachart` and advertise it through entry points, and every project that installs the package gets the theme by name, with no copy of the dictionary anywhere else. The `datachart.themes` group registers themes: the entry point name is the theme name, and its object is a theme dictionary or a zero-argument callable returning one, so a variant built with `derive_theme` is computed only when `datachart` is imported. The `datachart.default_theme` group names the theme the session starts in, so charts take the look without a call to `set_theme`:

```
[project.entry-points."datachart.themes"]
acme = "acme_datachart:THEME"

[project.entry-points."datachart.default_theme"]
acme = "acme_datachart:THEME"
```

```
# acme_datachart/__init__.py
from datachart.constants import THEME as BASE

from datachart.themes import derive_theme


def THEME():
    return derive_theme(BASE.MINIMAL, lead=["#003f5c", "#ffa600", "#bc5090"])
```

The themes are registered when the `config` singleton is created, before any theme name is looked up, and a package that fails to load is skipped with a warning. The default theme is applied once at that moment: `reset` still returns to the predefined default theme, and `set_theme` switches away and back by name.

Finally, reset the configuration back to the default theme:

```
config.reset()
```
