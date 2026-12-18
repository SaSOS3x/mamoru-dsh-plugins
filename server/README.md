# MCP-сервер mamoru в mamoru-dsh-plugins

Локальная копия сервера из [mamoru-qwen-plugins](https://github.com/SaSOS3x/mamoru-qwen-plugins),
привязанная к DSH-версии навыков этого репозитория. Режим **Mamoru MCP** (`preset-mamoru-mcp`
в `cordis.patch.yml`) запускает `python server/main.py` через `@deepseek-ai/dsh-mcp-client`
(stdio, `serverName: mamoru`) и рядом настоящий браузер через Playwright MCP
(`serverName: browser`).

## Что где лежит

| Путь | Что это |
|---|---|
| `server/main.py` | MCP-сервер: tools `catalog`, `get_skill`, `get_reference`, `run_harness`, `agents`, `lab_index`, `get_lab_journal` и доменные обёртки (`kubejs_lint`, `check_layout`, ...) |
| `server/agents/deepseek.json` | активный DSH-профиль: `skills_source` -> `skills` этого репозитория, компоненты `core` и `minecraft`, модели/оболочка |
| `server/catalog.json` | 19 записей: name, description, triggers, paths, harness_class, component |
| `server/requirements.txt` | Python-зависимость `mcp[cli]>=1,<2` (mcp 2.x несовместим) |
| `server/tests/smoke_browser_mcp.py` | живой smoke: stdio `initialize`, 25 инструментов, навигация, `navigator.brave` и DOM в реальном Brave |
| `skills/core/`, `skills/minecraft/` | DSH-версии 16+ навыков: `SKILL.md`, `CHANGELOG.md`, `scripts/harness.py`, скрипты/фикстуры |
| `skills/mcp/mamoru-guide/` | локальный 17-й навык-проводник режима (не входит в каталог сервера, загружается `skill mamoru-guide`) |

MCP-сервер по умолчанию использует `agent="deepseek"` и читает навыки из `skills/core` и
`skills/minecraft` этого плагина — путь к `mamoru-qwen-plugins` больше не нужен.
`skills_source.env` (`MAMORU_DSH_SKILLS`) остаётся для переопределения пути, по умолчанию
работает `skills`. Доменные tools выполняют скрипты тех же DSH-навыков; `env_probe` идёт в
`windows-shell-dsh`, `analyze_batch` — в `windows-shell-dev`.

## Запуск вручную

```powershell
python -m pip install -r server/requirements.txt
python server/main.py
```

Проверка встроенным MCP-клиентом:

```powershell
python server/tests/smoke_mcp.py --with-harness --with-domain
```

`--with-harness` проверяет красную мутацию (`mutation_red: true`). У всех 19 DSH-навыков есть
собственный `scripts/harness.py`; `run_harness(skill, mutate=True)` для dev-run/external без
среды даёт `exit 2` (JDK/Gradle/Minecraft/браузерный MCP), это штатная граница.

## Браузерный MCP в режиме Mamoru MCP

В `dependencies` корневого `package.json` закреплён `@playwright/mcp@0.0.88` (нужен Node.js 20+).
В `cordis.patch.yml` второй клиент `id: mcp-browser`, `serverName: browser`, `transport: stdio`
запускает `node .../@playwright/mcp/cli.js` с `--executable-path <Brave>/brave.exe --headless --viewport-size 1280,900`.
Отдельный Chromium не скачивается: используется установленный Brave Browser (Chromium-совместимый
`brave.exe`; по умолчанию `C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe`,
другой путь задаётся `MAMORU_BROWSER_EXE`). Профиль и снимки
лежат в `%USERPROFILE%\.dsh\mamoru-browser\`; личный профиль браузера не затрагивается.
DSH покажет инструменты как `mcp__browser__browser_*`, рядом с `mcp__mamoru__*`.

Проверка:

```powershell
npm install --prefix <путь к mamoru-dsh-plugins> --omit=dev
python server/tests/smoke_browser_mcp.py
```

Smoke занимает несколько секунд, открывает `https://example.com` в headless Brave, проверяет
`navigator.brave` и снимок DOM. Изменения в `cordis.patch.yml` применяются после перезапуска DSH; уже открытая
сессия новые инструменты не получает. Навык `browse-like-user` в режиме Mamoru MCP работает
с этим браузером по страницам сайтов, а не через запросы к внутренним API.

## Источник и синхронизация

Сервер перенесён копией из `mamoru-qwen-plugins/server/`; DSH-версия — единственная,
которую использует режим Mamoru MCP. Правки в сервере Qwen-репозитория при необходимости
переносятся сюда вручную с адаптацией под DSH-профиль (`server/agents/deepseek.json`).
Изменения навыков между средами сверяются `sync_skills.py` из `mamoru-qwen-plugins`
(`status` / `diff` / `copy`); проза и `harness.py` у сред разные и переносятся с адаптацией.
