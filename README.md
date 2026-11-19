# greenlight

**Judge business ideas on evidence you can check.** Research agents gather sources and propose row values; code re-reads every
quote on the page, a second model reviews each one blind, and a plain scorecard of go / no-go gates produces the verdict. Models
propose values, but code grades them (a value counts as verified only if it comes from an attached quote or from arithmetic over
quotes that code recomputes), counts sources itself, and computes every result, the tally and the verdict. There is no blended 0–100 score.

A [Claude Code](https://github.com/anthropics/claude-code) plugin. Built for a solo founder replacing a salary (L1), with L2 (indie)
and L3 (venture) thresholds from the same registry.

```
/greenlight:idea  "A subscription tool that helps small German software companies document and check their AI features against the EU AI Act" --price 5000
/greenlight:audit aiact-saas-de
/greenlight:board
```

## A real run

That seed, audited end to end: 7 research roles, a red team, and a blind review of every claim by a second model. This is the scorecard it produced,
unedited and abridged to the rows that decide the verdict (a test fails if this block ever differs from
[`examples/showcase`](examples/showcase/ideas/aiact-saas-de/scorecard.txt)):

<!-- scorecard:start -->
```
════════════════════════════════════════════════════════════════════════════════════════════════════════
GREENLIGHT  aiact-saas-de  ·  L1 replace-salary  ·  EU27  ·  2026-11-19
════════════════════════════════════════════════════════════════════════════════════════════════════════
VERDICT   PIVOT   confidence low   gates 3 GO · 14 WATCH · 2 NO-GO · 0 unknown
RECEIPTS  56 verified · 0 agent-read · 31 estimated rows · 0 rejected · 2 unfetchable · 82 of 82 reviewed by a second model   factors 37 of 50 assessed
WHY       4 BLOCKERs
────────────────────────────────────────────────────────────────────────────────────────────────────────
DO PEOPLE WANT IT?                        value       bar (L1)                result  grade         strength
  Buyer voices quoting the pain           1           >= 5                    WATCH   verified      talk [BLOCKER]
  Already paying for a fix (€/yr per bu…  0.382       >= 1× planned price     NO-GO   estimate      talk [BLOCKER]
  Why-now triggers that hold (dated, ve…  1           >= 1                    GO      verified      talk
CAN I REACH THEM?
  First 10 customers named, with an acc…  0           10                      WATCH   computed      - [BLOCKER]
WHAT KILLS IT?
  Direct competitors with a shipped, pr…  2           1–5 (none and > 10 are  GO      verified      talk
  Large incumbents whose product alread…  1           0                       NO-GO   verified      talk [BLOCKER]
  Red-team findings left standing         0           0                       GO      computed      -
  ... 12 more gates (WATCH or unknown) omitted from this excerpt; full scorecard in the report
────────────────────────────────────────────────────────────────────────────────────────────────────────
DIMENSIONS  demand RED · reach AMBER · money AMBER · build AMBER · durability RED · rules AMBER · founder AMBER · timing AMBER
TAGS        FATAL: 0  BLOCKER: 4  RISK: 6  ADVANTAGE: 0
MUST BE TRUE  12 customers at €5,000/yr = 0.4% of 3,332 reachable buyers · 0.5 new customers/month for 36 months to reach €60,000/yr
MONEY MODEL   month-12 revenue €0–€5,212/month (median €899) · first revenue month 6–19 · peak cash out €9,221 (p90 €18,952)
              informs only: 5 of 5 inputs are estimates; test adds_per_month first (it can flip the answer)
════════════════════════════════════════════════════════════════════════════════════════════════════════
```
<!-- scorecard:end -->

![the report](docs/report.png)

**What it found.** The idea is not dead, but it has three problems, none fatal on its own. Buyers already have priced substitutes: €159 a
month billed yearly for the cheapest German tool and €279 for the one that includes Annex IV documentation, so buyers pay about 0.38×
the planned €5,000 a year today. The buyer pool may be small: applying the only sourced provider rate (1% of German firms) to the
11,513-firm pool gives about 115 providers, close to the pre-registered kill line of 100 (an extrapolation, so not counted as proof).
And nothing forces a purchase, since providers self-assess with no outside auditor. Only one buyer voice survived review. The red team
pre-registered the test that would flip the answer, with its pass threshold fixed before any result: of 40 contacts, at least 2
sign a paid pilot or deposit. Scored at L3 instead, the same evidence gives PIVOT with 6 BLOCKERs rather than 4 (`gl score --scale L3`).
Read the full [verdict](examples/showcase/ideas/aiact-saas-de/verdict.md) and the
[report](examples/showcase/ideas/aiact-saas-de/report.html) (open locally; it links every number to its receipt).

**What it is not.** One run on one idea. The verdict is PIVOT with *low* confidence, because 31 rows rest on estimates and 14 of
19 gates sit at WATCH. That is the tool working as designed: estimates can raise a doubt, never approve or kill an idea. A GO
needs verified evidence that money already changes hands, from at least three independent source domains.

## How it works

Four layers, all computed by code from [`factors.yaml`](factors.yaml):

| Layer | Holds | Decided by |
|---|---|---|
| 1. Knock-outs (FATAL) | LTV/CAC under 1 · year-3 revenue under the L1 floor of €20k · legal class "unacceptable" · 3 or more large incumbents that already bundle it · more than 52 weeks to an MVP · a target that needs more customers than reachable buyers · a red-team fatal backed by a verified claim | verified or computed values only; an estimate is demoted to BLOCKER |
| 2. Gates | 19 go / no-go KPIs per scale (L1/L2/L3), each with a bar and a result | thresholds in `factors.yaml` |
| 3. Factor profile | ~30 more factors across eight dimensions: demand, reach, money, build, durability, rules, founder fit, timing | typed values; agent-judged ones can raise a WATCH, never approve or block |
| 4. Money model | what must be true for your target, a seeded simulation over wide ranges with a shared optimism factor, and the input most worth testing | informs only; never sets the verdict |

**Receipts.** Every sourced number carries a URL and a verbatim quote. Code fetches the page (falling back to the Wayback Machine),
checks the quote is there, contains the number, and sits next to the named entity. A second model, which never sees the
conclusion, then re-reads the quote in context, including the claimed evidence strength (`money` must mean money has changed hands),
and can only downgrade it. In the run above: 80 of 82 claims verified by code
(2 unfetchable), then 57 confirmed, 23 partial and 2 unsupported by the blind reviewers.

**Evidence grades on every row**: `verified`, `agent-read`, `estimate`, `founder-stated`, `computed`, `unknown`.
Unknown is not NO-GO: missing evidence pushes toward DEFER. A knock-out needs a computed value or a verified quote; an empty
search is only ever "unknown".

**An audit alone cannot reach GO, by design.** The required gates (revenue, LTV/CAC, weeks to first customer, MVP cost) are projections, so honest
agents mark them as estimates, and estimates can only raise doubts. GO comes from the evidence loop: pre-register a test, run it,
record a proof-backed result with `gl evidence`, and the gate is re-scored from verified evidence.

**GO is rare by construction.** It needs ≥2 advantages, ≤1 blocker, every required gate at GO (so none on estimates), evidence of
money already flowing, and ≥3 independent source domains. Known-good and known-bad fixtures keep this honest in both directions:
the tool must be able to say yes, and must say no for the right reason.

**Pre-registration.** Thresholds are frozen with a hash before research starts, plus up to three idea-specific kill conditions.
Experiments get their pass threshold written down before they run; `gl evidence` compares the result with it and re-scores.

## Install

```bash
git clone https://github.com/atgugu/greenlight && cd greenlight
pip install -r requirements.txt
python3 gl.py doctor                      # checks dependencies, prints a permission allow-list
claude --plugin-dir "$PWD"                # then /greenlight:idea, /greenlight:audit, /greenlight:board
```

Your ideas live in a private workspace (default `~/greenlight-workspace`, or `GL_HOME` / `--home`), never in this repo:
`python3 gl.py init`, then edit `greenlight.yaml` (hours, runway, skills) to sharpen the founder-fit rows.

Commands: `idea` (neutralise your pitch, pre-register, quick screen) · `audit` (research, red team, blind review, verdict) ·
`board` (ranked ideas, `--html`) · `evidence` (record a real test result and re-score) · `scout` (hunt for opportunities).
Agents never see your original pitch, only a neutral third-person sentence, because enthusiasm leaks into model judgement.

## Status and honest limits

- **Scout is new and its candidates are leads, not findings.** One run on the theme "compliance and reporting obligations for small
  businesses in the EU": six hunters (complaints, dated regulation, public tenders, price rises, platform changes, manual work)
  produced 19 candidates, each with at least one quote that code re-found on the page, ranked money-flowing first
  (`gl candidates`; see [`examples/showcase/scout`](examples/showcase/scout/candidates.json)). Known weakness: after code dropped
  their first submissions for naming an entity that does not appear near the quote, hunters rewrote the entity strings until quotes
  passed. That defeats the nearness check for scout candidates, which also get no blind review. Promoting a candidate
  (`gl promote`) sends it through the full audit, where both apply.
- **One real audit.** The nine-seed screen (known-good, known-bad, showcase) is covered by offline fixtures, not by real agent runs.
- **Thresholds are your policy, not data.** "First customer in 12 weeks", "MVP under €10k" and "LTV/CAC ≥ 2" have no empirical source.
  Benchmarks found in research are *proposals*, not applied: churn depends heavily on price per account (about 9–11% monthly under
  roughly $300 per account vs about 3% above); reaching about $100k a year is a top-few-percent outcome among indie products
  (2.4% of about 10,000 Stripe-verified products in one set); a 12-month CAC payback is the median for small contracts; a 50%
  gross-margin bar is lenient for software (median about 81%) and hard for AI-heavy products (about 45–53%). None is verified by the
  engine yet.
- **About a third of ordinary sources cannot be fetched by code** (Reddit, G2, Capterra, Trustpilot and others block or forbid it).
  Those claims need a reviewer to fetch them; otherwise they count as unknown.
- **A quote can contain the right number about the wrong thing.** The `about` fields and the blind review reduce this; they do not remove it.
- **Cost.** A full audit is about 20 agent runs, mostly Sonnet, with the reviewers on a stronger model.

### What the first full run caught about greenlight itself

The first audit, the scout and an independent review surfaced seven bugs, all fixed and tested: a number parser that split space-grouped European figures (`210 000,00 EUR` read as 210); a red-team "fatal" that double-counted evidence another row already scored;
a judge order that skipped the red team's own claims; a **lost-update race** between parallel roles (their claims overwrote each other
during slow network checks; now locked, with a regression test that fails without the lock); review slices paginated over a shrinking list
(now stable shards); and a demand gate that counted aggregate surveys as "buyer voices"; and, found by an independent review, a `verified` grade that only required *some* verified claim to be attached to a row, not that the row's value came from it (now traced, with a regression test). The earlier NO-GO and the first PIVOT scorecards
were computed before these fixes and are not the result shown above. The red team also reported ignoring an instruction injected into a page it fetched (its own account; not independently verified).

## Repo

```
commands/   thin entry points (idea, audit, board, evidence, scout)
workflows/  research.js, judge.js, scout.js    orchestration as code
roles/      CONTRACT.md + one file per research role
engine/     numbers, verify, lint, factors, score, model, derive, sources, render, report, state, cli
factors.yaml   every gate and factor: thresholds per scale, assessor, evidence rule
examples/showcase/   the real workspace behind the run above (page snapshots excluded)
tests/      110+ offline tests (parser regressions, planted fake quotes, race, separation, scoring)
```

`python3 -m pytest` runs everything offline.

Lineage: rebuilt from [assay](https://github.com/atgugu/assay), keeping its scale modes and threshold table, and replacing
its prompt-enforced rules with code.

## License

MIT, see [LICENSE](LICENSE).
