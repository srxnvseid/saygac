# Rules for AI agents and contributors

Saygac reads the logs of AI coding agents on this PC and shows tokens and cost per task.

## Never
- Keep, log or show a prompt, an answer or code. Titles, folders, branches and numbers only.
- Write to an agent's files. Open its databases read-only.
- Use a real log in tests, screenshots or issues. Use `--demo`.
- Guess a price or a token number. Unknown is shown as unknown.
- Keep or send something new without saying so in `src/saygac/legal/` (both languages). Raise `TERMS` in `controller.py` with it.

## Code
- Python 3.11+, standard library and PySide6. Ask before adding a dependency.
- A new agent: one class in `readers.py` and a colour in `views.py`.
- Every response has exactly one task (`Store.task_for`). Every screen adds up the same rows, and a test checks it.
- After a change call `Controller._refresh()`, never `changed.emit()`: Qt updates the screens before other listeners.
- The window never waits for the log: slow sums go through `Store.ask` and are worked out ahead in `Controller._add_up`. Lists that change while an agent works use `Rows`, not `Repeater`.
- Handlers written inside `Card` land in its right end. Put them next to it, as in `Expander`.

## Screens
- Dark only. Colours from `Theme.qml`, icons by name from `Icon.qml`. Text in `qsTr()`. Plain words, no jargon, no emoji.
- Check 1080×760 and 800×560.

## Check
`python -m pytest`, then `python -m saygac --demo`.
