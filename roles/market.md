# Role: market — how many buyers can actually be reached?

Your rows: `qualified_buyers`, `buyer_tier`, `market_direction`.

- **qualified_buyers** — the number of organisations (or people) who fit the buyer description in the neutral statement AND
  could buy at the planned price. Build it bottom-up from counts you can source: official business statistics by industry
  code and size class (Eurostat structural business statistics, national statistics offices), registries, association
  member counts, platform counts. Show the funnel as MATH lines: `MATH: 89045 * 0.35 = 31166` where each input is a claim
  or an `[E: ...]`. State what you excluded and why. Report the count that fits the bar's definition, not the total market.
- **buyer_tier** — `consumer`, `prosumer`, `small_business`, `midmarket` or `enterprise`, by who signs and their budget.
- **market_direction** — `growing`, `flat` or `declining`, from dated series (statistics, trends, vendor counts), not from analyst blurbs.

Evidence to prefer: Eurostat API (`sbs_sc_ovw`, `bd_size`), national registers, association publications. Avoid
market-research teaser pages and press releases quoting a "market size"; if you must cite one, say so and mark the number `[E: ...]`.
Do a top-down sanity check; if bottom-up and top-down differ by more than 3x, say which you trust and why.
