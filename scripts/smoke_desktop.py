#!/usr/bin/env python3
"""Open the built WebKit window against two offline workers and capture its own view."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from build_macos import APP, EXE
from smoke_macos import exercise, isolated_env, require


def check_forms(home, env):
    # Drive the real form in a disposable, re-signed copy. No automatic submission
    # code or test fixtures ship with the desktop app.
    test_app = home / APP.name
    shutil.copytree(APP, test_app)
    page = test_app / "Contents/Resources/desktop.html"
    js = """
    (async () => {
      const wait = () => new Promise(done => setTimeout(done, 200));
      while (!document.body.dataset.connected) await wait();
      const original = new Set(tasks.map(t => t.task_id));
      $('new').click();
      $('worker').value = 'codex';
      $('folder').value = TEST_FOLDER;
      $('prompt').value = 'Check the form';
      if ($('mode').value !== 'read-only') return;
      $('send').click();
      const latest = () => tasks.find(t => !original.has(t.task_id));
      while (!latest() || latest().status !== 'completed') { await wait(); await refresh(); }
      $('revise').click();
      $('task').value = latest().task_id;
      $('prompt').value = 'add tests';
      $('send').click();
      while (latest().rounds !== 2 || latest().status !== 'completed') { await wait(); await refresh(); }
      if (latest().output_preview.includes('revised') && $('summary').textContent.includes('495 tokens')) {
        document.body.dataset.ready = 'true';
      }
    })();
    """.replace("TEST_FOLDER", json.dumps(str(home)))
    html = page.read_text(encoding="utf-8").replace("dataset.ready", "dataset.connected")
    page.write_text(html.replace("</script>", js + "</script>"), encoding="utf-8")
    subprocess.run(["codesign", "--force", "--sign", "-", test_app], check=True)
    subprocess.run([test_app / "Contents/MacOS" / EXE, "--smoke-ui"], stdout=subprocess.DEVNULL,
                   cwd=home, env=env, check=True, timeout=45)
    print("PASS  Desktop New task and Revise buttons, read-only default and 495 simulated tokens")


def main():
    with tempfile.TemporaryDirectory(prefix="magent-ui-") as tmp:
        home = Path(tmp).resolve()
        env = isolated_env(home)
        contents = APP / "Contents"
        command = contents / "Resources/bin/magent"
        with subprocess.Popen([command, "mcp"], env=env, cwd=home, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, encoding="utf-8") as process:
            try:
                exercise(process, home)
                process.stdin.close()
                require(process.wait(timeout=8) == 0, "Bundled dispatcher exited unsuccessfully")
            finally:
                if process.poll() is None:
                    process.kill()
        result = subprocess.run([contents / "MacOS" / EXE, "--smoke-ui"], stdout=subprocess.PIPE,
                                cwd=home, env=env, check=True, timeout=45)
        require(result.stdout.startswith(b"\x89PNG\r\n\x1a\n"), "No monitor image")
        preview = APP.parent / "offline-preview.png"
        preview.write_bytes(result.stdout)
        print("PASS  Native UI and app bridge with simulated data:", preview)
        check_forms(home, env)


if __name__ == "__main__":
    main()
