# CoGrowth · 双向成长

在真实工作中掌握一个判断，让 Agent 试一种更好的协作方法。下一次做相似任务时，分别验证人的理解和策略的效果。

**个人学习** · **Agent 进化** · **项目改进** · **按需复盘**

## 快速体验

需要 Python 3.10+ 和浏览器。程序只使用 Python 标准库。用下面的命令克隆到与 Skill 同名的文件夹。

```sh
git clone https://github.com/2ogi/CoGrowth.git growth-review
cd growth-review
python -X utf8 scripts/review.py demo
```

打开输出的 `demo.html`。15 条虚构记录展示了主题筛选、练习、知识图解、指标对比和策略跟进。演示不会进入个人档案。

## 使用自己的学习目标与 Codex

```sh
python -X utf8 scripts/review.py init
python -X utf8 scripts/serve.py
```

在浏览器打开终端打印的本机地址。点击 **问 Codex → 学习目标**，填写你想解决的实际问题。也可以直接编辑初始化时输出的 `goals.md`。

本机问答需要用自己的 [Codex CLI](https://developers.openai.com/codex/cli/) 登录。运行 `codex login status` 检查状态，未登录时运行 `codex login`。仅提问时才调用 CLI，会消耗所用账号的额度。仓库不包含账号配置。没有 CLI 也可以管理目标和浏览看板。

**不启用服务时**，直接打开初始化生成的 `dashboard.html` 即可离线浏览。导出个人目标时只带走 Markdown 文件，无需转移 Codex 登录信息。

[私人目标与迁移](docs/profiles.md) · [本机问答与排错](docs/codex.md)

## 在 Codex 项目中使用 Skill

在 Codex 打开项目，发送下列任意一句。项目入口见 [AGENTS.md](AGENTS.md)，跨项目可以要求 Agent 读取本仓库的 [SKILL.md](SKILL.md)。宿主已经发现此 Skill 时可使用 `$growth-review`。克隆不会自动修改全局设置。

| 你说 | Agent 做什么 |
| --- | --- |
| 用上次的经验，帮我检查这份方案 | 优先找已验证的策略，核对适用条件 |
| 学点新知识 | 结合目标讲一个新概念，配图解和可选练习 |
| 改进 Agent | 提出一项策略，设计能检验效果的对照 |
| 收工复盘 | 汇总起点或上次完整复盘以来的工作对话，提炼知识和改进建议 |
| 查看成长总览 | 查看练习、策略和项目建议各自的最新状态 |

工作复盘由用户手动发起，跨项目读取取决于宿主提供的历史访问能力。本机网页对话只用于教学，不替代宿主的历史读取和记录功能。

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
