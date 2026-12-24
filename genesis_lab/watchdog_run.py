"""Run one Genesis child without a deadline. Silence is never a reason to kill it."""

import ctypes
import json
import os
import time

import psutil

from .settings import STATE

LOG = STATE / "watchdog.jsonl"
POLL = 30


def log(stage, pid, event, **info):
    try:
        with LOG.open("a", encoding="utf8") as out:
            record = dict(
                at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                stage=stage,
                pid=pid,
                event=event,
                **info,
            )
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


def wait_cycle(processes):
    """Return a thread in an OS-reported circular wait. Unknown means no action."""
    if os.name != "nt":
        return None
    api = ctypes.WinDLL("advapi32")
    ptr, dword = ctypes.c_void_p, ctypes.c_uint32
    start = api.OpenThreadWaitChainSession
    start.argtypes, start.restype = [dword, ptr], ptr
    close = api.CloseThreadWaitChainSession
    close.argtypes, close.restype = [ptr], None
    query = api.GetThreadWaitChain
    query.argtypes = [ptr, ctypes.c_size_t, dword, dword, ptr, ptr, ptr]
    query.restype = ctypes.c_int
    session = start(0, None)
    if not session:
        return None
    try:
        # 16 WCT_NODE_INFOs, overallocated and aligned. Only IsCycle is needed.
        nodes = (ctypes.c_uint64 * 1024)()
        for p in processes:
            for thread in p.threads():
                count, cycle = dword(16), ctypes.c_int()
                if (
                    query(
                        session,
                        0,
                        0,
                        thread.id,
                        ctypes.byref(count),
                        nodes,
                        ctypes.byref(cycle),
                    )
                    and cycle.value
                ):
                    return (p.pid, thread.id)
    finally:
        close(session)
    return None


def observe(root, folder, remote):
    tree = [root, *root.children(recursive=True)]
    activity = []
    links = []
    for p in tree:
        cpu, io = p.cpu_times(), getattr(p, "io_counters", lambda: None)()
        activity.append(
            (
                p.pid,
                p.create_time(),
                cpu.user,
                cpu.system,
                getattr(io, "read_bytes", 0),
                getattr(io, "write_bytes", 0),
            )
        )
        if remote and p == root:
            try:
                links = sorted(c.status for c in p.net_connections("tcp"))
            except psutil.Error:
                links = ["unknown"]
    stamp = None
    if folder:
        stamp = max(
            (entry.stat().st_mtime_ns for entry in folder.iterdir()), default=None
        )
    return tree, (sorted(activity), stamp, links)


class Check:
    """Confirm the same deadlock in three successive, otherwise idle samples."""

    def __init__(self):
        self.last = self.cycle = None
        self.confirmations = 0
        self.idle = 0

    def sample(self, activity, probe):
        if activity != self.last:
            self.last = activity
            self.idle = self.confirmations = 0
            self.cycle = None
            return None
        self.idle += 1
        cycle = probe()
        self.confirmations = (
            self.confirmations + 1
            if cycle and cycle == self.cycle
            else int(bool(cycle))
        )
        self.cycle = cycle
        return cycle if self.confirmations >= 3 else None


def watch(proc, stage, folder, remote, done, reason):
    try:
        root = psutil.Process(proc.pid)
    except psutil.Error:
        return
    check = Check()
    last_poll = time.monotonic()
    while not done.wait(POLL):
        if proc.poll() is not None or not root.is_running():
            return
        try:
            now = time.monotonic()
            if now - last_poll > POLL * 2:  # suspend/resume breaks continuity
                check = Check()
            last_poll = now
            tree, activity = observe(root, folder, remote)
            cycle = check.sample(activity, lambda: wait_cycle(tree))
            if check.idle in (1, 10) or (check.idle and check.idle % 60 == 0):
                log(
                    stage,
                    proc.pid,
                    "observing",
                    quiet_samples=check.idle,
                    processes=len(tree),
                    tcp=activity[-1],
                )
            if not cycle:
                continue
            # Never kill on stale evidence or when another child just started work.
            current, latest = observe(root, folder, remote)
            if latest != activity or done.is_set() or proc.poll() is not None:
                check = Check()
                continue
            if wait_cycle(current) != cycle:
                check = Check()
                continue
            log(stage, proc.pid, "deadlock", thread=cycle)
            reason.append(f"{stage} 检测到持续循环等待，保留工作区待恢复")
            # psutil checks PID identity. Scope is just this invocation and its children.
            for child in reversed(current):
                try:
                    child.kill()
                except psutil.Error as exc:
                    log(
                        stage,
                        proc.pid,
                        "stop_failed",
                        child=child.pid,
                        error=type(exc).__name__,
                    )
            return
        except (OSError, psutil.Error, AttributeError) as exc:
            check = Check()
            log(stage, proc.pid, "unknown", error=type(exc).__name__)
