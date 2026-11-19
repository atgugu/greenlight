## Base rate
Reference class: regulation-driven compliance obligations on German firms, with the GDPR as the nearest case. Bitkom reports that 71 percent of companies had largely implemented the GDPR in 2026 [c:c23]. That figure measures implementation, not purchase of dedicated tools, so it gives no base rate for tool uptake; I did not find one.

## Findings
Qualified buyers are counted bottom-up from Eurostat enterprise counts for Germany in 2024. Computer programming and consultancy firms (NACE J62) with 10 to 19, 20 to 49 and 50 to 249 staff number 5188 [c:c1], 3925 [c:c2] and 2064 [c:c3]. Software publishers (J582) in the same size bands number 159 [c:c7], 107 [c:c8] and 70 [c:c9].
MATH: 5188 + 3925 + 2064 + 159 + 107 + 70 = 11513
Not every such firm ships AI features. As a proxy I use the share of J62-J63 firms with 10+ staff using AI for production processes, 32.32 percent in 2025 [c:c15].
MATH: 11513 * 0.3232 = 3721
The 3721 is an estimate [E: proxy share applied to all 10-249 staff software firms]. Even 1 percent of the 11513 firms would be 115 [E: 11513 * 1 percent], above the pre-registered kill threshold of 100. Excluding the 10-19 band gives about 1993 [E: (3925+2064+107+70) * 0.3232].
Timing: high-risk rules for stand-alone systems apply from 2 December 2027 [c:c21], and providers and deployers have until December 2027 [c:c20]; the labelling deadline moved to December 2026 [c:c22]. Both fall before 2028. The Omnibus was a provisional agreement in May 2026; I did not confirm final publication.
Tier: smallest-band J62 turnover was 9998.82 million EUR in 2024 [c:c19], over 5188 firms [c:c1].
MATH: 9998.82 * 1000000 / 5188 = 1927298
Average turnover is about 1.9M EUR [E: derived above], so a 5000 EUR price is about 0.26 percent of it [E: 5000 / 1927298]. Tier: small_business.
Direction: J62 firms grew from 95922 [c:c13] to 100697 [c:c14] between 2021 and 2024.
MATH: 100697 / 95922 = 1.04978
The 10-249 staff software population is flat to down.
MATH: (5188+3925+2064+159+107+70) / (5796+4003+1998+218+110+62) = 0.9447
Sector AI use was 31.59 percent in 2021 [c:c18], 35.85 percent in 2023 [c:c17] and 78.22 percent in 2025 [c:c16]; the 2024 questionnaire change breaks comparability.

## Could not find
- A measured count of German software firms that ship AI features inside a product.
- Any independent top-down figure; no bottom-up versus top-down comparison is possible.
- The cost and depth of the Bundesnetzagentur AI Service Desk compliance compass; the press release describes a state tool that indicates whether an AI system is regulated or possibly high-risk, but I did not verify whether it produces documentation. Law-firm template availability was not searched.
- A tool-purchase base rate for GDPR or similar regimes.

## What would change this
- A survey of German software firms on AI in shipped products would replace the 32.32 percent proxy [c:c15] and move the count up or down.
- Final publication of the AI Omnibus in the Official Journal with different dates would change the timing test.
- Evidence that the free state tool or law-firm templates produce Annex IV style documentation would weaken demand; evidence that they stop at classification would strengthen it.
