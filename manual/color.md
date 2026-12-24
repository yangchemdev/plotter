# Colors and palettes

How to color traces, pick single colors, and make palettes. For all other keys, see
[syntax.md](syntax.md).

- [Quick guide](#quick-guide)
- [Ways to give a color](#ways-to-give-a-color)
- [Coloring many traces: `palette`](#coloring-many-traces-palette)
- [2D maps](#2d-maps)
- [Default palettes](#default-palettes)
- [Palette names](#palette-names)
- [Palette files](#palette-files)
- [Preview and Python helpers](#preview-and-python-helpers)

## Quick guide

| I want ... | Write |
|---|---|
| all traces colored from a palette | `axes: {palette: d_lock}` |
| one entry's traces from a palette | `palette: c_navy_orange` in that data entry |
| a series sampled from part of a continuous palette | `palette: {name: c_navy_orange, range: [0.1, 0.85]}` |
| one trace a specific palette color | `style: {color: d_lock:3}` |
| data and its fit in the same color | `style: [{..., color: C0}, {color: C0}]` |
| an exact color | `style: {color: '#3267ce'}` |
| matplotlib's own color cycle | `axes: {palette: null}` |
| the colors of a 2D map (`contour`) | `map2d: {palette: viridis}` |

**Priority:** a `color` in `style` always wins over a `palette`, and an entry's `palette`
wins over `axes.palette`.

## Ways to give a color

Anywhere a color goes in `style` (`color`, `mfc`, `mec`, `ecolor`, ...):

| Form | Example | Meaning |
|---|---|---|
| palette index | `d_lock:3` | color #3 of a discrete palette (from 0, wraps around) |
| palette position | `c_navy_orange:0.3` | the color 30 % along a continuous palette (0 to 1) |
| default palette | `discrete:2`, `continuous:0.5` | the same, from the [default palettes](#default-palettes) |
| cycle | `C0` ... `C9` | color N of matplotlib's color cycle (tab10 unless changed via `rc: {axes.prop_cycle: ...}`) |
| hex | `'#3267ce'` | quote it: `#` starts a YAML comment |
| name | `navy`, `k`, `tab:blue`, `xkcd:sky blue` | any matplotlib color name; `b g r c m y k w` are the single-letter ones |
| RGB | `[0.2, 0.4, 0.8]` | 0-1 values |

Notes:

- No quotes needed around `d_lock:3`, even inside `{...}`.
- `C0` reads matplotlib's cycle, **not** `palettes.discrete`. They agree only while
  `palettes.discrete` is `tab10`. To pick from your own discrete palette, use
  `discrete:0` or `d_lock:0`.
- Wrong values give an error: `d_lock:1.5` (a discrete palette needs a whole number),
  `c_navy_orange:2` (out of 0..1).

## Coloring many traces: `palette`

`palette` colors every trace that has no explicit `color`, in order:

```yaml
axes:
  palette: c_navy_orange        # whole figure: counts traces across all entries

data:
  - file: 'F:\data\series\*.csv'
    palette: d_lock             # this entry only
```

- **Discrete palettes** hand out their colors in order and start over at the end.
- **Continuous palettes** are sampled evenly: 5 traces get the colors at 0, 0.25, 0.5,
  0.75 and 1. To skip a pale or dark end, give a range:
  `palette: {name: c_navy_orange, range: [0.1, 0.85]}`.
- The palette counts **traces, not files**. With `y: [1, 2]` (data + fit), the data and
  its fit get two different colors. To pair them, set `color` in `style` instead
  (`C0`/`C0`, or `d_lock:2`/`d_lock:2`).

## 2D maps

`contour` takes its colors from `map2d.palette` (default `c_TA_bwr`), not from `axes.palette`.
For differential data, `map2d: {anchor: 0}` puts 0 at the middle of the palette (white in
`c_TA_bwr`). All color-range options: [syntax.md](syntax.md#map2d).

## Default palettes

The format section `palettes` names the two defaults:

```yaml
palettes:
  discrete: tab10               # = matplotlib's default cycle
  continuous: c_navy_orange
```

- `palette: discrete` and `palette: continuous` (and `discrete_r`, `continuous_r`)
  mean these palettes, as do `discrete:N` and `continuous:t` in `style`.
- `axes.palette` defaults to `discrete`, so traces without a color use tab10.
- Change them in a template or a job, like any format section:
  `palettes: {discrete: d_LOC_v1}`.

## Palette names

A palette name can be:

- a file in `palettes/`, without `.yaml`: `c_TA_bwr`, `d_lock`. Prefixes: `c_` =
  continuous, `d_` = discrete.
- a matplotlib colormap: `viridis`, `magma`, `tab10`, `Set1`. Qualitative maps with up
  to 20 colors (`tab10`, `Set1`, ...) count as discrete, the rest as continuous.
  A local file with the same name wins.
- either of the above + `_r` to reverse it: `c_navy_orange_r`, `viridis_r`.
- `discrete` / `continuous` for the [defaults](#default-palettes).
- a path to a palette file.

Stored palettes include `c_navy_orange` (navy → purple → orange), `c_TA_bwr`
(diverging for transient absorption: white = 0, dark ends for overflow), `d_lock`,
`d_LOC_v1`; see `palettes/` for the full list.

## Palette files

```yaml
# palettes/d_name.yaml
kind: discrete
colors: ["#C44E52", "#DD8452", "#55A868"]
```

```yaml
# palettes/c_name.yaml
kind: continuous
mode: oklab             # how to blend between stops (default oklab)
stops:                  # [position 0-1, color]; must include 0 and 1, increasing
  - [0, "#000099"]
  - [0.45, "#9B3FC4"]
  - [1, "#FF8000"]
```

Colors can be hex, 0-1 RGB, 0-255 RGB or matplotlib names.

| `mode` | Blending |
|---|---|
| `oklab` | straight line in OKLab: perceptually even steps (default) |
| `oklch_short`, `oklch_long` | hue goes the short / long way round the OKLab color wheel, lightness and chroma linear |
| `hsv_short`, `hsv_long` | the same in HSV (less even) |
| `rgb` | straight line in RGB |

Tips:

- For an ordered series, keep the lightness monotonic (always rising or falling). The
  preview checks this and warns if not.
- Going between hues that sit on opposite sides of red (e.g. purple → orange),
  `oklch_short` passes through saturated red/pink, `oklch_long` through green. `oklab`
  cuts through the middle and stays muted there; `c_navy_orange` uses it.

## Preview and Python helpers

```
python -m plotter.gadgets.color c_navy_orange              # -> output/palettes/c_navy_orange.png
python -m plotter.gadgets.color c_TA_bwr d_lock viridis_r   # several at once
```

The preview shows the colors and their lightness curve underneath.

In Python (`plotter/gadgets/color.py`):

| Function | Does |
|---|---|
| `load(name)` | palette by name, path or matplotlib name |
| `pick("d_lock:3")` | one color as an RGB tuple |
| `trace_colors(spec, n)` | n colors for n traces |
| `get_cmap(name)` | a matplotlib colormap (e.g. for `imshow`) |
| `gradient(stops, n, mode)` | n colors between stops |
| `change_brightness(pal, 0.1)` | a lighter (+) or darker (−) copy |
| `save(pal, name)` | write a palette to `palettes/<name>.yaml` |
| `swatch(pal)` | the preview PNG |
