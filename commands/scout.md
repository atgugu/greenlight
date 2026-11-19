---
description: Hunt for opportunities in real demand signals (complaints, dated regulation, tenders, price rises, platform changes, manual work); candidates whose quotes code cannot verify are dropped
argument-hint: [theme or industry]
---

Scout for opportunities with greenlight. `GL` means `python3 "${CLAUDE_PLUGIN_ROOT}/gl.py"`. The workspace is the directory
holding `greenlight.yaml` (or `$GL_HOME`); run `GL init` first if it does not exist.

1. Tell the user: six hunter agents run in parallel (one per signal type), plus code that checks every quote.
2. Call the Workflow tool with `scriptPath: "${CLAUDE_PLUGIN_ROOT}/workflows/scout.js"` and
   `args: {"root": "${CLAUDE_PLUGIN_ROOT}", "home": "<workspace dir>", "theme": "$ARGUMENTS"}` (omit `theme` if empty).
   Wait for its notification.
3. Run `GL candidates` and print it unchanged. Report from the workflow result how many candidates each hunter proposed and
   how many survived verification and de-duplication (the engine reports `dropped_no_verified_quote` and `dropped_duplicate`).
4. Candidates are NOT audited yet: they are ranked by evidence strength (money already flowing, then stated intent, then
   talk). Offer the user the top few and, for any they pick, run `GL promote <id> --price <EUR per customer per year>` and then
   follow `/greenlight:idea` from the quick screen step.

Never rank candidates yourself or add evidence by hand.
