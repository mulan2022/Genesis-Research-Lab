"""Domain-independent research rounds with immutable stage receipts."""

import concurrent.futures
import hashlib
import json
import os
import threading

from . import memory, personal, wake
from .settings import ROOT, STATE, config, now, read, write

PHASES = {
    "question": "从潜在使用者角度追问关键假设，提出最容易被忽略的反例。",
    "strategy": "独立评估问题的价值、可证伪性与评价偏差，建议策略和停止条件。",
    "proposal": "只针对分配给你的路径设计可执行方案。给出对照、成本、证据标准和失败条件。仅在需要时通过 helpers 申请独立核算或资料查证。",
    "gate": "导师决定两条方案是否立项。核查资源、公平性、可检验性和风险。decision 必选 approve、revise 或 stop，只有 approve 可以执行。写出每条路线的条件。",
    "helper": "只完成所附独立子任务，列出来源、可复核步骤及限制，不再转派。",
    "execute": "执行已批准的本路线研究，核查分身结论。可用时编写代码并实际验证。无条件完成时明确阻塞并在 alerts 直报。仅将适合审稿的文本放在 public/，列出证据与来源。不要把方案描述成实测。",
    "review": "独立审稿，仅使用提交材料和公开文献。核算证据、优劣、创新性和重合工作。可联网时主动核查相近论文与原始链接。无法检索就明确写未核实。给出改进意见及 approve、revise 或 stop。",
    "challenge": "组会互问。对照两份真实证据，向另一条路径提出一个可能推翻其结论的具体问题。",
    "response": "组会回应。正面回应同门的质疑，区分现有证据与下一步拟做的验证。",
    "meeting": "召开组会。逐项回应两条路线的结果、分歧和审稿意见。保留负结果和不确定性，分配下轮任务与复查标准。若需停止则决定 stop。",
    "memory": "将本轮证据、反例、负结果与适用边界整理成检索卡片。不得记录群聊或建立人格档案。",
    "draft": "撰写可审阅的研究草稿，包含问题、方法、实际结果、对照、威胁、局限及可核查的引用。不得夸大结论。",
}
NAMES = dict(
    zip(
        PHASES,
        [
            "模拟用户追问",
            "战略评议",
            "方案",
            "导师立项",
            "分身复核",
            "执行",
            "独立审稿",
            "组会互问",
            "组会回应",
            "组会纪要",
            "研究记忆",
            "论文草稿",
        ],
    )
)
LOCK = threading.RLock()
PRIVATE = STATE / "rounds"


class Paused(Exception):
    pass


def collect(folder, limit=60000):
    """Only explicitly supplied UTF-8 text, never symlinks, hidden files or a recursive repo scan."""
    out = {}
    if folder.is_symlink():
        raise ValueError("Input folders cannot be symlinks")
    for p in sorted(folder.glob("*")):
        if p.name.startswith(".") or p.is_symlink() or not p.is_file():
            continue
        if p.suffix.lower() not in (".txt", ".md", ".json", ".csv", ".tsv"):
            continue
        if p.stat().st_size > limit:
            raise ValueError("Material budget exceeded: " + p.name)
        limit -= p.stat().st_size
        out[p.name] = p.read_text("utf-8-sig")
    return out


def status(**patch):
    with LOCK:
        path = STATE / "status.json"
        s = read(path, {})
        s.update(patch, updated=now(), pid=os.getpid())
        write(path, s)


def active(key, role=None):
    with LOCK:
        a = read(STATE / "status.json", {}).get("active", {})
        if role:
            a[key] = role
        else:
            a.pop(key, None)
        status(active=a)


def rounds():
    return sorted(
        (p for p in PRIVATE.glob("[0-9]*") if p.is_dir() and p.name.isdigit()),
        key=lambda x: int(x.name),
    )


def receipts(folder):
    return [read(p) for p in sorted((folder / "receipts").glob("*.json"))]


def snapshot():
    import psutil

    from .group_chat import MEMBERS

    s = read(STATE / "status.json", {})
    if s.get("active") and not psutil.pid_exists(s.get("pid", 0)):
        s.update(active={}, state="interrupted")
    cfg = config()
    history = []
    for folder in rounds()[-12:]:
        info = read(folder / "result.json", {"state": "incomplete"})
        history.append(
            dict(number=int(folder.name), state=info["state"], steps=receipts(folder))
        )
    return dict(
        project={
            k: cfg[k] for k in ("title", "question", "criteria", "tracks", "backend")
        },
        members=MEMBERS,
        paused=wake.PAUSE.exists(),
        status=s,
        rounds=history,
    )


def public(report):
    return {k: report[k] for k in ("summary", "evidence", "limits", "sources")}


def publish(folder, state):
    rows = receipts(folder)
    meta = read(folder / "plan.json")
    title = meta["project"]["title"]
    lines = [
        f"# {title} · 第 {int(folder.name)} 轮",
        meta["project"]["question"],
        "评价标准为 " + meta["project"]["criteria"],
        "运行方式为 " + meta["backend"] + "，本轮状态为 " + state,
    ]
    if meta["backend"] == "local":
        lines.append("本轮为离线计算与固定流程示例，未调用模型。")
    for row in rows:
        r = row["report"]
        lines.extend(
            [f"## {row['key']} · {NAMES[row['phase']]} · {row['name']}", r["summary"]]
        )
        for field, label in (
            ("evidence", "证据"),
            ("limits", "限制"),
            ("sources", "来源"),
            ("alerts", "直报"),
        ):
            if r[field]:
                lines.append(
                    "### " + label + "\n\n" + "\n".join("- " + x for x in r[field])
                )
        if r["decision"] != "record":
            lines.append("决定为 " + r["decision"])
        if r["next"]:
            lines.append("下一步  " + r["next"])
        if row["phase"] == "meeting":
            write(
                folder / "meeting.json",
                [r for r in rows if r["phase"] in ("challenge", "response", "meeting")],
            )
        if row["phase"] == "draft":
            write(
                folder / "draft.md",
                "\n\n".join(
                    [r["summary"], *r["evidence"], *r["limits"], *r["sources"]]
                ),
            )
    write(folder / "report.md", "\n\n".join(lines) + "\n")
    write(STATE / "latest.md", "\n\n".join(lines) + "\n")
    write(folder / "result.json", dict(state=state, finished=now()))
    status(state=state, active={})
    return state


def run_round(*, live=False, allow_write=False, retry=False):
    from . import backend, group_chat, local

    cfg = config()
    if cfg["backend"] != "local" and not live:
        raise ValueError("Use --live after reviewing lab.toml and materials/")
    if wake.PAUSE.exists():
        return "paused"
    previous = rounds()
    pending = previous and not (previous[-1] / "result.json").exists()
    folder = (
        previous[-1]
        if pending
        else PRIVATE / f"{(int(previous[-1].name) + 1 if previous else 1):04d}"
    )
    project = {k: cfg[k] for k in ("title", "question", "criteria", "tracks")}
    materials = collect(ROOT / "materials")
    fingerprint = hashlib.sha256(
        json.dumps(
            [cfg, materials, allow_write], sort_keys=True, ensure_ascii=False
        ).encode()
    ).hexdigest()
    prior = [x for x in previous if x != folder]
    if pending and (folder / "plan.json").exists():
        plan = read(folder / "plan.json")
        if plan["fingerprint"] != fingerprint:
            raise ValueError(
                "Restore the same config, materials and permissions before resuming this round"
            )
    else:
        last = receipts(prior[-1]) if prior else []
        handoff = [r["report"] for r in last if r["phase"] in ("gate", "meeting")]
        plan = dict(
            handoff=handoff,
            fingerprint=fingerprint,
            project=project,
            backend=cfg["backend"],
            at=now(),
            memory=memory.recall(project["question"] + " " + project["criteria"]),
        )
        write(folder / "plan.json", plan)
    status(state="running", number=int(folder.name), active={}, error="")

    def stage(key, role, phase, inputs, *, with_materials=False):
        file = folder / "receipts" / (key + ".json")
        if file.is_file():
            return read(file)["report"]
        if wake.PAUSE.exists():
            raise Paused()
        work = folder / "work" / key
        marker = work / ".started"
        if marker.exists() and not retry:
            raise RuntimeError(
                "Unfinished model call at " + key + ". Inspect it before using --retry"
            )
        work.mkdir(parents=True, exist_ok=True)
        (work / "public").mkdir(exist_ok=True)
        packet = dict(
            version=1,
            project=project,
            phase=phase,
            role=role,
            instruction=PHASES[phase],
            inputs=inputs,
            materials=materials if with_materials else {},
        )
        if role not in group_chat.BLIND and phase in ("proposal", "gate", "meeting"):
            packet["memory"] = plan["memory"]
            packet["previous_decisions"] = plan.get("handoff", [])
        active(key, role)
        try:
            write(marker, now())
            if cfg["backend"] == "local":
                out = local.evaluate(packet, work, cfg["example"])
            else:
                out = backend.model_call(packet, work, allow_write, settings=cfg)
            backend.check(out)
            if phase in ("gate", "review") and out["decision"] == "record":
                raise ValueError("Missing explicit decision at " + key)
            write(
                file,
                dict(
                    key=key,
                    role=role,
                    name=group_chat.name(role),
                    phase=phase,
                    at=now(),
                    report=out,
                ),
            )
            if isinstance(out, personal.Report):
                personal.remember(file, out)
                return dict(out)
            return out
        finally:
            active(key)

    def parallel(fn):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(fn, range(2)))

    people = ("phd", "phdb")
    try:
        user = stage("01-question", "user", "question", {})
        advisor = stage("02-strategy", "strategy", "strategy", {}, with_materials=True)
        proposals = parallel(
            lambda i: stage(
                "03-" + people[i],
                people[i],
                "proposal",
                dict(track=project["tracks"][i], question=user, advice=advisor),
                with_materials=True,
            )
        )
        gate = stage(
            "04-gate", "mentor", "gate", dict(proposals=proposals, advice=advisor)
        )
        if gate["decision"] != "approve":
            return publish(folder, gate["decision"])

        def lane(i):
            role = people[i]
            helpers = []
            for j, task in enumerate(
                proposals[i]["helpers"][
                    : max(0, min(8, int(cfg.get("max_helpers", 2))))
                ]
            ):
                child = hashlib.sha256(
                    f"{folder.name}-{role}-{j}".encode()
                ).hexdigest()[:12]
                helpers.append(
                    stage(
                        f"05-{role}-{j}",
                        "fellow-" + child,
                        "helper",
                        dict(task=task),
                        with_materials=True,
                    )
                )
            return stage(
                "06-" + role,
                role,
                "execute",
                dict(
                    track=project["tracks"][i],
                    proposal=proposals[i],
                    approval=gate,
                    helpers=helpers,
                ),
                with_materials=True,
            )

        results = parallel(lane)
        findings = [public(r) for r in results]
        submissions = [
            collect(folder / "work" / ("06-" + role) / "public") for role in people
        ]
        review = stage(
            "07-review",
            "review",
            "review",
            dict(findings=findings, submissions=submissions),
            with_materials=True,
        )
        discussion = dict(findings=findings, review=review)
        questions = parallel(
            lambda i: stage(
                "08a-" + people[i], people[i], "challenge", dict(discussion, own=i)
            )
        )
        responses = parallel(
            lambda i: stage(
                "08b-" + people[i],
                people[i],
                "response",
                dict(discussion, own=i, challenge=questions[1 - i]),
            )
        )
        discussion.update(questions=questions, responses=responses)
        meeting = stage(
            "08c-meeting",
            "mentor",
            "meeting",
            dict(
                discussion,
                proposals=proposals,
                alerts=[a for row in receipts(folder) for a in row["report"]["alerts"]],
            ),
        )
        discussion["meeting"] = meeting
        note = stage("09-memory", "memory", "memory", discussion)
        write(
            STATE / "memory" / (folder.name + ".json"),
            dict(
                round=int(folder.name),
                question=project["question"],
                findings=findings,
                review=public(review),
                note=note,
                followup=meeting["next"],
            ),
        )
        stage("10-draft", "phd", "draft", discussion)
        decision = (
            "stop"
            if "stop" in (meeting["decision"], review["decision"])
            else (
                "revise"
                if "revise" in (meeting["decision"], review["decision"])
                else "complete"
            )
        )
        return publish(folder, decision)
    except Paused:
        status(state="paused", active={})
        return "paused"
    except Exception as exc:
        status(state="error", error=str(exc)[:350], active={})
        raise


def run(count, interval, **options):
    with wake.lease(STATE / "runner.lock"):
        for i in range(count):
            result = run_round(**options)
            print(result, flush=True)
            if result in ("paused", "stop"):
                break
            if i + 1 < count:
                import time

                for _ in range(interval):
                    if wake.PAUSE.exists():
                        return
                    time.sleep(1)
