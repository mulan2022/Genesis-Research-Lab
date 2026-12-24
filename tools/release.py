"""Build a deterministic source ZIP from reviewed, committed paths only."""

import io
import re
import subprocess
import tomllib
import zipfile
from hashlib import sha256
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
TOP = {
    "CHANGELOG.md",
    "README.md",
    "CONTRIBUTING.md",
    "LICENSE",
    "pyproject.toml",
    ".gitignore",
    ".gitattributes",
    "SECURITY.md",
}
FOLDERS = {"genesis_lab", "examples", "tests", "docs", "tools", ".github"}
SUFFIXES = {
    ".py",
    ".toml",
    ".json",
    ".css",
    ".js",
    ".html",
    ".md",
    ".txt",
    ".csv",
    ".yml",
    ".png",
}
DENY = {
    ".genesis",
    "__pycache__",
    ".env",
    "node_modules",
    "materials",
    "sessions",
    "workspaces",
    "lab.toml",
    "journal.json",
    "auth.json",
    "config.toml",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def validate(name, content):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or set(path.parts) & DENY:
        raise ValueError("Unexpected workspace path " + name)
    if name not in TOP and (
        path.parts[0] not in FOLDERS or path.suffix not in SUFFIXES
    ):
        raise ValueError("Review new release path " + name)
    if path.suffix != ".png":
        text = content.decode("utf8")
        if re.search(
            r"(?i)[a-z]:[\\/](?:users|documents and settings)[\\/]|[/]home/[^/\s]+/|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----|(?:github_pat_|ghp_|sk-)[A-Za-z0-9_-]{24,}",
            text,
        ):
            raise ValueError("Check personal paths or secrets in " + name)


def main():
    if git("status", "--porcelain").strip():
        raise SystemExit("Review and commit changes before packaging.")
    version = tomllib.loads(git("show", "HEAD:pyproject.toml").decode())["project"][
        "version"
    ]
    stem = "Genesis-Research-Lab-v" + version
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    archive = out / (stem + ".zip")
    with zipfile.ZipFile(io.BytesIO(git("archive", "--format=zip", "HEAD"))) as source:
        entries = []
        for file in source.infolist():
            if file.is_dir():
                continue
            if (file.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Symlink in source")
            content = source.read(file)
            validate(file.filename, content)
            entries.append((file.filename, content))
    with zipfile.ZipFile(archive, "w") as z:
        for name, content in sorted(entries):
            z.writestr(
                zipfile.ZipInfo(stem + "/" + name),
                content,
                compress_type=zipfile.ZIP_DEFLATED,
            )
    digest = sha256(archive.read_bytes()).hexdigest()
    (out / (archive.name + ".sha256")).write_text(
        digest + "  " + archive.name + "\n", encoding="ascii"
    )
    print(archive.name, len(entries), "files", digest)


if __name__ == "__main__":
    main()
