"""Usage:  python batch.py batch_config.py [more_configs.py ...] [--no-run]

A batch config names a template job and lists what changes per figure;
see plotter/batch.py and jobs/batch/example_batch.py.
  --no-run  write the merged jobs as .job.yaml files instead of plotting
"""
import argparse
import sys

import matplotlib
matplotlib.use("Agg")

from plotter.batch import run_batch
from plotter.reader import expand_paths

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("configs", nargs="+", help="batch config(s); wildcards allowed")
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    failed = sum(run_batch(c, do_run=not a.no_run) for c in expand_paths(a.configs))
    sys.exit(1 if failed else 0)
