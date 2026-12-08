"""Minimal processing: pure functions Data -> new Data (inputs are not modified).

Currently implemented for Data_1D (acts on y) and gridded/flat data (acts on values).
"""
import numpy as np

from ..data import Data_1D


def _vals(d):
    return (d.y, d.yerr) if isinstance(d, Data_1D) else (d.values, d.errors)


def _with_vals(d, v, e):
    return d.copy(y=v, yerr=e) if isinstance(d, Data_1D) else d.copy(values=v, errors=e)


def normalize(d, mode="max", value=None):
    """Normalize values (errors are scaled by the same factor).

    mode: 'max'    -> divide by max(values)
          'min'    -> divide by |min(values)|, so the minimum maps to -1
                      (use for negative-going signals, e.g. bleach)
          'absmax' -> divide by max(|values|), sign preserved
          'value'  -> divide by the number given in `value`
          'minmax' -> (v - min) / (max - min), maps onto [0, 1]
    """
    return _apply(d, *_reference(_vals(d)[0], mode, value))


def _apply(d, offset, scale):
    v, e = _vals(d)
    return _with_vals(d, (v - offset) / scale, None if e is None else e / abs(scale))


def _reference(v, mode="max", value=None):
    """Return (offset, scale) so that normalized = (v - offset) / scale."""
    if mode == "minmax":
        lo, hi = np.nanmin(v), np.nanmax(v)
        offset, scale = lo, hi - lo
    else:
        offset = 0.0
        scale = {"max": np.nanmax, "min": lambda a: abs(np.nanmin(a)),
                 "absmax": lambda a: np.nanmax(np.abs(a)),
                 "value": lambda a: value}[mode](v)
    if scale is None or scale == 0:
        raise ValueError(f"normalize: reference for mode={mode!r} is {scale}")
    return offset, scale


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
        name, kw = _parse_step(step)
        d = FUNCS[name](d, **kw)
    return d


def _parse_step(step):
    name, kw = (step, {}) if isinstance(step, str) else next(iter(step.items()))
    return name, dict(kw or {})


def apply_steps_group(ds, steps):
    """Apply steps to a group of traces read from one file (e.g. data + fit).

    `steps` is either one list applied to every trace, or a list of lists
    (one per trace).  normalize accepts `ref: i`: every trace is normalized with the
    reference computed from trace i, so data and fit keep the same scale.
    """
    if steps and isinstance(steps[0], list):
        return [apply_steps(d, s) for d, s in zip(ds, steps)]
    for step in steps or []:
        name, kw = _parse_step(step)
        if name == "normalize" and "ref" in kw:
            r = ds[kw.pop("ref")]
            offset, scale = _reference(_vals(r)[0], kw.get("mode", "max"), kw.get("value"))
            ds = [_apply(d, offset, scale) for d in ds]
        else:
            ds = [FUNCS[name](d, **kw) for d in ds]
    return ds
