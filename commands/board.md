---
description: The greenlight board — every idea ranked, with its light, gates and next action
argument-hint: [--html]
---

Run `python3 "${CLAUDE_PLUGIN_ROOT}/gl.py" board $ARGUMENTS` and print its output unchanged. The ranking rule is printed under
the table: verdict class, then fewer failed gates, then fewer weeks to first customer. For each idea say in one line what
the next action is (`GL next <slug>`), without re-ranking anything.
