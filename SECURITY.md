# Security

Please do not open a public issue for a security problem. Use **Security → Report a vulnerability** on the GitHub page of
this project. Say what you found and how to repeat it. Never attach a real usage log or an agent's session file: they can
contain private work.

Only the newest version gets fixes. Saygac has had no independent security review.

What to know: the log in `%LOCALAPPDATA%\Saygac` is not encrypted. It holds session titles, folder paths and numbers, no
prompts, answers or code. Agents' files are opened read-only. An update only runs if its SHA-256 is the one GitHub lists.
