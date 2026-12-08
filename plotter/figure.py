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
    """Single-panel figure sized in mm. (Multi-panel: add a layout key here later.)"""
    fig, ax = plt.subplots(figsize=(settings.get("width_mm", 85) * MM,
                                    settings.get("height_mm", 65) * MM))
    return fig, ax
