# Syntax reference

Every key a job, template, reader or batch config can use. For colors and palettes, see
[color.md](color.md). For a quick introduction, see the [README](../README.MD).

- [Commands](#commands)
- [Job file](#job-file): [top level](#top-level-keys), [data entries](#data-entries), [examples](#job-examples)
- [Format sections](#format-sections): [figure](#figure), [spines](#spines), [ticks](#ticks),
  [axes](#axes), [axes_right](#axes_right), [map2d](#map2d), [palettes](#palettes), [output](#output), [rc](#rc)
- [Processing](#processing)
- [Reader file](#reader-file)
- [Batch mode](#batch-mode)
- [Provenance](#provenance)
- [Checks and YAML tips](#checks-and-yaml-tips)

Override order (later wins):

- **Data:** default → reader → job
- **Format:** default (`plotter/figure.py`) → plotter → template → job

## Commands

Run from the repo root with the `ana` env active. Wildcards are expanded by the scripts,
so they work in PowerShell too.

```
# jobs (one figure each)
python main.py jobs/example_xy.yaml
python main.py jobs/example_xy.yaml jobs/example_dual_y.yaml
python main.py jobs/*.yaml
python main.py -h                                        # help + available plotters, readers, templates, palettes
python main.py "F:\OneDrive - purdue.edu\Data\TA\job_heater.yaml"    # quote paths with spaces

# batch (see Batch mode)
python batch.py jobs/batch/example_batch.py
python batch.py jobs/batch/*.py                          # several batch configs
python batch.py jobs/batch/example_batch.py --no-run     # write .job.yaml files instead of plotting
python batch.py -h

# plot one figure of a batch from a job file written with --no-run
python main.py output/batch/heating_3um.job.yaml

# palette preview -> output/palettes/<name>.png
python -m plotter.gadgets.color c_TA_bwr d_lock viridis_r

# read back the recipe stored in a figure
python -c "from plotter.provenance import extract; print(extract('output/example_xy.svg'))"
```

## Job file

One job = one figure.

### Top-level keys

| Key | Example | Meaning |
|---|---|---|
| `plot` | `xy`, `dual_y`, `contour` | plotter (required) |
| `data` | list of entries | the data (required, see below) |
| `reader` | `csv_xy` | default reader for all entries: `readers/<name>.yaml` or a path |
| `labels` | `[Time, ΔT/T]` | axis labels: axes first, values last |
| `units` | `[ps, ""]` | units, same order; shown as `Label (unit)` |
| `template` | `default` | style template `templates/<name>.mplstyle` + `.yaml`; default `default` |
| `figure`, `spines`, `ticks`, `axes`, `axes_right`, `map2d`, `palettes`, `output`, `rc` | | [format sections](#format-sections) |

Plotters: `xy` draws any number of 1D traces on one axes; `dual_y` adds a right y axis
(entries with `axis: right`); `contour` draws one 2D matrix as a color map (one data entry,
without `style`, `palette` or `axis`; colors are set in [map2d](#map2d)).

### Data entries

Each entry reads one file (or several, see `file`) and may give one or more traces.

| Key | Example | Meaning |
|---|---|---|
| `file` | `data/a.csv` | required. A path, a wildcard (`dir/*.csv`, natural order: 2 before 10) or a list |
| `reader` | `fit_params` | reader for this entry, overrides the job's |
| `read` | `{columns: {x: 0, y: [1, 2]}}` | override any [reader key](#reader-file) for this entry |
| `x_file` | `power.txt` | x values from a one-column file, one per row of data |
| `label` | `3 µm`, `[data, fit]` | legend text; a list = one per trace; `null` = no legend entry |
| `style` | `{marker: o, ls: none}` | matplotlib line keywords; a list = one dict per trace |
| `process` | `[{normalize: {mode: min}}]` | [processing](#processing) steps; a list of lists = one list per trace |
| `palette` | `d_lock` | color this entry's traces from a palette ([color.md](color.md)) |
| `labels`, `units` | `[Delay, ΔR/R]` | override the job-level ones for this entry |
| `axis` | `right` | `dual_y` only: put the traces on the right axis |

Several traces per entry: `read: {columns: {y: [1, 2]}}` gives two traces (e.g. data and
fit). `label`, `style` and `axis` then take lists, one value per trace; a single value
applies to all of them.

Common `style` keys: `color`, `ls` (`'-'`, `'--'`, `':'`, `'-.'`, `none`), `lw`,
`marker` (`o`, `s`, `^`, `d`, ...), `ms`, `mfc` (marker face color, `none` = hollow),
`mec`, `alpha`, `zorder`. Traces with `yerr`/`xerr` also take `capsize`, `elinewidth`, `ecolor`.

### Job examples

Data and fit in one file, both scaled by the fit's minimum:

```yaml
plot: xy
reader: csv_xy
labels: [Time, ΔT/T]
units: [ps, ""]
data:
  - file: 'F:\data\heating.csv'
    read: {columns: {x: 0, y: [1, 2]}}       # 2 traces: data, fit
    label: [3 µm, null]                       # fit gets no legend entry
    style: [{ls: none, marker: o, mfc: none, color: C0}, {color: C0}]
    process: [{normalize: {mode: min, ref: 1}}, {shift: {dy: 0.5}}]
output: {name: heating_3um}
```

One point per file (fit results), x from a separate file, columns by header name:

```yaml
reader: fit_params
data:
  - file: examples/params/*.csv               # natural order: 3, 4, 5, ...
    x_file: examples/params/power.txt         # one x value per file
    read: {columns: {y: "tau_eq1 value", yerr: "tau_eq1 std"}}
```

Two y axes:

```yaml
plot: dual_y
data:
  - file: a.csv
    label: τ$_1$
  - file: b.csv
    axis: right
    labels: [Incident power, Amplitude]       # right-axis label
    units: [mW, ""]
axes_right: {yscale: log}
```

A 2D map (matrix file, axes in its first row and column):

```yaml
plot: contour
reader: mat2D_with_header
labels: [Wavelength, Delay, ΔR/R]             # x, y, value as plotted
units: [nm, ps, ""]
data:
  - file: 'F:\data\ta.csv'
    # read: {column_in_x: false}               # if each column is one y instead
map2d: {anchor: 0, outlier_pct: 1}
output: {name: ta_map}
```

Overriding the template for one figure:

```yaml
figure: {width_mm: 170, height_mm: 80, suptitle: Heater series}
ticks: {direction: in, sides: [left, bottom, right, top]}
axes:
  xscale: log
  xlim: [0.5, 2000]
  ylabel: Norm. ΔT/T                          # replaces the labels/units text
  title: 3 µm
  legend: {loc: upper right, frameon: false}
output: {name: heating_v2, formats: [svg, pdf], sidecar: true}
rc: {font.size: 8}
```

## Format sections

Defaults live in `plotter/figure.py` (`DEFAULTS`) and `templates/default.yaml` (with
comments). A job repeats a section to override single keys; the rest is kept.

### figure

| Key | Default | Meaning |
|---|---|---|
| `width_mm`, `height_mm` | `85`, `65` | figure size (85 mm = single column) |
| `axes_mm` | `null` | `[w, h]`: fixed axes box (the frame), centered; the figure then keeps exactly its size when saved |
| `axes_offset_mm` | `null` | `[left, bottom]` margin for `axes_mm` instead of centering |
| `suptitle` | `null` | figure-level title: text, or `fig.suptitle` keywords `{t: ..., fontweight: bold, y: 0.95}` |

### spines

The axis lines.

| Key | Default | Meaning |
|---|---|---|
| `sides` | `[left, bottom, right, top]` | drawn sides; `[left, bottom]` for an open frame |
| `width` | `0.6` | line width (pt) |
| `offset_pt` | `0` | move spines outward (pt), e.g. `3` for a detached look |
| `color` | `black` | spine color |

### ticks

| Key | Default | Meaning |
|---|---|---|
| `direction` | `out` | `in`, `out`, `inout` |
| `sides` | `[left, bottom]` | sides with ticks; add `right`, `top` for a boxed look |
| `label_sides` | `[left, bottom]` | sides with tick labels |
| `minor` | `1` | minor ticks between majors (linear axes; `0` = none) |
| `major_length`, `minor_length` | `3`, `1.5` | pt |
| `major_width`, `minor_width` | `0.6`, `0.4` | pt |

### axes

| Key | Default | Meaning |
|---|---|---|
| `xscale`, `yscale` | `linear` | `linear`, `log`, `symlog` |
| `xlim`, `ylim` | auto | `[min, max]`; `null` on one side keeps it automatic |
| `xlabel`, `ylabel` | from `labels`/`units` | replace the axis label text |
| `title` | none | title above this axes (see also `figure.suptitle`) |
| `legend` | `true` | `true`, `false`, or `ax.legend` keywords: `{loc: best, ncol: 2, frameon: false}` |
| `palette` | `discrete` | trace colors, see [color.md](color.md); `null` = matplotlib's cycle |
| `color_axes` | `true` | `dual_y`: color each y axis like its traces (when a side has one color) |

### axes_right

`dual_y` only: `yscale`, `ylim`, `ylabel` for the right axis.

### map2d

`contour` only.

| Key | Default | Meaning |
|---|---|---|
| `palette` | `c_TA_bwr` | any [palette name](color.md#palette-names) |
| `anchor` | `null` | value pinned to the palette's middle (e.g. `0` for differential data), each side scaled linearly on its own; `null` = plain linear. Outside the color range: linear, with a warning |
| `anchor_range` | `own` | `own`: each side reaches its own end of the range; `symmetric`: both reach as far as the larger one |
| `outlier_pct` | `0` | % of points ignored at **each** end when setting the color range (the data are not changed) |
| `limits` | `null` | `[min, max]` color range; overrides `outlier_pct` and `symmetric` |
| `contour_lines` | `false` | `true`, a number of lines, or a list of levels |
| `colorbar` | `true` | show the colorbar; pointed ends mark clipped data |

Each data point is one cell sized from the real axis spacing, so uneven axes are fine. On a
log axis (`axes: {xscale: log}`) points <= 0 are left out. In SVG the map is an embedded image.

### palettes

What `palette: discrete` / `continuous` mean. Default `{discrete: tab10, continuous: c_navy_orange}`.
See [color.md](color.md).

### output

| Key | Default | Meaning |
|---|---|---|
| `dir` | `output` | folder, created if missing; relative to where you run the command |
| `name` | job file name | file name without extension |
| `formats` | `[svg, png]` | any matplotlib format: `svg`, `png`, `pdf`, `eps`, `jpg`, `tif`, ... |
| `dpi` | `600` | resolution of raster formats (`png`, `jpg`, `tif`) |
| `sidecar` | `false` | also write `<name>.yaml` with the recipe |

The recipe is embedded in `svg`, `png` and `pdf`; other formats are saved without it.
SVG text stays editable text (`svg.fonttype: none` in the style).

### rc

Any matplotlib rcParam on top of the template's `.mplstyle`, e.g.
`rc: {font.size: 8, axes.titlesize: 8, figure.titlesize: 8, lines.linewidth: 1.2}`.

## Processing

`process` is a list of steps, applied in order. A step is `{name: {options}}` or a bare
name for the defaults (`[normalize]`).

| Step | Options |
|---|---|
| `normalize` | `mode`: `max` (default), `min` (minimum → −1, for negative signals), `absmax`, `minmax` (0 to 1), `value` (divide by `value: 0.05`); `ref: i` = compute the factor from trace i and apply it to all traces of the entry |
| `smooth` | `window` (default 5): centered moving average; edges use a shrinking window |
| `shift` | `dx`, `dy`: add to x / y (time zero, vertical stacking) |

Errors are scaled with the data (`normalize`) or by 1/√n (`smooth`).

Per trace: `process: [[{normalize: {mode: max}}], []]` normalizes trace 0 only.

## Reader file

`readers/<name>.yaml` describes the file structure only (labels and units go in the job).

```yaml
type: Data_1D
delimiter: ","          # null = any whitespace
comments: "#"
skip_header: 0          # lines to skip before the table
names: false            # true: the line after skip_header is a header; columns can be given by name
columns: {x: 0, y: 1}   # also xerr, yerr; y (and yerr) can be lists
# x_file: power.txt     # x from a one-column file (usually set per data entry)
# parse: "readers/my_format.py:parse"   # custom parser: func(path, cfg) -> Data
```

| `type` | Columns |
|---|---|
| `Data_1D` | `x`, `y`, `xerr`, `yerr` |
| `Data_flat_nD` | `coords` (list of columns), `values`, `errors`, `coords_err` |
| `Data_2D` | as `Data_flat_nD`, then gridded |

Columns are 0-based indices, or header names with `names: true`. Several files (a
wildcard) are stacked as rows, one block per file.

Matrix files: `layout: matrix` reads one 2D block with its axes in the first row and first
column (the corner cell is ignored) and gives `Data_2D`; `columns` is not used. The
`mat2D_with_header` reader is set up for this.

| Key | Default | Meaning |
|---|---|---|
| `layout` | `table` | `table` or `matrix` |
| `column_in_x` | `true` | `matrix` only. `true`: each column is one x (first row = x axis); `false`: each column is one y |

## Batch mode

Many figures that differ only in a few keys. Two files make one batch:

- **Batch template** (`.yaml`): an ordinary job with only the shared parts; per-figure keys
  are left out. Keep it out of `jobs/*.yaml` (e.g. in `jobs/batch/`), since it cannot run alone.
- **Batch config** (`.py`): Python, run top to bottom. `batch.py` then reads two names:

| Name | Meaning |
|---|---|
| `TEMPLATE` | path of the batch template, relative to the config file or absolute |
| `JOBS` | list of dicts, one per figure, each holding only what differs from the template |

Everything else in the config (helper variables, loops, imports) is free. `__file__` is
set, so `Path(__file__).parent` finds files next to the config. Globs in the config are
relative to where you run the command, not to the config.

```yaml
# heater_template.yaml
plot: xy
reader: csv_xy
labels: [Time, ΔT/T]
units: [ps, ""]
data:
  - read: {columns: {x: 0, y: [1, 2]}}       # file, label come from the batch config
    style: [{ls: none, marker: o, mfc: none, color: C0}, {color: C0}]
axes: {xscale: log}
output: {dir: 'F:\figures\heater'}
```

```python
# heater_batch.py
from glob import glob
from pathlib import Path

TEMPLATE = "heater_template.yaml"

files = sorted(glob(str(Path(__file__).parent / "*.csv")))

JOBS = [
    {"output": {"name": f"heater_{Path(f).stem}"},
     "data": [{"file": f, "label": [Path(f).stem, None]}],
     "axes": {"title": Path(f).stem}}
    for f in files
]

JOBS[2]["axes"]["ylim"] = [-0.2, 0]            # tweak one figure
```

Merge rules (each `JOBS` entry into a copy of the template):

| Template value | Entry value | Result |
|---|---|---|
| dict | dict | merged per key (`output: {name}` keeps the template's `dir`) |
| list of dicts (`data`) | list of dicts | merged per position; extra entries appended |
| anything | anything else | entry replaces it (incl. plain lists like `xlim`, `style`) |

So in an entry, `data` is a list `[{...}]` and every format section is a dict `{...}`;
anything else is reported as an error. A key cannot be removed; `None` replaces its value.

Each merged job needs `output.name` and `output.dir` (from either side), no two may share
them, and `JOBS` may not be empty. Only the figures are saved. Entries that
fail are reported, and the rest still run. With `--no-run`, each merged job is written as
`<output.dir>/<output.name>.job.yaml` (overwriting) instead of plotted: a plain job, so
`python main.py <it>` plots that figure alone.

Use `r"..."` strings for Windows paths in the config. Full reference: the docstring of
`plotter/batch.py`.

## Provenance

Each figure (`svg`, `png`, `pdf`) stores its recipe: the job, the resolved format,
the source file paths and the date. For a batch figure, `job_file` is the batch config.
Read it back with:

```python
from plotter.provenance import extract
print(extract("output/my_figure.svg"))
```

`output.sidecar: true` also writes it as `<name>.yaml`.

## Checks and YAML tips

- Keys that nothing reads print a warning, with a suggestion:
  `unknown key palette (did you mean data[].palette or axes.palette?) -- ignored`.
  `rc` and the keyword dicts (`style`, `legend`, `suptitle`) are not checked.
- Quote text containing ` #`: `"Sample #3"`.
- Use single quotes for backslashes: `'$\Delta T/T$'`, `'F:\data'`.
- Math text: `τ$_1$`, `'$\Delta R/R$'`.
