# 私人学习目标

在仓库目录运行 `python -X utf8 scripts/review.py init`。输出第一行是私人 `goals.md` 的位置，第二行是离线看板。空档案从当前时刻开始。重复初始化保留已有目标、起点和历史记录。

默认使用仓库外同级的 `growth-review-local/`。需要区分工作和个人目标时，可在子命令前加 `--home <私人目录>`，并让 Agent 沿用这个目录。示例模板见 [goals.example.md](../examples/goals.example.md)。

## 按主题组织

编辑私人 `goals.md`，每个方向用 Markdown 二级标题。写清希望独立做什么、容易出错的地方，以及怎样验证进步。文件使用 UTF-8，非空，最多 16 KiB。

```markdown
## 数据分析

我想独立判断两份报告能不能直接比较。
请先展示一个样本分布不同的反例，再让我解释该如何重测。
```

使用 `goals show 数据分析` 仅查看相关章节。匹配标题和正文，旧版没有二级标题的文件按空行分段。`goals` 查看全文。目标只提供学习方向，不代表掌握程度。

## 换一台机器

1. 在原机器运行 `python -X utf8 scripts/review.py goals export ../my-goals.md`。使用仓库外尚不存在的文件名。
2. 查看这份 Markdown，确认只有学习目标。只转移这一份文件。导出会拦截常见的凭据、路径、日志或网页片段，不能识别所有敏感内容。
3. 在新机器初始化，然后运行 `python -X utf8 scripts/review.py goals import ../my-goals.md`。导入只写目标文件，不迁移日志、起点和看板。

已有自定义目标时，导入不会覆盖。可手动合并，或选择新的 `--home` 单独使用。

## 在任务中找回经验

`recall 错误恢复 --for work` 优先返回有效的 Agent 策略，其次是已采纳但尚待复测的策略，再补相关练习。`--for learn` 只看知识与练习。不带用途时保持按记录时间倒序。每次最多三项。
