"""Color map of one Data_2D, with optional contour lines.

Drawn with pcolormesh: one cell per data point, sized from the real axis spacing,
so uneven axes are shown truthfully and nothing is interpolated.

Options come from the `map2d` format section (see templates/default.yaml).
"""
import warnings

import numpy as np
from matplotlib.colors import Normalize, TwoSlopeNorm

from ..data import Data_2D

accepts = (Data_2D,)
twin = False
is_map = True            # job.build_figure passes map2d options instead of trace styles
CBAR_BOX = (1.04, 0, 0.05, 1)       # colorbar position, in fractions of the main axes
DEFAULT_LINES = 8                   # contour_lines: true


def make_norm(values, anchor=None, anchor_range="own", outlier_pct=0, limits=None):
    """Color normalization for `values` (NaN/inf ignored).

    outlier_pct:  percentage ignored at EACH end when finding the range (2 -> 2nd-98th percentile)
    limits:       [min, max] sets the range directly (outlier_pct and 'symmetric' then do nothing)
    anchor:       None -> linear.  A number -> two-slope: that value sits at the palette's
                  middle, with each side scaled linearly on its own.
    anchor_range: 'own' -> each side reaches its own end of the range;
                  'symmetric' -> both sides reach as far as the larger one.
    If the anchor is outside the range, a linear norm is returned with a warning.
    """
    if not 0 <= outlier_pct < 50:
        raise ValueError(f"outlier_pct must be in [0, 50), got {outlier_pct}")
    if anchor_range not in ("own", "symmetric"):
        raise ValueError(f"anchor_range must be 'own' or 'symmetric', got {anchor_range!r}")
    if limits is not None:
        lo, hi = map(float, limits)
        if lo >= hi:
            raise ValueError(f"limits must be [min, max] with min < max, got {limits}")
    else:
        v = np.asarray(values, dtype=float)
        v = v[np.isfinite(v)]
        if not v.size:
            raise ValueError("no finite values to plot")
        lo, hi = map(float, np.percentile(v, [outlier_pct, 100 - outlier_pct]))
    if anchor is None:
        return Normalize(lo, hi)
    if not lo < anchor < hi:
        warnings.warn(f"anchor {anchor:g} is outside the color range [{lo:g}, {hi:g}]; "
                      "using a linear color scale")
        return Normalize(lo, hi)
    if anchor_range == "symmetric" and limits is None:
        half = max(anchor - lo, hi - anchor)
        lo, hi = anchor - half, anchor + half
    return TwoSlopeNorm(vcenter=anchor, vmin=lo, vmax=hi)


def _prepare_axis(a, values, axis, log):
    """Sort `values` along `axis`; on a log scale drop points <= 0.
    Returns (centers, cell edges, values)."""
    name = "xy"[axis]
    order = np.argsort(a)
    if log:
        order = order[a[order] > 0]
    a, values = a[order], np.take(values, order, axis=axis)
    if len(a) < 2:
        raise ValueError(f"contour needs at least 2 {'positive ' if log else ''}{name} values")
    if np.any(np.diff(a) == 0):
        raise ValueError(f"{name} axis has repeated values")
    t = np.log(a) if log else a
    mid = (t[1:] + t[:-1]) / 2
    edges = np.concatenate([[2 * t[0] - mid[0]], mid, [2 * t[-1] - mid[-1]]])
    return a, np.exp(edges) if log else edges, values


def plot(ax, data_list, palette="c_TA_bwr", anchor=None, anchor_range="own", outlier_pct=0,
         limits=None, contour_lines=False, colorbar=True):
    """Set the axis scales before calling: cell edges depend on them."""
    from . import check_types
    from ..gadgets.color import get_cmap       # here, so the color CLI starts cleanly
    check_types(data_list, accepts, "contour")
    if len(data_list) != 1:
        raise ValueError(f"contour plots exactly one dataset, got {len(data_list)}")
    d = data_list[0]
    x, xe, v = _prepare_axis(d.x, d.values, 0, ax.get_xscale() == "log")
    y, ye, v = _prepare_axis(d.y, v, 1, ax.get_yscale() == "log")
    v = np.ma.masked_invalid(v)
    norm = make_norm(v.filled(np.nan), anchor, anchor_range, outlier_pct, limits)

    # rasterized: the map is one image inside the SVG; text and axes stay vector
    mesh = ax.pcolormesh(xe, ye, v.T, cmap=get_cmap(palette), norm=norm, rasterized=True)

    if contour_lines is not False and contour_lines is not None:
        if isinstance(contour_lines, list):
            levels = sorted(contour_lines)
        else:
            n = DEFAULT_LINES if contour_lines is True else int(contour_lines)
            levels = np.linspace(norm.vmin, norm.vmax, n + 2)[1:-1]
        if len(levels):
            ax.contour(x, y, v.T, levels=levels, colors="k", linewidths=0.4)

    if colorbar:
        below, above = v.min() < norm.vmin, v.max() > norm.vmax
        extend = {(0, 0): "neither", (1, 0): "min", (0, 1): "max", (1, 1): "both"}
        # inset axes: the main axes keep their size (figure.axes_mm stays exact)
        cb = ax.figure.colorbar(mesh, cax=ax.inset_axes(CBAR_BOX),
                                extend=extend[int(below), int(above)])
        cb.set_label(d.axis_label(-1))
        ax._colorbar = cb                   # formatted by job.build_figure
    ax.set_xlabel(d.axis_label(0))
    ax.set_ylabel(d.axis_label(1))
    return [ax]
