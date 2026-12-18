#!/usr/bin/env python3
"""Живой smoke Playwright MCP, который режим mamoru-mcp запускает рядом с mamoru.

Запуск из корня плагина: python server/tests/smoke_browser_mcp.py
Нужен Node.js 20+, установленная зависимость @playwright/mcp и Brave Browser.
Скрипт поднимает настоящий stdio MCP-процесс, открывает example.com в реальном
Brave (headless, изолированный профиль), проверяет navigator.brave и читает DOM.
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

REPO = Path(__file__).resolve().parent.parent.parent
CLI = REPO / "node_modules" / "@playwright" / "mcp" / "cli.js"
fails = []


def brave_executable():
    override = os.environ.get("MAMORU_BROWSER_EXE")
    if override:
        return Path(override)
    roots = [os.environ.get("ProgramFiles", r"C:\Program Files"),
             os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
             os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))]
    for root in roots:
        candidate = Path(root) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe"
        if candidate.is_file():
            return candidate
    return None


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def text(result):
    return "\n".join(c.text for c in result.content if getattr(c, "type", None) == "text")


async def main():
    if not CLI.is_file():
        print(f"FAIL  зависимость отсутствует: {CLI}; выполните npm install --omit=dev")
        return 2
    brave = brave_executable()
    if not brave or not brave.is_file():
        print("FAIL  Brave Browser не найден; задайте MAMORU_BROWSER_EXE")
        return 2
    print(f"Brave: {brave}")
    with tempfile.TemporaryDirectory(prefix="mamoru-browser-smoke-") as tmp:
        out = Path(tmp) / "output"
        args = [str(CLI), "--executable-path", str(brave), "--headless", "--isolated",
                "--viewport-size", "1280,900", "--output-dir", str(out)]
        params = StdioServerParameters(command="node", args=args, cwd=str(REPO))
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                check("initialize: Playwright MCP", init.serverInfo.name == "Playwright",
                      init.serverInfo.name)
                tools = await session.list_tools()
                names = {t.name for t in tools.tools}
                expected = {"browser_navigate", "browser_snapshot", "browser_click",
                            "browser_type", "browser_wait_for", "browser_take_screenshot",
                            "browser_tabs", "browser_close"}
                check("tools: навигация, снимок DOM, действия и вкладки",
                      expected <= names, str(expected - names))
                nav = await session.call_tool("browser_navigate", {"url": "https://example.com"})
                check("browser_navigate: example.com открыт в Brave",
                      not nav.isError and "example.com" in text(nav).lower(), text(nav)[:220])
                snap = await session.call_tool("browser_snapshot", {})
                body = text(snap)
                check("browser_snapshot: DOM настоящей страницы, а не HTTP-текст",
                      not snap.isError and "Example Domain" in body and 'link "Learn more"' in body,
                      body[:220])
                ua = await session.call_tool("browser_evaluate", {
                    "function": "() => ({userAgent: navigator.userAgent, brave: !!navigator.brave})"})
                ua_text = text(ua)
                check("реальный Brave: navigator.brave доступен, браузер не Edge",
                      not ua.isError and '"brave": true' in ua_text and "Edg/" not in ua_text,
                      ua_text[:300])
                await session.call_tool("browser_close", {})
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
