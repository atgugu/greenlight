---
description: Record what happened in a real test (sign-ups, pre-orders, replies) and re-score the idea
argument-hint: <idea-slug> "<what happened>"
---

Record a result against an idea. `GL` means `python3 "${CLAUDE_PLUGIN_ROOT}/gl.py"`.

1. Run `GL show <slug>` to see the pre-registered pass thresholds and the open experiment.
2. Turn the user's description into: the factor it bears on, the measured value, its strength (`talk` | `intent` | `money`:
   a paid pre-order or deposit is `money`; an email sign-up is `intent`), and where it can be checked (a URL, a screenshot
   file, a payment export).
3. Run `GL evidence <slug> --factor <id> --value <v> --strength <s> --note "<what happened>" [--proof <path-or-url>]`.
   The engine compares it with the threshold fixed before the test and prints the re-scored verdict. Show it unchanged.
4. If the result confirms or breaks a gate, say which, and what the next cheapest experiment is (`GL next <slug>`).
