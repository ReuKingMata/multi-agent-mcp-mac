"""macOS commands and shared defaults for the desktop monitor and the magent CLI."""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
HOSTS = ("local", "gemini", "codex", "claude")


def workers() -> None:
    from dispatcher.manager import DispatchManager
    from dispatcher.workers.base import ALL_WORKERS

    # Doctor only probes executable versions and key presence. Do not recover
    # or otherwise modify the user's task store while inspecting the environment.
    with tempfile.TemporaryDirectory() as tmp:
        report = DispatchManager(state_dir=Path(tmp)).doctor()
    print(f"Python {report['python']}   Git {'found' if report['git']['available'] else 'not found'}")
    for worker in ALL_WORKERS:
        info = report["workers"].get(worker)
        if info is None:
            status = "disabled"
        elif worker == "deepseek":
            status = "API key configured" if info["available"] else "API key not set"
        elif info["available"]:
            # Restrict output to the version, even when a wrapper prints diagnostics.
            version = re.search(r"\b[vV]?(\d+(?:\.\d+)+(?:-(?:alpha|beta|rc)[.\d]*)?)", info["version"] or "")
            status = f"CLI found ({version.group(1)})" if version else "CLI found"
        else:
            status = "CLI unavailable"
        print(f"{worker:<10} {status}")
    print("No sign-in or quota checks performed.")


def main(args: list[str]) -> int:
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9+ is required. Set MAGENT_PYTHON to its absolute path.")
    if args[:1] == ["config"]:
        host = args[1] if len(args) > 1 else "local"
        if len(args) > 2 or host not in HOSTS:
            sys.exit(f"Usage: magent config [{'|'.join(HOSTS)}]")
        entry = {"command": str(ROOT / "bin/magent"), "args": ["mcp"], "env": {"MULTI_AGENT_HOST_CLIENT": host}}
        print(json.dumps({"mcpServers": {"multi-agent-dispatcher": entry}}, ensure_ascii=False, indent=2))
        return 0

    if args[:1] in (["mcp"], ["workers"]):
        if len(args) != 1:
            sys.exit(f"Usage: magent {args[0]}")
        os.environ.setdefault("MULTI_AGENT_HOST_CLIENT", "local")
        if args[0] == "workers":
            workers()
            return 0

    # Let magent resolve an explicit --repo to its own .state directory.
    if not any(arg == "--repo" or arg.startswith("--repo=") for arg in args):
        state = os.environ.get("MULTI_AGENT_STATE_DIR") or "~/Library/Application Support/Multi-Agent MCP/state"
        os.environ["MULTI_AGENT_STATE_DIR"] = str(Path(state).expanduser())
    if args == ["mcp"]:
        from server import build_server

        build_server().run_stdio()
        return 0

    from magent import main as cli

    return cli(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
