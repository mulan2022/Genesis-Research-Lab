"""Genesis Research Lab command line."""

import argparse
import os
import sys
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(prog="genesis-lab")
    parser.add_argument(
        "--project", "-p", type=Path, help="Directory containing lab.toml"
    )
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init", help="Create an isolated research workspace")
    init.add_argument("directory", type=Path)
    init.add_argument(
        "--template", choices=["blank", "corpus", "forecast"], default="blank"
    )
    for action in ("run", "watch"):
        p = sub.add_parser(action)
        p.add_argument(
            "--live",
            action="store_true",
            help="Authorize Codex or configured external command",
        )
        p.add_argument(
            "--write",
            action="store_true",
            help="Allow Codex to write in execution and helper workspaces",
        )
        p.add_argument("--interval", type=int, default=3600 if action == "watch" else 0)
        if action == "run":
            p.add_argument("--rounds", type=int, default=1)
            p.add_argument(
                "--retry",
                action="store_true",
                help="Reissue an interrupted stage after inspection",
            )
    web = sub.add_parser("serve")
    web.add_argument("--port", type=int, default=18690)
    web.add_argument(
        "--live", action="store_true", help="Enable Codex replies for @ mentions"
    )
    sub.add_parser("pause")
    sub.add_parser("resume")
    sub.add_parser("status")
    sub.add_parser("chat").add_argument("args", nargs=argparse.REMAINDER)
    sub.add_parser("recall").add_argument("query")
    args = parser.parse_args()
    if args.project:
        os.environ["GENESIS_PROJECT"] = str(args.project.resolve())
    from . import settings as s

    if args.action == "init":
        s.init(args.directory, args.template)
        print(args.directory.resolve() / "lab.toml")
        return
    cfg = s.config()
    s.STATE.mkdir(parents=True, exist_ok=True)
    from . import lab, wake

    if args.action == "chat":
        from . import group_chat

        sys.argv = ["chat", *args.args]
        return group_chat.cli()
    if args.action == "serve":
        from .web import serve

        return serve(args.port, args.live)
    if args.action in ("pause", "resume"):
        wake.pause(args.action == "pause")
        return
    if args.action == "status":
        print(
            s.json.dumps(
                lab.snapshot()["status"] | {"paused": wake.PAUSE.exists()},
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if args.action == "recall":
        print(s.json.dumps(lab.memory.recall(args.query), ensure_ascii=False, indent=2))
        return
    if args.interval < 0 or getattr(args, "rounds", 1) < 1:
        parser.error("Invalid interval or round count")
    options = dict(live=args.live, allow_write=args.write)
    if args.action == "run":
        lab.run(args.rounds, args.interval, retry=args.retry, **options)
    else:
        if args.interval < 1:
            parser.error("watch needs a positive interval")
        with wake.lease(s.STATE / "runner.lock"):
            while True:
                if wake.PAUSE.exists():
                    time.sleep(2)
                    continue
                if s.config() != cfg:
                    raise RuntimeError(
                        "Config changed. Restart watch to load the new settings."
                    )
                result = lab.run_round(**options)
                print(result, flush=True)
                if result == "stop":
                    break
                if result != "paused":
                    for _ in range(args.interval):
                        time.sleep(1)
                        if wake.PAUSE.exists():
                            break


def cli():
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130)
    except (ValueError, OSError, RuntimeError) as exc:
        print("Genesis:", exc, file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    cli()
