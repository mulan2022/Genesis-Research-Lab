"""Reference stdin adapter. Compare paired measurements by mean and median without a model."""

import csv
import io
import json
import statistics
import sys
from pathlib import Path

request = json.load(sys.stdin)
role = request["role"]
phase = request["phase"]
out = dict(
    summary=request["instruction"],
    evidence=[],
    limits=["Descriptive paired differences only."],
    sources=[],
    decision="record",
    next="",
    helpers=[],
    alerts=[],
)


def differences():
    data = csv.DictReader(io.StringIO(request["materials"]["pairs.csv"]))
    return [float(r["after"]) - float(r["before"]) for r in data]


if phase == "gate":
    out.update(
        decision="approve", summary="Compare the same matched rows on both paths."
    )
elif phase == "proposal":
    out["summary"] = request["inputs"]["track"]
elif phase == "execute":
    ds = differences()
    f = statistics.mean if role == "phd" else statistics.median
    out.update(
        summary=f"{f.__name__} change = {f(ds):g}",
        evidence=[f"n={len(ds)}"],
        sources=["pairs.csv"],
    )
    Path("public/deltas.json").write_text(
        json.dumps(ds, allow_nan=False), encoding="utf8"
    )
elif phase == "review":
    rows = request["inputs"]["submissions"]
    equal = all(json.loads(x["deltas.json"]) == differences() for x in rows)
    out.update(
        decision="approve" if equal else "revise",
        summary="Row-level differences verified."
        if equal
        else "Row-level discrepancies.",
    )
elif phase in {"meeting", "memory", "draft"}:
    out.update(
        summary="Paired measurements",
        evidence=[item["summary"] for item in request["inputs"]["findings"]],
    )
elif phase == "challenge":
    out.update(summary="How does the largest change affect your estimate?")
elif phase == "response":
    out.update(summary="Compare the mean and median before inferring a typical change.")
elif phase == "strategy":
    out.update(summary="Report both summaries to expose sensitivity to outliers.")
elif phase == "question":
    out.update(summary="Do the two summaries agree in the presence of an outlier?")
json.dump(out, sys.stdout, ensure_ascii=False, allow_nan=False)
