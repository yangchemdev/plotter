"""Job file -> figure.  Shared by main.py (and later preview.py).

Relative paths in a job (data files, output dir) are relative to the current
working directory.  Run from the repo root.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import yaml

from . import provenance
from .figure import apply_spines, apply_ticks, make_fig, resolve_format, style_context
from .plotters import PLOTTERS
from .processing import apply_steps_group
from .reader import read

AXES_SETTERS = ("xscale", "yscale", "xlim", "ylim", "xlabel", "ylabel")


def load_job(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _per_trace(value, n):
    """A list gives one value per trace; anything else applies to all traces."""
    return value if isinstance(value, list) else [value] * n


def load_data(job):
    """Read every data entry. An entry whose reader returns several traces
    (e.g. columns y: [1, 2]) takes `label` / `style` as lists, one per trace."""
    out, styles = [], []
    for e in job["data"]:
        extra = {"x_file": e["x_file"]} if "x_file" in e else {}
        ds = read(e["file"], e.get("reader", job.get("reader")), **e.get("read", {}), **extra)
        ds = ds if isinstance(ds, list) else [ds]
        meta = {k: e.get(k, job.get(k)) for k in ("labels", "units")}
        ds = [d.copy(**{k: v for k, v in meta.items() if v is not None}) for d in ds]
        ds = apply_steps_group(ds, e.get("process"))
        labels = _per_trace(e.get("label"), len(ds))
        out += [d.copy(name=lab) if lab is not None else d for d, lab in zip(ds, labels)]
        styles += _per_trace(e.get("style", {}), len(ds))
    return out, styles


def build_figure(job, fmt):
    """Return (fig, ax). Call inside style_context(job, fmt); fmt = resolve_format(job)."""
    data, styles = load_data(job)
    fig, ax = make_fig(fmt["figure"])
    PLOTTERS[job["plot"]](ax, data, styles=styles, **job.get("plot_kw", {}))
    axes = fmt["axes"]
    for k in AXES_SETTERS:
        if axes.get(k) is not None:
            getattr(ax, f"set_{k}")(axes[k])
    apply_spines(ax, fmt["spines"])
    apply_ticks(ax, fmt["ticks"])               # after scales, which reset locators
    leg = axes.get("legend", True)
    if leg and any(d.name for d in data):
        ax.legend(**(leg if isinstance(leg, dict) else {}))
    return fig, ax


def save_figure(fig, job, fmt, job_path=None):
    """Save SVG/PNG with embedded provenance; optional sidecar YAML. Returns paths."""
    out = fmt["output"]
    folder = Path(out["dir"])
    folder.mkdir(parents=True, exist_ok=True)
    name = out.get("name") or (Path(job_path).stem if job_path else "figure")
    record = provenance.make_record(job, job_path, fmt)
    paths = []
    for ext in out["formats"]:
        p = folder / f"{name}.{ext}"
        kw = {"bbox_inches": fig.bbox_inches} if getattr(fig, "_fixed_size", False) else {}
        fig.savefig(p, dpi=out["dpi"], metadata={"Description": record}, **kw)
        paths.append(p)
    if out["sidecar"]:
        p = folder / f"{name}.yaml"
        p.write_text(record, encoding="utf-8")
        paths.append(p)
    return paths


def run(job_path):
    job = load_job(job_path)
    fmt = resolve_format(job)
    with style_context(job, fmt):
        fig, _ = build_figure(job, fmt)
        paths = save_figure(fig, job, fmt, job_path)
    plt.close(fig)
    return paths
