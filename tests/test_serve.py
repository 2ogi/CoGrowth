"""Loopback integration tests use a private temporary directory and no model calls."""
import http.client
import json
import re
import subprocess
import tempfile
import threading
import unittest
from contextlib import closing
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from scripts import review, serve


class LocalInterfaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        review.init(self.home)
        self.server = serve.LocalServer(self.home)
        worker = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02})
        worker.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)
        self.key = self.open_page()
        self.card = dict(topic="去重", insight="同名文件可能面向不同读者。", question="标题相同怎么判断？",
                         practice="用另一对资料验证。", tags=["溯源"], steps=["对照版本", "核查对象"])
        self.strategy = dict(observation="遗漏了适用对象。", action="先列出适用条件。", check="用新样本复测。")

    def request(self, path, body=None, headers=None, *, with_etag=False):
        with closing(http.client.HTTPConnection(self.server.host, timeout=5)) as conn:
            h = {"X-CoGrowth-Session": getattr(self, "key", ""), "Origin": self.server.origin,
                 "Content-Type": "application/json"}
            h.update(headers or {})
            conn.request("GET" if body is None else "POST", path,
                         None if body is None else review.encode(body), h)
            response = conn.getresponse()
            data = response.read()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            if data and response.getheader("Content-Type").startswith("application/json"):
                data = json.loads(data)
            if with_etag:
                return response.status, data, response.getheader("ETag")
            return response.status, data

    def save(self, kind, draft):
        body = {"request_id": str(uuid4()), "kind": kind, "draft": draft}
        status, response = self.request("/api/records", body)
        self.assertEqual(status, 200, response)
        return response["ref"]

    def open_page(self):
        status, html = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b"connect-src 'self'", html)
        return re.search(rb'<meta name="cogrowth-session" content="([^"]+)">', html)[1].decode()

    def test_profile_roundtrip_and_offline_separation(self):
        profile = {"goals": "## 小练习\n独立举出一个反例。"}
        self.assertEqual(self.request("/api/profile", profile), (200, {"ok": True}))
        self.assertEqual(self.request("/api/profile")[1]["goals"], profile["goals"])
        self.assertEqual(self.request("/api/profile", {"goals": " "})[0], 400)
        self.assertEqual(self.request("/api/profile", {"goals": "例" * 6000})[0], 400)
        self.assertEqual(review.read_goals(self.home / "goals.md"), profile["goals"])
        self.assertNotIn(profile["goals"].encode(), self.request("/")[1])
        self.assertNotIn(b'<meta name="cogrowth-session"', (self.home / "dashboard.html").read_bytes())

    def test_local_scope(self):
        self.assertEqual(self.request("/goals.md")[0], 404)
        for header in ({"Host": "example.org"}, {"Origin": "https://example.org"},
                       {"X-CoGrowth-Session": ""}):
            self.assertEqual(self.request("/api/profile", headers=header)[0], 403)

    def test_two_turn_window_isolated_per_page(self):
        contexts = []

        def respond(question, goals, history):
            contexts.append([pair["question"] for pair in history])
            return "教学回复"

        with patch.object(serve, "codex_answer", respond):
            for q in ["甲", "乙", "丙", "丁"]:
                self.assertEqual(self.request("/api/ask", {"question": q}), (200, {"answer": "教学回复"}))
            self.key = self.open_page()
            self.request("/api/ask", {"question": "新对话"})
        self.assertEqual(contexts, [[], ["甲"], ["甲", "乙"], ["乙", "丙"], []])
        self.assertFalse((self.home / "reviews.jsonl").exists())

    def test_structured_answer_requires_explicit_save_and_refreshes_records(self):
        status, empty, original = self.request("/api/records", with_etag=True)
        self.assertEqual((status, empty["rows"]), (200, []))
        self.assertTrue(original)
        raw = json.dumps(dict(self.card, answer="先核对读者。"))
        with patch.object(serve, "codex_answer", return_value=raw):
            status, reply = self.request("/api/ask", {"question": "两份同名资料怎么办？"})
        self.assertEqual((status, reply), (200, {"answer": "先核对读者。", "draft": self.card}))
        self.assertFalse((self.home / "reviews.jsonl").exists())
        self.assertEqual(self.request("/api/records", headers={"If-None-Match": original}), (304, b""))

        payload = dict(request_id=str(uuid4()), kind="learn", draft=reply["draft"])
        status, saved = self.request("/api/records", payload)
        self.assertEqual(status, 200, saved)
        self.assertEqual(self.request("/api/records", payload), (status, saved))
        changed = dict(payload, draft=dict(self.card, topic="另一个主题"))
        self.assertEqual(self.request("/api/records", changed)[0], 400)
        status, data, updated = self.request("/api/records", headers={"If-None-Match": original}, with_etag=True)
        self.assertEqual(status, 200)
        self.assertTrue(updated)
        self.assertNotEqual(updated, original)
        self.assertEqual(self.request("/api/records", headers={"If-None-Match": updated}, with_etag=True),
                         (304, b"", updated))
        self.assertEqual(len(data["rows"]), 1)
        record = data["rows"][0]
        self.assertEqual(record["id"], saved["ref"])
        self.assertEqual(record["learning"]["diagram"]["steps"], self.card["steps"])
        self.assertNotIn("先核对读者。", json.dumps(data, ensure_ascii=False))
        self.assertNotIn("两份同名资料怎么办？", json.dumps(data, ensure_ascii=False))
        code, offline = self.request("/api/export")
        self.assertEqual(code, 200)
        self.assertIn(saved["ref"].encode(), offline)
        self.assertIn(self.card["insight"].encode(), offline)
        self.assertNotIn(b'<meta name="cogrowth-session"', offline)
        self.assertNotIn(self.key.encode(), offline)
        self.assertNotIn(payload["request_id"].encode(), offline)
        self.assertEqual(self.request("/api/export", headers={"X-CoGrowth-Session": ""})[0], 403)
        self.assertEqual(self.request("/api/export", {})[0], 405)

    def test_first_sync_reuses_loaded_page_and_observes_later_writes(self):
        first = self.save("learn", self.card)
        status, page = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(first.encode(), page)
        etag = re.search(rb"""<meta name="records-etag" content='([^']+)'>""", page)[1].decode()
        with patch.object(review, "snapshot", side_effect=AssertionError("无需重读日志")):
            self.assertEqual(self.request("/api/records", headers={"If-None-Match": etag}), (304, b""))
        self.save("practice", dict(ref=first, status="再练习", evidence="需核对版本"))
        code, records = self.request("/api/records", headers={"If-None-Match": etag})
        self.assertEqual((code, records["rows"][0]["state"]["practice"]), (200, "再练习"))
        self.assertNotIn(b'<meta name="records-etag"', self.request("/api/export")[1])

    def test_decision_question_is_opt_in_and_cannot_invent_a_project_link(self):
        raw = dict(self.card, answer="试一下另一份手册。", choice="按型号和版本选资料", boundary="跨型号对照要保留多份")
        with patch.object(serve, "codex_answer", return_value=json.dumps(raw)) as ask:
            self.assertEqual(self.request("/api/ask", dict(question="测试", mode="other"))[0], 400)
            ask.assert_not_called()
            status, reply = self.request("/api/ask", dict(question="如何去重？", mode="decision"))
            self.assertEqual(status, 200)
            self.assertTrue(ask.call_args.kwargs["decision"])
            ask.assert_called_once()
        self.assertFalse((self.home / "reviews.jsonl").exists())
        self.assertEqual(set(serve.answer_schema(decision=True)["required"]), set(raw))
        self.assertNotIn("choice", serve.answer_schema()["required"])
        card = reply["draft"]
        self.assertEqual(card["decision"], {"choice": raw["choice"], "boundary": raw["boundary"]})
        bad = dict(raw, decision={"project": "未选择的项目", "ref": "20260304T000000Z"})
        self.assertNotIn("draft", serve.parse_response(json.dumps(bad), decision=True))
        self.assertNotIn("draft", serve.parse_response(json.dumps(dict(raw, boundary="")), decision=True))
        self.assertNotIn("draft", serve.parse_response(json.dumps(raw)))
        ref = self.save("learn", card)
        self.save("practice", dict(ref=ref, status="再练习", method="hint", evidence="看提示后才想起版本号。"))
        self.save("practice", dict(ref=ref, status="已验证", method="transfer", evidence="独立对照另一类设备的手册。"))
        rows = self.request("/api/records")[1]["rows"]
        self.assertEqual(rows[0]["learning"]["decision"], card["decision"])
        self.assertEqual(rows[0]["state"]["practice"], "已验证")
        self.assertEqual([r["followups"][0]["method"] for r in rows[1:]], ["hint", "transfer"])

    def test_project_exercise_starts_its_own_context_only_after_a_response(self):
        contexts = []

        def respond(question, goals, history, *, decision=False):
            contexts.append((decision, [item["question"] for item in history]))
            if question == "请求超时":
                raise subprocess.TimeoutExpired("test", 120)
            return "只供本页使用"

        with patch.object(serve, "codex_answer", respond):
            self.request("/api/ask", dict(question="普通问题"))
            self.assertEqual(self.request("/api/ask", dict(question="请求超时", mode="decision"))[0], 504)
            self.request("/api/ask", dict(question="继续追问"))
            self.request("/api/ask", dict(question="项目甲", mode="decision"))
            self.request("/api/ask", dict(question="我的判断"))
            self.request("/api/ask", dict(question="项目乙", mode="decision"))
            self.request("/api/ask", dict(question="换一道题"))
        self.assertEqual(contexts, [(False, []), (True, []), (False, ["普通问题"]), (True, []),
                                   (False, ["项目甲"]), (True, []), (False, ["项目乙"])])
        self.assertFalse((self.home / "reviews.jsonl").exists())

    def test_strategy_revision_stays_separate_from_the_previous_verdict(self):
        original = self.save("strategy", dict(self.strategy, tags=["评估方法"]))
        revision = dict(self.strategy, action="先找一道总量不变的反例。")
        feedback = dict(ref=original, status="无效", evidence="总量没变，逐题查发现有两题退步。", proposal=revision)
        payload = dict(request_id=str(uuid4()), kind="agent", draft=feedback)
        self.assertEqual(self.request("/api/records", dict(payload, draft=dict(feedback, status="已采纳")))[0], 400)
        self.assertEqual(self.request("/api/records", dict(payload, draft=dict(feedback, proposal={})))[0], 400)
        result = self.request("/api/records", payload)
        self.assertEqual(result[0], 200)
        self.assertEqual(self.request("/api/records", payload), result)
        previous, candidate = self.request("/api/records")[1]["rows"]
        self.assertEqual(previous["state"], {"agent": "无效"})
        self.assertEqual(candidate["agent"], dict(revision, revises=original))
        self.assertEqual(candidate["tags"], ["评估方法"])
        self.assertEqual(candidate["state"], {"agent": "待判断"})
        self.assertEqual(candidate["followups"][0]["ref"], original)
        self.assertEqual(candidate["followups"][0]["evidence"], feedback["evidence"])

    def test_incomplete_card_keeps_only_the_answer(self):
        for draft in (dict(self.card, steps=["仅一步"]), dict(self.card, practice=" ")):
            with patch.object(serve, "codex_answer", return_value=json.dumps(dict(draft, answer="建议"))):
                reply = self.request("/api/ask", {"question": "如何判断？"})
                self.assertEqual(reply, (200, {"answer": "建议"}))
        self.assertFalse((self.home / "reviews.jsonl").exists())

    def test_practice_proposal_and_strategy_feedback_keep_review_window(self):
        baseline = review.read_baseline(self.home / "baseline.txt")
        original = self.save("learn", self.card)
        proposal = self.save("practice", dict(ref=original, status="再练习", evidence="只看了发布日期。",
                                              proposal=self.strategy))
        initial = self.request("/api/records")[1]["rows"]
        self.assertEqual(initial[0]["state"]["practice"], "再练习")
        self.assertEqual(initial[1]["state"]["agent"], "待判断")
        self.assertEqual(initial[1]["followups"][0]["ref"], original)
        self.assertEqual(initial[1]["agent"], self.strategy)
        trial = self.save("agent", dict(ref=proposal, status="已采纳", evidence="同意下轮试用。"))
        tested = self.save("agent", dict(ref=proposal, status="有效", evidence="用新样本发现范围不一致。"))
        data = self.request("/api/records")[1]["rows"]
        self.assertEqual([row["id"] for row in data], [original, proposal, trial, tested])
        self.assertEqual(data[0]["state"], {"practice": "再练习"})
        self.assertEqual(data[1]["state"], {"agent": "有效"})
        for row in data[2:]:
            self.assertEqual(row["followups"][0]["ref"], proposal)
        index = review.read_log(self.home / "reviews.jsonl")
        self.assertEqual(review.window(index, datetime.now().astimezone(), baseline)[0], baseline)
        self.assertEqual(review.read_baseline(self.home / "baseline.txt"), baseline)

    def test_standalone_strategy_must_reference_the_correct_item(self):
        ref = self.save("strategy", dict(self.strategy, tags=["教学"]))
        self.assertEqual(self.request("/api/records")[1]["rows"][0]["state"], {"agent": "待判断"})
        body = dict(request_id=str(uuid4()), kind="practice", draft=dict(ref=ref, status="已验证", evidence="试验"))
        self.assertEqual(self.request("/api/records", body)[0], 400)
        self.assertEqual(len(self.request("/api/records")[1]["rows"]), 1)

    def test_project_change_only_updates_the_existing_project_item(self):
        log = self.home / "reviews.jsonl"
        card = serve.learning_card(self.card)
        row = dict(card, type="review", start="2026-03-02T09:00:00Z", at="2026-03-02T10:00:00Z",
                   agent=self.strategy, change=dict(observation="缺版本", action="添加版本", check="重建目录"))
        log.write_bytes(review.encode(row) + b"\n")
        draft = dict(ref=review.key(row), status="有效", evidence="导出后两个版本均可检索。")
        body = dict(request_id=str(uuid4()), kind="change", draft=draft)
        for extra in [dict(proposal=self.strategy), dict(status="已验证"), dict(evidence="  "),
                      dict(ref="unknown"), dict(evidence="token=EXAMPLE_ONLY")]:
            with self.subTest(extra=extra):
                code, payload = self.request("/api/records", dict(body, draft=dict(draft, **extra)))
                self.assertEqual(code, 400)
                self.assertNotIn("EXAMPLE_ONLY", payload["error"])
        code, saved = self.request("/api/records", body)
        self.assertEqual(code, 200, saved)
        self.assertEqual(self.request("/api/records", body), (code, saved))
        original, event = self.request("/api/records")[1]["rows"]
        self.assertEqual(original["state"], {"practice": "待练习", "change": "有效", "agent": "待判断"})
        self.assertEqual((event["type"], event["id"], event["state"]), ("change", saved["ref"], {}))
        self.assertEqual(event["followups"], [dict(draft, kind="change")])
        self.assertEqual(review.window(review.read_log(log), datetime.now().astimezone())[0], row["at"])

    def test_records_reject_unapproved_fields_and_sensitive_fragments(self):
        body = dict(request_id=str(uuid4()), kind="learn", draft=self.card)
        invalid = [dict(body, kind="review"), dict(body, kind="change"), dict(body, kind="unknown"),
                   dict(body, request_id="invalid"), dict(body, draft=dict(self.card, type="review")),
                   dict(body, draft=dict(self.card, steps=["一步"])), dict(body, at="2026-03-01T10:00:00Z"),
                   dict(body, kind="agent", draft=dict(ref="unknown", status="已验证", evidence="无")),
                   dict(body, kind="practice", draft=dict(ref="unknown", status="已验证", evidence="无"))]
        for case in invalid:
            with self.subTest(case=case):
                self.assertEqual(self.request("/api/records", case)[0], 400)
        for marker in ("password=EXAMPLE_ONLY", "密钥:EXAMPLE_ONLY", "D:\\EXAMPLE_ONLY\\note.md",
                       "<script>EXAMPLE_ONLY</script>"):
            case = dict(body, draft=dict(self.card, insight=marker))
            code, response = self.request("/api/records", case)
            self.assertEqual(code, 400)
            self.assertNotIn("EXAMPLE_ONLY", response["error"])
        for header in ({"Content-Type": "text/plain"}, {"X-CoGrowth-Session": ""}):
            self.assertEqual(self.request("/api/records", body, headers=header)[0], 403)
        self.assertFalse((self.home / "reviews.jsonl").exists())

    def test_errors_do_not_clear_history_or_leak_cli_diagnostics(self):
        with patch.object(serve, "codex_answer", side_effect=subprocess.TimeoutExpired("private", 120)):
            code, payload = self.request("/api/ask", {"question": "为什么"})
            self.assertEqual(code, 504)
            self.assertNotIn("private", payload["error"])
        with patch.object(serve.shutil, "which", return_value=None):
            self.assertEqual(self.request("/api/ask", {"question": "下一题"})[0], 503)
        self.assertEqual(self.request("/api/ask", {"question": "?" * 3001})[0], 400)
        self.assertEqual(self.request("/api/ask", {"question": ""})[0], 400)

    def test_unavailable_tool_list_stops_before_model_call(self):
        response = subprocess.CompletedProcess(["codex"], 0, stdout=b"UNEXPECTED_DIAGNOSTIC")
        with patch.object(serve.shutil, "which", return_value="codex"), \
             patch.object(serve.subprocess, "run", return_value=response) as run:
            status, data = self.request("/api/ask", {"question": "测试问题"})
        self.assertEqual(status, 503)
        run.assert_called_once()
        self.assertNotIn("UNEXPECTED_DIAGNOSTIC", data["error"])
        self.assertFalse((self.home / "reviews.jsonl").exists())

    def test_cli_uses_stdin_and_cleans_temporary_output(self):
        def fake_cli(args, **opts):
            self.assertNotIn("--ignore-user-config", args)
            self.assertNotIn("login", args)
            for feature in ("plugins", "apps", "hooks"):
                self.assertEqual(args[args.index(feature) - 1], "--disable")
            if "mcp" in args:
                self.assertEqual(args[-3:], ["mcp", "list", "--json"])
                self.assertEqual(opts["stdout"], subprocess.PIPE)
                return subprocess.CompletedProcess(args, 0, stdout=b'[{"name":"sample","enabled":true}]')
            if "exec" in args:
                self.assertIn("read-only", args)
                self.assertIn("--ephemeral", args)
                self.assertIn("--output-schema", args)
                self.assertIn("mcp_servers.sample.enabled=false", args)
                self.assertNotIn("独立回答", " ".join(args))
                self.assertIn("独立回答", opts["input"].decode())
                schema = json.loads((Path(opts["cwd"]) / "schema.json").read_text(encoding="utf-8"))
                self.assertEqual(set(schema["required"]), {"answer", *self.card.keys()})
                self.output = Path(opts["cwd"]) / "reply.txt"
                self.output.write_text(json.dumps(dict(self.card, answer="示例")), encoding="utf-8")
            return subprocess.CompletedProcess(args, 0)
        with patch.object(serve.shutil, "which", return_value="codex"), \
             patch.object(serve.subprocess, "run", side_effect=fake_cli):
            self.assertEqual(self.request("/api/ask", {"question": "独立回答"}),
                             (200, {"answer": "示例", "draft": self.card}))
        self.assertFalse(self.output.exists())
        self.assertFalse((self.home / "reviews.jsonl").exists())
