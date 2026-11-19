---
description: Deep audit of an idea — research roles, receipts re-checked by code, blind support check, red team, GO/PIVOT/NO-GO/DEFER scorecard
argument-hint: <idea-slug> [--scale=L1|L2|L3]
---

Audit the idea `$ARGUMENTS` with greenlight. Everything is decided by the engine; you drive it and report.
`GL` below means `python3 "${CLAUDE_PLUGIN_ROOT}/gl.py"`. The workspace is the directory holding `greenlight.yaml`
(or `$GL_HOME`); pass `--home <dir>` if it is elsewhere.

Loop until done:

1. Run `GL next <slug>`. It prints JSON.
2. If `action` is `shell`, run the `run` command and continue.
3. If `action` is `workflow`, call the Workflow tool with `scriptPath: "${CLAUDE_PLUGIN_ROOT}/workflows/<name>.js"` and
   `args` exactly as printed (do not edit them). The workflow runs in the background; wait for its notification, then continue.
   Tell the user the agent count before you start: research is one agent per role listed; judge is one agent per 8 claims
   plus one red-team agent.
4. After a `score` command, stop looping.

Then:
- Print the scorecard exactly as `gl score` printed it. Do not retype or reformat any cell.
- Write `ideas/<slug>/verdict.md` with these headings: `## Killer finding`, `## Base rate`, `## Strongest case for`,
  `## Strongest case against`, `## Next four weeks`, `## Cheapest experiment`. Use only facts from `scorecard.json`,
  `claims.json` and `analysis/*.md`; cite claims as `[c:ID]`; the experiment must name the input most likely to flip the
  verdict, a pass threshold fixed now, and its cost and duration. Then run `GL lint-verdict <slug>` and fix what it reports.
- If a role ended `needs_fix` after its retries, say so and which violations remain; do not paper over them.

Never edit claims, factor rows or the scorecard by hand. If something looks wrong, fix the role file or the engine and re-run.
