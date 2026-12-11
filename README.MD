# plotter

A master plotter for repetitively plotting publication-level academic figures.

## Quick start

```
conda env update -n ana -f environment.yml
python main.py jobs/example_xy.yaml
```

Figures are saved to `output/` as SVG and PNG.

## Commands

Run from the repo root with the `ana` env active. Wildcards work in PowerShell too.

```
# plot jobs (one figure each)
python main.py jobs/example_xy.yaml
python main.py jobs/example_xy.yaml jobs/example_dual_y.yaml
python main.py jobs/*.yaml
python main.py "F:\OneDrive - purdue.edu\Data\TA\job_heater.yaml"    # quote paths with spaces

# batch: template + batch config -> one job file + figure per JOBS entry
python batch.py jobs/batch/example_batch.py
python batch.py jobs/batch/*.py                  # several batch configs
python batch.py jobs/batch/example_batch.py --no-run    # only write the .job.yaml files
python batch.py -h

# re-plot one figure of a batch from its generated job
python main.py output/batch/heating_3um.job.yaml

# palette preview -> output/palettes/<name>.png (with lightness curve)
python -m plotter.gadgets.color c_TA_bwr
python -m plotter.gadgets.color c_TA_bwr d_lock viridis_r

# read back the recipe stored in a figure
python -c "from plotter.provenance import extract; print(extract('output/example_xy.svg'))"
```

## How it works

| Part | Folder | Role |
|---|---|---|
| Reader | `readers/` | reads data files (file structure only) |
| Plotter | `plotter/plotters/` | draws into a figure structure (`xy`, `dual_y`) |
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

### Job examples

Data and fit in one file, both scaled by the fit's minimum:

```yaml
data:
  - file: 'F:\data\heating.csv'
    read: {columns: {x: 0, y: [1, 2]}}       # 2 traces: data, fit
    label: [3 µm, null]                       # fit gets no legend entry
    style: [{ls: none, marker: o, mfc: none, color: C0}, {color: C0}]
    process: [{normalize: {mode: min, ref: 1}}, {shift: {dy: 0.5}}]
```

One point per file (fit results), x from a separate file, columns by header name:

```yaml
reader: fit_params
data:
  - file: examples/params/*.csv               # natural order: 3, 4, 5, ...
    x_file: examples/params/power.txt         # one x value per file
    read: {columns: {y: "tau_eq1 value", yerr: "tau_eq1 std"}}
```

Two y axes (`plot: dual_y`):

```yaml
data:
  - file: a.csv
    label: τ$_1$
  - file: b.csv
    axis: right
    labels: [Incident power, Amplitude]       # right-axis label
    units: [mW, ""]
axes_right: {yscale: log}
```

Overriding the template for one figure:

```yaml
figure: {width_mm: 170, height_mm: 80}        # double column
ticks: {direction: in, sides: [left, bottom, right, top]}
axes:
  xscale: log
  xlim: [0.5, 2000]
  ylabel: Norm. ΔT/T                          # replaces labels/units text
  legend: {loc: upper right, frameon: false}
  palette: c_navy_orange
output: {name: heating_v2, formats: [svg], sidecar: true}
rc: {font.size: 8}
```

## Batch mode

For many figures that differ only in a few keys (usually the data file and the
output name). Two files make one batch:

- **Batch template** (`.yaml`): an ordinary job with only the shared parts. The
  per-figure keys are left out. Keep it out of `jobs/*.yaml` (e.g. in `jobs/batch/`).
- **Batch config** (`.py`): defines `TEMPLATE` (path of the template, relative to
  the config) and `JOBS` (a list with one dict per figure, holding only what
  differs). Everything else in the file is free Python.

```
python batch.py jobs/batch/example_batch.py [--no-run]
```

Each `JOBS` entry is merged into the template, written as
`<output.dir>/<output.name>.job.yaml` (overwritten every run) and plotted.
`--no-run` only writes the job files.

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
TEMPLATE = "heater_template.yaml"

runs = {                                       # name suffix: data file
    "1mW": r"F:\data\heater_1mW.csv",
    "2mW": r"F:\data\heater_2mW.csv",
    "5mW": r"F:\data\heater_5mW.csv",
}

JOBS = [
    {"output": {"name": f"heater_{k}"},
     "data": [{"file": f, "label": [k, None]}]}
    for k, f in runs.items()
]

JOBS[2]["axes"] = {"ylim": [-0.2, 0]}          # tweak one figure
```

Merge rules (entry into template):

| Template value | Entry value | Result |
|---|---|---|
| dict | dict | merged per key (`output: {name}` keeps the template's `dir`) |
| list of dicts (`data`) | list of dicts | merged per position; extra entries appended |
| anything | anything else | entry replaces it (incl. plain lists like `xlim`, `style`) |

To change one figure, edit its `JOBS` entry, not the generated `.job.yaml`. The
generated file is a plain job, so `python main.py <it>` re-plots that figure alone.
Use `r"..."` strings for Windows paths in the config. Reference: the docstring of
`plotter/batch.py`.

## Reader file

```yaml
type: Data_1D
delimiter: ","          # null = any whitespace
comments: "#"
skip_header: 0
names: false            # true: columns can be given by header name
columns: {x: 0, y: 1}   # also xerr, yerr; y can be a list
```

## Template file

`templates/<name>.mplstyle` holds fonts and other matplotlib settings. `templates/<name>.yaml` holds everything else. A job can repeat any of these sections to override single keys.

| Section | Main keys |
|---|---|
| `figure` | `width_mm`, `height_mm`, `axes_mm`, `axes_offset_mm` |
| `spines` | `sides`, `width`, `offset_pt`, `color` |
| `ticks` | `direction`, `sides`, `label_sides`, `minor`, lengths/widths |
| `axes` | `xscale`, `xlim`, `xlabel` (same for y), `legend`, `palette` |
| `axes_right` | `yscale`, `ylim`, `ylabel` (`dual_y` only) |
| `output` | `dir`, `name`, `formats`, `dpi`, `sidecar` |
| `rc` | any matplotlib rcParam |

See `templates/default.yaml` for every key with comments.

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
