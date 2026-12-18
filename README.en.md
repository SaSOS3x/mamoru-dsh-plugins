# mamoru-dsh-plugins

[Русская версия](README.md)

A port of my [mamoru-claude-plugins](https://github.com/SaSOS3x/mamoru-claude-plugins) skills
(a Claude Code plugin marketplace) to **DeepSeek Harness**. Nineteen skills grown out of real
work: porting the DeceasedCraft modpack to Minecraft 1.21.1 NeoForge, the Space Journey mod, large
Windows batch scripts, long projects with subagents, and looking up prices on marketplaces. Plus
the local `mamoru-guide` entry skill for the **Mamoru MCP** mode, where the `mamoru` MCP server
from [mamoru-qwen-plugins](https://github.com/SaSOS3x/mamoru-qwen-plugins) serves the skills.

Skills live flat in `skills/<name>/SKILL.md` because DSH scans only `<root>/<name>/SKILL.md` and
ignores nested trees. The three original plugins (`agent-workflow`, `minecraft-modding`,
`writing-and-scripts`) survive only as groups in the table below.

## Install

This repository is the npm package `mamoru-dsh-plugins`, which declares a DSH bundle
(`"dsh": { "bundle": { "patch": "./cordis.patch.yml" } }`). Two ways work; one is enough.

### Option 1: the DSH plugin manager (primary)

1. The repository must be reachable over HTTPS (GitHub). Publishing to the npm registry is not
   needed: installation goes straight from Git.
2. Open DSH -> **Plugins** (or **Settings -> Plugins**) -> install a plugin from a Git repository ->
   enter `https://github.com/SaSOS3x/mamoru-dsh-plugins`.
3. After installation the plugin `mamoru-dsh-plugins` appears in the list and is enabled; its
   `preset-mamoru-work`, `preset-mamoru-minecraft-work` and `preset-mamoru-mcp` rows add the modes; enable them in the plugin card. Load a skill with `skill <name>` or
   invoke it as `/name`.

Update with the **Update** button (reinstalls the latest commit of the branch) or by installing the
same address again. Changes under `skills/` arrive with the package update.

The same can be done from a terminal (the same profile the app uses):

```powershell
dsh plugin --profile <profile> add https://github.com/SaSOS3x/mamoru-dsh-plugins
```

### Option 2: without the plugin manager

Junctions per skill under `%USERPROFILE%\.dsh\skills`: DSH scans that root and watches it, so edits
in the repository are live without reinstalling.

```powershell
powershell -NoProfile -File install.ps1
```

Other modes:

```powershell
powershell -NoProfile -File install.ps1 -List     # what is installed and where it points
powershell -NoProfile -File install.ps1 -Copy     # copies instead of links
powershell -NoProfile -File install.ps1 -Remove   # remove the links
```

If the execution policy blocks an unsigned script, add `-ExecutionPolicy Bypass` to the command
line; the file is plain text and can be read first. `-SkillsRoot` installs into another root, for
example `<project>\.dsh\skills`, so the skills apply to one project only.

Do not use both options at once: the skills would be listed twice (the filesystem provider wins over
the package provider, but the duplication is still confusing).

### Package layout

| File | Role |
|---|---|
| `package.json` | name, version, `exports`, `files`, and the bundle declaration `dsh.bundle.patch` |
| `cordis.patch.yml` | the bundle layer: inserts three modes, `preset-mamoru-work`, `preset-mamoru-minecraft-work` and `preset-mamoru-mcp` |
| `lib/core.js`, `lib/minecraft.js`, `lib/mcp.js` | component providers: read `skills/<component>/<skill>/SKILL.md` |
| `lib/provider.js` | shared provider code (frontmatter, catalog, body loading per the `@deepseek-ai/dsh-skill` contract) |
| `lib/index.js` | aggregate `mamoru-skills` plugin for old profiles: registers both components |
| `skills/core/`, `skills/minecraft/` | the DSH versions of the skills, split by component and packed whole |
| `skills/mcp/mamoru-guide/` | the local entry skill of the Mamoru MCP mode: teaches calling `mcp__mamoru__*` |
| `server/` | bundled MCP server: `main.py`, `catalog.json`, `agents/deepseek.json`, `requirements.txt`, test `tests/smoke_mcp.py` |

The package has no npm dependencies: the provider uses Node built-ins only, so a Git install pulls
nothing from the registry.

## Modes and components

One package, but it adds **three agent presets**, and each preset mounts its own skills:

| Mode | Profile id | Skills inside |
|---|---|---|
| `mamoru-work` | `preset-mamoru-work` | `core` only: journal, delegation, skill-forge, audit, tests, shell, docs, browsing |
| `mamoru-minecraft-work` | `preset-mamoru-minecraft-work` | `core` + `minecraft`: NeoForge 1.21.1, pack ports, worldgen, KubeJS, TPS |
| `mamoru-mcp` | `preset-mamoru-mcp` | the local `mamoru-guide` entry skill + the `mamoru` MCP server (stdio): 19 DSH skills and domain tools + Playwright MCP for `browse-like-user` |

A preset mounts its skill provider in its own scope, so `mamoru-work` does not see Minecraft skills,
while `mamoru-minecraft-work` sees both components. The shipped Standard, PTC, Minimal and Creator
modes do not load these skills: they have their own tool sets and prompts.

Enable the modes in Plugins → `mamoru-dsh-plugins` (new rows are off by default, including
`preset-mamoru-mcp`), then pick the mode for a new task.

### Mamoru MCP mode

The preset mounts two `@deepseek-ai/dsh-mcp-client` entries (stdio). The first one, `serverName: mamoru`,
runs the **bundled server of this same package**: `python <mamoru-dsh-plugins>/server/main.py`. The only
local skill in the mode is the `mamoru-guide` entry skill (`skills/mcp/mamoru-guide/`). The
server reads the DSH skill version from this repository's `skills/core` and `skills/minecraft`
(19 skills: `windows-shell-dsh`, `windows-shell-dev`, `session-error-audit`,
`port-from-1182-pack`, and the same-name ones shared with Qwen) via
`server/agents/deepseek.json` -> `skills_source: skills`. The server catalog is
`server/catalog.json` (19 entries). There is no runtime dependency on `mamoru-qwen-plugins`:
this is a separate DSH copy of the server.

In DSH the tools appear as `mcp__mamoru__catalog`, `mcp__mamoru__get_skill`, and so on. The
default agent of this server is `deepseek`, so `mcp__mamoru__catalog()` and
`mcp__mamoru__get_skill(name)` already return the DSH version. Explicit `agent="deepseek"` is
accepted too; the Qwen profile does not exist in this server. `run_harness(skill, mutate=True)`
runs the DSH skill's `scripts/harness.py`: all 19 skills have a `## Harness` section and a class
`static`, `windows`, `dev-run`, or `external`. `exit 0` = verified, `1` = failure, `2` =
environment not ready (JDK/Gradle/Minecraft or browser MCP); `mutate=True` gives a red mutation.

The second entry, `serverName: browser`, is the official **Playwright MCP** `@playwright/mcp@0.0.88`.
It runs a real Brave browser (headless, 1280×900) with a dedicated persistent profile under
`%USERPROFILE%\.dsh\mamoru-browser\`; it does not touch the user's Brave profile. Its tools appear as
`mcp__browser__browser_*`; `browse-like-user` uses them to read and interact with the loaded page.
The `mamoru` server receives `MAMORU_BROWSER_MCP=1`, so after a restart
`run_harness("browse-like-user")` knows that the browser environment of this mode is connected.

Requirements:

1. Python 3.11+ and `python -m pip install -r server/requirements.txt` from the installed
   `mamoru-dsh-plugins` package (`mcp[cli]>=1,<2`; mcp 2.x is incompatible). On this PC:
   `python -m pip install -r "C:\Users\Alexandr\.dsh\profiles\desktop\node_modules\mamoru-dsh-plugins\server\requirements.txt"`.
2. No `mamoru-qwen-plugins` clone or junction is needed anymore. The server, catalog, and
   skills live inside `mamoru-dsh-plugins` and are included in the npm package `files`.
3. Node.js 20+ and Brave Browser. `@playwright/mcp@0.0.88` is a package dependency; for a manual
   copy run `npm install --prefix <mamoru-dsh-plugins> --omit=dev`. No separate Chromium download is
   needed: Playwright launches `brave.exe` by explicit path via `--executable-path`. The default is
   `C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe`; set `MAMORU_BROWSER_EXE`
   before starting DSH to use another path. Smoke test: `python server/tests/smoke_browser_mcp.py`.
4. Restart DSH after updating the plugin and pick the mode for a new task; the running session does
   not load the new server into an already-open task.

Skill version sync: `mamoru-qwen-plugins` contains `sync_skills.py`.
`python sync_skills.py status` shows which DSH and Qwen files are identical, differ, or exist on
one side only; `diff <skill> <file>` prints a unified diff; `copy <skill> <file> --from dsh|qwen`
copies one file (script, test, reference) with LF normalization. Prose (`SKILL.md`,
`CHANGELOG.md`) differs per environment on purpose and is ported manually with shell/tool
adaptation (`copy` requires `--force` for it). Name map: Qwen `windows-shell` = merge of DSH
`windows-shell-dsh` + `windows-shell-dev`; Qwen `modpack-port-neoforge/references/port-from-1182.md`
is the former DSH `port-from-1182-pack`; DSH `session-error-audit` is `archive/session-error-audit`
in Qwen. Each environment has its own `mamoru-guide` and its own `scripts/harness.py`: DSH
harnesses check the DSH text/PowerShell 5.1, Qwen harnesses check the Qwen text/cmd.exe.
`server/` is a copy of `mamoru-qwen-plugins/server/`; server changes are ported here manually
with DSH bindings.

The MCP row sets `toolCallTimeoutMs: 660000`: `run_harness` with `mutate=true` may run for minutes,
and the MCP client's 60 s default would cut it off. If the server fails to start,
`failOnStartupError: true` makes preset activation fail instead of silently giving a mode without
skills. DSH does not support MCP prompts (`/mamoru_<name>`) — use the server's tools; the
`mamoru://...` resources return the DSH version from this repository.

Compatibility: DSH 0.2.2 dropped the `@deepseek-ai/dsh-tool-subagent-control/list-agents` subpath;
child discovery now ships inside `dsh-tool-subagent-control`. 1.2.1 removes that row from both
modes. While the row is present (DSH 0.2.1 and older), the mode counts as broken: DSH hides it from
the mode picker and refuses to open sessions recorded under it (this concerns pre-1.2.1 mode
versions; the row is now removed in all three modes).

## Skills

| Group | Skill | Turns on for |
|---|---|---|
| core | `project-journal` | any multi-step project: tasks, plan check, a journal entry after every step, journal compaction |
| | `agent-delegation` | before `subagent`, `subagent_fork`, `send_message`, `workflow`: model, prompt, review of a report |
| | `session-error-audit` | once per stage: failed tool calls from the DSH session logs, lessons that were never written down |
| | `skill-forge` | turning verified experience into a skill or improving an existing one |
| | `test-mutations` | proving with mutations that a check catches what it promises |
| | `windows-shell-dsh` | Windows in DSH: PowerShell 5.1, python.exe, JDK, encodings, exit codes |
| | `browse-like-user` | live prices and delivery on websites through a browser MCP, without captchas |
| minecraft | `kubejs-neoforge-2101` | KubeJS 2101 scripts, porting from 1.20.1, Rhino errors |
| | `neoforge-mod-configs` | 1.21.1 mod configs: which file, when it is read, why it did not apply |
| | `modpack-port-neoforge` | porting a pack 1.20.1 Forge -> 1.21.1 NeoForge with converters |
| | `port-from-1182-pack` | porting content that exists only in a 1.18.2 pack |
| | `lostcities-biome-zones-mixin` | biome zones by rule, mixin, a city-free strip at the border |
| | `minecraft-worldgen-density-1-21` | terrain: density functions, TerraBlender, measuring without starting the game |
| | `tps-optimization-neoforge` | lag: spark profiles, cause, before/after report |
| | `neoforge-dev-experiments` | autotests of your own mod in Gradle dev runs |
| | `sinytra-connector-server-patch` | server patch for a Fabric mod on NeoForge via Connector: ITransformer, mixins, accessor, DSBG |
| core | `readable-docs` | texts for people and the layout of a student report in docx |
| | `windows-shell-dev` | large .bat/.cmd scripts with embedded PowerShell |
| mcp | `mamoru-guide` | entry to the Mamoru MCP mode: `mcp__mamoru__catalog` → `get_skill(name, agent="deepseek")` → domain tools |

Every skill ships a `CHANGELOG.md` (what changed, when, why) and, where needed, `scripts/`,
`references/`, `tests/`. Skill development journals live in `skills-lab/`.

## What changed in the port

The full specification is in [docs/PORTING.md](docs/PORTING.md). In short:

- **Layout.** `plugins/<plugin>/skills/<skill>/` became flat `skills/<skill>/`.
- **Metadata.** Only `name` (kebab-case, equal to the folder) and `description` up to 500
  characters, because the DSH catalog truncates descriptions there; triggers come first.
- **Tools.** `Bash` -> `pwsh` (Windows PowerShell 5.1 on Windows), `Read/Write/Edit` ->
  `read/write/edit`, `Agent` -> `subagent`/`subagent_fork`, `SendMessage` -> `send_message`,
  `Workflow` -> `workflow`, `TodoWrite` -> `todo_write`, `AskUserQuestion` -> `ask_user_question`.
- **Models.** `deepseek-flash` and `deepseek-v4-pro` with `off`/`low`/`high`/`max` effort instead of
  Opus/Sonnet/Haiku; the choice table is rewritten by principle, older measurements stay labelled
  as history.
- **Scripts.** DSH has no `CLAUDE_SKILL_DIR`: calls use paths relative to the skill folder that DSH
  prints as `Base directory for this skill`.
- **Session logs.** `session-error-audit` reads DSH logs
  (`%USERPROFILE%\.dsh\sessions\...\session.v4.jsonl.zstd`, Zstandard frames) or a `/export` ZIP;
  the audit scripts were rewritten for DSH events.
- **Windows shell.** The original `windows-shell-claude-code` (Git Bash) became
  `windows-shell-dsh` (Windows PowerShell 5.1): Git Bash traps moved to history, PowerShell, python
  and JDK traps added.
- **Browser.** DSH has no built-in browser; in `mamoru-mcp` mode it uses the official Playwright MCP. `browse-like-user` describes
  actions rather than another product's tool names.

## Development

- Edit `skills/<name>/SKILL.md` and add an entry to `skills/<name>/CHANGELOG.md` (what, when, why).
  A decision with a recorded reason is not reverted without a new argument.
- Before a commit run `python check_skills.py`: frontmatter (name and description length), leftover
  Claude Code paths, references to skill files, and the CHANGELOG rule for changed skills.
- Commit, then refresh the installation (`git pull`, or `install.ps1 -Copy -Force`).

## Known limitations

- `windows-shell-dsh`, `session-error-audit` and `agent-delegation` were checked on one machine
  (Windows 11, DSH 0.2.1-rc.5); the text marks what was not re-measured in DSH.
- The Minecraft skills were verified on real projects under Claude Code; commands are translated to
  PowerShell 5.1, but the runs themselves were not repeated in DSH.
- The browser skill needs a browser MCP server; `mamoru-mcp` ships one. Other modes without it only report what is missing.
- Session audit over compressed logs needs `python -m pip install zstandard`, or `zstd.exe` on PATH.
