## Base rate
Reference class: vertical B2B SaaS sold at roughly €5000 per year to small companies [E: planned price from the brief]. Churn depends on contract size: the Pacific Crest survey (median contract value $21K) shows a median annual customer churn of 8 percent, about 0.69 percent monthly [c:c1], while the Open Startups sample (median contract value $552) shows 5.4 percent monthly user churn [c:c2]. The planned price sits between them. For CAC, the 2025 Aleph x Benchmarkit median B2B SaaS payback is 16 months [c:c4], and 11 months for contracts under $5K [c:c3].

## Findings
Price context. A direct competitor sells a Starter plan at €4,990 a year if paid yearly [c:c7]; a German-hosted one lists Professional at €349 per month net of VAT [c:c8]. The planned price is therefore in the same band as the top of the visible market, with lower tiers priced well below it.

Monthly price: 5000 / 12 is €416.67 per month [E: planned price divided by 12].

Gross margin. The software gross margin median for 2025 is 80 percent [c:c6]. For this product I build it bottom-up with unsourced inputs: hosting plus model API cost of €25 per customer per month [E: assumption, no vendor quote], payment fees of 1.5 percent of revenue [E: assumption], and 1.5 hours of support at €50 per hour per month [E: assumption]. That gives a margin of 74.5 percent [E: derived from these assumptions], below the 80 percent median because support time is counted in.
MATH: 5000 / 12 - 25 - 5000 / 12 * 0.015 - 75 = 310.42
MATH: 310.42 / (5000 / 12) * 100 = 74.5

Churn. I set 2.0 percent monthly [E: interpolated between 0.69 percent at $21K contract value and 5.4 percent at $552 contract value, leaning to the low side because compliance duties are recurring, but with risk that a firm documents once and cancels]. That is about 21.5 percent per year [E: 1 - 0.98 ** 12].

CAC and payback. I take the all-company median payback of 16 months [c:c4] as the base because a first-time vertical product at €5000 sits at the top of the under-$5K band and a new entrant is unlikely to beat the median. CAC is then 16 months of gross profit, about €4,967 [E: 16 x monthly gross profit]. The sub-$5K band median of 11 months [c:c3] would give 11 x 310.42 = about €3,415 [E: derived]. The new-name CAC ratio of $1.63 per $1 of new ARR [c:c5] would give about €8,150 and a 26-month payback [E: 1.63 x 5000, currency mix ignored]. That last case fails the 24-month bar.
MATH: 16 * 310.42 = 4966.72
MATH: 310.42 / 0.02 = 15521
MATH: 15521 / 4966.72 = 3.13

Revenue in year 3. Assumption: 1 new paying customer per month from month 1 [E: no reference class found for customers per month of similar small products], with 2.0 percent monthly churn. Customers in month 30 are about 22.7 [E: steady-state formula], so year 3 revenue is about €113.6k [E: depends on the 1 per month rate].
MATH: 1 / 0.02 * (1 - 0.98 ** 30) * 5000 = 113629

Pricing fit: 4 of 5 [E: annual billing and a €4,990-per-year price are already offered by a comparable product, c7, but cheaper tiers exist]. better_by_x is left unknown.

New customers per month. I use 1 per month [E: assumption, no sourced reply or conversion rate for this price band], with an 80 percent interval of 0.3 to 3 [E: judgement]. At 0.3 per month year 3 revenue would be about 30k euros [E: derived].
MATH: 0.3 / 0.02 * (1 - 0.98 ** 30) * 5000 = 34089

## Could not find
A primary-source churn benchmark for the planned contract band specifically; the figure above is an interpolation. Lawyer hourly rates or consulting prices for AI Act work in Germany (search returned only secondary blogs), so no cost comparison against the main alternative could be built. Real hosting and model costs per customer. A reference rate for new customers per month for small compliance SaaS. Vendor churn or customer counts for competitors.

## What would change this
A measured retention figure from a comparable compliance tool with annual contracts would replace the churn interpolation and could move LTV/CAC a lot [E: judgement]. A priced offer from a German law firm for AI Act documentation would allow a better_by_x calculation. A pilot showing CAC from a named channel well below the modelled figure would move payback under 12 months; one far above it would make payback fatal [E: thresholds are the brief's bars].