# CHANGELOG mamoru-guide

## 2026-12-16 | Новый навык режима Mamoru MCP

Что: проводник по MCP-серверу mamoru для DSH. Адаптирован из
`mamoru-qwen-plugins/skills/mamoru-guide/SKILL.md`: инструменты DSH называются
`mcp__mamoru__*`, `get_skill` вызывается с `agent="deepseek"`, учтены DSH-поправки из
`server/agents/deepseek.json` (pwsh = PowerShell 5.1, карта инструментов Qwen → DSH,
модели deepseek-flash/deepseek-v4-pro, reference `dsh-shell.md`).

Почему: режим Mamoru MCP подключает готовый MCP-сервер с 16 навыками; DSH MCP не
авто-триггерит навыки, поэтому нужен локальный проводник. В DSH нет Qwen-команд
`/mamoru_<name>` и `@mamoru:skill/<name>`, а MCP-промпты DSH не поддерживает — проводник
учит работать только через tools сервера.

## 2026-12-16 | Проводник под отдельную DSH-версию навыков

Что: проводник переписан под отдельную DSH-версию навыков из
`mamoru-dsh-plugins/skills/core` и `skills/minecraft` (19 навыков): `catalog(agent="deepseek")`,
`get_skill(name, agent="deepseek")` отдаёт DSH-тело из этого репозитория, а не общее
Qwen-тело с `adaptation.preamble`. Упомянуты DSH-имена (`windows-shell-dsh`,
`windows-shell-dev`, `session-error-audit`, `port-from-1182-pack`), общий пул доменных
tools и честная граница: харнессов у DSH-версии пока нет, `run_harness(..., agent="deepseek")`
возвращает exit 2 `no harness`. Полный `profile` возвращает `skills_source`.

Почему: решение пользователя 2026-12-16 — версия навыков под DSH живёт отдельно в
mamoru-dsh-plugins, изменения синхронизируются между средами через `sync_skills.py`.

## 2026-12-16 | DSH-харнессы появились

Что: шаг 4 проводника обновлён: у всех 19 DSH-навыков есть собственный scripts/harness.py и секция ## Harness. mcp__mamoru__run_harness(skill, agent="deepseek") запускает DSH-харнесс; exit 0 = проверено, 1 = провал, 2 = среда не готова (JDK/Gradle/Minecraft/браузерный MCP); mutate=True даёт mutation_red. agent="qwen" проверяет Qwen-версию, не DSH.
Почему: 2026-12-16 написаны DSH-харнессы для core и minecraft; прежняя пометка «харнессов пока нет» устарела.
Проверено: все 19 baseline-харнессов проходят статику (static/windows exit 0, dev-run/external exit 2 по среде), все 19 --mutate exit 1; check_skills.py проверяет наличие harness.py и формат ## Harness.

## 2026-12-16 | Сервер встроен в плагин, агент по умолчанию deepseek

Что: проводник обновлён под локальный MCP-сервер server/main.py этого пакета: catalog() и get_skill(name) по умолчанию отдают DSH-версию; agent="deepseek" — default, Qwen-профиля в сервере нет. Доменные скрипты берутся из папок DSH-навыков (env_probe -> windows-shell-dsh, analyze_batch -> windows-shell-dev), задан путь skills_source=skills. Внешний mamoru-qwen-plugins для работы режима больше не нужен.
Почему: 2026-12-16 пользователь попросил перенести копию сервера в mamoru-dsh-plugins, чтобы плагин был самодостаточным и сразу работал с DSH-навыками.
Проверено: server/tests/smoke_mcp.py --with-harness --with-domain -> все проверки ok; check_patch.mjs — args[0] = этот пакет/server/main.py, MAMORU_*-путей на qwen нет.

## 2026-12-16 | Позитивное объяснение локализации

Что: в проводник добавлен раздел «Зачем MCP»: каталог и get_skill загружают только нужные данные и не заполняют контекст всеми навыками; доменные tools и run_harness сразу дают проверки. Прямой запрет читать файлы и проверка запрета не добавлялись.
Почему: решение пользователя 2026-12-16 — агент должен понимать пользу локализации; практическая проверка важнее ограничений, большое число запретов может ухудшить работу.
Проверено: check_skills.py — без замечаний; smoke сервера/каталога не менялись.

## 2026-12-22 | Удалён browse-like-user, счёт 18 навыков

Что: из текущей версии удалён активный навык browse-like-user (папка skills/core/browse-like-user), его запись из server/catalog.json, браузерный MCP Playwright, зависимость @playwright/mcp и smoke_browser_mcp.py; проводник обновлён на 18 DSH-навыков. Журнал skills-lab/browse-like-user оставлен как история.
Почему: запрос пользователя 2026-12-22 убрать browse-like-user из текущей версии.
Проверено: check_skills.py — 19 навыков (18 core/minecraft + mcp guide), 0 замечаний; server/tests/smoke_mcp.py --with-harness --with-domain — все проверки ok (prompts: 18 навыков + harness).

