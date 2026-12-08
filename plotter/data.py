"""Data containers.

Array-order convention (checked in __post_init__):
    values.shape == (len(axes[0]), len(axes[1]), ..., len(axes[n-1]))
i.e. values[i, j, ...] sits at (axes[0][i], axes[1][j], ...).  For Data_2D
this means values[ix, iy] -- note matplotlib's imshow/pcolormesh expect the
transpose, which the 2D plotters will handle.

Every error array is optional (None) and must have the same shape as the
array it belongs to.  Errors are 1-sigma, symmetric.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np


def _arr(a):
    return None if a is None else np.asarray(a, dtype=float)


def _check_err(err, ref, name):
    if err is not None and err.shape != ref.shape:
        raise ValueError(f"{name} shape {err.shape} != data shape {ref.shape}")


@dataclass(kw_only=True)
class Data:
    """Base class: metadata shared by all data types.

    labels / units: one entry per axis followed by one for the values,
    e.g. Data_1D -> [x, y]; Data_2D -> [x, y, z].
    """
    labels: list = None
    units: list = None
    name: str = ""          # legend label
    meta: dict = field(default_factory=dict)

    ndim = None             # number of independent axes, set by subclasses

    def _init_labels(self):
        n = self.ndim + 1
        self.labels = list(self.labels) if self.labels else [""] * n
        self.units = list(self.units) if self.units else [""] * n
        if len(self.labels) != n or len(self.units) != n:
            raise ValueError(f"{type(self).__name__} needs {n} labels/units")

    def axis_label(self, i):
        """'Label (unit)' for axis i (i = -1 for the values)."""
        lab, unit = self.labels[i], self.units[i]
        return f"{lab} ({unit})" if unit else lab

    def copy(self, **changes):
        return replace(self, **changes)


@dataclass(kw_only=True)
class Data_1D(Data):
    """Typical x-y data."""
    x: np.ndarray
    y: np.ndarray
    xerr: np.ndarray = None
    yerr: np.ndarray = None

    ndim = 1

    def __post_init__(self):
        self.x, self.y = _arr(self.x), _arr(self.y)
        self.xerr, self.yerr = _arr(self.xerr), _arr(self.yerr)
        if self.x.ndim != 1 or self.x.shape != self.y.shape:
            raise ValueError(f"x {self.x.shape} and y {self.y.shape} must be equal-length 1D")
        _check_err(self.xerr, self.x, "xerr")
        _check_err(self.yerr, self.y, "yerr")
        self._init_labels()


@dataclass(kw_only=True)
class Data_nD(Data):
    """Gridded n-d data: values[n1, n2, ..., nn] plus n 1D axes."""
    values: np.ndarray
    axes: list
    errors: np.ndarray = None          # error on values
    axes_err: list = None              # list of n arrays (or None entries)

    def __post_init__(self):
        self.values = _arr(self.values)
        self.axes = [_arr(a) for a in self.axes]
        self.errors = _arr(self.errors)
        self.ndim = len(self.axes)
        expected = tuple(len(a) for a in self.axes)
        if self.values.shape != expected:
            raise ValueError(f"values shape {self.values.shape} != axis lengths {expected} "
                             "(convention: values[i, j, ...] at axes[0][i], axes[1][j], ...)")
        _check_err(self.errors, self.values, "errors")
        if self.axes_err is None:
            self.axes_err = [None] * self.ndim
        self.axes_err = [_arr(e) for e in self.axes_err]
        if len(self.axes_err) != self.ndim:
            raise ValueError("axes_err needs one entry per axis")
        for k, (e, a) in enumerate(zip(self.axes_err, self.axes)):
            _check_err(e, a, f"axes_err[{k}]")
        self._init_labels()

    def cut(self, axis, value):
        """Slice at the grid point nearest `value` along `axis`.

        Returns Data_1D if one axis remains, else Data_nD.
        """
        i = int(np.nanargmin(np.abs(self.axes[axis] - value)))
        keep = [k for k in range(self.ndim) if k != axis]
        take = lambda a: None if a is None else np.take(a, i, axis=axis)
        labels = [self.labels[k] for k in keep] + [self.labels[-1]]
        units = [self.units[k] for k in keep] + [self.units[-1]]
        meta = dict(self.meta, cut={"axis": axis, "value": float(self.axes[axis][i])})
        if len(keep) == 1:
            k = keep[0]
            return Data_1D(x=self.axes[k], y=take(self.values), xerr=self.axes_err[k],
                           yerr=take(self.errors), labels=labels, units=units,
                           name=self.name, meta=meta)
        cls = Data_2D if len(keep) == 2 else Data_nD
        return cls(values=take(self.values), axes=[self.axes[k] for k in keep],
                   errors=take(self.errors), axes_err=[self.axes_err[k] for k in keep],
                   labels=labels, units=units, name=self.name, meta=meta)


@dataclass(kw_only=True)
class Data_2D(Data_nD):
    """2D matrix data: values[nx, ny], axes = [x, y]."""

    def __post_init__(self):
        super().__post_init__()
        if self.ndim != 2:
            raise ValueError(f"Data_2D needs exactly 2 axes, got {self.ndim}")

    @property
    def x(self):
        return self.axes[0]

    @property
    def y(self):
        return self.axes[1]


@dataclass(kw_only=True)
class Data_flat_nD(Data):
    """Scattered data: N values plus an (N, n) coordinate table."""
    values: np.ndarray
    coords: np.ndarray
    errors: np.ndarray = None          # (N,)
    coords_err: np.ndarray = None      # (N, n)

    def __post_init__(self):
        self.values, self.errors = _arr(self.values), _arr(self.errors)
        self.coords, self.coords_err = _arr(self.coords), _arr(self.coords_err)
        if self.coords.ndim == 1:
            self.coords = self.coords[:, None]
        if self.values.ndim != 1 or self.coords.shape[0] != self.values.shape[0]:
            raise ValueError(f"values {self.values.shape} / coords {self.coords.shape} mismatch")
        _check_err(self.errors, self.values, "errors")
        _check_err(self.coords_err, self.coords, "coords_err")
        self.ndim = self.coords.shape[1]
        self._init_labels()

    def to_grid(self):
        """Place values on the grid of unique coordinates (missing points -> NaN).

        Coordinates must repeat exactly (no rounding is done).  Coordinate
        errors are dropped, since they are not defined per grid axis.
        """
        axes, idx = [], []
        for k in range(self.ndim):
            u, inv = np.unique(self.coords[:, k], return_inverse=True)
            axes.append(u)
            idx.append(inv.ravel())
        shape = tuple(len(a) for a in axes)

        def fill(v):
            if v is None:
                return None
            g = np.full(shape, np.nan)
            g[tuple(idx)] = v
            return g

        cls = Data_2D if self.ndim == 2 else Data_nD
        return cls(values=fill(self.values), axes=axes, errors=fill(self.errors),
                   labels=self.labels, units=self.units, name=self.name, meta=dict(self.meta))
