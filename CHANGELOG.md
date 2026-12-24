# Changelog

Versions follow [Semantic Versioning](https://semver.org). Installers are under [Releases](https://github.com/srxnvseid/saygac/releases).

## 0.4.0 (2026-12-25)

- Updates download in the background, so only the restart is left. Settings turns it off
- Downloads are several times faster on networks where GitHub is slow: the file comes in 8 parts at once. A dropped part goes on where it stopped, and a failed check or download is tried again by itself
- After an update Saygac says which version is running
- Home has a shortcut to report a problem on GitHub
- The privacy policy is shown again, because new versions are now downloaded without asking
- The installer adds a desktop icon, unless you untick it

## 0.3.3 (2026-12-24)

- Settings has a link to the GitHub page of the developer

## 0.3.2 (2026-12-24)

- Clicking quickly from screen to screen no longer freezes the window while an agent works. It shows the last sums until the new ones are ready
- A screen is only built again when something has changed, and the price forms under Agents when they are opened

## 0.3.1 (2026-12-24)

- Changing screens no longer freezes the window on a long log. The sums are worked out in the background and kept until the log changes
- Rows stay in place while an agent works, so clicks, tooltips and the keyboard focus are no longer lost every few seconds
- "Working now" goes away when a session has gone quiet
- A half-finished rename is closed when another task is opened

## 0.3.0 (2026-12-24)

- Antigravity: tokens, models, cost and branches, also for its IDE. What a helper agent did counts for the conversation that called it
- Four more agents: Grok Build, DeepSeek Harness and Kimi Code with tokens and cost, and the sessions of Cursor
- Prices of Gemini 4 Argon, Grok, DeepSeek with its busy hours, Kimi, GLM, MiniMax, Mistral, Qwen 3.8 Max, Muse Wonder and Composer
- What you really pay: type in your plans and extra credits, and see them next to the API value, with an estimated share for each task
- Reading a database no longer leaves two small SQLite files next to it
- The privacy policy is shown again, because more files are read

## 0.2.0 (2026-12-24)

- Eight more agents: GitHub Copilot, Gemini CLI, Cline, Roo Code, Kilo Code, Qwen Code, Goose and Pi
- Next to the clock: today's cost when you point at the icon, and a small window with today by agent, the month and the running task
- Prices of Gemini models, including the ones that change on 1 January 2027
- The terms and the privacy policy are shown again, because more agents are read

## 0.1.0 (2026-12-24)

First version.

- Reads Claude Code, Codex and OpenCode with tokens and cost, and lists Antigravity sessions
- Tasks by Git branch, by session, or started and stopped by hand
- Rename, merge and move, with undo
- Monthly budget, own prices, CSV export
- Terms of use and privacy policy in Azerbaijani and English
- Installer, updates, and going back to an earlier version
