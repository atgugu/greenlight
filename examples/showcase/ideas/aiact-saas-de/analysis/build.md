## Base rate
Reference class: vertical B2B compliance or documentation SaaS built by one developer with AI coding tools and sold to small firms. No sourced base rate for MVP time or cash in this class was found. I treat 3 to 6 months of founder time and under 10k EUR of cash as the usual shape [E: reference-class judgement, no source]. The build is ordinary web work (forms, rules engine, document export, billing); the unusual cost is legal content that must be correct.

## Findings
Capability blocks (founder weeks): legal content model and German rule set 3, auth plus multi-tenant plus billing 1.5, AI-system inventory plus classification wizard 2.5, documentation generator with versioned export 3, task and evidence tracking 1.5, LLM drafting assist 1, site plus German legal pages 1, testing and pilot fixes 2 [E: own estimates, no source].
MATH: 3 + 1.5 + 2.5 + 3 + 1.5 + 1 + 1 + 2 = 15.5

The binding date for the content scope is not 2026: the consolidated Article 113 text now applies Annex III high-risk duties from 2 December 2027 [c:c1]. The rule set therefore changes while being built and needs upkeep.

Infrastructure is cheap. A 2 GB Hetzner cloud server is 9.99 EUR per month [c:c2]; object storage is 6.49 EUR per month for 1 TB [c:c3]; transactional email is 15 USD per month [c:c4]; the model API lists Sonnet 5.5 at 1 USD input and 5 USD output per million tokens, so drafting costs stay in the tens of euros at pilot volume [c:c6]. Card fees of 1.5% + 0.25 EUR per standard EEA card [c:c5] are variable, about 75 EUR on a 5000 EUR annual invoice [E: 5000*0.015+0.25], and SEPA debit avoids most of it.
IT liability cover starts at 10.10 EUR per month [c:c8]; a SaaS provider will pay more, assumed 50 EUR per month [E: assumption].

MVP cash (EUR): lawyer review of templates and wording 2,500 [E: assumed 8 to 10 hours at a German lawyer rate, no quote obtained], UG formation 600 [E: assumed notary plus register, no price found], hosting plus API plus domain during build 250 [E: derived from c2 and c6 prices], two ISO/IEC standards at CHF 225 each [c:c7] converted at an assumed 1.07 [E: FX], 1,500 for ad tests [E: assumed], insurance for the build period 240 [E: 4 months at 60].
MATH: 2500 + 600 + 250 + 225*2*1.07 + 1500 + 240 = 5571.5

Fixed monthly (EUR): two servers, object storage, email, model API 60 [E: assumed], insurance 50 [E: assumed], accountant 150 [E: assumed, no price found], tools and monitoring 40 [E: assumed].
MATH: 2*9.99 + 6.49 + 15 + 60 + 50 + 150 + 40 = 341.47

Break-even plan: launch in month 5; marketing 1,000 EUR per month [E: assumed cold outreach plus ads]; one new customer every second month from month 7 at the planned 5000 EUR per year (416.67 EUR per month) [E: pace assumed, no conversion data]. Monthly costs 1,341.47 are covered once 4 customers pay (month 13). Cash needed is the MVP spend plus the monthly shortfall in months 5 to 12.
MATH: 5571.5 + 2*1341.47 + 2*(1341.47-416.67) + 2*(1341.47-833.33) + 2*(1341.47-1250) = 11303.26

Data: the law text is public on the Article 113 page [c:c1]. Harmonised standards that would give a presumption of conformity are being written by CEN-CENELEC JTC 21, which has over 300 experts [c:c9],; they give a presumption of conformity only once cited in the Official Journal [E: from the page wording, not a number]. They are paid documents but optional for an MVP.

Platform exposure: Hetzner, Stripe, Postmark and the model API are each replaceable (Mistral is an EU alternative). No vendor holds data the product cannot do without. The real dependence is on the regulator's text and guidance, not a platform.

Operations after launch: about 3 h per week for rule updates, 4 h support, 1 h billing and admin [E: assumed split].
MATH: 3 + 4 + 1 = 8

## Could not find
No sourced reference-class base rate for MVP time or cash. No German lawyer, notary or accountant price pages that could be quoted (a fee page returned 404, another garbled characters). A search on Hacker News for AI Act compliance SaaS returned no hits. The CEN-CENELEC page gave no list of published harmonised standards. No EUR-Lex fetch (needs JavaScript). Support effort per customer has no source.

## What would change this
A lawyer quote above 6,000 EUR for template review [E: threshold judgement] would push MVP cash toward the 10k bar [E: bar from brief]. A rule that makes classification advice a regulated legal service would add cost and limit product scope. Slower sales (one customer per quarter) would raise break-even cash above 20k [E: scenario judgement, not computed]. Published harmonised standards that must be licensed per customer would move data_access to licensed. A fast, free official checker would reduce the value of the build work itself.
