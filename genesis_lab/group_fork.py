"""One native, non-persistent Codex child. Never resume or send a turn to the parent."""

import json
import os
import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path

from . import watchdog_run


class ForkError(RuntimeError):
    pass


class Client:
    def __init__(self, proc):
        self.proc = proc
        self.seq = 0
        self.events = []

    def send(self, **obj):
        self.proc.stdin.write(json.dumps(obj, ensure_ascii=False).encode() + b"\n")
        self.proc.stdin.flush()

    def receive(self):
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise ForkError("disconnected")
            obj = json.loads(line)
            if "method" in obj and "id" in obj:
                # This branch is text only. Reject every server-side tool/approval request.
                self.send(id=obj["id"], error=dict(code=-32601, message="Text only"))
                continue
            return obj

    def rpc(self, method, **params):
        self.seq += 1
        self.send(id=self.seq, method=method, params=params)
        while True:
            obj = self.receive()
            if obj.get("id") == self.seq:
                if "error" in obj:
                    raise ForkError(method)
                return obj["result"]
            if method == "turn/start" and obj.get("method") in (
                "item/completed",
                "turn/completed",
            ):
                self.events.append(obj)

    def answer(self, child, turn):
        text = None
        while True:
            obj = self.events.pop(0) if self.events else self.receive()
            data = obj.get("params", {})
            if data.get("threadId") != child:
                continue
            if obj.get("method") == "item/completed" and data.get("turnId") == turn:
                item = data["item"]
                if item["type"] == "agentMessage" and item.get("phase") != "commentary":
                    text = item["text"]
            if obj.get("method") == "turn/completed" and data["turn"]["id"] == turn:
                if data["turn"]["status"] != "completed" or not text:
                    raise ForkError("turn_failed")
                return json.loads(text)


@contextmanager
def server(cwd):
    from . import backend as meter

    env = {
        k: v
        for k, v in os.environ.items()
        if k
        not in (
            "OPENAI_API_KEY",
            "CODEX_API_KEY",
            "OPENAI_BASE_URL",
            "CODEX_THREAD_ID",
            "CODEX_SESSION_ID",
            "GENESIS_GROUP_MEMBER",
        )
    }
    env.update(
        TMP=str(cwd), TEMP=str(cwd), TMPDIR=str(cwd), PYTHONDONTWRITEBYTECODE="1"
    )
    args = [
        meter.executable(),
        "app-server",
        "--stdio",
        "--enable",
        "respect_system_proxy",
        "--disable",
        "shell_tool",
        "--disable",
        "code_mode_host",
        "-c",
        'web_search="disabled"',
        "-c",
        'forced_login_method="chatgpt"',
    ]
    with subprocess.Popen(
        args,
        stdin=-1,
        stdout=-1,
        stderr=subprocess.DEVNULL,
        cwd=cwd,
        env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as proc:
        stop = threading.Event()
        monitor = threading.Thread(
            target=watchdog_run.watch,
            args=(proc, "group-reply.json", cwd, True, stop, []),
            daemon=True,
        )
        monitor.start()
        try:
            client = Client(proc)
            client.rpc(
                "initialize",
                clientInfo=dict(name="genesis_local", version="1"),
                capabilities=dict(experimentalApi=True),
            )
            client.send(method="initialized")
            yield client
        finally:
            stop.set()
            monitor.join()
            proc.stdin.close()
            # Only clean up this private server after the chat turn has ended.
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()


def reply(prompt, source, *, cwd):
    from . import backend as meter

    parent = source["thread"]
    with server(cwd) as client:
        fork = client.rpc(
            "thread/fork",
            threadId=parent,
            ephemeral=True,
            excludeTurns=True,
            sandbox="read-only",
            approvalPolicy="never",
            cwd=str(cwd),
            model=meter.MODEL,
            modelProvider="openai",
            config={
                "web_search": "disabled",
                "features.shell_tool": False,
                "features.code_mode_host": False,
            },
        )
        child = fork["thread"]
        if (
            not child.get("ephemeral")
            or child.get("forkedFromId") != parent
            or not child.get("id")
            or child["id"] == parent
            or fork["sandbox"].get("type") != "readOnly"
            or fork["sandbox"].get("networkAccess")
        ):
            raise ForkError("invalid_fork")
        branch = child["id"]
        try:
            schema = json.loads(
                Path(__file__).with_name("group-reply.json").read_text(encoding="utf8")
            )
            started = client.rpc(
                "turn/start",
                threadId=branch,
                model=meter.MODEL,
                effort=meter.EFFORT,
                environments=[],
                outputSchema=schema,
                input=[dict(type="text", text=prompt, text_elements=[])],
            )
            return client.answer(branch, started["turn"]["id"])
        finally:
            try:
                client.rpc("thread/unsubscribe", threadId=branch)
            except (OSError, ForkError):
                pass
