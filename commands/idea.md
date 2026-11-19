---
description: Add your own idea to the board and run the quick screen (demand, market, rules) with receipts
argument-hint: "<your idea in a sentence>" [--price=<EUR per customer per year>] [--scale=L1|L2|L3]
---

Add the idea in `$ARGUMENTS` to greenlight. `GL` means `python3 "${CLAUDE_PLUGIN_ROOT}/gl.py"`.

1. **Neutralise it.** Rewrite the user's pitch as one neutral third-person sentence: who the buyer is, what problem, what the
   product does. Remove adjectives, enthusiasm, certainty, comparisons to successes and any hint of a desired answer.
   Show the user the neutral sentence. Agents will only ever see this sentence, never the original wording.
2. Run `GL init` if the workspace does not exist, then `GL new "<neutral sentence>" --price <P> [--scale S]`.
   If no price was given, ask for the planned price per customer per year (one question).
3. Write up to three idea-specific kill conditions as measurable statements ("fewer than N buyers can be reached", "a free
   official tool already covers it"), then `GL prereg <slug> --kill "..." --kill "..."`. These are frozen now.
4. Ask the founder-fit questions that `GL factors` lists with assessor `founder` (3 or 4 short questions; skip any already
   answered in `greenlight.yaml`). Record answers with `GL answer <slug> <factor-id> <1-5>`.
5. Run the quick screen: loop `GL next <slug> --screen`; for a `workflow` action call the Workflow tool with
   `scriptPath: "${CLAUDE_PLUGIN_ROOT}/workflows/<name>.js"` and the printed `args`; for `shell` run the command. Stop after `score`.
6. Print the scorecard exactly as printed, then `GL board`. Say what `/greenlight:audit <slug>` would add.
