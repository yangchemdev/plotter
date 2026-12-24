# Field rerun: one map per R_*.csv, named <number>_<field>
# (00_0T, 01_0.1T, ..., 25_-0.2T, ...), so files sort in measurement order.
# Run:  python batch.py jobs/batch/field_rerun.py      (overwrites PNGs of the same name)
import re
from pathlib import Path

TEMPLATE = "field_rerun.yaml"

DATA_DIR = Path(r"G:\My Drive\Research_drive_purdue\Data\Optical Spectra\TAM\260722 CrSBr all data"
                r"\260722 TAM data\260725 angle refl\field-rerun\processed")


def fig_name(path):
    """R_01-..._0.1T.csv -> 01_0.1T,  R_25-..._N0.2T.csv -> 25_-0.2T"""
    number, field = re.search(r"^R_(\d+)-.*_(N?[\d.]+T)$", path.stem).groups()
    return f"{number}_{field.replace('N', '-')}"


JOBS = [{"output": {"name": fig_name(f)}, "data": [{"file": str(f)}]}
        for f in sorted(DATA_DIR.glob("R_*.csv"))]
