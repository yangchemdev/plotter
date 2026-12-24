"""Plotters: module with `accepts` and plot(ax, data_list, styles=None, **kw) -> list of axes.

The first returned axes is the main one; twin plotters (twin = True) also take
`sides` (one "left"/"right" per trace) and return [left_ax, right_ax].
Map plotters (is_map = True) take the `map2d` options instead of styles.
Plotters only draw: all formatting is applied afterwards by job.build_figure.
"""
from . import contour, dual_y, xy

PLOTTERS = {"xy": xy, "dual_y": dual_y, "contour": contour}


def check_types(data_list, accepts, name):
    for d in data_list:
        if not isinstance(d, accepts):
            raise TypeError(f"{name} plotter accepts {[c.__name__ for c in accepts]}, "
                            f"got {type(d).__name__}")


def draw_traces(ax, data_list, styles, default_style=None):
    """Draw Data_1D traces (errorbars when errors exist). Returns each trace's color."""
    colors = []
    for d, st in zip(data_list, styles):
        st = {**(default_style or {}), **(st or {})}
        st.setdefault("label", d.name or None)
        if d.xerr is not None or d.yerr is not None:
            art = ax.errorbar(d.x, d.y, xerr=d.xerr, yerr=d.yerr, **st).lines[0]
        else:
            art = ax.plot(d.x, d.y, **st)[0]
        colors.append(art.get_color())
    return colors
