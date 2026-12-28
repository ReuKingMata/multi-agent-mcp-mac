#!/usr/bin/env python3
"""Offline verification in a Git checkout with Python 3.11+, Git and Node with TypeScript support."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINDOWS_ONLY = {
    "test_verify_release.ReleaseTests.test_relative_python_path_is_persisted_as_absolute",
    "test_windows_no_popup.TestWindowsNoPopupSubprocess.test_cmd_wrapper_skips_active_process_limit",
    "test_windows_no_popup.TestWindowsNoPopupSubprocess.test_fail_closed_when_job_assignment_fails",
    "test_windows_no_popup.TestWindowsNoPopupSubprocess.test_windows_job_object_blocks_grandchild_spawn",
}


def run_tests() -> int:
    # Use the discovery API to check test identities without parsing verbose console output.
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_*.py")
    result = unittest.TextTestRunner().run(suite)
    unexpected = [(test.id(), reason) for test, reason in result.skipped if test.id() not in WINDOWS_ONLY]
    for name, reason in unexpected:
        print(f"Unexpected skip: {name} ({reason})", file=sys.stderr)
    return int(not result.wasSuccessful() or not result.testsRun or bool(unexpected))


def main() -> int:
    if sys.version_info < (3, 11):
        sys.exit("The macOS verification suite requires Python 3.11 or newer.")
    checks = (
        ("Unit tests", "-m", "scripts.verify_macos", "--tests"),
        ("Skill validation", "scripts/verify_release.py", "--gates", "2"),
        ("Offline MCP and CLI smoke test", "scripts/smoke_macos.py"),
    )
    failed = []
    for label, *args in checks:
        print(f"\n[{label}]", flush=True)
        with tempfile.TemporaryDirectory(prefix="magent-verify-") as home:
            # Avoid inheriting credentials, provider settings, or installed worker CLIs.
            env = {
                "HOME": home, "TMPDIR": home, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin",
                "CLAUDE_BIN": "/usr/bin/false", "CODEX_BIN": "/usr/bin/false",
                "AGY_BIN": "/usr/bin/false", "COLAB_BIN": "/usr/bin/false",
            }
            result = subprocess.run([sys.executable, "-S", *args], cwd=ROOT, env=env)
            if result.returncode:
                failed.append(label)
    if failed:
        sys.exit("Failed: " + ", ".join(failed))
    print("\nAll macOS checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests() if sys.argv[1:] == ["--tests"] else main())
