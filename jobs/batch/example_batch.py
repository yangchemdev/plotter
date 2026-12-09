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

TEMPLATE = "example_batch.yaml"

runs = {                                   # name suffix: data file
    "3um": "examples/xy/05-MMBA-ex2-3_3um-v1_260216_heating.csv",
    "5um": "examples/xy/08-MMBA-ex2-3_5um-v1_260205_heating.csv",
}

JOBS = [
    {"output": {"name": f"heating_{k}"},
     "data": [{"file": f, "label": [k.replace("um", " µm"), None]}]}
    for k, f in runs.items()
]

# Tweak a single figure after the loop (the final value of `JOBS` is what counts).
JOBS[1]["data"][0]["style"] = [{"ls": "none", "marker": "s", "mfc": "none", "color": "C1"},
                               {"color": "C1"}]
