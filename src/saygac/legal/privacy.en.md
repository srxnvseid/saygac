# Privacy policy

Version 4 · 25 December 2026

**In short:** Saygac collects nothing about you. It reads the logs your AI coding agents already keep on this PC, adds up the tokens, and writes the result to a file on the same PC. Nothing is sent to the author or to anyone else.

## 1. Who is responsible

Saygac is made by Said Sarukhanov (srxnvseid on GitHub). There is no account, no server, no statistics, no advertising and no crash reports, so the author does not receive any data about you and cannot see any.

## 2. What Saygac reads

- **Claude Code:** the session files in the .claude folder
- **Codex:** the session files in the .codex folder
- **GitHub Copilot:** the session files in the .copilot folder
- **OpenCode and Kilo Code:** their databases
- **Gemini CLI, Qwen Code and Pi:** the session files in the .gemini, .qwen and .pi folders
- **Cline, Roo Code and Kilo Code:** their task files in the folder of VS Code and similar editors, and in the .cline folder
- **Goose:** its database
- **Antigravity:** its list of conversations and its conversation databases in the .gemini folder
- **Grok Build, DeepSeek Harness and Kimi Code:** the session files in the .grok, .dsh, .kimi-code and .kimi folders
- **Cursor:** the titles, times and folders of its conversations, in its database

These files belong to the agents and also contain your prompts, the answers and parts of your code. Saygac goes through them to find the numbers. It never changes them. You can turn off each agent on the Agents page. Nothing is read before you accept this policy.

## 3. What Saygac keeps

- The time, agent and model of each response, and its number of tokens and cost
- The title the agent gave the session
- The path of the folder and the name of the Git branch
- The names of tasks you type in, your budget, your own prices, and what you pay for your plans and extra credits

**Saygac never keeps prompts, answers or code.** Keep in mind that a title or a folder name can still say something about your work.

## 4. Where it is kept, and for how long

In the Saygac folder inside your Windows user folder (AppData, Local). The log is not encrypted, so anyone who can use your Windows account can read it. It stays until you delete it, also after the agents have removed their own old logs and after you uninstall Saygac. To delete everything, quit Saygac and delete that folder. Settings has a button that opens it.

An export is an ordinary file in the place you choose. Look at it before you share it.

## 5. When Saygac uses the internet

Only to ask **GitHub** for a new version, and to download it. Like every website, GitHub sees your IP address, and its own privacy statement applies. The installed app asks when it starts and once a day, and downloads a new version in the background. It is only installed when you choose it. If GitHub cannot be reached, it tries again every 15 minutes. You can turn off the download, or both, in Settings. GitHub only shows the author the total number of downloads.

Nothing from your log is part of these requests.

## 6. Your rights

You have all of the data yourself: you can see it, export it and delete it at any time without asking anyone. Because the author has no data about you, there is nothing the author could hand over or delete.

## 7. Changes

If a new version keeps or sends anything new, this policy changes with it and Saygac shows it to you again before you go on. Older versions stay visible in the project's history on GitHub.

Questions: open an issue at github.com/srxnvseid/saygac. Do not put private data in it.
