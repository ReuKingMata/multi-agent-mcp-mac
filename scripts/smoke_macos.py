#!/usr/bin/env python3
"""Exercise the real stdio server and CLI offline, with two temporary worker executables."""
from __future__ import annotations

import json
import os
import shlex
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

LAUNCHER = Path(__file__).resolve().parents[1] / "bin/magent"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def fake_cli(args):
    """Emulate only the CLI contracts exercised by this smoke test."""
    if "--version" in args:
        print("offline fixture 1.0")
    elif "--help" in args:
        print("Usage: codex exec resume [OPTIONS] [SESSION_ID]")
    elif args[0] == "app-server":
        for line in sys.stdin:
            request = json.loads(line)
            if "id" not in request:
                continue
            result = {}
            if request["method"] == "account/rateLimits/read":
                result = {"rateLimits": {"primary": {"usedPercent": 15}, "secondary": {"usedPercent": 30}}}
            print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)
            if result:
                return
    elif args[0] == "exec":
        prompt = sys.stdin.read()
        resumed = "resume" in args
        require("read-only" in args and "--json" in args, "Unexpected Codex flags")
        if resumed:
            require("sample-thread" in args and "add tests" in prompt, "Lost session or review feedback")
        print(json.dumps({"type": "thread.started", "thread_id": "sample-thread"}))
        print(json.dumps({"type": "agent_message", "text": "revised" if resumed else "draft"}))
        print(json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": 100, "cached_input_tokens": 30, "output_tokens": 10,
        }}))
    elif args[0] == "-p":
        require("draft" in sys.stdin.read() and "plan" in args, "Reviewer must see the draft in read-only mode")
        print(json.dumps({"result": "add tests", "total_cost_usd": 0.01, "usage": {
            "input_tokens": 40, "cache_read_input_tokens": 10, "output_tokens": 5,
        }}))
    else:
        raise ValueError("Unexpected worker invocation")


def isolated_env(home):
    # Full quota refresh probes even disabled workers. Pin all CLIs, use a clean
    # home, and never inherit credentials or the invoking shell's configuration.
    env = {
        "HOME": str(home), "TMPDIR": str(home), "PATH": f"{home}:/usr/bin:/bin",
        "MAGENT_PYTHON": sys.executable, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1",
        "MULTI_AGENT_STATE_DIR": str(home / "state"), "MULTI_AGENT_HOST_CLIENT": "local",
        "MULTI_AGENT_DISABLED_WORKERS": "gemini,deepseek",
    }
    command = shlex.join([sys.executable, "-S", str(Path(__file__).resolve()), "--fixture"])
    for name in ("codex", "claude", "agy", "colab"):
        path = home / name
        action = f'exec {command} "$@"' if name in ("codex", "claude") else 'echo "not logged in" >&2; exit 1'
        path.write_text(f"#!/bin/sh\n{action}\n", encoding="utf-8")
        path.chmod(0o700)
        env[name.upper() + "_BIN"] = str(path)
    return env


def exercise(server, home):
    seq = 0

    def rpc(method, **params):
        nonlocal seq
        seq += 1
        request = {"jsonrpc": "2.0", "method": method, "params": params, "id": seq}
        print(json.dumps(request, ensure_ascii=False), file=server.stdin, flush=True)
        line = server.stdout.readline()
        require(line, f"Server closed stdout during {method}")
        reply = json.loads(line)
        require(reply.get("id") == seq and "result" in reply, f"{method}: {reply.get('error')}")
        return reply["result"]

    def call(name, **arguments):
        reply = rpc("tools/call", name=name, arguments=arguments)
        require(not reply["isError"], f"{name}: {reply['content']}")
        result = reply["structuredContent"]
        require(not result.get("error"), f"{name}: {result.get('error')}")
        return result

    init = rpc("initialize", protocolVersion="2024-11-05", capabilities={},
               clientInfo={"name": "macos-smoke", "version": "1"})
    require(init["serverInfo"]["name"] == "multi-agent-dispatcher", "Wrong MCP server")
    print('{"jsonrpc":"2.0","method":"notifications/initialized"}', file=server.stdin, flush=True)
    names = {t["name"] for t in rpc("tools/list")["tools"]}
    require({"dispatch_task", "check_task", "revise_task", "ack_task", "monitor_snapshot"} <= names, "Missing tools")
    ui = rpc("resources/read", uri="ui://multi-agent-dispatcher/monitor.html")["contents"][0]
    require("Multi-Agent Monitor" in ui["text"], "Missing monitor UI")
    doctor = call("agent_doctor")
    for name in ("codex", "claude"):
        require(doctor["workers"][name]["version"] == "offline fixture 1.0", f"Wrong {name} executable")
    print(f"PASS  MCP handshake, {len(names)} tools, monitor resource and offline workers")

    draft = call("dispatch_task", role="implementer", prompt="Prepare a draft", working_dir=str(home),
                 sandbox_mode="read-only", wait_seconds=0, timeout_seconds=10)
    task = draft["task_id"]
    first = call("check_task", task_id=task, wait_seconds=10)
    require(first["status"] == "completed" and first["output"] == "draft", "Draft failed")
    review = call("dispatch_task", role="reviewer", prompt="Review " + first["output"],
                  working_dir=str(home), wait_seconds=10, timeout_seconds=10)
    require(review["worker"] == "claude" and review["output"] == "add tests", "Review failed")
    revised = call("revise_task", task_id=task, feedback=review["output"], wait_seconds=10)
    require(revised["rounds"] == 2 and revised["output"] == "revised", "Revision failed")
    require(call("ack_task", task_id=task, round=2)["acked"], "Sign-off failed")
    print("PASS  Codex draft, Claude review, same-session revision and sign-off")

    snap = call("monitor_snapshot", force_refresh=True)
    require(snap["quotas"]["codex"]["five_hour"]["remaining_percent"] == 85, "Incorrect quota")
    tasks = {t["task_id"]: t for t in snap["tasks"]}
    require(len(tasks) == 2 and tasks[task]["acked_round"] == 2, "Incorrect monitor state")
    require(tasks[task]["resumable"] and not tasks[review["task_id"]]["resumable"], "Incorrect resume options")
    require(tasks[task]["cost_summary"]["input_tokens"] == 200, "Monitor lost a round")
    require(tasks[review["task_id"]]["cost_summary"]["cost_usd"] == 0.01, "Missing monitor cost")
    print("PASS  Monitor snapshot, task history and simulated quota")


def timeout(*_):
    raise TimeoutError("Offline smoke test exceeded 45 seconds")


def main():
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(45)
    with tempfile.TemporaryDirectory(prefix="magent café ") as tmp:
        home = Path(tmp).resolve()
        env = isolated_env(home)
        config = subprocess.check_output([LAUNCHER, "config", "local"], env=env, cwd=home, timeout=10)
        entry = json.loads(config)["mcpServers"]["multi-agent-dispatcher"]
        require(entry["command"] == str(LAUNCHER) and entry["args"] == ["mcp"], "Wrong launch command")
        require(entry["env"] == {"MULTI_AGENT_HOST_CLIENT": "local"}, "Wrong client configuration")
        with subprocess.Popen([entry["command"], *entry["args"]], env=env, cwd=home,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8") as server:
            try:
                exercise(server, home)
                server.stdin.close()
                require(server.wait(timeout=5) == 0, "Server exited unsuccessfully")
            finally:
                if server.poll() is None:
                    server.kill()
        data = subprocess.check_output([LAUNCHER, "--json", "stats"],
                                       cwd=home, env=env, timeout=10)
        state = Path(env["MULTI_AGENT_STATE_DIR"]) / "tasks.json"
        require(state.stat().st_mode & 0o077 == 0, "Task history should be private")
        stats = json.loads(data)
        require(stats["completed"] == 2 and stats["revise_rounds_total"] == 1, "Wrong task totals")
        require(stats["input_tokens_total"] == 250 and stats["cache_read_tokens_total"] == 70, "Wrong input totals")
        require(sum(w["output_tokens"] for w in stats["by_worker"].values()) == 25, "Wrong output total")
        require(stats["api_cost_usd_total"] == 0.01 and stats["cost_unknown_count"] == 1, "Wrong costs")
        print("PASS  magent stats: 250 input (70 cached), 25 output, $0.01 simulated + 1 unpriced task")
    signal.alarm(0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--fixture"]:
        fake_cli(sys.argv[2:])
    elif os.name == "posix":
        main()
    else:
        sys.exit("This test requires a POSIX platform.")
