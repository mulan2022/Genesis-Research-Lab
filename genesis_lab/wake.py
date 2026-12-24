"""Cooperative pause and cross-platform single writer leases."""

import os
from contextlib import contextmanager

from .settings import STATE

PAUSE = STATE / "paused"


def pause(value):
    STATE.mkdir(parents=True, exist_ok=True)
    if value:
        PAUSE.touch()
    else:
        PAUSE.unlink(missing_ok=True)


def on_power():
    return True


@contextmanager
def lease(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Already running: " + path.stem) from exc
        yield
