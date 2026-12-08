"""Line / marker plot of one or more Data_1D. Errorbars drawn when errors exist."""
from ..data import Data_1D

accepts = (Data_1D,)


def plot(ax, data_list, styles=None, **kw):
    """styles: list of per-dataset kwargs for ax.plot / ax.errorbar (same order as data_list).
    Axis labels default to the first dataset's labels/units."""
    from . import check_types
    check_types(data_list, accepts, "xy")
    styles = styles or [{}] * len(data_list)
    for d, st in zip(data_list, styles):
        st = dict(st or {})
        st.setdefault("label", d.name or None)
        if d.xerr is not None or d.yerr is not None:
            st.setdefault("capsize", 0)
            ax.errorbar(d.x, d.y, xerr=d.xerr, yerr=d.yerr, **st)
        else:
            ax.plot(d.x, d.y, **st)
    if data_list:
        ax.set_xlabel(data_list[0].axis_label(0))
        ax.set_ylabel(data_list[0].axis_label(-1))
    return ax
