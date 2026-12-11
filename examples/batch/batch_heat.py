# Batch config: what changes per figure.  Run:  python batch.py jobs/batch/example_batch.py
# Full reference: the docstring of plotter/batch.py.
#
# Required top-level names (batch.py reads only these two):
#   TEMPLATE  the batch template job, relative to this file or absolute
#   JOBS      list of dicts, one per figure, with only what differs from the template
# Everything else here (runs, loops, imports) is free-form Python.
#
# Merge rule: dicts per key, `data` per position (JOBS[i]["data"][0] updates the
# template's data[0]), anything else (incl. plain lists) replaces the template's value.
# Each figure needs output.name and output.dir (template or entry).

from glob import glob as glob
from pathlib import Path


TEMPLATE = "F:\\Git\\plotter\\examples\\batch\\batch_heat_fig.yaml"

HERE = Path(__file__).parent              # glob next to this file, not in the cwd
fs = sorted(glob(str(HERE / "*.csv")))

suffixes = []

for f in fs:
    suffix = Path(f).stem
    suffixes.append(suffix)

JOBS = []
for i in range(len(fs)):
    JOBS.append(
        {
            "output": {"name": f"#{i}-heating_plot_{suffixes[i]}"},
            "data": [{"file": fs[i]}],            # a list: data[0] merges into the template's data[0]
            "axes": {"title": suffixes[i]},       # a dict: merged key by key into the template's axes
        }
    )
