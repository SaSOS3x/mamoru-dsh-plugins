---
name: mamoru-guide
description: 'Точка входа в навыки Mamoru через локальный MCP-сервер mamoru (режим Mamoru MCP). Загружай до кода: NeoForge/KubeJS/порт сборки/worldgen/TPS, .bat/.cmd и оболочка Windows, дневник проекта, приёмка субагента, skill-forge, docx-отчёты, живые цены. Вызови mcp__mamoru__catalog, затем mcp__mamoru__get_skill(name).'
---
# Mamoru guide для DeepSeek Harness

У Mamoru две версии навыков. DSH-версия живёт в этом репозитории
(`mamoru-dsh-plugins`: `skills/core/<name>/`, `skills/minecraft/<name>/`, 19 навыков).
Встроенный MCP-сервер `mamoru` (`server/main.py` этого плагина) запускается режимом
Mamoru MCP и отдаёт именно её: агент по умолчанию в сервере — `deepseek`. Qwen-версия
(16 навыков, имена вроде `windows-shell`) живёт отдельно в `mamoru-qwen-plugins` и для DSH
не используется. Локально в режиме установлен только этот проводник.

Инструменты сервера DSH регистрирует с префиксом `mcp__mamoru__`: `catalog`, `get_skill`,
`get_reference`, `run_harness`, `agents`, `lab_index`, `get_lab_journal` и доменные
`config_probe`, `kubejs_lint`, `port_check`, `quest_lint`, `journal_lint`, `journal_compact`,
`spark_summary`, `spark_chains`, `check_text`, `check_layout`, `env_probe`, `analyze_batch`.

## Зачем MCP

Локализация данных: сначала `catalog` даёт короткие описания и триггеры, затем
`get_skill(name)` загружает в контекст только тело нужного навыка. Не нужно читать все
`SKILL.md` или держать их в промпте; доменные tools и `run_harness` сразу дают готовые
проверки. Это удобный и экономный способ работать, а не набор запретов: прямой доступ к
файлам остаётся на усмотрение агента.

## Порядок работы

1. `mcp__mamoru__catalog()` → 19 DSH-навыков этого репозитория; сопоставь задачу с
   `triggers` / `description` / `paths`. У DSH-версии свои имена: `windows-shell-dsh`
   (оболочка DSH, PowerShell 5.1), `windows-shell-dev` (большие `.bat`/`.cmd`),
   `session-error-audit`, `port-from-1182-pack`.
2. `mcp__mamoru__get_skill(name)` → DSH-тело навыка ТОЧНО; не выдумывай содержимое.
   Ответ: `body` (DSH-версия без вставок), `base_dir` (папка навыка для относительных путей
   к его скриптам и референсам), `profile` (источник навыков, оболочка, модели).
   `agent="deepseek"` — значение по умолчанию; Qwen-профиля в этом сервере нет.
3. Предпочитай доменные tools пересказу прозы: `config_probe`, `kubejs_lint`, `port_check`,
   `quest_lint`, `journal_lint`, `journal_compact`, `spark_summary`, `spark_chains`,
   `check_text`, `check_layout`, `env_probe`, `analyze_batch`. Их скрипты лежат в папках
   этих же DSH-навыков (`env_probe` — в `windows-shell-dsh`, `analyze_batch` — в
   `windows-shell-dev`), это общий инструмент, а не текст навыка.
4. Перед «готово»: `mcp__mamoru__run_harness(skill)` → `exit` 0; для static-навыков также
   `mutate=True` → `mutation_red: true`. У всех 19 DSH-навыков есть собственный `harness.py`
   в папке навыка, и `run_harness` запускает именно его. `exit` 1 = провал, `exit` 2 =
   среда не готова (JDK/Gradle/Minecraft/браузерный MCP) — честно скажи, что не проверено.
5. Референсы: `mcp__mamoru__get_reference(skill, file)`. Журналы разработки:
   `mcp__mamoru__lab_index` → `mcp__mamoru__get_lab_journal(name)` (`archive=True` — архив).
   Читай журнал перед правкой навыка и при разборе прошлых решений.

## Окружение DSH

- Оболочка на Windows — `pwsh`, это Windows PowerShell 5.1 (не cmd.exe, не PowerShell 7).
  Для неё навык `windows-shell-dsh`; для файлов `.bat`/`.cmd` — `windows-shell-dev`.
- Модели: готовый путь и ошибку легко заметить — `deepseek-flash`; нет готового пути или
  ошибку трудно заметить — `deepseek-v4-pro`; `reasoningEffort`: `off` / `low` / `high` / `max`.
- Поле `profile` ответа `get_skill` или `mcp__mamoru__agents` показывает `skills_source`:
  путь `skills` этого репозитория (переопределяется `MAMORU_DSH_SKILLS`, по умолчанию не нужен).

## Один сервер — одна версия

Этот сервер отдаёт только DSH-версию навыков. Qwen-версия и её сервер живут отдельно в
`mamoru-qwen-plugins`; изменения навыков синхронизируются `sync_skills.py` оттуда. Не
выдавай Qwen-имена (`windows-shell`) или Qwen-тела за DSH-версию.

## Сосуществование со встроенными навыками DSH

- Механика брифинга субагентов → встроенный `agent-delegation`; приёмка/границы/экономика → mamoru.
- Упаковка плагинов DSH → `dsh-doc`; гейт качества навыков (красная мутация + CHANGELOG
  «что/когда/почему») → mamoru `skill-forge`. НЕ удалять skill-forge.
- Ревью/оркестрация → встроенные средства; доменные проверки → mamoru tools.

Если сервер недоступен (нет инструментов `mcp__mamoru__*` или вызов падает) — скажи об этом
прямо и не подменяй навыки догадками.
