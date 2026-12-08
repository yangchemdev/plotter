"""Minimal processing: pure functions Data -> new Data (inputs are not modified).

Currently implemented for Data_1D (acts on y) and gridded/flat data (acts on values).
"""
import numpy as np

from .data import Data_1D


def _vals(d):
    return (d.y, d.yerr) if isinstance(d, Data_1D) else (d.values, d.errors)


def _with_vals(d, v, e):
    return d.copy(y=v, yerr=e) if isinstance(d, Data_1D) else d.copy(values=v, errors=e)


def normalize(d, mode="max", value=None):
    """Divide values (and errors) by a reference.

    mode: 'max'    -> max(values)
          'min'    -> min(values)   (use for negative-going signals, e.g. bleach)
          'absmax' -> max(|values|), sign preserved
          'value'  -> the number given in `value`
    """
    v, e = _vals(d)
    ref = {"max": np.nanmax, "min": np.nanmin,
           "absmax": lambda a: np.nanmax(np.abs(a)),
           "value": lambda a: value}[mode](v)
    if ref == 0 or ref is None:
        raise ValueError(f"normalize: reference for mode={mode!r} is {ref}")
    ref = abs(ref) if mode == "min" else ref    # 'min' -> min maps to -1
    return _with_vals(d, v / ref, None if e is None else e / abs(ref))


def smooth(d, window=5):
    """Centered moving average over `window` points along the last axis.

    Edges use a shrinking window (no padding artifacts). Errors are scaled
    by 1/sqrt(n) per point (assumes uncorrelated noise).
    """
    v, e = _vals(d)
    k = np.ones(int(window))
    conv = lambda a: np.apply_along_axis(lambda r: np.convolve(r, k, mode="same"), -1, a)
    n = conv(np.ones_like(v))
    v_s = conv(v) / n
    e_s = None if e is None else np.sqrt(conv(e ** 2)) / n
    return _with_vals(d, v_s, e_s)


def shift(d, dx=0.0, dy=0.0):
    """Offset Data_1D: x += dx, y += dy (e.g. time-zero correction, vertical stacking).

    For gridded data, dx may be a list (one offset per axis) and dy offsets the values.
    """
    if isinstance(d, Data_1D):
        return d.copy(x=d.x + dx, y=d.y + dy)
    dxs = np.broadcast_to(dx, (d.ndim,))
    if hasattr(d, "axes"):
        return d.copy(axes=[a + o for a, o in zip(d.axes, dxs)], values=d.values + dy)
    return d.copy(coords=d.coords + dxs, values=d.values + dy)


FUNCS = {"normalize": normalize, "smooth": smooth, "shift": shift}


def apply_steps(d, steps):
    """Apply a list of steps from a job file, e.g.
    [{"normalize": {"mode": "min"}}, {"smooth": {"window": 3}}]
    A bare string ("normalize") uses default arguments.
    """
    for step in steps or []:
        name, kw = (step, {}) if isinstance(step, str) else next(iter(step.items()))
        d = FUNCS[name](d, **(kw or {}))
    return d
