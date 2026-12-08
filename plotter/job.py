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
from .processing import apply_steps
from .reader import read

AXES_SETTERS = ("xscale", "yscale", "xlim", "ylim", "xlabel", "ylabel")


def load_job(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_data(job):
    out, styles = [], []
    for e in job["data"]:
        d = read(e["file"], e.get("reader", job.get("reader")), **e.get("read", {}))
        meta = {k: e.get(k, job.get(k)) for k in ("labels", "units")}
        d = d.copy(**{k: v for k, v in meta.items() if v is not None})
        d = apply_steps(d, e.get("process"))
        if "label" in e:
            d = d.copy(name=e["label"])
        out.append(d)
        styles.append(e.get("style", {}))
    return out, styles


def build_figure(job):
    """Return (fig, ax). Must be called inside template_context(job)."""
    _, settings = load_template(job.get("template", "default"))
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
        fig.savefig(p, dpi=out.get("dpi", 600), metadata={"Description": record})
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
