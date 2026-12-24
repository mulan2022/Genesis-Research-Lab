"""One project per process. No runtime files in the installed package."""

import json
import os
import tomllib
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ.get("GENESIS_PROJECT", ".")).resolve()
STATE = ROOT / ".genesis"
TEMPLATES = Path(__file__).parent / "templates"
ROLES = ("phd", "phdb", "mentor", "review", "strategy", "user", "memory")


def config():
    c = tomllib.loads((ROOT / "lab.toml").read_text(encoding="utf-8-sig"))
    for k in ("title", "question", "criteria"):
        if not isinstance(c.get(k), str) or not c[k].strip():
            raise ValueError("Missing research field: " + k)
    if (
        not isinstance(c.get("tracks"), list)
        or len(c["tracks"]) != 2
        or not all(isinstance(x, str) and x.strip() for x in c["tracks"])
    ):
        raise ValueError("tracks must contain two complementary research assignments")
    if c.get("backend") not in {"codex", "local", "command"}:
        raise ValueError("backend must be local, codex or command")
    if c["backend"] == "local" and c.get("example") not in ("forecast", "corpus"):
        raise ValueError("The local backend only runs the two bundled examples")
    if c["backend"] == "command" and not (
        isinstance(c.get("command"), list)
        and c["command"]
        and all(isinstance(x, str) for x in c["command"])
    ):
        raise ValueError("Set command to an array of arguments")
    if c.get("effort", "high") not in ("low", "medium", "high", "xhigh"):
        raise ValueError("Invalid effort")
    names = c.get("names", {})
    if (
        set(names) != set(ROLES)
        or not all(
            isinstance(x, str)
            and 1 <= len(x) <= 24
            and not any(k in x for k in "\r\n@＠")
            for x in names.values()
        )
        or len(set(names.values())) != 7
    ):
        raise ValueError("Configure seven distinct member names")
    return c


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name("." + path.name + "." + uuid.uuid4().hex)
    value = (
        data
        if isinstance(data, str)
        else json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    )
    temp.write_text(value, encoding="utf8")
    os.replace(temp, path)


def read(path, default=None):
    try:
        return json.loads(path.read_text("utf8"))
    except FileNotFoundError:
        return default


def init(folder, template):
    folder = folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise ValueError("Choose an empty project directory")
    (folder / "materials").mkdir()
    write(folder / "lab.toml", (TEMPLATES / (template + ".toml")).read_text("utf8"))
    write(folder / ".gitignore", ".genesis/\nmaterials/\n.env*\n")
    if template == "corpus":
        for name in ("letters", "minutes"):
            write(
                folder / "materials" / (name + ".txt"),
                (TEMPLATES / (name + ".txt")).read_text("utf8"),
            )
