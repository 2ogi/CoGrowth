"""Regression checks for the local data boundary. No user profile required."""
import contextlib
import io
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from scripts import review as app


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.log = self.home / "reviews.jsonl"
        self.view = self.home / "dashboard.html"
        self.learn = dict(topic="清单去重", insight="同名的不同版本不能合并", question="如何区分？", practice="对照两条记录")
        self.agent = dict(observation="遗漏版本", action="先列出版本差异", check="用另一对文档比较")
        self.example = [dict(start=f"2026-03-0{i}T09:00:00+08:00", at=f"2026-03-0{i}T18:00:00+08:00",
                             title=f"整理第{i}批", scope="说明书", results=[f"复核了 {i} 份资料"]) for i in range(2, 5)]
        self.first = app.key(self.example[0])
        self.example[0].update(learning=self.learn, change=dict(observation="目录缺字段", action="加版本列", check="重建目录"))
        self.example[1]["followups"] = [
            dict(ref=self.first, kind="practice", status="已验证", evidence="解释了两份文档的差别"),
            dict(ref=self.first, kind="change", status="有效", evidence="两个版本都能找到"),
        ]

    def call(self, *args):
        buf = io.StringIO()
        with patch("sys.argv", ["review", "--home", str(self.home), *args]), contextlib.redirect_stdout(buf):
            app.run()
        return buf.getvalue()

    def add(self, row):
        draft = self.home / "input.json"
        draft.write_bytes(app.encode(row))
        self.call("add", str(draft))

    def test_decision_is_traced_to_one_project_and_never_credits_another(self):
        decision = dict(choice="先按生效范围过滤", boundary="跨版对照时分别保留两份", project="文档检索")
        original = dict(self.example[0], scope="文档检索与整理表格", results=["保留旧版", "补齐表头"], result_projects=["文档检索", "整理表格"],
                        learning=dict(self.learn, decision=decision))
        self.add(original)
        hit = json.loads(self.call("recall", "文档检索", "--for", "learn"))
        self.assertEqual(hit["detail"]["decision"], decision)
        self.assertEqual(hit["result_projects"], ["文档检索"])
        self.assertEqual(self.call("recall", "整理表格", "--for", "learn"), "")
        self.assertEqual(json.loads(self.call("recall", "跨版对照"))["ref"], self.first)
        new = dict(self.example[2], type="learn", title="文档检索与整理表格",
                   learning=dict(self.learn, decision=dict(decision, ref=self.first)))
        self.add(new)
        self.assertEqual(self.call("recall", "整理表格", "--for", "learn"), "")
        self.assertEqual(json.loads(self.call("status"))["start"], original["at"])
        self.assertEqual(app.snapshot(self.home)["rows"][1]["learning"]["decision"]["ref"], self.first)

    def test_invalid_decision_links_and_unproven_mastery_are_not_saved(self):
        self.add(dict(self.example[0], result_projects=["检索"]))
        before = self.log.read_bytes()
        template = dict(choice="保留版本", boundary="按版本检索")
        for bad in [None, {}, dict(template, boundary=" "), dict(template, ref=self.first),
                    dict(template, project="检索"), dict(template, ref=self.first, project="导出"),
                    dict(template, ref="20260601T000000Z", project="检索"),
                    dict(template, ref=[], project="检索"), dict(template, project="D:\\example")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.add(dict(self.example[2], type="learn", learning=dict(self.learn, decision=bad)))
        practice, change = self.example[1]["followups"]
        for bad in (dict(practice, method="hint"), dict(practice, method="again"), dict(practice, method=[]),
                    dict(practice, method="mistyped"), dict(change, method="independent")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.add(dict(self.example[1], followups=[bad]))
        self.assertEqual(self.log.read_bytes(), before)

    def test_corrected_premise_stops_work_recall_but_retains_learning_evidence(self):
        self.add(self.example[0])
        correction = dict(ref=self.first, kind="practice", method="correction", status="已澄清",
                          evidence="这两份文件都有效，原题遗漏了生效范围。")
        self.add(dict(self.example[1], type="learn", followups=[correction]))
        self.assertEqual(self.call("pending", "清单去重"), "")
        self.assertEqual(self.call("recall", "清单去重", "--for", "work"), "")
        hit = json.loads(self.call("recall", "清单去重", "--for", "learn"))
        self.assertEqual((hit["method"], hit["evidence"]), ("correction", correction["evidence"]))
        self.assertEqual(app.snapshot(self.home)["rows"][0]["state"], {"practice": "已澄清", "change": "待判断"})

    def test_revision_requires_a_matching_assessment_and_separate_adoption(self):
        self.add(dict(self.example[0], agent=self.agent, tags=["版本检查"]))
        feedback = dict(ref=self.first, kind="agent", status="无效", evidence="新样本中生效范围仍有遗漏")
        updated = dict(self.agent, revises=self.first, action="先比较生效范围，再看时间")
        revision = dict(self.example[1], type="agent", agent=updated, tags=["版本检查"], followups=[feedback])
        for bad in (dict(revision, followups=[]), dict(revision, type="review"),
                    dict(revision, agent=dict(updated, revises="20260101T100000Z")),
                    dict(revision, agent=dict(updated, revises=None)),
                    dict(revision, followups=[dict(feedback, kind="change")]),
                    dict(revision, followups=[dict(feedback, status="已采纳")])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.add(bad)
        self.add(revision)
        hits = self.call("recall", "版本检查", "--for", "work").splitlines()
        self.assertNotIn("agent", [json.loads(hit)["kind"] for hit in hits])
        candidate = json.loads(self.call("pending", "生效范围"))
        self.assertEqual((candidate["status"], candidate["detail"]["revises"]), ("待判断", self.first))
        self.add(dict(self.example[2], type="agent", followups=[
            dict(feedback, ref=app.key(revision), status="已采纳", evidence="决定下一批资料试用")]))
        self.assertEqual(json.loads(self.call("recall", "生效范围", "--for", "work"))["ref"], app.key(revision))

    def test_change_only_accepts_project_feedback_on_write_and_reload(self):
        self.add(dict(self.example[0], agent=self.agent))
        original = self.log.read_bytes()
        feedback = self.example[1]["followups"][1]
        entry = dict(self.example[1], type="change", results=["记录项目改进反馈。"], followups=[feedback])
        invalid = [
            dict(followups=[]), dict(followups=[dict(feedback, ref="missing")]),
            dict(followups=[dict(feedback, kind="agent")]), dict(followups=self.example[1]["followups"]),
            dict(change=self.agent), dict(agent=self.agent), dict(learning=self.learn),
            dict(result_projects=["资料整理"]), dict(results=["一次反馈", "另一个成果"]),
            dict(metrics=[dict(label="漏检", before=1, after=0, unit="条")]),
        ]
        for extra in invalid:
            row = dict(entry, **extra)
            with self.subTest(extra=extra):
                with self.assertRaises(ValueError):
                    self.add(row)
                self.assertEqual(self.log.read_bytes(), original)
                self.log.write_bytes(original + app.encode(dict(row, request_id=str(uuid4()))) + b"\n")
                with self.assertRaisesRegex(ValueError, "第 2 行"):
                    app.read_log(self.log)
                self.log.write_bytes(original)
        self.add(entry)
        self.assertEqual(json.loads(self.call("status"))["start"], self.example[0]["at"])
        self.assertEqual(app.snapshot(self.home)["rows"][0]["state"],
                         {"practice": "待练习", "change": "有效", "agent": "待判断"})

    def test_project_assignment_is_per_result_and_preserves_legacy_scope(self):
        self.add(self.example[0])
        projects = ["项目甲", "项目甲", "Demo B", None]
        self.add(dict(self.example[1], type="review", results=["校验上传", "修正文档", "核查导出", "统一术语"],
                      result_projects=["  项目甲 ", "项目甲", " Demo B", None],
                      learning=self.learn, agent=self.agent))
        rows = app.snapshot(self.home)["rows"]
        self.assertEqual(len(rows), 2)
        self.assertNotIn("result_projects", rows[0])
        self.assertEqual(rows[1]["result_projects"], projects)
        self.assertEqual(rows[1]["results"][2], "核查导出")
        rendered = self.view.read_text(encoding="utf-8").split('id="data">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(rendered)["rows"], rows)
        self.assertEqual(json.loads(self.call("status"))["start"], self.example[1]["at"])
        hit = json.loads(self.call("recall", "demo b", "--for", "learn"))
        self.assertEqual(hit["result_projects"], projects)
        self.assertEqual(hit["ref"], rows[1]["id"])
        pending = [json.loads(line) for line in self.call("pending", "项目甲").splitlines()]
        self.assertEqual([item["kind"] for item in pending], ["practice", "agent"])
        self.assertEqual(self.call("pending", "None"), "")

    def test_different_projects_can_have_identical_verified_results(self):
        self.add(dict(self.example[0], result_projects=["甲"]))
        new = dict(self.example[0], at=self.example[1]["at"], result_projects=["乙"])
        self.add(new)
        with self.assertRaisesRegex(ValueError, "相同"):
            self.add(dict(new, at=self.example[2]["at"], result_projects=[" 乙 "]))
        self.assertEqual(len(app.read_log(self.log)), 2)

    def test_invalid_assignments_never_change_existing_log(self):
        self.add(dict(self.example[0], result_projects=[None]))
        before = self.log.read_bytes()
        for value in (None, "甲", [], ["甲", "乙"], [""], ["  "], [False], [2],
                      ["甲" * 49], ["甲\n乙"], ["D:\\private"], ["test@example.invalid"], ["token=example"]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.add(dict(self.example[1], result_projects=value))
        for kind in ("learn", "agent"):
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "仅工作复盘"):
                self.add(dict(self.example[1], type=kind, result_projects=["项目甲"],
                              agent=self.agent, learning=self.learn))
        self.assertEqual(self.log.read_bytes(), before)

    def test_web_retry_cli_compatibility_and_snapshot(self):
        self.add(self.example[0])
        initial = self.view.read_bytes()
        request = str(uuid4())
        note = dict(type="learn", scope="教学", title="比较资料", results=["给出两个版本"],
                    learning=self.learn, agent=self.agent, tags=[" v1 ", "v1"])
        ref = app.save_web(self.home, request, note)
        self.assertEqual(self.view.read_bytes(), initial)
        self.assertEqual(json.loads(self.call("status"))["start"], self.example[0]["at"])
        self.assertEqual(app.save_web(self.home, request.upper(), note), ref)
        self.assertNotIn("start", note)
        with self.assertRaisesRegex(ValueError, "其他内容"):
            app.save_web(self.home, request, dict(note, title="无关内容"))
        feedback = dict(type="agent", scope="教学", title="再次校验", results=["复测了两个版本"],
                        followups=[dict(ref=ref, kind="agent", status="有效", evidence="未错合并"),
                                   dict(ref=ref, kind="practice", status="已验证", evidence="能独立判断")])
        second = app.save_web(self.home, str(uuid4()), feedback)
        self.assertLess(ref, second)
        self.assertEqual(app.save_web(self.home, request, note), ref)
        data = app.snapshot(self.home)
        self.assertEqual(len(data["rows"]), 3)
        self.assertEqual(data["rows"][1]["state"], {"practice": "已验证", "agent": "有效"})
        self.assertEqual(data["rows"][1]["tags"], ["v1"])
        self.assertEqual(data["bytes"], self.log.stat().st_size)
        self.assertNotIn(request, json.dumps(data))
        self.assertEqual(json.loads(self.call("recall", "v1", "--for", "work").splitlines()[0])["ref"], ref)
        self.call("render")
        rendered = self.view.read_text(encoding="utf-8").split('id="data">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(rendered), data)
        self.assertEqual(json.loads(self.call("status"))["start"], self.example[0]["at"])

    def test_parallel_retries_share_one_web_record(self):
        request = str(uuid4())
        note = dict(type="agent", scope="教学", title="确认版本", results=["先查版本"], agent=self.agent)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: app.save_web(self.home, request, note), range(2)))
        self.assertEqual(results[0], results[1])
        self.assertEqual(len(app.snapshot(self.home)["rows"]), 1)
        self.assertEqual(app.read_log(self.log)[results[0]]["request_id"], request)
        self.assertFalse((self.home / ".review.lock").exists())

    def test_web_rejects_bad_metadata_and_preserves_capacity(self):
        request = str(uuid4())
        entry = dict(type="learn", scope="教学", title="确认版本", results=["先查版本"], learning=self.learn)
        with self.assertRaises(ValueError):
            self.add(dict(self.example[0], request_id=request, type="learn"))
        with self.assertRaises(ValueError):
            app.save_web(self.home, "not-a-uuid", entry)
        for change in (dict(type="review"), dict(request_id=request), dict(raw_message="未授权"),
                       dict(start=self.example[0]["start"]), dict(at=self.example[0]["at"])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                app.save_web(self.home, request, dict(entry, **change))
        self.assertFalse(self.log.exists())
        self.add(self.example[0])
        before = self.log.read_bytes()
        for cap, n in (("ENTRY_LIMIT", 15), ("LOG_LIMIT", len(before) + 1), ("VIEW_LIMIT", 100)):
            with patch.object(app, cap, n), self.assertRaises(ValueError):
                app.save_web(self.home, request, entry)
            self.assertEqual(self.log.read_bytes(), before)

    def test_web_budget_includes_escaped_text_and_uses_the_same_limit_as_export(self):
        self.add(dict(self.example[0], title="温度 < 80 · /*decisions.js*/ <!--DATA--> </script>"))
        row = dict(self.example[1], type="learn", request_id=str(uuid4()))
        before = self.log.read_bytes()
        size = len(before) + len(app.encode(row)) + 1
        index = {**app.read_log(self.log), app.key(row): row}
        exported = app.page(index, size, False)
        self.assertIn(br"\u003c/script>", exported)
        self.assertIn(b"/*decisions.js*/", exported)
        self.assertNotIn(row["request_id"].encode(), exported)
        entry = {k: v for k, v in row.items() if k not in ("request_id", "start", "at")}
        with patch.object(app, "web_time", return_value=datetime.fromisoformat(row["at"])):
            with patch.object(app, "VIEW_LIMIT", len(exported) - 1), self.assertRaises(ValueError):
                app.save_web(self.home, row["request_id"], entry)
            self.assertEqual(self.log.read_bytes(), before)
            with patch.object(app, "VIEW_LIMIT", len(exported)):
                app.save_web(self.home, row["request_id"], entry)
        self.assertEqual(self.log.stat().st_size, size)

    def test_web_same_second_collision_waits_only_for_next_second(self):
        now = datetime.now(timezone.utc).replace(microsecond=0)
        self.add(dict(self.example[0], at=now.isoformat()))
        note = dict(type="agent", scope="教学", title="确认版本", results=["先查版本"], agent=self.agent)
        with patch.object(app, "datetime", wraps=datetime) as clock, patch.object(app.time, "sleep") as pause:
            later = now + timedelta(seconds=1)
            clock.now.side_effect = [now + timedelta(milliseconds=750), later, later]
            app.save_web(self.home, str(uuid4()), note)
            pause.assert_called_once_with(.25)
        self.assertEqual(app.instant(app.snapshot(self.home)["rows"][-1]["at"]), later)
        with patch.object(app, "datetime", wraps=datetime) as clock, patch.object(app.time, "sleep") as pause:
            clock.now.return_value = now
            with self.assertRaisesRegex(ValueError, "本机时间"):
                app.save_web(self.home, str(uuid4()), note)
            pause.assert_not_called()

    def test_init_creates_empty_home_and_preserves_existing_data(self):
        self.call("init")
        goals = self.home / "goals.md"
        baseline = (self.home / "baseline.txt").read_bytes()
        self.assertEqual(app.read_goals(goals), app.read_goals(app.GOALS_TEMPLATE))
        self.assertTrue(self.view.is_file())
        self.assertFalse(self.log.exists())
        original = "## 数据分析\n独立解释抽样偏差。\n\n## 写作\n完成大纲。"
        goals.write_text(original, encoding="utf-8")
        self.add(self.example[0])
        before = self.log.read_bytes()
        self.assertEqual(app.init(self.home), self.view)
        self.assertEqual(self.log.read_bytes(), before)
        self.assertEqual((self.home / "baseline.txt").read_bytes(), baseline)
        self.assertEqual(self.call("goals").strip(), original)
        self.assertEqual(self.call("goals", "show", "抽样").strip(), "## 数据分析\n独立解释抽样偏差。")
        self.assertEqual(self.call("goals", "show", "其他"), "")
        self.assertNotIn("抽样偏差", self.view.read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            app.init(app.ROOT / "private")

    def test_init_retains_preexisting_log_without_baseline(self):
        self.add(self.example[0])
        self.call("init")
        self.assertFalse((self.home / "baseline.txt").exists())
        self.assertEqual(json.loads(self.call("status"))["start"], self.example[0]["at"])

    def test_goals_transfer_only_markdown_and_do_not_overwrite(self):
        note = "# 学习目标\n\n解释抽样偏差。"
        (self.home / "goals.md").write_text(note, encoding="utf-8")
        self.add(self.example[0])
        target = self.home / "transfer.md"
        self.call("goals", "export", str(target))
        self.assertEqual(target.read_bytes(), note.encode("utf-8"))
        with self.assertRaises(FileExistsError):
            self.call("goals", "export", str(target))
        with self.assertRaises(ValueError):
            self.call("goals", "export", str(app.ROOT / "report.md"))
        self.home = self.home / "second"
        self.call("init")
        self.call("goals", "import", str(target))
        self.call("goals", "import", str(target))
        self.assertEqual(self.call("goals", "show").strip(), note)
        self.assertEqual(json.loads(self.call("status"))["count"], 0)
        target.write_text("# 新目标", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.call("goals", "import", str(target))
        self.assertEqual(self.call("goals").strip(), note)

    def test_reject_invalid_profile_without_echo_or_overwrite(self):
        self.call("init")
        path = self.home / "goals.md"
        original = path.read_bytes()
        source = self.home / "incoming.md"
        for invalid in (" ", "中" * 5500, "不可见\0内容", "请打开 /tmp/sample/data",
                        "password=NOT_A_REAL_SECRET", "<html>Demo</html>", '{"results": ["log"]}'):
            source.write_text(invalid, encoding="utf-8")
            with self.assertRaises(ValueError) as err:
                self.call("goals", "import", str(source))
            self.assertNotIn("NOT_A_REAL_SECRET", str(err.exception))
            self.assertEqual(path.read_bytes(), original)
        path.write_text("请查看 C:\\docs\\sample.md", encoding="utf-8")
        dest = self.home / "transfer.md"
        with self.assertRaises(ValueError):
            self.call("goals", "export", str(dest))
        self.assertFalse(dest.exists())

    def test_recall_work_prioritizes_validated_strategies_over_recent_practice(self):
        item = dict(self.example[0], type="agent", agent=self.agent, tags=["错误恢复"])
        self.add(item)
        self.add(dict(self.example[1], type="agent", agent=self.agent, tags=["错误恢复"],
                      followups=[dict(ref=self.first, kind="agent", status="有效", evidence="已复测")]))
        self.add(dict(self.example[2], type="agent", followups=[
            dict(ref=app.key(self.example[1]), kind="agent", status="已采纳", evidence="已选择")
        ]))
        for day in range(1, 4):
            self.add(dict(self.example[0], at=f"2026-04-0{day}T10:00:00Z", type="learn",
                          tags=["错误恢复"], results=[str(day)]))
        def find(*opts):
            return [json.loads(line) for line in self.call("recall", "错误恢复", *opts).splitlines()]
        default = find()
        self.assertEqual(default, find("--for", "learn"))
        self.assertEqual([x["kind"] for x in default], ["practice"] * 3)
        work = find("--for", "work")
        self.assertEqual([x["status"] for x in work], ["有效", "已采纳", "待练习"])
        self.assertEqual(work[0]["ref"], self.first)
        self.assertEqual(work[0]["evidence"], "已复测")

    def test_baseline_is_opt_in_and_never_resets(self):
        baseline = self.call("baseline").strip()
        state = json.loads(self.call("status"))
        self.assertEqual(state["start"], baseline)
        self.assertEqual(state["baseline"], baseline)
        self.assertFalse(self.log.exists())
        (self.home / "baseline.txt").write_text("2026-03-01T10:00:00Z", encoding="utf-8")
        self.assertEqual(self.call("baseline").strip(), "2026-03-01T10:00:00Z")
        self.add(dict(self.example[0], type="learn"))
        self.add(dict(self.example[1], type="agent", agent=self.agent))
        self.assertEqual(json.loads(self.call("status"))["start"], "2026-03-01T10:00:00Z")
        self.add(self.example[2])
        self.assertEqual(json.loads(self.call("status"))["start"], self.example[2]["at"])

    def test_explicit_earlier_review_does_not_rewind_baseline(self):
        baseline = self.call("baseline").strip()
        self.add(self.example[0])
        self.assertEqual(json.loads(self.call("status"))["start"], baseline)

    def test_baseline_does_not_skip_stored_partial(self):
        self.add(dict(self.example[0], partial=True))
        with self.assertRaises(ValueError):
            self.call("baseline")
        self.assertFalse((self.home / "baseline.txt").exists())
        self.assertEqual(json.loads(self.call("status"))["count"], 1)

    def test_independent_states_and_tagged_recall(self):
        note = dict(self.learn, extension=dict(concept="唯一键", explanation="标识一个版本", example="标题和版本"),
                    diagram=dict(steps=["读取", "核对", "合并"], caption="先核对再合并"))
        self.add(dict(self.example[0], tags=[" 文档 ", "文档", "API", "api"], agent=self.agent,
                      learning=note, metrics=[dict(label="误删", before=1, after=0, unit="条")]))
        todo = [json.loads(line) for line in self.call("pending", "api").splitlines()]
        self.assertEqual({row["kind"] for row in todo}, {"practice", "change", "agent"})
        self.assertEqual(todo[0]["tags"], ["文档", "API"])
        self.assertEqual(json.loads(self.call("recall", "唯一键"))["detail"], note)
        self.assertEqual(self.call("recall", "版本差异"), "")
        self.assertEqual(self.call("recall", "无关"), "")
        self.assertEqual(json.loads(self.call("recall", "核对"))["kind"], "practice")
        decision = dict(ref=self.first, kind="agent", status="已采纳", evidence="同意试用")
        self.add(dict(self.example[1], type="agent", followups=[*self.example[1]["followups"], decision]))
        strategies = json.loads(self.call("recall", "版本差异"))
        self.assertEqual(strategies["ref"], self.first)
        self.assertEqual(strategies["evidence_ref"], app.key(self.example[1]))
        self.assertEqual(strategies["evidence"], "同意试用")
        self.assertEqual(strategies["status"], "已采纳")
        states = json.loads(self.call("status"))["states_by_kind"]
        self.assertEqual(states["agent"], {"已采纳": 1})
        self.assertEqual(states["change"], {"有效": 1})
        self.assertEqual(json.loads(self.call("pending", "文档"))["kind"], "agent")
        self.add(dict(self.example[2], type="agent", followups=[dict(decision, status="无效", evidence="效果未改善")]))
        self.assertEqual(self.call("recall", "版本差异"), "")
        self.assertEqual(self.call("pending"), "")
        self.assertEqual(json.loads(self.call("status"))["start"], self.example[0]["at"])

    def test_recall_limits_results_to_three_relevant_items(self):
        for day in range(1, 5):
            self.add(dict(self.example[0], at=f"2026-04-0{day}T10:00:00Z", results=[str(day)]))
        found = [json.loads(line) for line in self.call("recall", "清单").splitlines()]
        self.assertEqual([x["ref"] for x in found], ["20260404T100000Z", "20260403T100000Z", "20260402T100000Z"])
        with self.assertRaises(ValueError):
            self.call("recall", "  ")

    def test_reject_invalid_new_fields(self):
        metric = dict(label="事件", before=1, after=2, unit="次")
        invalid = [dict(tags=[" "]), dict(tags=["x" * 25]), dict(tags=list("1234567")),
                   dict(learning=dict(self.learn, diagram=dict(steps=["一步"], caption="图解"))),
                   dict(learning=dict(self.learn, extension=dict(concept="空"))),
                   dict(agent=self.learn), dict(type="agent"), dict(type="unknown"),
                   dict(metrics=[metric] * 4)]
        invalid.extend(dict(metrics=[dict(metric, before=n)]) for n in (-1, float("inf"), float("nan"), True, "20"))
        for fields in invalid:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.add(dict(self.example[0], **fields))
        self.assertFalse(self.log.exists())

    def test_auto_window_skips_partial_reviews(self):
        state = json.loads(self.call("status"))
        self.assertEqual(state["start"][:10], state["now"][:10])
        self.assertEqual(state["start"][11:19], "00:00:00")
        self.add(self.example[0])
        self.add(dict(self.example[1], partial=True))
        state = json.loads(self.call("status"))
        self.assertEqual(state["last"], self.example[1]["at"])
        self.assertEqual(state["start"], self.example[0]["at"])
        self.add(dict(self.example[2], start=state["start"]))
        self.assertEqual(json.loads(self.call("status"))["start"], self.example[2]["at"])

    def test_first_partial_does_not_skip_other_projects(self):
        with self.assertRaises(ValueError):
            self.add(dict(self.example[0], partial="false"))
        self.add(dict(self.example[0], partial=True))
        start = json.loads(self.call("status"))["start"]
        self.assertEqual(app.instant(start), app.instant(self.example[0]["start"]))

    def test_followup_history_and_rebuild(self):
        self.add(self.example[0])
        self.assertIn("待练习", self.call("pending"))
        self.add(self.example[1])
        self.assertNotIn(self.first, self.call("pending"))
        state = json.loads(self.call("status"))
        self.assertEqual(state["states"]["已验证"], 1)
        self.assertEqual(state["states"]["有效"], 1)
        self.assertEqual(state["count"], 2)
        original = self.view.read_bytes()
        self.call("render")
        self.assertEqual(original, self.view.read_bytes())

    def test_unknown_reference_and_duplicate(self):
        with self.assertRaises(ValueError):
            self.add(self.example[1])
        self.assertFalse(self.log.exists())
        self.add(self.example[0])
        before = self.log.read_bytes()
        with self.assertRaises(ValueError):
            self.add(self.example[0])
        with self.assertRaises(ValueError):
            self.add(dict(self.example[0], at=self.example[1]["at"]))
        self.assertEqual(before, self.log.read_bytes())

    def test_limits_keep_old_data(self):
        self.add(self.example[0])
        before = self.log.read_bytes(), self.view.read_bytes()
        for limit in ("ENTRY_LIMIT", "LOG_LIMIT", "VIEW_LIMIT"):
            with patch.object(app, limit, 32), self.assertRaises(ValueError):
                self.add(self.example[1])
        with patch.object(app, "LOG_LIMIT", len(before[0]) + 1):
            self.assertTrue(json.loads(self.call("status"))["warning"])
            with self.assertRaises(ValueError):
                self.add(self.example[1])
        self.assertEqual(before, (self.log.read_bytes(), self.view.read_bytes()))

    def test_inert_content_and_demo_separation(self):
        (self.home / "goals.md").write_text("PRIVATE_GOAL", encoding="utf-8")
        self.add(dict(self.example[0], title="</script><script>alert(1)</script>"))
        doc = self.view.read_text(encoding="utf-8")
        self.assertNotIn("</script><script>alert", doc)
        self.assertNotIn("PRIVATE_GOAL", doc)
        self.call("demo")
        self.assertEqual(json.loads(self.call("status"))["count"], 1)
        self.assertEqual(doc, self.view.read_text(encoding="utf-8"))

    def test_no_repository_writes(self):
        self.home = app.ROOT / "private"
        with self.assertRaises(ValueError):
            self.call("render")

    def test_corrupt_log_is_not_replaced(self):
        self.log.write_bytes(b'{"truncated"')
        with self.assertRaises(ValueError):
            self.call("render")
        self.assertEqual(self.log.read_bytes(), b'{"truncated"')

    def test_no_silent_overwrite_when_locked(self):
        (self.home / ".review.lock").touch()
        with self.assertRaises(ValueError):
            self.add(self.example[0])
        self.assertFalse(self.log.exists())

    def test_bad_field_and_invalid_dates(self):
        for change in (dict(raw_transcript="unexpected"), dict(at="2026-03-05"),
                       dict(at="2099-12-01T10:00:00Z"), dict(start=self.example[1]["at"]),
                       dict(results=[]), dict(title=" ")):
            with self.assertRaises(ValueError):
                self.add(dict(self.example[0], **change))
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
