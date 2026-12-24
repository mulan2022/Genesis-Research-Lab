"""Retrieve research cards only. Never index the message database."""

import math
import re
from collections import Counter

from .settings import STATE, read


def terms(text):
    text = text.casefold()
    counts = Counter(re.findall(r"[a-z0-9]+", text))
    for run in re.findall(r"[\u3400-\u9fff]+", text):
        counts.update(run[i : i + 2] for i in range(max(1, len(run) - 1)))
    return counts


def recall(query, n=6):
    rows = []
    for path in sorted((STATE / "memory").glob("*.json")):
        card = read(path)
        rows.append((card, terms(str(card))))
    if not rows:
        return []
    q = terms(query)
    df = Counter(term for _, ts in rows for term in ts if term in q)
    length = sum(sum(ts.values()) for _, ts in rows) / len(rows)
    scored = []
    for item, ts in rows:
        ratio = sum(ts.values()) / max(length, 1)
        score = sum(
            math.log((len(rows) + 1) / (df[t] + 0.5))
            * min(q[t], 2)
            * ts[t]
            / (ts[t] + 0.35 + 0.65 * ratio)
            for t in q.keys() & ts.keys()
        )
        if score:
            scored.append((score, item))
    return [i for _, i in sorted(reversed(scored), key=lambda x: -x[0])[:n]]
