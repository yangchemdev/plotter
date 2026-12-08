"""Two y axes (left/right) sharing x, for two quantities on very different scales
(typically fit parameters vs. a control variable).

Traces default to markers joined by lines.  Each trace goes to the side given in
`sides` (job: per-entry `axis: right`, default left).
"""
from ..data import Data_1D

accepts = (Data_1D,)
twin = True
DEFAULT_STYLE = {"marker": "o"}


def plot(ax, data_list, styles=None, sides=None):
    from . import check_types, draw_traces
    check_types(data_list, accepts, "dual_y")
    styles = styles or [{}] * len(data_list)
    sides = sides or ["left"] * len(data_list)
    ax2 = ax.twinx()
    for side, a in (("left", ax), ("right", ax2)):
        idx = [i for i, s in enumerate(sides) if s == side]
        ds = [data_list[i] for i in idx]
        colors = draw_traces(a, ds, [styles[i] for i in idx], DEFAULT_STYLE)
        a._trace_colors = colors            # used for axis color-coding
        if ds:
            a.set_ylabel(ds[0].axis_label(-1))
    if data_list:
        ax.set_xlabel(data_list[0].axis_label(0))
    return [ax, ax2]
