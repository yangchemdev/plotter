"""Generic text-table reader driven by YAML configs in readers/.

A reader config describes file structure only. Labels, units and other
physical meaning belong in the job file.

Config keys (all optional except `type` and, for tables, `columns`):
    type:        Data_1D | Data_flat_nD | Data_2D | Data_nD
                 (Data_2D / Data_nD are read as a flat table and gridded)
    delimiter:   "," (default), null = any whitespace
    comments:    "#" (default)
    skip_header: 0
    names:       false; true = first (non-skipped) line holds column names,
                 and columns may then be given by name instead of index
    columns:     0-based column indices
                   Data_1D:      {x, y, xerr, yerr}; y (and yerr) may be a
                                 list -> returns a list of Data_1D sharing x
                   flat/gridded: {coords: [i, j, ...], values, errors, coords_err: [...]}
    layout:      table (default) | matrix.  matrix = one 2D block with its axes in the
                 first row and first column (corner cell ignored); gives Data_2D,
                 `columns` is not used
    column_in_x: matrix only. true (default): each column is one x, so the first
                 row is the x axis; false: each column is one y
    x_file:      (usually set per job entry) a one-column text file supplying x,
                 one value per row of the stacked table (e.g. incident powers)
    parse:       "module:function" or "path/to/file.py:function" -- custom
                 parser called as function(path, config) -> Data; overrides all above.
"""
import glob
import importlib
import re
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

    paths = expand_paths(path)
    layout = cfg.get("layout", "table")
    if layout == "matrix":
        return _read_matrix(paths, cfg)
    if layout != "table":
        raise ValueError(f"unknown layout {layout!r}; use table or matrix")
    tables = [_load_table(p, cfg) for p in paths]
    names = tables[0][1]
    table = np.vstack([t for t, _ in tables])     # several files -> one row block each
    cols = {k: _resolve(v, names) for k, v in cfg["columns"].items()}
    if cfg.get("x_file"):
        xs = np.genfromtxt(cfg["x_file"], delimiter=",", comments="#", ndmin=2)[:, 0]
        if len(xs) != len(table):
            raise ValueError(f"x_file has {len(xs)} values but data has {len(table)} rows")
        table = np.column_stack([table, xs])
        cols["x"] = table.shape[1] - 1
    path = paths if len(paths) > 1 else paths[0]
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


def _read_matrix(paths, cfg):
    """One matrix file with axes in its first row and column -> Data_2D."""
    if len(paths) != 1:
        raise ValueError(f"layout: matrix reads one file per entry, got {len(paths)}")
    if cfg.get("type", "Data_2D") != "Data_2D":
        raise ValueError(f"layout: matrix gives Data_2D, not {cfg['type']}")
    if cfg.get("x_file"):
        raise ValueError("layout: matrix takes both axes from the file; x_file is not supported")
    table, _ = _load_table(paths[0], {**cfg, "names": False})
    row, col, block = table[0, 1:], table[1:, 0], table[1:, 1:]
    for name, a in (("first row", row), ("first column", col)):
        if not np.all(np.isfinite(a)):
            raise ValueError(f"{paths[0]}: {name} must be all numbers (it holds an axis)")
    meta = {"source": str(paths[0])}
    if cfg.get("column_in_x", True):              # Data_2D wants values[ix, iy]
        return D.Data_2D(values=block.T, axes=[row, col], meta=meta)
    return D.Data_2D(values=block, axes=[col, row], meta=meta)


def _natural_key(p):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(p))]


def expand_paths(path):
    """A path, a glob pattern ('dir/*.csv') or a list of either -> list of files.
    Glob matches are sorted naturally (2.csv before 10.csv); lists keep their order."""
    out = []
    for p in (path if isinstance(path, list) else [path]):
        hits = sorted(glob.glob(str(p)), key=_natural_key) if glob.has_magic(str(p)) else [p]
        if not hits:
            raise FileNotFoundError(f"no files match {p}")
        out += hits
    return out


def _load_table(path, cfg):
    """Return (2D float table, list of column names or None)."""
    skip = cfg.get("skip_header", 0)
    delim = cfg.get("delimiter", ",")
    names = None
    if cfg.get("names"):
        with open(path, encoding="utf-8") as f:
            line = f.readlines()[skip]
        names = [n.strip() for n in line.strip().split(delim)]
        skip += 1
    table = np.genfromtxt(path, delimiter=delim, comments=cfg.get("comments", "#"),
                          skip_header=skip, dtype=float, ndmin=2)
    return table, names


def _resolve(c, names):
    """Column spec (index, name, list of them, or None) -> indices."""
    if isinstance(c, list):
        return [_resolve(x, names) for x in c]
    if isinstance(c, str):
        if names is None or c not in names:
            raise KeyError(f"column {c!r} not found; set names: true or check header {names}")
        return names.index(c)
    return c
