# plotter

A master plotter for repetitively plotting publication-level academic figures.

## Quick start

```
conda env update -n ana -f environment.yml
python main.py jobs/example_xy.yaml
```

Figures are saved to `output/` as SVG and PNG.

## How it works

| Part | Folder | Role |
|---|---|---|
| Reader | `readers/` | reads data files (file structure only) |
| Plotter | `plotter/plotters/` | draws into a figure structure (`xy`, `dual_y`, `contour`) |
| Template | `templates/` | defines format details |
| Job | `jobs/` | brings in the actual data, and has the final say over all of the above |
| Palette | `palettes/` | colors: `c_` = continuous, `d_` = discrete |

Later steps override earlier ones:

- **Data:** default → reader → job
- **Format:** default → plotter → template → job

## Job file

One job = one figure. A minimal job:

```yaml
plot: xy
reader: csv_xy
labels: [Time, ΔT/T]      # axes first, values last
units: [ps, ""]

data:
  - file: examples/xy/sample.csv
    label: 3 µm

output: {name: my_figure}
```

Optional keys for each `data` entry:

| Key | Example | Meaning |
|---|---|---|
| `read` | `{columns: {x: 0, y: [1, 2]}}` | override reader keys for this file |
| `label` | `[data, fit]` | legend text, one per trace (`null` = none) |
| `style` | `{marker: o, ls: none}` | any matplotlib line style |
| `process` | `[{normalize: {mode: min}}]` | processing steps (below) |
| `palette` | `c_navy_orange` | color this entry's traces from a palette |
| `labels`, `units` | `[Delay, ΔR/R]` | override the job-level ones |
| `x_file` | `power.txt` | take x from a one-column file |
| `axis` | `right` | `dual_y` only |

`file` can be a path, a wildcard (`dir/*.csv`) or a list. A list in `label` / `style` gives one value per trace, and a single value applies to all traces.

## Reader file

```yaml
type: Data_1D
delimiter: ","          # null = any whitespace
comments: "#"
skip_header: 0
names: false            # true: columns can be given by header name
columns: {x: 0, y: 1}   # also xerr, yerr; y can be a list
```

For a 2D matrix with its axes in the first row and first column, use the `mat2D_with_header` reader. By default each column is one x; set `read: {column_in_x: false}` if each column is one y. `labels` and `units` are always `[x, y, value]` as plotted.

## Template file

`templates/<name>.mplstyle` holds fonts and other matplotlib settings. `templates/<name>.yaml` holds everything else. A job can repeat any of these sections to override single keys.

| Section | Main keys |
|---|---|
| `figure` | `width_mm`, `height_mm`, `axes_mm`, `axes_offset_mm` |
| `spines` | `sides`, `width`, `offset_pt`, `color` |
| `ticks` | `direction`, `sides`, `label_sides`, `minor`, lengths/widths |
| `axes` | `xscale`, `xlim`, `xlabel` (same for y), `legend`, `palette` |
| `axes_right` | `yscale`, `ylim`, `ylabel` (`dual_y` only) |
| `map2d` | `palette`, `anchor`, `anchor_range`, `outlier_pct`, `limits`, `contour_lines`, `colorbar` (`contour` only) |
| `output` | `dir`, `name`, `formats`, `dpi`, `sidecar` |
| `rc` | any matplotlib rcParam |

See `templates/default.yaml` for every key with comments.

## 2D maps

`plot: contour` draws one matrix per figure, one colored cell per data point (uneven and log axes are fine). See `jobs/example_contour.yaml`.

```yaml
map2d:
  anchor: 0               # pin 0 to the palette's middle (white), e.g. for TA; default: plain linear
  anchor_range: own       # own = each side uses its full color; symmetric = same reach both sides
  outlier_pct: 2          # ignore the lowest 2% and highest 2% when setting the color range
  contour_lines: 6        # off by default; a list gives exact levels
```

## Processing

| Step | Options |
|---|---|
| `normalize` | `mode`: `max`, `min`, `absmax`, `minmax` (0 to 1), `value`; `ref: i` = use trace i for all traces |
| `smooth` | `window` (moving average) |
| `shift` | `dx`, `dy` |

## Palettes

```yaml
# palettes/d_name.yaml
kind: discrete
colors: ["#C44E52", "#DD8452"]
```

```yaml
# palettes/c_name.yaml
kind: continuous
mode: oklch_short       # rgb | hsv_short | hsv_long | oklab | oklch_short | oklch_long
stops: [[0, "#000099"], [1, "#FF8000"]]
```

- Matplotlib names (`viridis`, `tab10`) work too, and `_r` reverses any palette.
- `python -m plotter.gadgets.color <name>` saves a preview to `output/palettes/`.
- For Python helpers, see `plotter/gadgets/color.py`.

## Provenance

Each figure stores the job that made it. Read it back with:

```python
from plotter.provenance import extract
print(extract("output/my_figure.svg"))
```

## YAML tips

- Quote text containing ` #`: `"Sample #3"`.
- Use single quotes for backslashes: `'$\Delta T/T$'`, `'F:\data'`.
