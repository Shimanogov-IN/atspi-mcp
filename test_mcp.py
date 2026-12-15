"""End-to-end tests through the official MCP stdio client."""
import asyncio
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent
native = os.environ.get("TEST_NATIVE") == "1" and sys.platform in ("win32", "darwin")
live = native or os.environ.get("TEST_GTK") == "1"
title = "AT-SPI Lab" + (" " + secrets.token_hex(6) if native else "")


async def exercise(write):
    args = [str(ROOT / "server.py")]
    if not live:
        args.append("--demo")
    if write:
        args.append("--allow-write")
    params = StdioServerParameters(command=sys.executable, args=args, env=dict(os.environ))
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        tools = {t.name for t in (await client.list_tools()).tools}
        assert tools == {"list_windows", "inspect_tree", "read_text"} | (
            {"perform_action", "set_text", "focus"} if write else set())

        async def call(tool, error=False, **kw):
            r = await client.call_tool(tool, kw)
            assert bool(r.isError) == error, r.content
            if not error:
                return r.structuredContent or json.loads(r.content[0].text)

        for _ in range(40):
            result = await call("list_windows")
            windows = [w for w in result["windows"] if w["name"] == title]
            if windows:
                break
            await asyncio.sleep(.15)
        assert len(windows) == 1, f"Test window unavailable, skipped {result['skipped']} windows"
        root = windows[0]["id"]
        await call("inspect_tree", id="bad", error=True)
        await call("inspect_tree", id=root, limit=9999, error=True)
        page = await call("inspect_tree", id=root, limit=1)
        assert page["nodes"][0]["next_offset"] == 0
        nodes = (await call("inspect_tree", id=root))["nodes"]
        assert "demo-secret" not in str(nodes)
        def find(name):
            return next(n for n in nodes if n["name"] == name)
        password = next(n for n in nodes if n["role"] == "password text")
        await call("read_text", id=password["id"], error=True)
        if write:
            await call("set_text", id=password["id"], text="blocked", error=True)
        entry = next(n["id"] for n in nodes
                     if n["name"] == "Message" and "editable" in n["states"])
        assert (await call("read_text", id=entry))["text"] == ""
        if not write:
            return
        button = find("Apply")
        old = find("Waiting")["id"]
        await call("perform_action", id=button["id"], action="bogus", error=True)
        if native or not live:
            await call("focus", id=entry)
        msg = "Hello, world! \U0001f30d"
        await call("set_text", id=entry, text=msg)
        assert (await call("read_text", id=entry, start=1, length=3))["text"] == "ell"
        action = {"win32": "invoke", "darwin": "AXPress"}[sys.platform] if native else button["actions"][0]
        assert action in button["actions"]
        await call("perform_action", id=button["id"], action=action)
        for _ in range(30):
            nodes = (await call("inspect_tree", id=root))["nodes"]
            if any(n["name"] == msg and n["role"] == "label" for n in nodes):
                break
            await asyncio.sleep(.1)
        assert find(msg)["role"] == "label", nodes
        await call("inspect_tree", id=old, error=True)


class TestMCP(unittest.TestCase):
    def run_case(self, write):
        if live:
            cmd = [sys.executable, str(ROOT / "form.py")]
            if native and sys.platform == "win32":
                cmd = [sys.executable, str(ROOT / "form_windows.py")]
            elif native:
                cmd = [sys.executable, str(ROOT / "form_macos.py")]
            app = subprocess.Popen(cmd, env=dict(os.environ, LAB_TITLE=title))
            self.addCleanup(app.wait, timeout=5)
            self.addCleanup(app.terminate)
        asyncio.run(asyncio.wait_for(exercise(write), timeout=40))

    def test_read_only(self):
        self.run_case(False)

    def test_write(self):
        self.run_case(True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
