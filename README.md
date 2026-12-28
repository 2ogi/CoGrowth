# CoGrowth · 人与 Agent 的双向成长

> **Grow with your AI, while your AI learns to grow with you.**
>
> 与你的 AI 一起成长，也让 AI 学会如何帮助你成长。

CoGrowth 探索有人参与的 **RSI（Recursive Self-Improvement，递归自我改进）**。人在实践中学会独立判断，Agent 根据工作反馈调整策略，进一步改进自己提出、筛选和验证策略的方法。复盘是收集反馈的一个入口。

例如，修完一个缺陷后，测试全部通过，却没证明旧代码真的会失败。第一轮让 Agent 在旧代码上复现，再验证修复。下一轮追问它为什么选中了一个区分不了新旧行为的测试，换一批缺陷检验新的选例规则。

**试用版**　可以在同一个页面做互动实验、追问 Codex、确认保存学习卡、记录独立练习，试用或撤回教学策略。递归改进的实际效果仍需多轮验证。查看[反馈回路与验收方法](docs/requirements.md#rsi)。

[V0.2 与 V0.3 规划及风险应对](docs/improvements.md)涵盖持续更新的本地工作台和自适应技术导师。

## 快速体验

需要 Python 3.10+ 和浏览器。程序只使用 Python 标准库。用下面的命令克隆到与 Skill 同名的文件夹。

```sh
git clone https://github.com/2ogi/CoGrowth.git growth-review
cd growth-review
python -X utf8 scripts/serve.py --open
```

先试首页的**功率三角形**或 **Top-K 检索实验**。预测结果后拖动参数，看图解释变化。无需模型或账号。点击“存为学习卡”只会打开草稿，确认后才记入私人档案。关闭时点击页脚“停止工作台”。

想先看看积累一段时间的效果，可运行 `python -X utf8 scripts/review.py demo` 并打开输出的 `demo.html`。15 条虚构记录演示主题筛选、图解、指标对比和策略跟进，不进入学习日志。

## 使用自己的学习目标与 Codex

点击 **问 Codex → 学习目标**，填写你想解决的实际问题。服务启动时会补齐空档案。也可以直接编辑私人目录中的 `goals.md`。

网页问答沿用你的 [Codex CLI](https://developers.openai.com/codex/cli/) 模型和服务商配置，支持自定义 API 与标准登录。发送问题时，当前问题、已保存的学习目标和本页最近两轮问答会交给 CLI，可能产生费用。密钥留在你的 CLI 配置中。问答不会自动记档。

**离线浏览**　点击页脚“导出离线看板”，或运行 `python -X utf8 scripts/review.py render`。离线文件是生成时的快照。换机时可以只迁移目标 Markdown，不转移登录信息。

[私人目标与迁移](docs/profiles.md) · [本机问答与排错](docs/codex.md)

## 在 Codex 项目中使用 Skill

在 Codex 打开项目，发送下列任意一句。项目入口见 [AGENTS.md](AGENTS.md)，跨项目可以要求 Agent 读取本仓库的 [SKILL.md](SKILL.md)。宿主已经发现此 Skill 时可使用 `$growth-review`。克隆不会自动修改全局设置。

| 你说 | Agent 做什么 |
| --- | --- |
| 跑一轮 RSI，用这次修复检验回归测试的选例方法 | 查找已有策略，围绕一个漏检案例试验，给出证据和下一轮验证方法 |
| 用上次的经验，帮我检查这份方案 | 优先找已验证的策略，核对适用条件 |
| 这次边做边教 | 仅用当前信息给一个提示，不开启额外查询。说“先交付”停止教学 |
| 学点新知识 | 结合目标讲一个新概念，配图解和可选练习 |
| 改进 Agent | 提出一项策略，设计能检验效果的对照 |
| 收工复盘 | 汇总起点或上次完整复盘以来的工作对话，提炼知识和改进建议 |
| 查看成长总览 | 查看练习、策略和项目建议各自的最新状态 |

第一次使用时，在看板的 **开始行动 → 跑一轮 RSI** 中复制指令，发到正在处理任务的 Codex 会话。Agent 从当前任务提出一个候选策略，你决定是否试用。没有可比结果时先保留为待验证，之后在同类任务中说“跑一轮 RSI，继续验证上次的选例方法”。

工作复盘由用户手动发起，跨项目读取取决于宿主提供的历史访问能力。网页能跟进练习和策略，跨项目复盘和任务对照试验仍在加载了 Skill 的工作会话中进行。

## 存储与隐私

默认使用仓库外同级的 `<仓库目录名>-local/`。需要切换档案时，让脚本和 Skill 使用相同的 `--home` 目录。

- `goals.md` 存放个人目标，`baseline.txt` 记录起点，`reviews.jsonl` 保存脱敏摘要与验证证据。
- `dashboard.html` 包含全部摘要，按私人文件处理，可从日志重建。
- 所有本地档案都是明文。请勿写入密钥、账号凭据、内部路径或客户数据。

## 开发与验证

```sh
python -B -X utf8 -m unittest discover -s tests -v
```

测试使用虚构材料与临时目录，不发起真实模型请求。

[设计与验收](docs/requirements.md) · [问题与改进记录](docs/improvements.md) · [记录格式与命令](references/record.md)
