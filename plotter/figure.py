"""Templates (.mplstyle + YAML) and figure creation."""
from pathlib import Path

import matplotlib.pyplot as plt
import yaml

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
MM = 1 / 25.4


def load_template(name):
    """Return (mplstyle path, settings dict) for templates/<name>.mplstyle/.yaml."""
    style = TEMPLATES_DIR / f"{name}.mplstyle"
    ypath = TEMPLATES_DIR / f"{name}.yaml"
    settings = {}
    if ypath.exists():
        with open(ypath, encoding="utf-8") as f:
            settings = yaml.safe_load(f) or {}
    return style, settings


def make_fig(settings):
    """Single-panel figure sized in mm. (Multi-panel: add a layout key here later.)

    settings: width_mm, height_mm      figure size
              axes_mm: [w, h]          optional fixed axes-box size (the frame, not
                                       counting tick labels); centered unless
              axes_offset_mm: [l, b]   gives the left/bottom margin.
    With axes_mm set the figure keeps exactly width_mm x height_mm when saved
    (no tight-bbox cropping), so labels outside the figure would be clipped.
    """
    W, H = settings.get("width_mm", 85), settings.get("height_mm", 65)
    fig = plt.figure(figsize=(W * MM, H * MM))
    if settings.get("axes_mm"):
        w, h = settings["axes_mm"]
        l, b = settings.get("axes_offset_mm") or ((W - w) / 2, (H - h) / 2)
        ax = fig.add_axes((l / W, b / H, w / W, h / H))
        fig._fixed_size = True
    else:
        ax = fig.add_subplot()
        fig._fixed_size = False
    return fig, ax
