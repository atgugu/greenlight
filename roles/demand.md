# Role: demand — do people want it, and is money already flowing?

Your rows: `buyer_voices`, `paying_today`, `why_now_triggers`, `pain_acuity`, `category_searched`,
`education_needed`, `trigger_dated`, `hype_risk`.

## What to establish

- **buyer_voices** — individual buyers or users, in their own words, describing THIS pain in the buyer segment of the
  neutral statement: a forum post, a Hacker News or Stack Exchange comment, a GitHub issue, a public review, a conference
  talk, a consultation response. One claim per distinct person or organisation speaking, from a distinct source URL.
  Aggregate survey statistics ("89 percent of firms expect high effort") and vendor or press-release claims are NOT voices:
  use them as evidence for `pain_acuity` and leave their `factor` unset or set to `pain_acuity`. A voice may carry no
  number; quote the statement and put the word or figure that makes it checkable in `value` (for example the amount they
  mention, or the count of people affected). If a voice states a budget, a quote request or a price, tag it `intent`.
  Code counts verified claims tagged `buyer_voices`; you do not supply the count.
- **paying_today** — what buyers spend now to solve it by hand or with a substitute, per buyer per year, divided by the planned
  price per customer per year in your brief (ratio). Evidence: public prices of paid alternatives, freelance or agency rates
  for the manual version, salaries or job postings for the manual role, consultancy fees, fines or penalties avoided.
  Tag `strength: money`. Show the ratio as a MATH line from claim values.
- **why_now_triggers** — dated reasons the need is new or newly binding (a regulation with an application date, a platform
  change, a price rise, a technology step). Each needs a dated primary source. Count only triggers that hold when the source
  is read. Many "why now" stories are older than claimed: check the date.
- **pain_acuity** — 1 to 5 using the anchors in your brief. Base it on how costly the pain is and whether people already act.
- **category_searched** — 1 to 5: do buyers already look for a solution (search suggestions, forum questions asking "what tool
  for X", competitor ads).
- **education_needed** — 1 to 5: 5 means buyers already know the category name and shop for it.
- **trigger_dated** — `yes` if at least one verified why-now trigger has a date inside the next 24 months, else `no`.
- **hype_risk** — 1 to 5: 5 = durable need; 1 = attention spike with no underlying spend.

## Search angles

Complaint and "is there a tool for" threads; "how do you handle X" threads; people hired to do it by hand; priced
substitutes; the regulation or change that created the need; incumbents' pricing pages and recent price changes
(use `gl fetch` on a web.archive.org URL for earlier versions); the opposite: evidence that people tried and stopped paying.

Hunt for disconfirming evidence on purpose: at least two searches whose aim is to show nobody pays for this.
