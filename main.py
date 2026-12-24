"""Usage:  python main.py jobs/example_xy.yaml [more_jobs.yaml ...]
Wildcards (jobs/*.yaml) are expanded here too, since PowerShell does not."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

from plotter import run
from plotter.plotters import PLOTTERS
from plotter.reader import expand_paths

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
               "All format options: templates/default.yaml.  Every key: manual/syntax.md")
    p.add_argument("jobs", nargs="+", metavar="job.yaml", help="job file(s), see jobs/; wildcards allowed")
    p.add_argument("-h", "-help", "--help", action="help", help="show this message")
    return p.parse_args()


if __name__ == "__main__":
    for job_path in expand_paths(parse_args().jobs):
        for p in run(job_path):
            print("saved", p)
