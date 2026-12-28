"""Offline macOS CLI discovery and quota probes, including GUI-only PATHs."""

from __future__ import annotations

import io
import json
import os
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dispatcher import quota
from dispatcher.workers import base


class _PosixWorkerChecks:
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="mac cli ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        for context in (
            patch.object(sys, "platform", "darwin"),
            patch.dict(os.environ, {"HOME": str(self.home), "PATH": "/usr/bin:/bin"}, clear=True),
        ):
            context.start()
            self.addCleanup(context.stop)

    def test_search_order_and_npm_interpreter_path(self):
        local = self.home / ".local/bin/codex"
        custom = self.home / "my tools/codex"
        for cli in (local, custom):
            cli.parent.mkdir(parents=True)
            cli.touch(mode=0o700)
        self.assertEqual(base.find_executable("codex", "CODEX_BIN"), str(local))
        os.environ["PATH"] = f"{custom.parent}:/usr/bin:/bin"
        self.assertEqual(base.find_executable("codex", "CODEX_BIN"), str(custom))
        os.environ["CODEX_BIN"] = "~/.local/bin/codex"
        self.assertEqual(base.find_executable("codex", "CODEX_BIN"), str(local))
        child_path = base.build_sanitized_subprocess_env()["PATH"].split(":")
        self.assertEqual(child_path[:3], [str(custom.parent), "/usr/bin", "/bin"])
        self.assertIn("/opt/homebrew/bin", child_path)
        self.assertIn("/usr/local/bin", child_path)
        self.assertNotIn("/opt/homebrew/bin", os.environ["PATH"])
        os.environ["PATH"] = ""
        empty_path = base.build_sanitized_subprocess_env()["PATH"].split(":")
        self.assertNotIn("", empty_path)
        self.assertIn("/usr/bin", empty_path)

    def test_bundled_codex_fallback_requires_executable(self):
        bundled = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex")
        with (
            patch.object(base.shutil, "which", return_value=None),
            patch.object(Path, "is_file", autospec=True, side_effect=lambda path: path == bundled),
            patch.object(os, "access", return_value=True) as access,
        ):
            self.assertEqual(base.find_executable("codex", "CODEX_BIN"), str(bundled))
            access.assert_called_once_with(bundled, os.X_OK)
            access.return_value = False
            self.assertIsNone(base.find_executable("codex", "CODEX_BIN"))

    def test_quota_stdio_uses_private_process_group_and_sanitized_env(self):
        # Use a disposable CLI and no real credentials, model calls, or network access.
        script = """
import json, os, sys
assert sys.argv[1:] == ["app-server", "--stdio"]
assert os.getpgrp() == os.getpid()
assert "DEEPSEEK_API_KEY" not in os.environ
assert "/opt/homebrew/bin" in os.environ["PATH"].split(":")
for method in ("initialize", "initialized", "account/rateLimits/read"):
    request = json.loads(sys.stdin.readline())
    assert request["method"] == method
limits = {"primary": {"usedPercent": 25}, "secondary": {"usedPercent": 10}}
print(json.dumps({"id": request["id"], "result": {"rateLimits": limits}}), flush=True)
"""
        fake = self.home / "fake codex"
        fake.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} -c {shlex.quote(script)} \"$@\"\n")
        fake.chmod(0o700)
        os.environ.update(CODEX_BIN=str(fake), DEEPSEEK_API_KEY="test-only")
        result = quota.fetch_codex_quota(timeout_seconds=3)
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["five_hour"]["remaining_percent"], 75)
        self.assertEqual(result["weekly"]["remaining_percent"], 90)

    def test_refresh_never_submits_a_claude_prompt_on_mac(self):
        with patch.object(quota.subprocess, "run") as run:
            self.assertFalse(quota._refresh_claude_oauth_via_cli())
            run.assert_not_called()


# The Windows release gate rejects all skips. Register POSIX fixtures only on compatible systems.
if os.name == "posix":
    class MacWorkersTests(_PosixWorkerChecks, unittest.TestCase):
        pass


class CodexWindowTests(unittest.TestCase):
    def test_feature_limits_do_not_block_regular_tasks(self):
        for duration, expected in [(10080, 25), (60, None)]:
            with self.subTest(duration=duration), patch.object(quota, "find_executable", return_value="codex"), \
                    patch.object(quota.subprocess, "Popen") as spawn:
                buckets = {
                    "code_review": {"primary": {"usedPercent": 100, "windowDurationMins": 300}},
                    "codex": {"primary": {"usedPercent": 25, "windowDurationMins": duration}},
                }
                spawn.return_value.stdout = io.StringIO(json.dumps({"id": 2, "result": {"rateLimitsByLimitId": buckets}}))
                spawn.return_value.poll.return_value = 0
                result = quota.fetch_codex_quota()
                self.assertIsNone(result["five_hour"])
                self.assertEqual((result["weekly"] or {}).get("used_percent"), expected)


    def test_weekly_only_primary_uses_weekly_thresholds(self):
        five, week = quota._codex_windows({"primary": {"usedPercent": 75, "windowDurationMins": 10080}})
        self.assertIsNone(five)
        self.assertEqual(week["remaining_percent"], 25)
        with patch.dict(os.environ, {"QUOTA_WARN_PERCENT": "10", "QUOTA_WARN_PERCENT_7D": "30",
                                     "QUOTA_CRITICAL_PERCENT_7D": "5"}):
            guard = quota.evaluate_worker_quota({"codex": {"status": "ok", "weekly": week}}, "codex")
        self.assertEqual((guard["window"], guard["level"]), ("7d", "warning"))

    def test_swapped_and_legacy_windows(self):
        five, week = quota._codex_windows({"primary": {"usedPercent": 20, "windowDurationMins": 10080},
                                           "secondary": {"usedPercent": 50, "window_duration_mins": "300"}})
        self.assertEqual((five["used_percent"], week["used_percent"]), (50, 20))
        five, week = quota._codex_windows({"primary": {"usedPercent": 30}, "secondary": {"usedPercent": 80}})
        self.assertEqual((five["used_percent"], week["used_percent"]), (30, 80))
        self.assertEqual(quota._codex_windows({"primary": {"usedPercent": 25, "windowDurationMins": 60}}),
                         (None, None))
