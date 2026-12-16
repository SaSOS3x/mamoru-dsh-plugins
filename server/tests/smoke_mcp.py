#!/usr/bin/env python3
"""Smoke MCP-сервера mamoru, встроенного в mamoru-dsh-plugins (DSH-версия).

Запуск из корня плагина: python server/tests/smoke_mcp.py [--with-harness] [--with-domain]
Проверяет: stdio initialize, tools, resources, prompts, catalog() -> 19 DSH-навыков,
get_skill() -> DSH-секция skills/core|minecraft (без agent), get_reference, run_harness
(exit 0; с --with-harness ещё и mutation_red), Qwen-only имя windows-shell недоступно,
agents() -> только deepseek.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

REPO = Path(__file__).resolve().parent.parent.parent
SERVER = REPO / "server" / "main.py"
SKILLS = REPO / "skills"
fails = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def _json(result):
    if result.isError:
        return None
    vals = []
    for c in result.content:
        if c.type == "text":
            try:
                v = json.loads(c.text)
            except ValueError:
                v = c.text
            if isinstance(v, dict) and set(v) == {"result"}:
                v = v["result"]
            vals.append(v)
    return vals[0] if len(vals) == 1 else vals


async def main():
    env = dict(os.environ)
    for key in ("MAMORU_DSH_SKILLS", "MAMORU_SKILLS", "MAMORU_LAB"):
        env.pop(key, None)  # проверяем пути по умолчанию внутри плагина
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)], env=env, cwd=str(REPO))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            check("initialize", init.serverInfo.name == "mamoru", init.serverInfo.name)

            tools = await session.list_tools()
            tnames = {t.name for t in tools.tools}
            core = {"catalog", "get_skill", "get_reference", "run_harness", "agents"}
            domain = {"config_probe", "kubejs_lint", "port_check", "quest_lint", "journal_lint",
                      "journal_compact", "spark_summary", "spark_chains", "check_text",
                      "check_layout", "env_probe", "analyze_batch"}
            check("tools: ядро", core <= tnames, str(core - tnames))
            check("tools: доменные", domain <= tnames, str(domain - tnames))

            cat = _json(await session.call_tool("catalog", {}))
            names = {e["name"] for e in cat} if isinstance(cat, list) else set()
            expected = {p.name for g in ("core", "minecraft") for p in (SKILLS / g).iterdir()
                        if p.is_dir() and (p / "SKILL.md").is_file()}
            check("catalog() по умолчанию: 19 DSH-навыков этого репозитория",
                  isinstance(cat, list) and len(cat) == 19 and names == expected
                  and {"windows-shell-dsh", "windows-shell-dev", "session-error-audit",
                       "port-from-1182-pack"} <= names and "windows-shell" not in names,
                  f"{len(cat) if isinstance(cat, list) else cat} {sorted(names ^ expected)[:5]}")
            check("catalog(): harness_class у всех 19",
                  isinstance(cat, list) and all(e.get("harness_class") in {"static", "windows", "dev-run", "external"} for e in cat)
                  and {e["name"]: e["harness_class"] for e in cat}.get("windows-shell-dev") == "windows")

            ds_file = SKILLS / "core" / "project-journal" / "SKILL.md"
            sk = _json(await session.call_tool("get_skill", {"name": "project-journal"}))
            check("get_skill() без agent: DSH-тело как есть, base_dir в этом репозитории",
                  isinstance(sk, dict) and sk.get("status") == "ok"
                  and sk.get("body") == ds_file.read_text(encoding="utf-8")
                  and Path(sk.get("base_dir", "")).resolve() == ds_file.parent.resolve(),
                  str(sk)[:220])
            dsh_only = _json(await session.call_tool("get_skill", {"name": "windows-shell-dsh"}))
            check("get_skill(windows-shell-dsh): DSH-only навык",
                  isinstance(dsh_only, dict) and dsh_only.get("status") == "ok"
                  and "PowerShell 5.1" in dsh_only.get("body", "")
                  and Path(dsh_only.get("base_dir", "")).parent.name == "core",
                  str(dsh_only)[:180])
            qonly = await session.call_tool("get_skill", {"name": "windows-shell"})
            check("get_skill(windows-shell): Qwen-only имя недоступно в DSH-сервере", qonly.isError)
            qagent = await session.call_tool("catalog", {"agent": "qwen"})
            check("catalog(agent='qwen') недоступен: в этом сервере только DSH-профиль", qagent.isError)

            ag = _json(await session.call_tool("agents", {}))
            ag = ag if isinstance(ag, list) else [ag] if isinstance(ag, dict) else []
            check("agents(): только deepseek active",
                  [a.get("agent") for a in ag] == ["deepseek"]
                  and ag[0].get("status") == "active", str(ag)[:200])

            ref = await session.call_tool("get_reference", {"skill": "skill-forge", "file": "tool-call.md"})
            ref_text = "".join(c.text for c in ref.content if c.type == "text") if not ref.isError else ""
            check("get_reference(skill-forge, tool-call.md): DSH reference", not ref.isError and len(ref_text) > 100)
            bad = await session.call_tool("get_reference", {"skill": "project-journal", "file": "../../main.py"})
            check("path-guard: traversal отклонён", bad.isError)

            res = await session.list_resources()
            ruri = {str(r.uri) for r in res.resources}
            check("resources: skills/agents", {"mamoru://skills", "mamoru://agents"} <= ruri)
            r = await session.read_resource("mamoru://skill/project-journal")
            check("resources/read: DSH-тело навыка", "## Harness" in r.contents[0].text)
            prompts = await session.list_prompts()
            pnames = {p.name for p in prompts.prompts}
            check("prompts: 19 навыков + harness", len(pnames) >= 20 and "mamoru_harness" in pnames)
            p = await session.get_prompt("mamoru_project_journal", {"task": "тест"})
            check("prompts/get: тело + Task", "Task: тест" in p.messages[0].content.text)

            h = _json(await session.call_tool("run_harness", {"skill": "project-journal"}))
            check("run_harness(project-journal): DSH-харнесс exit 0",
                  isinstance(h, dict) and h.get("exit") == 0, str(h)[:220])
            if "--with-harness" in sys.argv:
                hm = _json(await session.call_tool("run_harness", {"skill": "project-journal", "mutate": True}))
                check("run_harness(mutate=True): mutation_red",
                      isinstance(hm, dict) and hm.get("mutation_red") is True, str(hm)[:220])
            if "--with-domain" in sys.argv:
                kj = SKILLS / "minecraft" / "kubejs-neoforge-2101" / "tests" / "fixtures"
                clean = _json(await session.call_tool("kubejs_lint", {"dir": str(kj / "clean")}))
                dirty = _json(await session.call_tool("kubejs_lint", {"dir": str(kj / "dirty")}))
                check("kubejs_lint: DSH-скрипт на clean/dirty фикстурах",
                      isinstance(clean, dict) and clean.get("exit") == 0
                      and isinstance(dirty, dict) and dirty.get("exit") == 1, str(dirty)[:220])
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
