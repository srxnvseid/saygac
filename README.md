<p align="center"><img src="src/saygac/ui/qml/icons/app.svg" width="88" alt=""></p>
<h1 align="center">Saygac</h1>
<p align="center"><b>See what every task costs, across your AI coding agents.</b><br>
Claude Code · Codex · GitHub Copilot · OpenCode · Gemini CLI · Cline · Roo Code<br>
Kilo Code · Qwen Code · Goose · Pi · Antigravity · Grok Build · DeepSeek Harness · Kimi Code · Cursor<br>
English · <a href="README.az.md">Azərbaycanca</a> · <a href="README.ru.md">Русский</a></p>

Saygac is a small Windows app that reads the logs your coding agents already keep, and shows tokens, cost and time
**per task**, not only per month. Everything stays on your PC. *Sayğac* is the Azerbaijani word for a meter.

![The home screen: cost of the last 30 days, a chart by agent, and the running task](docs/images/home.png)

## Install

1. Download `Saygac-Setup` from the [latest release](https://github.com/srxnvseid/saygac/releases/latest).
2. Run it. No administrator password is needed.
3. Read and accept the terms and the privacy policy. Your past sessions appear within seconds.

Windows may say "Windows protected your PC", because the installer is not signed yet. Compare the SHA-256 with the
one in the release notes, then choose **More info** and **Run anyway**. Windows 10 and 11, 64-bit.

## What it does

- **Cost per task.** Work on the same Git branch is one task, even when you switch agents. On `main`, each session is a task.
- **Start and stop a task** yourself, and everything your agents do in that folder until then belongs to it.
- **Logs while you work.** New responses show up within seconds, with the agent and model that wrote them.
- **Rename, merge and move.** Put sessions where they belong. Every change can be undone.
- **One set of numbers.** Every response belongs to exactly one task, so tasks, sessions, agents and totals always agree.
- **Next to the clock.** Point at the icon to see today's cost. Click it for today by agent, the month, and the running task.
- **Monthly budget** with a notice at 80% and at 100%.
- **What you really pay:** type in your plans and extra credits, and see what your use is worth at API prices and about how much
  of your money went to each task.
- **Your own prices** for models that are new or cheaper for you. Unknown prices are shown as unknown, never as zero.
- **CSV export** of everything.
- **Updates** are downloaded for you and installed when you say so, with a way back to an earlier version.

<img src="docs/images/tray.png" width="300" alt="Next to the clock: today by agent, the month and the running task">

![One task with two agents: cost, kinds of tokens, models and sessions](docs/images/task.png)

## What it can read

| Agent | Sessions | Tokens and cost | Where it looks |
|---|---|---|---|
| Claude Code | Yes | Yes | `~/.claude/projects` |
| Codex | Yes | Yes | `~/.codex/sessions` |
| GitHub Copilot, command line and VS Code agent | Yes | Yes, its own cost | `~/.copilot/session-state` |
| OpenCode | Yes | Yes, its own cost when it reports one | `~/.local/share/opencode` |
| Gemini CLI | Yes | Yes | `~/.gemini/tmp` |
| Cline | Yes | Yes, its own cost when it reports one | VS Code, `~/.cline/data` |
| Roo Code | Yes | Yes, its own cost when it reports one | VS Code |
| Kilo Code | Yes | Yes, its own cost when it reports one | VS Code, `~/.local/share/kilo` |
| Qwen Code | Yes | Yes | `~/.qwen/projects` |
| Goose 1.42 and newer | Yes | Yes, its own cost when it reports one | `%APPDATA%\Block\goose` |
| Pi | Yes | Yes, its own cost when it reports one | `~/.pi/agent/sessions` |
| Antigravity | Yes | Yes | `~/.gemini/antigravity`, `antigravity-ide` |
| Grok Build | Yes | Yes, its own cost when it reports one | `~/.grok/sessions` |
| DeepSeek Harness | Yes | Yes | `~/.dsh/sessions` |
| Kimi Code | Yes | Yes | `~/.kimi-code/sessions`, `~/.kimi/sessions` |
| Cursor | Yes | No, it keeps them in your online account | `%APPDATA%\Cursor` |

Claude Code, Codex, GitHub Copilot, OpenCode and Antigravity were tried with real logs. The others follow their published log
formats and were tested with made-up files. If a number looks wrong, please open an issue.

`CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `COPILOT_HOME`, `GEMINI_CLI_HOME`, `GOOSE_PATH_ROOT`, `PI_CODING_AGENT_DIR`, `GROK_HOME`,
`DSH_HOME`, `KIMI_CODE_HOME` and `XDG_DATA_HOME` are respected.

## About the cost

The amount is what the same tokens would cost **through the API**. With a subscription you pay your plan instead, so it is
not your bill. It includes cache reads and writes, higher prices for long prompts, fast mode and web searches for Claude.
DeepSeek's higher prices at busy hours are included, but not its lower prices on Chinese public holidays. It does not know
about discounts, taxes, regional prices or Codex speed modes. Prices are in [prices.json](src/saygac/prices.json), with the
date they were checked.

## Privacy

There is no account, no server and no statistics. Saygac never keeps prompts, answers or code. It keeps numbers, session
titles, folder paths and branch names in a database on your PC. The only connection it makes is to GitHub, to look for a
new version and download it, and you can turn that off.

[Privacy policy](src/saygac/legal/privacy.en.md) · [Terms of use](src/saygac/legal/terms.en.md) · [Security](SECURITY.md)

## Run it from source

```powershell
git clone https://github.com/srxnvseid/saygac
cd saygac
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m saygac --demo
```

`--demo` shows made-up data. Without it, Saygac reads your own logs. To build the installer, see [docs/BUILD.md](docs/BUILD.md).
To add an agent, write one class in [readers.py](src/saygac/readers.py).

## Licence

[MIT](LICENSE). Not made or approved by the makers of any of these agents.
[Other people's software in Saygac](docs/THIRD-PARTY.md).
