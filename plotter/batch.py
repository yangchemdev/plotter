"""Batch mode: template job + batch config (.py) -> one job per figure -> plot.

    python batch.py my_batch.py [more.py ...] [--no-run]

Example pair: jobs/batch/example_batch.py + jobs/batch/example_batch.yaml.

BATCH TEMPLATE (.yaml)
    An ordinary job holding everything shared by all figures in the batch.
    It may be incomplete: per-figure keys (typically data[i].file, label,
    output.name) are left out and come from the batch config.
    - Keep it out of jobs/*.yaml (e.g. in jobs/batch/), since `main.py jobs/*.yaml`
      would fail on the missing data files.
    - Its `template:` key is still the *style* template (templates/), unrelated
      to the batch config's `TEMPLATE` (the path of this file).
    - Order matters in `data`: entry i of the template pairs with entry i of
      each batch entry.

BATCH CONFIG (.py)
    A Python file, run top to bottom by runpy.run_path; afterwards batch.py
    reads two top-level names from it. Anything else (helper variables, loops,
    imports, functions) is allowed and ignored.
      TEMPLATE  str/Path: the batch template; relative to the config file, or absolute
      JOBS      list of dicts, one per figure, each holding only what differs
                from the template (same keys/shape as a job)
    `__file__` is set, so Path(__file__).parent finds files next to the config.

MERGE (entry into a copy of the template, see `merge`)
    dict + dict              merged per key, recursively
    list of dicts (`data`)   merged per position; extra entries are appended
    anything else            the entry's value replaces the template's
                             (incl. plain lists: labels, xlim, style lists)
    A key cannot be removed; setting it to None replaces the value with None.

RESULT
    Every merged job needs output.name and output.dir (from either side), and
    no two may share them. Jobs are plotted directly, only the figures are saved.
    With --no-run they are not plotted but written to <output.dir>/<output.name>.job.yaml
    (overwriting): plain jobs, so `python main.py <it>` plots one figure.
    Relative paths inside jobs (data files, output.dir) are relative to the
    current working directory, as for main.py; absolute paths are safest.
"""
import copy
import runpy
from pathlib import Path

import yaml

from .figure import FORMAT_SECTIONS
from .job import load_job, run


def merge(base, over):
    """Dicts merge per key; lists of dicts (e.g. data) merge per position, extra
    entries are appended; anything else in `over` replaces `base`."""
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = merge(base[k], v) if k in base else copy.deepcopy(v)
        return out
    if (isinstance(base, list) and isinstance(over, list)
            and all(isinstance(x, dict) for x in base + over)):
        return [merge(b, o) for b, o in zip(base, over)] + \
               copy.deepcopy(base[len(over):] or over[len(base):])
    return copy.deepcopy(over)


def load_config(path):
    path = Path(path).resolve()
    ns = runpy.run_path(str(path))           # no __pycache__ next to the config
    for name in ("TEMPLATE", "JOBS"):
        if name not in ns:
            raise ValueError(f"{path.name} must define `{name}`")
    template = Path(ns["TEMPLATE"])
    if not template.is_absolute():
        template = path.parent / template
    return template, list(ns["JOBS"])


def generate(config_path):
    """Merge every entry with the template, without writing anything.
    Returns [(index, job or None, error or None)]."""
    template_path, entries = load_config(config_path)
    template = load_job(template_path)
    if not entries:
        raise ValueError(f"{Path(config_path).name}: JOBS is empty (did a glob find no files? "
                         "globs in the config are relative to the cwd, not the config)")
    results, seen = [], {}
    for i, entry in enumerate(entries):
        try:
            if not isinstance(entry.get("data", []), list):
                raise ValueError('"data" must be a list of dicts, e.g. "data": [{"file": f}]')
            for k, v in entry.items():               # format sections are dicts, never lists
                if (k in FORMAT_SECTIONS or isinstance(template.get(k), dict)) and not isinstance(v, dict):
                    raise ValueError(f'"{k}" must be a dict, e.g. "{k}": {{...}}, not {type(v).__name__}')
            job = merge(template, entry)
            out = job.get("output", {})
            if not out.get("name") or not out.get("dir"):
                raise ValueError("output.name and output.dir must be set (template or entry)")
            p = (Path(out["dir"]) / str(out["name"])).resolve()
            if p in seen:
                raise ValueError(f"same output as JOBS[{seen[p]}]: {p}")
            seen[p] = i
            job = yaml.safe_load(yaml.safe_dump(job, sort_keys=False))   # plain YAML types only
            results.append((i, job, None))
        except Exception as err:
            results.append((i, None, f"{type(err).__name__}: {err}"))
    return results


def write_job(job, config_path, i):
    """Write a merged job as <output.dir>/<output.name>.job.yaml. Returns the path."""
    p = Path(job["output"]["dir"]) / f"{job['output']['name']}.job.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"# Generated by batch.py --no-run from {Path(config_path).resolve()} (JOBS[{i}])\n"
                 + yaml.safe_dump(job, sort_keys=False, allow_unicode=True,
                                  default_flow_style=None, width=100), encoding="utf-8")
    return p


def run_batch(config_path, do_run=True, log=print):
    """Plot every job (do_run=False: write the job files instead).
    Returns the number of failed entries."""
    failed = 0
    for i, job, err in generate(config_path):
        log(f"JOBS[{i}]: {'ERROR ' + err if err else job['output']['name']}")
        if err:
            failed += 1
            continue
        try:
            for out in run(config_path, job) if do_run else [write_job(job, config_path, i)]:
                log(f"  saved {out}")
        except Exception as e:
            log(f"  ERROR {type(e).__name__}: {e}")
            failed += 1
    log(f"done, {failed} failed" if failed else "done")
    return failed
