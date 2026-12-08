"""Usage:  python main.py jobs/example_xy.yaml [more_jobs.yaml ...]"""
import sys

import matplotlib
matplotlib.use("Agg")

from plotter import run

if __name__ == "__main__":
    for job_path in sys.argv[1:]:
        for p in run(job_path):
            print("saved", p)
