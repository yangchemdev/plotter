"""Job file -> figure.  Shared by main.py (and later preview.py).

Relative paths in a job (data files, output dir) are relative to the current
working directory.  Run from the repo root.
"""
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import yaml

from . import provenance
from .figure import load_template, make_fig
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


def build_figure(job):
    """Return (fig, ax). Must be called inside template_context(job)."""
    _, settings = load_template(job.get("template", "default"))
    settings = {**settings, **job.get("figure", {})}    # job can override template sizes
    data, styles = load_data(job)
    fig, ax = make_fig(settings)
    PLOTTERS[job["plot"]](ax, data, styles=styles, **job.get("plot_kw", {}))
    axes = job.get("axes", {})
    for k in AXES_SETTERS:
        if k in axes:
            getattr(ax, f"set_{k}")(axes[k])
    leg = axes.get("legend", True)
    if leg and any(d.name for d in data):
        ax.legend(**(leg if isinstance(leg, dict) else {}))
    return fig, ax


def template_context(job):
    style, _ = load_template(job.get("template", "default"))
    return plt.style.context(str(style))


def save_figure(fig, job, job_path=None):
    """Save SVG/PNG with embedded provenance; optional sidecar YAML. Returns paths."""
    out = job.get("output", {})
    folder = Path(out.get("dir", "output"))
    folder.mkdir(parents=True, exist_ok=True)
    name = out.get("name") or (Path(job_path).stem if job_path else "figure")
    record = provenance.make_record(job, job_path)
    paths = []
    for fmt in out.get("formats", ["svg", "png"]):
        p = folder / f"{name}.{fmt}"
        kw = {"bbox_inches": fig.bbox_inches} if getattr(fig, "_fixed_size", False) else {}
        fig.savefig(p, dpi=out.get("dpi", 600), metadata={"Description": record}, **kw)
        paths.append(p)
    if out.get("sidecar", False):
        p = folder / f"{name}.yaml"
        p.write_text(record, encoding="utf-8")
        paths.append(p)
    return paths


def run(job_path):
    job = load_job(job_path)
    with template_context(job):
        fig, _ = build_figure(job)
        paths = save_figure(fig, job, job_path)
    plt.close(fig)
    return paths
