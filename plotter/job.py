"""Job file -> figure.  Shared by main.py (and later preview.py).

Relative paths in a job (data files, output dir) are relative to the current
working directory.  Run from the repo root.
"""
import difflib
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import yaml

from . import provenance
from .figure import (DEFAULTS, FORMAT_SECTIONS, apply_spines, apply_ticks, make_fig,
                     resolve_format, style_context)
from .plotters import PLOTTERS
from .gadgets.processing import apply_steps_group
from .reader import read

AXES_SETTERS = ("xscale", "yscale", "xlim", "ylim", "xlabel", "ylabel", "title")

# Every key a job may use (format sections: DEFAULTS plus these extras; rc is free).
TOP_KEYS = {"plot", "template", "reader", "labels", "units", "plot_kw", "data", *FORMAT_SECTIONS}
ENTRY_KEYS = {"file", "reader", "read", "x_file", "label", "labels", "units", "style",
              "process", "palette", "axis"}
EXTRA_KEYS = {"axes": set(AXES_SETTERS), "axes_right": {"yscale", "ylim", "ylabel"},
              "output": {"name"}}


def load_job(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def check_keys(job):
    """Messages for keys the job has but nothing reads (they would be ignored)."""
    known = {"": TOP_KEYS, "data[]": ENTRY_KEYS}
    known |= {s: set(DEFAULTS[s]) | EXTRA_KEYS.get(s, set()) for s in FORMAT_SECTIONS if s != "rc"}
    everywhere = [(f"{s}.{k}" if s else k) for s, ks in known.items() for k in ks]

    def hint(key):
        same = [p for p in everywhere if p.rsplit(".", 1)[-1] == key]
        close = same or [p for p in everywhere
                         if difflib.get_close_matches(key, [p.rsplit(".", 1)[-1]], cutoff=0.75)]
        return f" (did you mean {' or '.join(close)}?)" if close else ""

    msgs = []
    def check(where, d):
        if isinstance(d, dict):
            msgs.extend(f"unknown key {where + '.' if where else ''}{k}{hint(k)}"
                        for k in d if k not in known[where])
    check("", job)
    for s in known:
        if s and s != "data[]":
            check(s, job.get(s))
    for e in job.get("data") or []:
        check("data[]", e)
    return msgs


def _per_trace(value, n):
    """A list gives one value per trace; anything else applies to all traces."""
    return value if isinstance(value, list) else [value] * n


def load_data(job, palettes=None):
    """Read every data entry. An entry whose reader returns several traces
    (e.g. columns y: [1, 2]) takes `label` / `style` as lists, one per trace.
    `palettes`: the format's default palettes, for `palette: discrete / continuous`."""
    out, styles, sides = [], [], []
    for e in job["data"]:
        extra = {"x_file": e["x_file"]} if "x_file" in e else {}
        ds = read(e["file"], e.get("reader", job.get("reader")), **e.get("read", {}), **extra)
        ds = ds if isinstance(ds, list) else [ds]
        meta = {k: e.get(k, job.get(k)) for k in ("labels", "units")}
        ds = [d.copy(**{k: v for k, v in meta.items() if v is not None}) for d in ds]
        ds = apply_steps_group(ds, e.get("process"))
        labels = _per_trace(e.get("label"), len(ds))
        out += [d.copy(name=lab) if lab is not None else d for d, lab in zip(ds, labels)]
        st = _per_trace(e.get("style", {}), len(ds))
        if e.get("palette"):                     # color this entry's traces from a palette
            from .gadgets.color import trace_colors
            st = [{"color": tuple(c), **(x or {})} for x, c in zip(st, trace_colors(e["palette"], len(ds), palettes))]
        styles += st
        sides += _per_trace(e.get("axis", "left"), len(ds))
    return out, styles, sides


def build_figure(job, fmt):
    """Return (fig, ax). Call inside style_context(job, fmt); fmt = resolve_format(job)."""
    data, styles, sides = load_data(job, fmt["palettes"])
    plotter = PLOTTERS[job["plot"]]
    kw = dict(job.get("plot_kw", {}))
    is_map = getattr(plotter, "is_map", False)
    if is_map:
        for e in job["data"]:
            bad = [k for k in ("style", "palette", "axis") if k in e]
            if bad:
                raise ValueError(f"plotter {job['plot']!r} does not use {bad} in a data entry; "
                                 "set colors in the map2d section")
    if plotter.twin:
        kw["sides"] = sides
    elif "right" in sides:
        raise ValueError(f"plotter {job['plot']!r} has no right axis; use dual_y")
    pal = fmt["axes"].get("palette")
    if pal and not is_map:                                      # traces without an explicit color
        from .gadgets.color import trace_colors
        cols = trace_colors(pal, len(data), fmt["palettes"])
        styles = [{"color": tuple(c), **(st or {})} for st, c in zip(styles, cols)]
    from .gadgets.color import pick                # 'd_lock:3' -> color #3 of d_lock
    styles = [{k: pick(v, fmt["palettes"]) for k, v in (st or {}).items()} for st in styles]
    fig, ax = make_fig(fmt["figure"])
    if is_map:
        from .gadgets.color import resolve_name
        for k in ("xscale", "yscale"):           # cell edges depend on the scales
            if fmt["axes"].get(k) is not None:
                getattr(ax, f"set_{k}")(fmt["axes"][k])
        opts = {k: v for k, v in fmt["map2d"].items() if k in DEFAULTS["map2d"]} | kw
        opts["palette"] = resolve_name(opts["palette"], fmt["palettes"])
        axs = plotter.plot(ax, data, **opts)
    else:
        axs = plotter.plot(ax, data, styles=styles, **kw)

    axes = fmt["axes"]
    for k in AXES_SETTERS:
        if axes.get(k) is not None:
            getattr(ax, f"set_{k}")(axes[k])
    if len(axs) == 1:
        apply_spines(ax, fmt["spines"])
        apply_ticks(ax, fmt["ticks"])           # after scales, which reset locators
    else:
        _format_twin(axs, fmt)
    if getattr(ax, "_colorbar", None):
        _format_colorbar(ax._colorbar, fmt)

    leg = axes.get("legend", True)
    handles = [h for a in axs for h in a.get_legend_handles_labels()[0]]
    if leg and handles:                          # one legend for all axes, on top
        axs[-1].legend(handles=handles, **(leg if isinstance(leg, dict) else {}))
    sup = fmt["figure"].get("suptitle")
    if sup:                                      # figure-level title (axes.title is per axes)
        fig.suptitle(**sup) if isinstance(sup, dict) else fig.suptitle(sup)
    return fig, ax


def _format_colorbar(cb, fmt):
    """Match the colorbar's outline and ticks to the main axes."""
    sp, t = fmt["spines"], fmt["ticks"]
    cb.outline.set_linewidth(sp["width"])
    cb.outline.set_edgecolor(sp["color"])
    cb.ax.tick_params(which="major", direction=t["direction"],
                      length=t["major_length"], width=t["major_width"])
    cb.ax.minorticks_off()


def _format_twin(axs, fmt):
    """Spines/ticks/labels for [left_ax, right_ax] sharing x."""
    ax, ax2 = axs
    right = fmt["axes_right"]
    for k in ("yscale", "ylim", "ylabel"):
        if right.get(k) is not None:
            getattr(ax2, f"set_{k}")(right[k])
    sp, t = fmt["spines"], fmt["ticks"]
    no_right = lambda l: [s for s in l if s != "right"]
    apply_spines(ax, {**sp, "sides": no_right(sp["sides"])})
    apply_spines(ax2, {**sp, "sides": ["right"]})
    apply_ticks(ax, {**t, "sides": no_right(t["sides"]), "label_sides": no_right(t["label_sides"])})
    apply_ticks(ax2, {**t, "sides": ["right"], "label_sides": ["right"]})
    if fmt["axes"].get("color_axes", True):
        for a, side in ((ax, "left"), (ax2, "right")):
            colors = set(getattr(a, "_trace_colors", []))
            if len(colors) == 1:                 # only when the side is unambiguous
                c = colors.pop()
                a.spines[side].set_color(c)
                a.tick_params(axis="y", which="both", colors=c)
                a.yaxis.label.set_color(c)


META_KEY = {"svg": "Description", "png": "Description", "pdf": "Subject"}  # formats that hold the record


def save_figure(fig, job, fmt, job_path=None):
    """Save each format (provenance embedded in SVG/PNG/PDF; other formats,
    e.g. jpg/tif/eps, are saved without it); optional sidecar YAML. Returns paths."""
    out = fmt["output"]
    folder = Path(out["dir"])
    folder.mkdir(parents=True, exist_ok=True)
    name = out.get("name") or (Path(job_path).stem if job_path else "figure")
    record = provenance.make_record(job, job_path, fmt)
    paths = []
    for ext in out["formats"]:
        p = folder / f"{name}.{ext}"
        kw = {"bbox_inches": fig.bbox_inches} if getattr(fig, "_fixed_size", False) else {}
        key = META_KEY.get(ext.lower())
        if key:
            kw["metadata"] = {key: record}
        fig.savefig(p, dpi=out["dpi"], **kw)
        paths.append(p)
    if out["sidecar"]:
        p = folder / f"{name}.yaml"
        p.write_text(record, encoding="utf-8")
        paths.append(p)
    return paths


def run(job_path, job=None):
    """Plot one job file.  Batch mode passes the job dict itself; job_path is then
    only where it came from (used in messages and the embedded recipe)."""
    if job is None:
        job = load_job(job_path)
    for msg in check_keys(job):
        print(f"warning: {job_path}: {msg} -- ignored", file=sys.stderr)
    fmt = resolve_format(job)
    with style_context(job, fmt):
        fig, _ = build_figure(job, fmt)
        paths = save_figure(fig, job, fmt, job_path)
    plt.close(fig)
    return paths
