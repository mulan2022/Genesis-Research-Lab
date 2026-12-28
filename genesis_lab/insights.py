"""Read-only analysis of published research. Never open prompts or personal notes."""

import csv
import io
import json
import re
import stat
from datetime import datetime

from . import lab, reports

BEFORE_GATE = {
    "01-question": ("user", "question"),
    "02-strategy": ("strategy", "strategy"),
    "03-phd": ("phd", "proposal"),
    "03-phdb": ("phdb", "proposal"),
    "04-gate": ("mentor", "gate"),
}
AFTER_GATE = {
    "06-phd": ("phd", "execute"),
    "06-phdb": ("phdb", "execute"),
    "07-review": ("review", "review"),
    "08a-phd": ("phd", "challenge"),
    "08a-phdb": ("phdb", "challenge"),
    "08b-phd": ("phd", "response"),
    "08b-phdb": ("phdb", "response"),
    "08c-meeting": ("mentor", "meeting"),
    "09-memory": ("memory", "memory"),
    "10-draft": ("phd", "draft"),
}
STEPS = BEFORE_GATE | AFTER_GATE
BAD_DATA = (ValueError, OSError, RecursionError, OverflowError)


def checked(path):
    """Check each directory before descending, including junctions on Windows."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return path
    if (
        stat.S_ISLNK(info.st_mode)
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        or not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode))
    ):
        raise ValueError("Unexpected link or special file")
    return path


def document(path):
    if checked(path).stat().st_size > 4 * 1024 * 1024:
        raise ValueError("Oversized record")
    obj = json.loads(path.read_text("utf-8-sig"))
    if not isinstance(obj, dict) or not obj:
        raise ValueError("Expected a nonempty record")
    return obj


def timestamp(text):
    if isinstance(text, str):
        try:
            dt = datetime.fromisoformat(text)
            if dt.tzinfo is not None:
                return dt.timestamp()
        except BAD_DATA:
            pass
    return None


def usage(work):
    raw = document(work / "usage.json")
    values = [
        raw.get(k) for k in ("input_tokens", "output_tokens", "cached_input_tokens")
    ]
    if (
        not all(type(n) is int and 0 <= n < 2**53 for n in values)
        or values[2] > values[0]
    ):
        raise ValueError("Invalid usage")
    return {"input": values[0], "output": values[1], "cached": values[2]}


def receipt(path):
    row = document(path)
    key = path.stem
    if (
        row.get("key") != key
        or not isinstance(row.get("name"), str)
        or not row["name"].strip()
    ):
        raise ValueError("Invalid identity")
    role, phase = row.get("role"), row.get("phase")
    if re.fullmatch(r"05-phdb?-[0-7]", key):
        if (
            phase != "helper"
            or not isinstance(role, str)
            or not re.fullmatch(r"fellow-[0-9a-f]{12}", role)
        ):
            raise ValueError("Invalid helper")
    elif STEPS.get(key) != (role, phase):
        raise ValueError("Invalid role or phase")
    report = reports.check(row.get("report"))
    if phase in ("gate", "review") and report["decision"] == "record":
        raise ValueError("Missing decision")
    # Explicit projection: future metadata must not be exposed by default.
    step = {
        "key": key,
        "role": role,
        "phase": phase,
        "name": row["name"],
        "report": report,
        "at": None,
        "seconds": None,
        "usage": None,
    }
    return step, timestamp(row.get("at")), row


def check_table(name, text):
    reader = csv.reader(
        io.StringIO(text, newline=""),
        delimiter="\t" if name.endswith(".tsv") else ",",
        strict=True,
    )
    rows = (r for r in reader if r)
    width = len(next(rows, []))
    if not width or any(len(r) != width for r in rows):
        raise ValueError("Empty or ragged table")


def public_files(work, key, issues):
    folder = checked(work / "public")
    files = lab.collect(folder)
    for name, text in files.items():
        lower = name.lower()
        try:
            if lower.endswith(".json"):
                json.loads(text, parse_constant=invalid_number)
            elif lower.endswith((".csv", ".tsv")):
                check_table(lower, text)
        except (*BAD_DATA, csv.Error):
            reason = (
                "JSON 语法异常"
                if lower.endswith(".json")
                else "表格为空、列数不一致或引号异常"
            )
            issues.append(f"{key} · {name} · {reason}")
    return files


def invalid_number(_):
    raise ValueError("Non-finite number")


def audit_flow(steps, result, issues):
    decisions = {s["key"]: s["report"]["decision"] for s in steps}
    gate = decisions.get("04-gate")
    if gate in ("stop", "revise") and decisions.keys() - BEFORE_GATE.keys():
        issues.append("导师未批准却有后续阶段")
    if not result:
        return
    required = STEPS if gate == "approve" else BEFORE_GATE
    missing = [key for key in required if key not in decisions]
    if missing:
        issues.append("缺少有效回执 · " + "、".join(missing))
    if gate and not missing:
        expected = (
            gate
            if gate != "approve"
            else reports.verdict(decisions["07-review"], decisions["08c-meeting"])
        )
        if result.get("state") != expected:
            issues.append("结案状态与导师或审稿决定不一致")


def analyze(folder):
    issues, steps, times = [], [], []
    try:
        plan = document(folder / "plan.json")
    except BAD_DATA:
        plan = {}
        issues.append("计划缺失或损坏")
    try:
        result = document(folder / "result.json")
        if result.get("state") not in ("complete", "revise", "stop"):
            raise ValueError("Invalid state")
    except FileNotFoundError:
        result = {}
    except BAD_DATA:
        result = {}
        issues.append("结案记录损坏")
    start, end = timestamp(plan.get("at")), timestamp(result.get("finished"))
    if (plan and start is None) or (result and end is None):
        issues.append("轮次时间缺失或格式错误")
    if start is not None and end is not None and end < start:
        issues.append("结案时间早于开始时间")
    backend = plan.get("backend")
    if backend not in ("local", "command", "codex"):
        backend = "unknown"
    paths = checked(folder / "receipts")
    work = checked(folder / "work")
    hashes = None
    for path in sorted(paths.glob("*.json")):
        key = path.stem
        try:
            step, at, raw = receipt(path)
        except BAD_DATA:
            issues.append(f"{key} · 回执损坏、重复或身份与阶段不符")
            continue
        steps.append(step)
        if key == "07-review":
            hashes = raw.get("submission_hashes")
        if at is None:
            issues.append(f"{key} · 回执时间无效")
        else:
            step["at"] = raw["at"]
            times.append(at)
            if (start is not None and at < start) or (end is not None and at > end):
                issues.append(f"{key} · 回执时间超出本轮范围")
        try:
            stage = checked(work / key)
            marker = checked(stage / ".started")
            began = (
                timestamp(marker.read_text("utf8").strip())
                if marker.stat().st_size < 128
                else None
            )
            if began is None or (at is not None and began > at):
                raise ValueError("Invalid stage time")
            if at is not None:
                step["seconds"] = at - began
        except BAD_DATA:
            issues.append(f"{key} · 阶段起始时间缺失或异常")
        try:
            step["usage"] = usage(checked(work / key))
        except FileNotFoundError:
            if backend == "codex":
                issues.append(f"{key} · 缺少 Token 记录")
        except BAD_DATA:
            issues.append(f"{key} · Token 记录无效")
    audit_flow(steps, result, issues)
    files, verified = 0, None
    keys = {s["key"] for s in steps}
    if "07-review" in keys or (result and keys.intersection(("06-phd", "06-phdb"))):
        try:
            submissions = [
                public_files(checked(work / k), k, issues)
                for k in ("06-phd", "06-phdb")
            ]
            files = sum(map(len, submissions))
            if hashes is not None:
                verified = reports.submission_hashes(submissions) == hashes
                if not verified:
                    issues.append("当前公开提交物与送审时的文件名或内容不符")
        except BAD_DATA:
            issues.append("无法读取公开提交物，请检查链接、编码和大小")
    # Parallel lanes overlap. Use the wall clock, never sum step durations.
    lo, hi = start if start is not None else min(times, default=None), end
    if hi is None:
        hi = max(times, default=None)
    elapsed = hi - lo if lo is not None and hi is not None and hi >= lo else None
    steps.sort(key=lambda s: (s["at"] is None, timestamp(s["at"]), s["key"]))
    return {
        "number": int(folder.name),
        "state": result.get("state", "incomplete"),
        "backend": backend,
        "seconds": elapsed,
        "partial": start is None or end is None,
        "steps": steps,
        "issues": issues,
        "files": files,
        "verified": verified,
    }


def build(state):
    root = checked(checked(state) / "rounds")
    rounds, warnings = [], []
    seen = set()
    for folder in sorted(root.glob("*")):
        if not re.fullmatch(r"[0-9]{1,12}", folder.name):
            continue
        try:
            if not checked(folder).is_dir():
                continue
            number = int(folder.name)
            if number in seen:
                warnings.append(f"{folder.name} · 重复轮次，已跳过")
                continue
            rounds.append(analyze(folder))
            seen.add(number)
        except BAD_DATA:
            warnings.append(f"{folder.name} · 目录不可读或包含不安全链接，已跳过")
    rounds.sort(key=lambda r: r["number"], reverse=True)
    return {"rounds": rounds, "warnings": warnings, "phases": lab.NAMES}
