"""Record how a figure was made: job YAML + source files + date.

Embedded in every SVG/PNG as the 'Description' metadata field; optionally also
written as a sidecar <name>.yaml.  `extract(path)` pulls it back out.
"""
import datetime
import re
from html import unescape
from pathlib import Path

import yaml


def make_record(job, job_path=None, fmt=None):
    from .reader import expand_paths
    sources = []
    for e in job.get("data", []):
        sources += [str(Path(p).resolve()) for p in expand_paths(e["file"])]
        if "x_file" in e:
            sources.append(str(Path(e["x_file"]).resolve()))
    rec = {"created": datetime.datetime.now().isoformat(timespec="seconds"),
           "job_file": str(Path(job_path).resolve()) if job_path else None,
           "sources": sources,
           "job": job,
           "format": fmt}        # resolved default -> template -> job settings
    return yaml.safe_dump(rec, sort_keys=False, allow_unicode=True)


def extract(path):
    """Return the provenance YAML text stored in a saved .svg or .png."""
    path = Path(path)
    if path.suffix.lower() == ".png":
        from PIL import Image
        return Image.open(path).text.get("Description")
    m = re.search(r"<dc:description>(.*?)</dc:description>", path.read_text(encoding="utf-8"), re.S)
    return unescape(m.group(1)) if m else None
