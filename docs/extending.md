# 自定义领域和后端

## 先定义证据

新建空白课题，配置 `title`、`question`、`criteria` 和两条 `tracks`。可以把访谈编码规则、数学命题的反例要求或仿真评测标准写入 criteria。两条路径可以是两种方法，或一条主方法加一个独立复核。项目间的轮次、成员会话、暂停状态和消息库相互分开。

离线模板仅计算它们内置的指标。要换成任意研究问题，选用 Codex 或自己的命令适配器。Codex 使用本机登录。留空 model 使用本机默认模型，effort 可选 low、medium、high 和 xhigh，以模型实际支持为准。

## 可执行的适配器示例

```sh
python -m genesis_lab init workspaces/pairs
```

将源码中的 `examples/paired.py` 复制到新工作区根目录，把 `examples/pairs.csv` 复制进该工作区的 `materials/`。将配置中 [names] 之前的研究字段和后端设置替换为以下内容，保留成员表。

```toml
title = "配对观测"
question = "离群值会怎样改变典型变化量的估计？"
criteria = "两个分支必须使用完全相同的配对样本，逐行核查差值。"
tracks = ["报告变化均值", "报告变化中位数"]
backend = "command"
command = ["python", "{project}/paired.py"]
```

```sh
python -m genesis_lab -p workspaces/pairs run --live
```

样例数据对应均值 4、中位数 1。示例使用确定性程序，适合验证数据交接。实际接入模型、实验系统或文献库时，替换该程序即可。命令后端没有原生 Codex 会话，因此不提供自动 @ 分支和实时回传。

## 数据契约

调度器直接执行参数数组，不通过 shell 拼接命令。每次调用的当前目录是本轮阶段的独立工作目录。标准输入是一个 UTF-8 JSON 对象，标准输出只写一个符合 [report.json](../genesis_lab/report.json) 的对象。调试信息可写到标准错误。失败请返回非零退出码。

| 字段 | 约定 |
| --- | --- |
| version | 当前为 1 |
| project | 标题、问题、标准和两条路径 |
| phase | question、strategy、proposal、gate、helper、execute、review、challenge、response、meeting、memory 或 draft |
| role | user、strategy、phd、phdb、mentor、review、memory 或单次分身编号 |
| instruction | 当前阶段的目标 |
| inputs | 本步依赖的报告、已批准方案或指定提交物 |
| materials | 允许交付本阶段的文本材料，文件名映射到内容 |
| memory、previous_decisions | 仅在方案、立项和组会裁决中加入 |

填写 summary、evidence、limits、sources、decision、next、helpers 和 alerts。即使没有来源也应返回空数组。立项和审稿必须明确选择 approve、revise 或 stop。其他阶段可以填 record。两条研究路径同时执行，路线内部依次完成分身任务。max_helpers 默认每条路径 2 个，上限 8。

研究员可以将可公开的 UTF-8 提交物写入本阶段 `public/` 顶层。审稿器接收两份公开报告字段、提交物和允许使用的材料，不接收导师决策、分身聊天或长期记忆。单个提交目录也采用 60,000 字节预算。数值正确性、领域安全和引用质量需要独立核验。

## 运行产物

- `.genesis/rounds/0001/plan.json` 保留输入指纹和研究设置。原材料由研究者自行版本化。
- `receipts/` 记录阶段结果。成功提交过的阶段在恢复时跳过。中断后检查 `work/` 再决定是否重试，避免重复外部操作。
- `meeting.json` 汇总双方互问、回应和导师裁决。`report.md` 汇总本轮流程，`draft.md` 仅是待审阅的草稿。
- `.genesis/memory/` 保存研究卡片。检索对中英文词项排序，群聊不进检索库。
- `.genesis/chat/chat.sqlite3` 保存消息和每个角色的工作会话编号。新项目可直接更改成员名，已有项目请保持角色和署名稳定。
