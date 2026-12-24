# plotter

A master plotter for repetitively plotting publication-level academic figures.

**Manual:** [syntax.md](manual/syntax.md) (every key and command) ·
[color.md](manual/color.md) (colors and palettes)

## Quick start

```
conda env update -n ana -f environment.yml
python main.py jobs/example_xy.yaml
```

Figures are saved to `output/` as SVG and PNG.

## Commands

Run from the repo root with the `ana` env active. Wildcards work in PowerShell too.

```
python main.py jobs/example_xy.yaml              # one job = one figure
python main.py jobs/*.yaml                       # several jobs
python main.py -h                                # help + available plotters, readers, palettes
python batch.py jobs/batch/example_batch.py      # batch: one figure per JOBS entry
python -m plotter.gadgets.color c_navy_orange    # palette preview -> output/palettes/
```

More in [syntax.md](manual/syntax.md#commands).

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

One job = one figure:

```yaml
plot: xy
reader: csv_xy
labels: [Time, ΔT/T]      # axes first, values last
units: [ps, ""]

data:
  - file: examples/xy/sample.csv
    read: {columns: {x: 0, y: [1, 2]}}         # 2 traces: data, fit
    label: [3 µm, null]                         # null = no legend entry
    style: [{marker: o, ls: none, color: C0}, {color: C0}]
    process: [{normalize: {mode: min, ref: 1}}] # scale both by the fit's minimum

axes:
  xscale: log
  legend: {loc: upper right}

output: {name: my_figure}
```

Common keys:

| Key | Example | Meaning |
|---|---|---|
| `file` | `data/a.csv`, `data/*.csv` | data file(s) of an entry |
| `read` | `{columns: {x: 0, y: [1, 2]}}` | override reader keys for this entry |
| `label` | `3 µm`, `[data, fit]` | legend text, one per trace |
| `style` | `{marker: o, ls: none, color: C0}` | matplotlib line style, one per trace |
| `process` | `[{normalize: {mode: max}}]` | `normalize`, `smooth`, `shift` |
| `axes` | `{xscale: log, xlim: [1, 1000], title: ...}` | scales, limits, labels, legend, palette |
| `figure` | `{width_mm: 85, height_mm: 65}` | size, figure title |
| `output` | `{name: fig, formats: [svg, png]}` | where and how to save |
| `rc` | `{font.size: 8}` | any matplotlib setting |

Colors: `color: C0`, `color: d_lock:3` (one color of a palette), or `axes: {palette: d_lock}`
for all traces. See [color.md](manual/color.md).

Every key: [syntax.md](manual/syntax.md). Unknown keys print a warning with a suggestion.

## Batch mode

For many figures that differ only in a few keys (usually the data file and the name):

- **Batch template** (`.yaml`): a job with only the shared parts.
- **Batch config** (`.py`): `TEMPLATE` = the template's path, `JOBS` = one dict per figure
  with only what differs. Everything else in the file is free Python.

```python
TEMPLATE = "heater_template.yaml"
JOBS = [
    {"output": {"name": f"heater_{k}"},
     "data": [{"file": rf"F:\data\heater_{k}.csv", "label": [k, None]}]}
    for k in ["1mW", "2mW", "5mW"]
]
```

`python batch.py heater_batch.py` plots them all and saves only the figures. In an entry, `data`
is a list `[{...}]`, everything else a dict `{...}`.
Details: [syntax.md](manual/syntax.md#batch-mode).

## 2D maps

`plot: contour` draws one matrix per figure, one colored cell per data point (uneven and log axes are fine).
The `mat2D_with_header` reader takes a matrix with its axes in the first row and first column. By default each
column is one x; set `read: {column_in_x: false}` if each column is one y. See `jobs/example_contour.yaml`.

```yaml
map2d:
  anchor: 0               # pin 0 to the palette's middle (white), e.g. for TA; default: plain linear
  outlier_pct: 2          # ignore the lowest 2% and highest 2% when setting the color range
```

Details: [syntax.md](manual/syntax.md#map2d).

## Provenance

Each figure stores the job that made it:

```
python -c "from plotter.provenance import extract; print(extract('output/my_figure.svg'))"
```

## YAML tips

- Quote text containing ` #`: `"Sample #3"`, and hex colors: `'#3267ce'`.
- Use single quotes for backslashes: `'$\Delta T/T$'`, `'F:\data'`.
