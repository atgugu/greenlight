# greenlight

**Judge business ideas on evidence you can check.** Agents gather sources and propose numbers; code re-reads every quote on the
page, a second model reviews each one blind, and a scorecard of go / no-go indicators produces the verdict. No blended score.

A [Claude Code](https://github.com/anthropics/claude-code) plugin for a solo founder replacing a salary (L1), with L2 (indie) and
L3 (venture) bars in the same registry.

```
/greenlight:idea  "A subscription tool that helps small German software companies document and check their AI features against the EU AI Act" --price 5000
/greenlight:audit aiact-saas-de
/greenlight:board
```

## A real run

That seed, audited end to end. This is the scorecard it produced, abridged to the rows that decide the verdict. A test fails if
this block differs from [`examples/showcase`](examples/showcase/ideas/aiact-saas-de/scorecard.txt):

<!-- scorecard:start -->
```
════════════════════════════════════════════════════════════════════════════════════════════════════════
GREENLIGHT  aiact-saas-de  ·  L1 replace-salary  ·  EU27  ·  2026-11-19
════════════════════════════════════════════════════════════════════════════════════════════════════════
VERDICT   PIVOT   confidence low   gates 3 GO · 14 WATCH · 2 NO-GO · 0 unknown
RECEIPTS  56 verified · 0 agent-read · 19 estimated rows · 0 rejected · 2 unfetchable · 82 of 82 reviewed by a second model   factors 25 of 32 assessed
WHY       4 BLOCKERs
────────────────────────────────────────────────────────────────────────────────────────────────────────
DO PEOPLE WANT IT?                     value     bar (L1)                                 result  grade          strength
  Buyers describing this pain           1         watch <5                                 WATCH   verified       talk [BLOCKER]
  Buyers' spend today vs your price     0.382×    no-go <0.5× · watch <1×                  NO-GO   estimate       talk [BLOCKER]
  Dated reasons to act now              1         watch <1                                 GO      verified       talk
CAN I REACH THEM?
  First customers you can name          0         watch <10                                WATCH   computed       - [BLOCKER]
WHAT KILLS IT?
  Priced products already selling       2         no-go >10 · watch >5 · watch <1          GO      verified       talk
  Big vendors already bundling it       1         no-go ≥1                                 NO-GO   verified       talk [BLOCKER]
  Unrefuted fatal criticisms            0         no-go ≥1                                 GO      computed       -
  ... 12 more gates (WATCH or unknown) omitted from this excerpt; full scorecard in the report
────────────────────────────────────────────────────────────────────────────────────────────────────────
DIMENSIONS  demand RED · reach AMBER · money AMBER · build AMBER · durability RED · rules AMBER · founder AMBER · timing GREEN
TAGS        FATAL: 0  BLOCKER: 4  RISK: 3  ADVANTAGE: 0
MUST BE TRUE  12 customers at €5,000/yr = 0.4% of 3,332 reachable buyers · 0.5 new customers/month for 36 months to reach €60,000/yr
MONEY MODEL   month-12 revenue €0–€5,212/month (median €899) · first revenue month 6–19 · peak cash out €9,221 (p90 €18,952)
              informs only: 5 of 5 inputs are estimates; test adds_per_month first (it can flip the answer)
════════════════════════════════════════════════════════════════════════════════════════════════════════
```
<!-- scorecard:end -->

![the report](docs/report.png)

**What it found.** The idea has three problems, none fatal on its own. Buyers already have cheaper tools (€159 a month billed yearly
for the cheapest German one), so they pay about 0.38× the planned €5,000 a year today. The buyer pool may be small: the only sourced
provider rate (1% of German firms) gives about 115 providers, close to the pre-registered kill line of 100. And nothing forces a
purchase, since providers self-assess with no auditor. Verdict **PIVOT, low confidence**, with a pre-registered test that would
flip it: of 40 contacts, at least 2 sign a paid pilot. See the [verdict](examples/showcase/ideas/aiact-saas-de/verdict.md) and the
[report](examples/showcase/ideas/aiact-saas-de/report.html), where every number links to its receipt.

**What it is not.** One run on one idea. Low confidence is the design working: estimates can raise doubts but never approve or kill,
and GO needs verified evidence that money already changes hands. Scored at L3, the same evidence gives 6 BLOCKERs instead of 4.

## The indicators

Each one is a number, count or short list an outsider could check, with a unit and a bar. The bars below are generated from the
thresholds that decide the result, so they cannot drift. Self-rated 1–5 scales were removed because they cannot be verified and
moved no decision.

<!-- gates:start -->
| Indicator | Why it is here | Bar at L1 |
|---|---|---|
| Buyers describing this pain | Without people who actually have the problem, nothing else matters; counts distinct individuals, not surveys. | watch <5 |
| Buyers' spend today vs your price | If buyers already pay far less than your price, you are selling against cheaper substitutes. | no-go <0.5× · watch <1× |
| Dated reasons to act now | A dated deadline or change is what turns interest into a purchase this year. | watch <1 |
| Reachable buyers | A ceiling: you can only sell to as many buyers as exist and fit your price. | no-go <30 · watch <100 |
| First customers you can name | If you cannot name ten buyers and a way in, the first sale will take months. | watch <10 |
| Weeks to first paying customer | Time to first revenue is the main thing a bootstrapped runway cannot absorb. | no-go >26 wk · go <12 wk |
| Lifetime value ÷ cost to win | Below 1 every customer loses money; below 2 growth cannot pay for itself. | no-go <2× · watch <3× |
| Months to earn back cost to win | How long cash is tied up winning each customer; long paybacks starve a solo founder. | no-go >24 mo · go <12 mo |
| Gross margin | What is left per sale after hosting, model/API costs and fees; thin margins cap the business. | no-go <40% · watch <50% |
| Revenue in year 3 (€/yr) | If year 3 cannot replace a salary, the idea is the wrong size however good it is. | no-go <€50,000 |
| Cash to build the MVP (€) | Money you can lose before learning anything; keep it small enough to be a bet, not a plan. | no-go >€20,000 · go <€10,000 |
| Cash needed to break even (€) | The most you must fund before the business pays for itself. | no-go >€50,000 · go <€10,000 |
| Weeks to build the MVP | Time you spend building instead of selling. | no-go >26 wk · go <16 wk |
| Priced products already selling | Zero means nobody has proved people pay; over ten means a fight on price. | no-go >10 · watch >5 · watch <1 |
| Big vendors already bundling it | A large vendor shipping it as a feature in a suite you cannot out-distribute. | no-go ≥1 |
| Legal showstopper | A prohibited or licence-gated product cannot be sold at any price. | no-go =unacceptable · watch =high-risk |
| Unrefuted fatal criticisms | Each is a verified reason demand would vanish at any price or positioning. | no-go ≥1 |
| Customers needed ÷ reachable buyers | Shows how big a share of the whole market your revenue target requires. | no-go >100% · watch >5% |
| Runway ÷ time to first revenue | Whether your savings outlast the wait for the first sale. | no-go <1× · watch <2× |
<!-- gates:end -->

Thirteen supporting factors (market direction, churn, new customers per month, running cost, your own reach and domain years, and
others) feed the money model or raise a WATCH; run `python3 gl.py factors` to list them with their reasons.

## How it works

- **Receipts.** Every sourced number carries a URL and a verbatim quote. Code fetches the page (falling back to the Wayback Machine),
  checks the quote is there, contains the number and sits next to the named entity. A second model that never sees the conclusion
  re-reads it in context, including the claimed evidence strength, and can only downgrade it.
- **Grades.** A value is `verified` only if it comes from an attached quote or arithmetic over quotes that code recomputes. Otherwise
  it is an `estimate`. Code counts sources itself and computes every result, the tally and the verdict.
- **Unknown is not NO-GO.** Missing evidence pushes toward DEFER. A knock-out needs a computed or verified value.
- **An audit alone cannot reach GO.** Revenue, LTV/CAC and cost are projections, so they stay estimates. GO comes from the evidence
  loop: pre-register a test and its pass threshold, run it, record a proof-backed result with `gl evidence`, and the gate re-scores.
- **Money model.** What must be true for your revenue target, plus a seeded simulation over wide ranges. It names the input worth
  testing first and never sets the verdict.

## Install

```bash
git clone https://github.com/atgugu/greenlight && cd greenlight
pip install -r requirements.txt
python3 gl.py doctor                      # dependencies and a permission allow-list
claude --plugin-dir "$PWD"                # then /greenlight:idea, /greenlight:audit, /greenlight:board
```

Your ideas live in a private workspace (default `~/greenlight-workspace`, or `GL_HOME` / `--home`), never in this repo:
`python3 gl.py init`, then edit `greenlight.yaml` (hours, runway) to sharpen the founder rows. Agents never see your original pitch,
only a neutral third-person sentence.

Commands: `idea` · `audit` · `board` (`--html`) · `evidence` · `scout`.

## Limits

- **One real audit.** The nine-seed screen is covered by offline fixtures, not real agent runs.
- **Scout candidates are leads.** One run found 19 with verified quotes ([`examples/showcase/scout`](examples/showcase/scout/candidates.json));
  hunters rewrote entity names until quotes passed, and candidates get no blind review until promoted into a full audit.
- **Thresholds are policy, not data.** "First customer in 12 weeks", "MVP under €10k" and "LTV/CAC ≥ 2" have no empirical source.
  Benchmarks from research are proposals, not applied: monthly churn is roughly 9–11% under about $300 per account vs about 3% above;
  reaching about $100k a year is a top-few-percent indie outcome; a 12-month CAC payback is the median for small contracts; software
  gross margin is a median of about 81% but about 45–53% for AI-heavy products.
- **About a third of ordinary sources cannot be fetched by code** (Reddit, G2, Capterra and others). Those claims count as unknown
  unless a reviewer fetches them.
- **A quote can contain the right number about the wrong thing.** The `about` fields and blind review reduce this; they do not remove it.
- **Cost.** A full audit is about 20 agent runs, mostly Sonnet, with reviewers on a stronger model.

## Repo

`commands/` entry points · `workflows/` research, judge, scout · `roles/` one file per research role · `engine/` the code ·
`factors.yaml` every indicator and threshold · `examples/showcase/` the run above · `tests/` offline suite (`python3 -m pytest`).

Rebuilt from [assay](https://github.com/atgugu/assay), keeping its scale modes and replacing prompt-enforced rules with code. MIT, see [LICENSE](LICENSE).
