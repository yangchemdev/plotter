"""Plotters: plotter(ax, data_list, **kw). Each module defines `accepts`."""
from . import xy

PLOTTERS = {"xy": xy.plot}


def check_types(data_list, accepts, name):
    for d in data_list:
        if not isinstance(d, accepts):
            raise TypeError(f"{name} plotter accepts {[c.__name__ for c in accepts]}, "
                            f"got {type(d).__name__}")
