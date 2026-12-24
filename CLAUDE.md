# plotter — notes for Claude

A Python "master plotter": reads lab data repeatedly and makes publication-quality figures.
Plain matplotlib only (no seaborn). README.MD and TODO.txt are maintained by the user; don't rewrite them unasked.
User docs: README.MD (short, common keys) -> `manual/syntax.md` (every key, command, batch)
and `manual/color.md` (colors/palettes). When adding or changing a key, update the manual.

## Environment
- Main use: Windows, conda env `ana` (Python >= 3.10, numpy, matplotlib >= 3.6, pyyaml). See `environment.yml`.
- Run: `python main.py jobs/example_xy.yaml [more jobs...]` -> `output/` (git-ignored).
- Headless check: `MPLBACKEND=Agg python main.py jobs/*.yaml`.
- Work branch: `dev`.

## Architecture
- Package `plotter/`. Entry points stay thin (I/O only): `main.py`, `batch.py`. Planned: `preview.py`
  (file watcher + importlib.reload + redraw in a Qt window).
- **Batch** (`plotter/batch.py`): `python batch.py config.py [--no-run]`. template job (shared)
  + batch config `.py` (defines `TEMPLATE`, `JOBS` = list of per-figure overrides) -> merged job
  plotted from memory (`--no-run`: written to `<output.dir>/<output.name>.job.yaml` instead). Merge: dicts per
  key, lists of dicts (`data`) per position + append, else replace. The batch config is the one
  deliberate non-YAML config (.py for loops/f-strings). Example: `jobs/batch/`.
- **Readers** (`readers/*.yaml`): describe file structure only (delimiter, comments, skip_header,
  columns, type), optional `parse: module:func`. Labels, units and science belong in the job.
- **Data classes** (`plotter/data.py`): base `Data` (labels/units/meta) -> `Data_1D`, `Data_nD`
  -> `Data_2D`, `Data_flat_nD`. Errors on every axis. Axis order is fixed and checked in
  `__post_init__`. Converters: `to_grid`, `cut`.
- **Plotters** (`plotter/plotters/`): take `ax`, declare `accepts = (...)`. Existing: `xy`
  (multiple Data_1D), `dual_y`, `contour` (one Data_2D; options in format section `map2d`).
- **Templates** (`templates/`): `.mplstyle` plus YAML for non-rcParams settings (fig width, ticks).
  Default ticks: outward on left/bottom, 1 minor tick between majors, none on top/right.
- **Jobs** (`jobs/*.yaml`): plot, template, reader, plot_kw, data[] (file, reader, read override,
  label, process [normalize/smooth/shift], style), axes, output {dir, name, formats [svg, png],
  dpi, sidecar}. Jobs stay lean but can override any template setting.
- Override order — data: default -> reader -> job; format: default -> plotter -> template -> job.
- **Output**: SVG + PNG, single panel for now. The job recipe is embedded in the file metadata
  (`plotter/provenance.py`), with an optional sidecar YAML.
- All configs are YAML (no JSON). `gadgets/processing.py` stays minimal: normalize, smooth, shift.
- **Palettes** (`gadgets/color.py`, `palettes/`): `c_` = continuous, `d_` = discrete, incl. `c_TA_bwr`.
  Format section `palettes: {discrete: tab10, continuous: c_navy_orange}` defines the aliases
  `discrete` / `continuous` (+`_r`); `axes.palette` defaults to `discrete`. Single colors in
  `style`: `<palette>:<index>` / `<palette>:<0..1>` (`color.pick`, resolved in build_figure).
  Origin .pal (RIFF) import: `python -m plotter.gadgets.color import "*.pal"`.
  Taste: oklch "short curve"; avoid hue paths through red.

## Status / next
- main.py verified on Windows; the color CLI is untested there.
- TODO #3 edit mode: `output.bundle` -> `<name>.npz` of plotted traces + job; an edit job
  references the bundle (plan in TODO.txt).
- Ideas: preview.py, multi-panel.
- Possible trims (package felt overcomplicated): Data_nD/flat_nD, `*_long` palette modes,
  per-trace process lists. Prefer simpler designs over adding layers.
