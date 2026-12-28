"""Loopback integration tests use a private temporary directory and no model calls."""
import http.client
import json
import re
import subprocess
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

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

    def request(self, path, body=None, headers=None):
        with closing(http.client.HTTPConnection(self.server.host, timeout=5)) as conn:
            h = {"X-CoGrowth-Session": getattr(self, "key", ""), "Origin": self.server.origin,
                 "Content-Type": "application/json"}
            h.update(headers or {})
            conn.request("GET" if body is None else "POST", path,
                         None if body is None else review.encode(body), h)
            response = conn.getresponse()
            data = response.read()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            if response.getheader("Content-Type").startswith("application/json"):
                data = json.loads(data)
            return response.status, data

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

    def test_errors_do_not_clear_history_or_leak_cli_diagnostics(self):
        with patch.object(serve, "codex_answer", side_effect=subprocess.TimeoutExpired("private", 120)):
            code, payload = self.request("/api/ask", {"question": "为什么"})
            self.assertEqual(code, 504)
            self.assertNotIn("private", payload["error"])
        with patch.object(serve.shutil, "which", return_value=None):
            self.assertEqual(self.request("/api/ask", {"question": "下一题"})[0], 503)
        self.assertEqual(self.request("/api/ask", {"question": "?" * 3001})[0], 400)
        self.assertEqual(self.request("/api/ask", {"question": ""})[0], 400)

    def test_cli_uses_stdin_and_cleans_temporary_output(self):
        def fake_cli(args, **opts):
            if "exec" in args:
                self.assertIn("read-only", args)
                self.assertIn("--ephemeral", args)
                self.assertNotIn("独立回答", " ".join(args))
                self.assertIn("独立回答", opts["input"].decode())
                self.output = Path(opts["cwd"]) / "reply.txt"
                self.output.write_text("示例", encoding="utf-8")
            return subprocess.CompletedProcess(args, 0)
        with patch.object(serve.shutil, "which", return_value="codex"), \
             patch.object(serve.subprocess, "run", side_effect=fake_cli):
            self.assertEqual(self.request("/api/ask", {"question": "独立回答"}), (200, {"answer": "示例"}))
        self.assertFalse(self.output.exists())
