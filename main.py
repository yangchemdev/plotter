"""Usage:  python main.py jobs/example_xy.yaml [more_jobs.yaml ...]
Wildcards (jobs/*.yaml) are expanded here too, since PowerShell does not."""
import sys

import matplotlib
matplotlib.use("Agg")

from plotter import run
from plotter.reader import expand_paths

if __name__ == "__main__":
    for job_path in expand_paths(sys.argv[1:]):
        for p in run(job_path):
            print("saved", p)
