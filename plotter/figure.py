"""Templates and figure creation.

Format settings resolve as   DEFAULTS -> templates/<name>.yaml -> job   (deep merge),
sections: see FORMAT_SECTIONS.  `rc` holds rcParams on top of
templates/<name>.mplstyle, so a job can override any rcParam too.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import yaml
from matplotlib.ticker import AutoMinorLocator, NullLocator

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
MM = 1 / 25.4
FORMAT_SECTIONS = ("figure", "spines", "ticks", "axes", "axes_right", "map2d", "palettes", "output", "rc")

DEFAULTS = {
    "figure": {"width_mm": 85, "height_mm": 65, "axes_mm": None, "axes_offset_mm": None,
               "suptitle": None},
    "spines": {"sides": ["left", "bottom", "right", "top"], "width": 0.6,
               "offset_pt": 0, "color": "black"},
    "ticks": {"direction": "out", "sides": ["left", "bottom"],
              "label_sides": ["left", "bottom"], "minor": 1,
              "major_length": 3, "major_width": 0.6,
              "minor_length": 1.5, "minor_width": 0.4},
    "axes": {"legend": True, "color_axes": True, "palette": "discrete"},
    "axes_right": {},
    "map2d": {"palette": "c_TA_bwr", "anchor": None, "anchor_range": "own", "outlier_pct": 0,
              "limits": None, "contour_lines": False, "colorbar": True},
    "palettes": {"discrete": "tab10", "continuous": "c_navy_orange"},
    "output": {"dir": "output", "formats": ["svg", "png"], "dpi": 600, "sidecar": False},
    "rc": {},
}


def deep_merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_template(name):
    """Return (mplstyle path, settings dict) for templates/<name>.mplstyle/.yaml."""
    style = TEMPLATES_DIR / f"{name}.mplstyle"
    ypath = TEMPLATES_DIR / f"{name}.yaml"
    settings = {}
    if ypath.exists():
        with open(ypath, encoding="utf-8") as f:
            settings = yaml.safe_load(f) or {}
    return style, settings


def resolve_format(job):
    """DEFAULTS -> template YAML -> job, for every format section."""
    _, tmpl = load_template(job.get("template", "default"))
    fmt = deep_merge(DEFAULTS, tmpl)
    return deep_merge(fmt, {k: job[k] for k in FORMAT_SECTIONS if k in job})


def style_context(job, fmt):
    style, _ = load_template(job.get("template", "default"))
    return plt.style.context([str(style), fmt["rc"]])


def make_fig(fig_settings):
    """Single-panel figure sized in mm. (Multi-panel: add a layout key here later.)

    width_mm, height_mm      figure size
    axes_mm: [w, h]          optional fixed axes-box size (the frame, not counting
                             tick labels); centered unless
    axes_offset_mm: [l, b]   gives the left/bottom margin.
    With axes_mm set the figure keeps exactly width_mm x height_mm when saved
    (no tight-bbox cropping), so labels outside the figure would be clipped.
    """
    s = fig_settings
    W, H = s["width_mm"], s["height_mm"]
    fig = plt.figure(figsize=(W * MM, H * MM))
    if s.get("axes_mm"):
        w, h = s["axes_mm"]
        l, b = s.get("axes_offset_mm") or ((W - w) / 2, (H - h) / 2)
        ax = fig.add_axes((l / W, b / H, w / W, h / H))
        fig._fixed_size = True
    else:
        ax = fig.add_subplot()
        fig._fixed_size = False
    return fig, ax


def apply_spines(ax, sp):
    """Apply the `spines` section (the axis lines themselves).

    sides:     which of left/bottom/right/top are drawn
    width:     line width in pt (tick widths are set separately in `ticks`)
    offset_pt: move the drawn spines outward by this many points (0 = touching)
    color:     spine color
    """
    for name, spine in ax.spines.items():
        spine.set_visible(name in sp["sides"])
        spine.set_linewidth(sp["width"])
        spine.set_color(sp["color"])
        if sp["offset_pt"]:
            spine.set_position(("outward", sp["offset_pt"]))


def apply_ticks(ax, t):
    """Apply the `ticks` section. Call after axis scales are set.

    direction: in | out | inout
    sides:       which of left/bottom/right/top get ticks
    label_sides: which of them get tick labels
    minor:     minor ticks between majors on linear axes (0 = none);
               log axes keep matplotlib's 2..9 minor ticks
    """
    names = ("left", "right", "top", "bottom")
    ax.tick_params(which="both", direction=t["direction"],
                   **{s: s in t["sides"] for s in names},
                   **{f"label{s}": s in t["label_sides"] for s in names})
    ax.tick_params(which="major", length=t["major_length"], width=t["major_width"])
    ax.tick_params(which="minor", length=t["minor_length"], width=t["minor_width"])
    for axis, scale in ((ax.xaxis, ax.get_xscale()), (ax.yaxis, ax.get_yscale())):
        if scale == "linear":
            n = int(t["minor"])
            axis.set_minor_locator(AutoMinorLocator(n + 1) if n > 0 else NullLocator())
