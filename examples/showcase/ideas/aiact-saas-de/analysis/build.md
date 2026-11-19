## Base rate
Reference class: subscription legal-compliance products sold to German small businesses. The IT-Recht Kanzlei legal-text service lists its top tier at 24.90 EUR per month [c:c11]. The planned price of 5000 EUR per year is 416.67 EUR per month [E: 5000/12], about 17 times that tier [E: 416.67/24.90]. A sourced base rate for how long a solo founder needs to reach first revenue with a B2B compliance SaaS was not found (see below), so the schedule and breakeven rows below are builder estimates, not reference-class figures.

## Findings
Scope assumed for the MVP: an AI-feature inventory, a classification wizard (prohibited / high-risk / transparency / minimal), an Annex IV-style documentation generator with versioning and PDF/DOCX export, a gap checklist per article, German UI, Stripe billing. The legal inputs are public: the Act text and Annex IV are readable on a free site [c:c7], so data access is open.

Schedule, founder weeks per block: legal-content structuring 4, core app (auth, tenants, inventory, versions) 3, document generator and export 3, LLM drafting and gap check 2, billing and security paperwork 2, pilot fixes and lawyer review 2.
MATH: 4 + 3 + 3 + 2 + 2 + 2 = 16

MVP cash: two small cloud servers at a listed floor of 5.99 EUR per month each [c:c1], object storage at 6.49 EUR per month [c:c2], and LLM calls at 2 USD per million input tokens and 10 USD per million output tokens [c:c3]. Assumed test volume is 50M input and 5M output tokens, treated 1:1 as EUR [E: assumed token volume, USD taken as EUR]. Transactional email fits a free tier with 3,000 mails per month [c:c5]. Lawyer review of classification logic plus contract templates (3000 EUR) and test ads (1500 EUR) have no source [E: builder assumption].
MATH: (5.99 * 2 + 6.49) * 12 = 221.64
MATH: 50 * 2 + 5 * 10 = 150
MATH: 221.64 + 150 + 3000 + 1500 + 100 = 4971.64

Breakeven plan [E: assumed]: launch at month 5, running cost 300 EUR per month, outbound sales and content 800 EUR per month, customers won at months 6, 8, 10, 12, billed monthly-equivalent at 416.67 EUR each. Card fees are 1.5% + 0.25 EUR per standard EEA card payment [c:c4], small against that revenue. Peak cumulative cash need falls at month 9: MVP cash plus five months of 1100 EUR, less six customer-months of revenue [E: derived from the stated plan].
MATH: 4971.64 + 5 * 1100 - 6 * (5000 / 12) = 7971.64

Platform dependency: LLM API (Anthropic or an equivalent, swappable; drafting can fall back to templates), hosting (Hetzner, swappable), Stripe (swappable). The legal source is open. Rated 4.

Support and ops: the rules keep moving; the Annex III high-risk date now reads 2 December 2027 [c:c6] and the timeline page was last updated 31 August 2026 [c:c12], so content upkeep is recurring. Individual-case legal assessment is a regulated activity in Germany once it requires a legal check of the single case [c:c10], so support must stay with product guidance and not case advice. Estimated 8 hours per week at roughly 5 to 20 customers [E: builder estimate].

## Could not find
- A sourced base rate for solo-founder B2B compliance SaaS time-to-first-revenue.
- A public price for German lawyer review of AI Act classification logic; the 3000 EUR is an assumption [E: builder assumption].
- Anthropic's usage policy page was read but no passage on legal-content products was located; terms for this use are unverified.
- EUR-Lex and the artificialintelligenceact.eu Digital Omnibus page did not return readable text.

## What would change this
A quote from a German law firm above 8000 EUR for content review would push MVP cash toward the 10k bar [E: 4971.64 - 3000 + 8000 = 9971.64]. A published Commission simplified SME documentation form [c:c7] that customers accept as sufficient would cut what the product adds. Two paying pilots before month 6 would shorten the breakeven path; none by month 9 would lengthen it.