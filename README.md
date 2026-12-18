# mamoru-dsh-plugins

[English version](README.en.md)

Порт моих навыков из [mamoru-claude-plugins](https://github.com/SaSOS3x/mamoru-claude-plugins)
(маркетплейс плагинов Claude Code) в **DeepSeek Harness**. Девятнадцать навыков, собранных на реальной
работе: порт сборки DeceasedCraft на NeoForge 1.21.1, мод Space Journey, большие .bat-скрипты для
Windows, длинные проекты с подагентами и поиск товаров на маркетплейсах. Плюс локальный
проводник `mamoru-guide` для режима **Mamoru MCP**, где навыки отдаёт MCP-сервер `mamoru`
из [mamoru-qwen-plugins](https://github.com/SaSOS3x/mamoru-qwen-plugins).

Навыки лежат плоско в `skills/<имя>/SKILL.md`: DSH видит только такой корень и вложенные деревья не
сканирует. Три исходных плагина (`agent-workflow`, `minecraft-modding`, `writing-and-scripts`)
остались смысловыми группами в таблице ниже.

## Установка

Репозиторий — это npm-пакет `mamoru-dsh-plugins`, который объявляет bundle для DSH
(`"dsh": { "bundle": { "patch": "./cordis.patch.yml" } }`). Поэтому работают два способа, и
достаточно одного из них.

### Способ 1: менеджер плагинов DSH (основной)

1. Репозиторий должен быть доступен по HTTPS (GitHub). Публиковать пакет в npm-реестр не нужно:
   установка идёт прямо из Git.
2. Откройте DSH → **Plugins** (или **Settings → Plugins**) → установка плагина из Git-репозитория →
   укажите `https://github.com/SaSOS3x/mamoru-dsh-plugins`.
3. После установки плагин `mamoru-dsh-plugins` появится в списке. В его карточке включи
   `preset-mamoru-work`, `preset-mamoru-minecraft-work` и `preset-mamoru-mcp` (новые строки по
   умолчанию выключены).
   В новом задании выбери нужный режим; навык грузится командой `skill <имя>` или `/имя`.

Обновление: кнопка **Update** у плагина (переустанавливает последний коммит ветки) или установка
того же адреса заново. Изменения в `skills/` подхватываются после обновления пакета.

Проверить установку можно и из терминала (тот же профиль, что у приложения):

```powershell
dsh plugin --profile <профиль> add https://github.com/SaSOS3x/mamoru-dsh-plugins
```

### Способ 2: без менеджера плагинов

Ссылки (junction) на каждый навык в `%USERPROFILE%\.dsh\skills` — DSH сканирует этот корень и
следит за ним, поэтому правки в репозитории видны без переустановки:

```powershell
powershell -NoProfile -File install.ps1
```

Другие режимы:

```powershell
powershell -NoProfile -File install.ps1 -List     # что установлено и куда смотрит
powershell -NoProfile -File install.ps1 -Copy     # копиями, без ссылок
powershell -NoProfile -File install.ps1 -Remove   # убрать ссылки
```

Если политика выполнения блокирует неподписанный скрипт, добавьте в строку
`-ExecutionPolicy Bypass`: файл текстовый, его можно прочитать перед запуском. Другой корень
задаётся ключом `-SkillsRoot`, например `<проект>\.dsh\skills`, чтобы навыки действовали только в
одном проекте.

Не ставьте оба способа сразу: навыки будут видны дважды (файловый провайдер выигрывает у
пакетного, но путаницы это не отменяет).

### Как устроен пакет

| Файл | Роль |
|---|---|
| `package.json` | имя, версия, `exports`, `files` и объявление bundle: `dsh.bundle.patch` |
| `cordis.patch.yml` | слой bundle: вставляет три режима, `preset-mamoru-work`, `preset-mamoru-minecraft-work` и `preset-mamoru-mcp` |
| `lib/core.js`, `lib/minecraft.js`, `lib/mcp.js` | провайдеры навыков для режимов: читают `skills/<компонент>/<навык>/SKILL.md` |
| `lib/provider.js` | общий код провайдера (фронтматтер, каталог, выдача текста по контракту `@deepseek-ai/dsh-skill`) |
| `lib/index.js` | агрегатный плагин `mamoru-skills` для старых профилей: регистрирует оба компонента сразу |
| `skills/core/`, `skills/minecraft/` | DSH-версии навыков, разложенные по компонентам; попадают в пакет целиком |
| `skills/mcp/mamoru-guide/` | локальный проводник режима Mamoru MCP: учит вызывать `mcp__mamoru__*` |
| `server/` | встроенный MCP-сервер: `main.py`, `catalog.json`, `agents/deepseek.json`, `requirements.txt`, тест `tests/smoke_mcp.py` |

Зависимостей npm у пакета нет: провайдер использует только встроенные модули Node, поэтому установка
из Git не тянет ничего из реестра.

## Режимы и компоненты

Пакет один, но он добавляет **три режима (agent preset)**, и каждый сам монтирует свои навыки:

| Режим | id в профиле | Навыки внутри |
|---|---|---|
| `mamoru-work` | `preset-mamoru-work` | только `core`: журнал, делегирование, skill-forge, аудит, тесты, оболочка, тексты, браузер |
| `mamoru-minecraft-work` | `preset-mamoru-minecraft-work` | `core` + `minecraft`: NeoForge 1.21.1, порты сборок, worldgen, KubeJS, TPS |
| `mamoru-mcp` | `preset-mamoru-mcp` | локальный проводник `mamoru-guide` + MCP-сервер `mamoru` (stdio): 19 DSH-навыков из `skills/core` и `skills/minecraft` и доменные tools + браузерный MCP Playwright для навыка `browse-like-user` |

Режим монтирует провайдер навыков в своём scope, поэтому `mamoru-work` не видит
minecraft-навыки, а `mamoru-minecraft-work` видит оба компонента. Штатные Standard, PTC, Minimal
и Creator наши навыки не подключают: у них свои наборы инструментов и промптов.

Включение: Plugins → `mamoru-dsh-plugins` → включить `preset-mamoru-work` и
`preset-mamoru-minecraft-work` (и `preset-mamoru-mcp` для MCP-режима); затем в новом задании
выбрать режим. Отключить ненужный режим можно тем же тумблером.

### Режим Mamoru MCP

Режим монтирует два клиента `@deepseek-ai/dsh-mcp-client` (stdio). Первый со `serverName: mamoru`
запускает **встроенный сервер этого же пакета**: `python <mamoru-dsh-plugins>/server/main.py`. Локально
в режиме установлен только навык-проводник `mamoru-guide` (`skills/mcp/mamoru-guide/`).
Сервер читает DSH-версию навыков из `skills/core` и `skills/minecraft` этого репозитория
(19 навыков: `windows-shell-dsh`, `windows-shell-dev`, `session-error-audit`,
`port-from-1182-pack` и общие имя-в-имя с Qwen) через `server/agents/deepseek.json` ->
`skills_source: skills`. Каталог сервера — `server/catalog.json` (19 записей). Зависимости
от `mamoru-qwen-plugins` во время работы нет: это отдельная DSH-копия сервера.

В DSH инструменты видны как `mcp__mamoru__catalog`, `mcp__mamoru__get_skill` и т. д.
Агент по умолчанию в этом сервере — `deepseek`, поэтому `mcp__mamoru__catalog()` и
`mcp__mamoru__get_skill(name)` уже отдают DSH-версию. Явный `agent="deepseek"` тоже
принимается; Qwen-профиля в этом сервере нет. `run_harness(skill, mutate=True)` запускает
`scripts/harness.py` DSH-навыка: у всех 19 есть секция `## Harness` и класс `static`,
`windows`, `dev-run` или `external`. `exit 0` = проверено, `1` = провал, `2` = среда не
готова (JDK/Gradle/Minecraft или браузерный MCP); `mutate=True` даёт красную мутацию.

Второй клиент — `serverName: browser`, официальный **Playwright MCP** `@playwright/mcp@0.0.88`.
Он даёт настоящий браузер Brave: навигацию, снимок доступности DOM, клики, ввод,
ожидание и чтение загруженной страницы. Инструменты видны как `mcp__browser__browser_*`.
Браузер запускается по первому вызову в headless-режиме с окном 1280×900, отдельным постоянным
профилем `%USERPROFILE%\.dsh\mamoru-browser\profile` и каталогом снимков
`%USERPROFILE%\.dsh\mamoru-browser\output`; личный профиль Brave не используется. Навык
`browse-like-user` работает через эту страницу, а `mcp__mamoru__*` продолжает отдавать навыки.
Сервер `mamoru` получает `MAMORU_BROWSER_MCP=1`, поэтому после перезапуска
`run_harness("browse-like-user")` видит, что браузерная среда режима подключена.

Что нужно для режима:

1. Python 3.11+ и `python -m pip install -r server/requirements.txt` из установленного
   пакета `mamoru-dsh-plugins` (`mcp[cli]>=1,<2`; mcp 2.x несовместим). Для этого ПК:
   `python -m pip install -r "C:\Users\Alexandr\.dsh\profiles\desktop\node_modules\mamoru-dsh-plugins\server\requirements.txt"`.
2. Node.js 20+ и установленный Brave Browser. Зависимость `@playwright/mcp@0.0.88` объявлена
   в `dependencies` пакета, поэтому менеджер плагинов ставит её сам; для копии без менеджера:
   `npm install --prefix <mamoru-dsh-plugins> --omit=dev`. Отдельный Chromium скачивать не нужно:
   Playwright запускает Chromium-совместимый `brave.exe` по явному пути через `--executable-path`.
   По умолчанию это `C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe`;
   другой путь можно задать переменной `MAMORU_BROWSER_EXE` перед запуском DSH. Проверка без агента:
   `python server/tests/smoke_browser_mcp.py` — она подтверждает `navigator.brave` и DOM.
3. Клон или junction `mamoru-qwen-plugins` больше не нужен. Сервер, каталог и навыки уже
   внутри `mamoru-dsh-plugins` (и входят в `files` npm-пакета).
4. Перезапуск DSH после обновления плагина и выбор режима в новом задании: текущий процесс
   не подхватывает новый сервер в уже открытую сессию.

Синхронизация версий навыков: в `mamoru-qwen-plugins` есть `sync_skills.py`.
`python sync_skills.py status` показывает, какие файлы DSH- и Qwen-версий совпадают,
различаются или есть только с одной стороны; `diff <skill> <file>` печатает unified diff;
`copy <skill> <file> --from dsh|qwen` переносит выбранный файл (скрипт, тест, reference) с
нормализацией LF. Проза (`SKILL.md`, `CHANGELOG.md`) у сред разная и переносится вручную с
адаптацией под оболочку и инструменты (`copy` для неё требует `--force`). Карта имён:
Qwen `windows-shell` — слияние DSH `windows-shell-dsh` + `windows-shell-dev`; Qwen
`modpack-port-neoforge/references/port-from-1182.md` — бывший DSH `port-from-1182-pack`;
DSH `session-error-audit` в Qwen — `archive/session-error-audit`. Проводники `mamoru-guide`
у каждой среды свои. `scripts/harness.py` тоже свой: DSH-харнессы проверяют DSH-текст и
PowerShell 5.1, Qwen-харнессы — Qwen-текст и cmd.exe. Сервер в `server/` — копия из
`mamoru-qwen-plugins/server/`; его изменения переносятся сюда вручную с DSH-привязкой.

У MCP-строки `toolCallTimeoutMs: 660000`: `run_harness` с `mutate=true` может идти минуты, а
дефолтные 60 с MCP-клиента его обрезают. Если сервер не поднялся, `failOnStartupError: true`
даёт ошибку активации пресета, а не тихий режим без навыков. MCP-промпты (`/mamoru_<name>`)
DSH не поддерживает — работа идёт через tools сервера; ресурсы `mamoru://...` отдают
DSH-версию этого репозитория.

Совместимость: в DSH 0.2.2 у `@deepseek-ai/dsh-tool-subagent-control` больше нет подпути
`/list-agents` — поиск подагентов входит в сам `dsh-tool-subagent-control`. В 1.2.1 лишняя строка
удалена из обоих режимов. Если строка осталась (DSH 0.2.1 и старше), режим считается сломанным:
DSH убирает его из выбора режимов и не открывает сессии, записанные под этим режимом
(речь про версии режимов до 1.2.1; сейчас строка удалена во всех трёх).

## Навыки

| Группа | Навык | Когда включается |
|---|---|---|
| core | `project-journal` | любой многошаговый проект: задачи, проверка плана, дневник после каждого шага, сжатие дневника |
| | `agent-delegation` | перед вызовом `subagent`, `subagent_fork`, `send_message`, `workflow`: модель, промпт, проверка отчёта |
| | `session-error-audit` | раз в этап: аудит упавших вызовов по журналам DSH, поиск незаписанных уроков |
| | `skill-forge` | из проверенного опыта сделать новый навык или улучшить существующий |
| | `test-mutations` | доказать мутациями, что проверка ловит то, что обещает |
| | `windows-shell-dsh` | Windows в DSH: PowerShell 5.1, python.exe, JDK, кодировки, коды выхода |
| | `browse-like-user` | живые цены и доставка на сайтах через браузерный MCP, без капчи |
| minecraft | `kubejs-neoforge-2101` | KubeJS 2101: скрипты, перенос с 1.20.1, ошибки Rhino |
| | `neoforge-mod-configs` | конфиги модов 1.21.1: какой файл, когда читается, почему не применился |
| | `modpack-port-neoforge` | порт сборки 1.20.1 Forge -> 1.21.1 NeoForge конвертерами |
| | `port-from-1182-pack` | перенос контента из сборки 1.18.2 |
| | `lostcities-biome-zones-mixin` | зоны биомов по правилу, миксин, полоса без городов |
| | `minecraft-worldgen-density-1-21` | рельеф: density-функции, TerraBlender, замер без запуска игры |
| | `tps-optimization-neoforge` | лаги: spark, поиск причины, отчёт до/после |
| | `neoforge-dev-experiments` | автотесты своего мода в Gradle dev-прогонах |
| | `sinytra-connector-server-patch` | серверный патч Fabric-мода под NeoForge через Connector: ITransformer, миксины, accessor, DSBG |
| core | `readable-docs` | тексты для людей и оформление отчёта в docx |
| | `windows-shell-dev` | большие .bat/.cmd со встроенным PowerShell |
| mcp | `mamoru-guide` | вход в режим Mamoru MCP: `mcp__mamoru__catalog` → `get_skill(name, agent="deepseek")` → доменные tools |

У каждого навыка рядом с `SKILL.md` лежит `CHANGELOG.md` (что менялось, когда и почему) и, если
нужно, `scripts/`, `references/`, `tests/`. Историю разработки навыков (журналы с исследованиями и
тестами) репозиторий хранит в `skills-lab/`.

## Чем порт отличается от исходного репозитория

Полная спецификация — в [docs/PORTING.md](docs/PORTING.md). Коротко:

- **Раскладка.** `plugins/<плагин>/skills/<навык>/` заменено на `skills/<компонент>/<навык>/`:
  компоненты (`core`, `minecraft`) монтируются отдельными плагинами, а каждый навык остаётся
  папкой с `SKILL.md` и `CHANGELOG.md`.
- **Метаданные.** У навыка только `name` (kebab-case, совпадает с папкой) и `description` до
  500 знаков: каталог DSH показывает описание урезанным, поэтому триггеры стоят в начале.
- **Инструменты.** `Bash` → `pwsh` (Windows PowerShell 5.1 на Windows), `Read/Write/Edit` →
  `read/write/edit`, `Agent` → `subagent`/`subagent_fork`, `SendMessage` → `send_message`,
  `Workflow` → `workflow`, `TodoWrite` → `todo_write`, `AskUserQuestion` → `ask_user_question`.
- **Модели.** Вместо Opus/Sonnet/Haiku — `deepseek-flash` и `deepseek-v4-pro` с усилиями
  `off`/`low`/`high`/`max`; таблица выбора в `agent-delegation` переписана по принципу, цифры
  старых замеров оставлены как история и подписаны.
- **Скрипты.** Переменной `CLAUDE_SKILL_DIR` в DSH нет: вызовы идут относительными путями от папки
  навыка, которую DSH печатает при загрузке.
- **Журналы сессий.** `session-error-audit` читает журналы DSH
  (`%USERPROFILE%\.dsh\sessions\...\session.v4.jsonl.zstd`, сжатие Zstandard) или ZIP из
  `/export`; скрипты аудита переписаны под события DSH.
- **Оболочка Windows.** Исходный `windows-shell-claude-code` (Git Bash) стал
  `windows-shell-dsh` (Windows PowerShell 5.1): ловушки Git Bash убраны в историю, добавлены
  проверенные ловушки PowerShell, python и JDK.
- **Браузер.** Встроенного браузера в DSH нет, в режиме `mamoru-mcp` подключается официальный
  Playwright MCP; `browse-like-user` по-прежнему описывает действия, а не имена инструментов,
  чтобы навык не ломался при смене браузерного сервера.

## Разработка

- Правка навыка: `skills/<имя>/SKILL.md` и запись в `skills/<имя>/CHANGELOG.md` (что, когда,
  почему). Решение с записанной причиной не отменяется без нового довода.
- Перед коммитом: `python check_skills.py`. Проверяет фронтматтер (имя, длина описания), остатки
  путей Claude Code, ссылки на файлы навыка и правило CHANGELOG (у изменённого навыка должна быть
  новая запись).
- Коммит, затем обновление установки (`git pull` или `install.ps1 -Copy -Force`).

## Известные ограничения

- `windows-shell-dsh`, `session-error-audit` и `agent-delegation` проверены на одной машине
  (Windows 11, DSH 0.2.1-rc.5) и в тексте честно помечено, что в DSH не перемерялось.
- Навыки про Minecraft проверялись на реальных проектах в Claude Code; команды переведены на
  PowerShell 5.1, но сами прогоны в DSH не повторялись.
- Браузерному навыку нужен браузерный MCP-сервер; в режиме `mamoru-mcp` он входит в плагин.
  Если сессия работает в другом режиме без браузерного MCP, навык только скажет, чего не хватает.
- Аудит сессий для сжатых журналов требует `python -m pip install zstandard` или `zstd.exe` в PATH.
