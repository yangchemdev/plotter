"""Usage:  python main.py jobs/example_xy.yaml [more_jobs.yaml ...]"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

from plotter import run
from plotter.plotters import PLOTTERS

ROOT = Path(__file__).resolve().parent


def parse_args():
    names = lambda folder: ", ".join(sorted(p.stem for p in (ROOT / folder).glob("*.yaml")))
    p = argparse.ArgumentParser(
        description="Make one figure per job file.",
        formatter_class=argparse.RawDescriptionHelpFormatter, add_help=False,
        epilog=f"plotters:   {', '.join(PLOTTERS)}\n"
               f"readers:    {names('readers')}\n"
               f"templates:  {names('templates')}\n"
               f"palettes:   {names('palettes')}\n\n"
               "example:    python main.py jobs/example_xy.yaml\n"
               "All format options: templates/default.yaml.  Job file guide: README.MD")
    p.add_argument("jobs", nargs="+", metavar="job.yaml", help="job file(s), see jobs/")
    p.add_argument("-h", "-help", "--help", action="help", help="show this message")
    return p.parse_args()


if __name__ == "__main__":
    for job_path in parse_args().jobs:
        for p in run(job_path):
            print("saved", p)
