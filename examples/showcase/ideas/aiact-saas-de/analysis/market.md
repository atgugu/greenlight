## Base rate
Reference class: German software and IT-services firms with 10 to 249 staff, sold a compliance-tooling subscription. Official statistics give the pool size, not a conversion rate. The only sourced adoption anchor is the share of German companies with at least 20 staff that expect to be directly affected by the AI Act: 37 percent [c:c21]. Any funnel below that line is an estimate, and I found no sourced conversion rate for niche compliance tools, so none is used.

## Findings
Pool. Germany had 5188 [c:c1], 3925 [c:c2] and 2064 [c:c3] NACE J62 enterprises with 10-19, 20-49 and 50-249 persons employed in 2024. Software publishers (J58.2) add 159 [c:c4], 107 [c:c5] and 70 [c:c6] in the same classes.
MATH: 5188 + 3925 + 2064 = 11177
MATH: 159 + 107 + 70 = 336
MATH: 11177 + 336 = 11513

Obligation timing. The AI Omnibus provisional agreement puts stand-alone Annex III high-risk rules at 2 December 2027 [c:c19] and the watermarking duty for generative-AI providers already on the market at 2 December 2026 [c:c20]. Both fall before 2028, so the first kill condition turns on counting firms, not on dates. Formal adoption of the Omnibus was not confirmed by me; Sidley wrote that Council approval was pending.

Funnel. Of German J62-J63 firms with 10+ staff, 78.22 percent used at least one AI technology in 2025 [c:c13]. That covers use, not building AI into a sold product, so it is an upper bound for providers. Bitkom reports 37 percent of companies expect to be directly affected [c:c21]. Applying both filters in sequence:
MATH: 11513 * 0.7822 = 9005.7
MATH: 9005.7 * 0.37 = 3332
The 37 percent figure [c:c21] comes from all sectors at 20+ staff, so applying it to software firms at 10+ staff is an assumption [E: population mismatch, no software-specific figure found]. Software firms are more likely than average to ship AI, so the figure is probably conservative for this pool. Strictest cross-check, restricting to high-risk only: the Commission estimated 5-15 percent of AI applications would be high-risk [c:c23]. That is a share of applications, not firms, so the following is only an order of magnitude [E: lower bound 5 percent applied to firms using AI].
MATH: 9005.7 * 0.05 = 450
Both routes exceed 100, so the first kill condition does not trigger on count.

Price fit. At 5000 EUR per year [E: planned price from the brief] the tool is a small line item for firms with 10+ staff [E: no revenue-per-firm figure fetched; not haircut in the count]. The 10-19 staff class is 5188 of 11177 J62 firms in 2024 [c:c1] and is the most price-sensitive.

Substitutes. The Future of Life Institute publishes a free interactive checker (page read; no number to cite), but it classifies a system and lists duties; it does not produce a maintained technical file. Whether buyers accept it or a law-firm template instead is not measurable from public data here.

Direction. J62 and J58.2 firms with 10-249 staff fell from 12187 in 2021 to 11513 in 2024, from claims c7-c12.
MATH: 5796 + 4003 + 1998 + 218 + 110 + 62 = 12187
MATH: (11513 - 12187) / 12187 = -0.0553
That is a mild decline in firm count over three years [E: net change from two end points]. AI use in J62-J63 rose from 31.59 percent in 2021 [c:c14] to 63.94 percent in 2024 [c:c15] and 78.22 percent in 2025 [c:c13]. Bitkom shows 20 percent, 36 percent and 57 percent of 20+ staff companies using AI in 2024-2026 [c:c22]. Buyer count is flat; the regulated-feature share is growing.

Tier. Signers are owners or CTOs of firms with 10-249 staff, hence small_business.

## Could not find
- Share of German software firms that ship AI features in a sold product (Eurostat isoc_eb_ain2 has use, not own development, for J62-J63; the own-development indicator was empty).
- Software-sector breakdown of the Bitkom AI Act survey.
- Any willingness-to-pay data for AI Act tooling at the planned price [E: 5000 EUR per year from the brief]; no price-bearing vendor page was read.
- Confirmation that the AI Omnibus was published in the Official Journal.
- A top-down market size; no independent top-down figure was used, so there is no bottom-up versus top-down comparison.

## What would change this
Qualified buyers would drop below 100 only if the combined provider and affected share of the pool fell under about 0.9 percent [E: 100 / 11513 = 0.0087], which looks implausible against the AI-use share in [c:c13]. It would drop under 1000 if provider share times affected share fell below about 9 percent [E: 1000 / 11513]. A sector-specific Bitkom or Eurostat provider share, or vendor pricing and customer counts for existing AI Act documentation tools, would move the row. Evidence that German buyers treat the free checker or a law-firm template as sufficient would move the substitute question, which is outside this row. A rising J62 firm count would move direction to growing.
