"""Generic text-table reader driven by YAML configs in readers/.

A reader config describes file structure only. Labels, units and other
physical meaning belong in the job file.

Config keys (all optional except `type` and `columns`):
    type:        Data_1D | Data_flat_nD | Data_2D | Data_nD
                 (Data_2D / Data_nD are read as a flat table and gridded)
    delimiter:   "," (default), null = any whitespace
    comments:    "#" (default)
    skip_header: 0
    columns:     0-based column indices
                   Data_1D:      {x, y, xerr, yerr}; y (and yerr) may be a
                                 list -> returns a list of Data_1D sharing x
                   flat/gridded: {coords: [i, j, ...], values, errors, coords_err: [...]}
    parse:       "module:function" or "path/to/file.py:function" -- custom
                 parser called as function(path, config) -> Data; overrides all above.
"""
import importlib
import importlib.util
from pathlib import Path

import numpy as np
import yaml

from . import data as D

READERS_DIR = Path(__file__).resolve().parent.parent / "readers"


def load_config(name_or_path):
    """A reader name ('csv_xy') looks in readers/; anything else is a path."""
    p = Path(name_or_path)
    if not p.suffix:
        p = READERS_DIR / f"{name_or_path}.yaml"
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _load_func(spec):
    mod, func = spec.rsplit(":", 1)
    if mod.endswith(".py"):
        s = importlib.util.spec_from_file_location(Path(mod).stem, mod)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
    else:
        m = importlib.import_module(mod)
    return getattr(m, func)


def read(path, config, **overrides):
    """Read `path` into a Data object. `config` is a dict or a reader name/path;
    `overrides` replace top-level config keys (e.g. columns={"x": 0, "y": 2})."""
    cfg = load_config(config) if isinstance(config, (str, Path)) else dict(config)
    cfg.update(overrides)
    if cfg.get("parse"):
        return _load_func(cfg["parse"])(path, cfg)

    table = np.genfromtxt(path, delimiter=cfg.get("delimiter", ","),
                          comments=cfg.get("comments", "#"),
                          skip_header=cfg.get("skip_header", 0), dtype=float, ndmin=2)
    cols = cfg["columns"]
    col = lambda k: None if cols.get(k) is None else table[:, cols[k]]
    meta = {"source": str(path)}
    common = dict(meta=meta)

    kind = cfg.get("type", "Data_1D")
    if kind == "Data_1D":
        if isinstance(cols["y"], list):
            yerr = cols.get("yerr") or [None] * len(cols["y"])
            return [D.Data_1D(x=col("x"), y=table[:, iy], xerr=col("xerr"),
                              yerr=None if ie is None else table[:, ie], **common)
                    for iy, ie in zip(cols["y"], yerr)]
        return D.Data_1D(x=col("x"), y=col("y"), xerr=col("xerr"), yerr=col("yerr"), **common)

    ce = cols.get("coords_err")
    flat = D.Data_flat_nD(values=col("values"), coords=table[:, cols["coords"]],
                          errors=col("errors"),
                          coords_err=None if ce is None else table[:, ce], **common)
    if kind == "Data_flat_nD":
        return flat
    if kind in ("Data_2D", "Data_nD"):
        return flat.to_grid()
    raise ValueError(f"unknown data type {kind!r}")
