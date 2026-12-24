"""Reproducible examples. All offline analyses are computations or fixed workflow checks."""

import math
import random
import re
import statistics

from .settings import write


def measure(example, index, materials):
    if example == "forecast":
        # Paired noise draws across conditions, independent trajectories across seeds.
        sigma = (0.05, 1.0)[index]
        rows = []
        for seed in range(20):
            rng = random.Random(seed)
            y = [math.sin(t / 6) + rng.gauss(0, sigma) for t in range(120)]
            last = statistics.mean(abs(y[t] - y[t - 1]) for t in range(3, len(y)))
            avg = statistics.mean(
                abs(y[t] - statistics.mean(y[t - 3 : t])) for t in range(3, len(y))
            )
            rows.append({"seed": seed, "last_mae": last, "mean3_mae": avg})
        a, b = (
            statistics.mean(row[k] for row in rows) for k in ("last_mae", "mean3_mae")
        )
        return (
            f"噪声 σ={sigma}，沿用上期 MAE {a:.4f}，三期均值 MAE {b:.4f}，后者差值 {b - a:+.4f}",
            rows,
        )
    filename = ("letters.txt", "minutes.txt")[index]
    words = re.findall("[A-Za-z]+", materials[filename].lower())
    pronouns = "i me my mine myself we us our ours ourselves".split()
    if not words:
        raise ValueError("No English words in " + filename)
    counts = {w: words.count(w) for w in pronouns}
    n = sum(counts.values())
    return (
        f"{filename} 第一人称 {n}/{len(words)}，每千词 {1000 * n / len(words):.2f} 次",
        {"counts": counts, "words": len(words)},
    )


def evaluate(p, folder, example):
    project = p["project"]
    phase = p["phase"]
    a = p["role"] == "phd"
    limit = (
        "仅在合成周期信号上测试，未覆盖真实序列。"
        if example == "forecast"
        else "两段虚构短文均未抽样，无法推断体裁差异。"
    )
    result = dict(
        summary="",
        evidence=[],
        limits=[limit],
        sources=[],
        decision="record",
        next="",
        helpers=[],
        alerts=[],
    )
    data = p["inputs"]
    labels = {
        "question": "先定义比较单位，哪些观察可以推翻预期？",
        "strategy": project["criteria"],
        "proposal": project["tracks"][0 if a else 1],
        "gate": "两条路径均有明确输入和可重算指标，准予离线计算。",
        "helper": "已核对本阶段的输入与比较单位。",
        "review": "独立复算两条路径。示例没有进行在线文献检索，创新性未评估。",
        "challenge": (
            "换一组随机种子还会同向吗？"
            if example == "forecast"
            else "文本长度和体裁能否分开比较？"
        ),
        "response": (
            "各组使用相同的 20 个种子，外部数据尚未测试。"
            if example == "forecast"
            else "已按词数归一化，但仍需更多独立文本。"
        ),
        "meeting": "保留两条路径的差异与反例，下一轮需要扩大输入范围。",
        "memory": "记录指标、比较条件和范围限制，后续结果需要在相同条件下比较。",
        "draft": "可复算的描述性结果。结论仅限本次输入。",
    }
    if phase == "execute":
        text, raw = measure(example, 0 if a else 1, p["materials"])
        write(folder / "measurements.json", raw)
        result.update(summary=text, evidence=[text], sources=["measurements.json"])
    else:
        result["summary"] = labels[phase]
    if phase == "gate":
        result["decision"] = "approve"
    if phase == "proposal":
        result["helpers"] = ["检查输入是否足以重算指标"]
    if phase in ("memory", "draft", "meeting", "review"):
        result["evidence"] = [x["summary"] for x in data["findings"]]
        result["next"] = "增加独立数据，再判断能否推广。"
    if phase == "review":
        replay = [measure(example, i, p["materials"])[0] for i in (0, 1)]
        ok = result["evidence"] == replay
        result["decision"] = "approve" if ok else "revise"
        result["summary"] += " 两项数值均一致。" if ok else " 复算不一致。"
        if not ok:
            result["alerts"] = ["复算不一致"]
    return result
