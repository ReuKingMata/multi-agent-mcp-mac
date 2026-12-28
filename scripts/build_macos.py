#!/usr/bin/env python3
"""Build and locally sign a native macOS app using Apple's command line tools."""
from __future__ import annotations

import json
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "build/Multi-Agent MCP.app"
EXE = "MultiAgentMCP"


def build():
    if sys.platform != "darwin":
        sys.exit("Run on macOS with the Apple command line tools installed.")
    APP.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=APP.parent) as tmp:
        bundle = Path(tmp) / APP.name
        contents = bundle / "Contents"
        resources = contents / "Resources"
        binary = contents / "MacOS" / EXE
        binary.parent.mkdir(parents=True)
        target = platform.machine() + "-apple-macosx12.3"
        subprocess.run(["xcrun", "swiftc", "-module-cache-path", str(Path(tempfile.gettempdir()) / "magent-swift"),
                        "-target", target, "-O", str(ROOT / "macos/main.swift"), "-o", str(binary)], check=True)
        for rel in ["LICENSE", "THIRD_PARTY_NOTICES.md", "server.py", "bin/magent", "scripts/macos_cli.py", "scripts/magent.py",
                    "ui/dist/monitor.html", *(p.relative_to(ROOT) for p in (ROOT / "dispatcher").rglob("*.py"))]:
            dst = resources / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, dst)
        monitor = (resources / "ui/dist/monitor.html").read_text(encoding="utf-8")
        template = (ROOT / "macos/desktop.html").read_text(encoding="utf-8")
        literal = json.dumps(monitor).replace("<", r"\u003c")
        (resources / "desktop.html").write_text(template.replace("__MONITOR_DOCUMENT__", literal), encoding="utf-8")
        icons = Path(tmp) / "Monitor.iconset"
        icons.mkdir()
        subprocess.run(["xcrun", "swift", "-module-cache-path", str(Path(tempfile.gettempdir()) / "magent-swift"),
                        str(ROOT / "macos/icon.swift"), str(icons)], check=True)
        subprocess.run(["iconutil", "-c", "icns", str(icons), "-o", str(resources / "Monitor.icns")], check=True)
        plist = dict(CFBundleIconFile="Monitor.icns", CFBundleIdentifier="local.multi-agent-mcp.desktop", CFBundleName="Multi-Agent MCP",
                     CFBundleDisplayName="Multi-Agent MCP", CFBundlePackageType="APPL",
                     CFBundleExecutable=EXE, CFBundleVersion="1", CFBundleShortVersionString="1.0.0",
                     LSMinimumSystemVersion="12.3", NSHighResolutionCapable=True,
                     NSPrincipalClass="NSApplication", NSQuitAlwaysKeepsWindows=False)
        (contents / "Info.plist").write_bytes(plistlib.dumps(plist))
        subprocess.run(["codesign", "--force", "--sign", "-", str(bundle)], check=True)
        subprocess.run(["codesign", "--verify", "--strict", str(bundle)], check=True)
        if APP.exists():
            if APP.is_symlink() or not (APP / "Contents/MacOS" / EXE).is_file():
                sys.exit(f"Refusing to replace unknown output: {APP}")
            APP.rename(Path(tmp) / "previous.app")
        bundle.rename(APP)
    print(APP)


if __name__ == "__main__":
    build()
