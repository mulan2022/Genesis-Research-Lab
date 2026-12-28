"""Public stage report contract shared by the runner and the history reader."""

import hashlib
import json
from pathlib import Path

from .settings import read

REQUIRED = set(read(Path(__file__).with_name("report.json"))["required"])


def check(out):
    if not isinstance(out, dict) or set(out) != REQUIRED:
        raise ValueError("Invalid report fields")
    for key in ("summary", "decision", "next"):
        if not isinstance(out[key], str):
            raise ValueError("Expected string for " + key)
    for key in ("evidence", "limits", "sources", "helpers", "alerts"):
        if not isinstance(out[key], list) or not all(
            isinstance(x, str) for x in out[key]
        ):
            raise ValueError("Expected list of strings for " + key)
    if not out["summary"].strip() or out["decision"] not in (
        "approve",
        "revise",
        "stop",
        "record",
    ):
        raise ValueError("Invalid summary or decision")
    return out


def submission_hashes(submissions):
    """Fingerprint exactly the normalized text and filenames supplied for review."""
    return [
        hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        for files in submissions
    ]


def verdict(review, meeting):
    if "stop" in (review, meeting):
        return "stop"
    if "revise" in (review, meeting):
        return "revise"
    return "complete"
