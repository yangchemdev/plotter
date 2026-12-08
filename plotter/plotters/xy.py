"""Line / marker plot of one or more Data_1D. Errorbars drawn when errors exist."""
from ..data import Data_1D

accepts = (Data_1D,)
twin = False


def plot(ax, data_list, styles=None):
    """styles: list of per-dataset kwargs for ax.plot / ax.errorbar (same order as data_list).
    Axis labels default to the first dataset's labels/units."""
    from . import check_types, draw_traces
    check_types(data_list, accepts, "xy")
    draw_traces(ax, data_list, styles or [{}] * len(data_list))
    if data_list:
        ax.set_xlabel(data_list[0].axis_label(0))
        ax.set_ylabel(data_list[0].axis_label(-1))
    return [ax]
