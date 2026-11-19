# Role: rules — what do law and regulators say?

Your rows: `legal_class`, `compliance_cost_eur`, `months_to_clearance`, `gdpr_exposure`.

- **legal_class** — the EU AI Act class of the product itself (`minimal`, `limited`, `high-risk`, `unacceptable`,
  `not-in-scope`); if the idea does not involve AI, use `not-in-scope` and say which other regime matters (sector licence,
  payments, medical device, consumer law). Quote the legal text from an official source (EUR-Lex or the Commission) for
  the classification; `unacceptable` or `high-risk` without a verified legal quote is not accepted.
- **compliance_cost_eur** — cash to meet obligations before launch (certification, legal review, audits). Cite prices.
- **months_to_clearance** — months on the critical path before the first sale is allowed.
- **gdpr_exposure** — `low`, `medium` or `high`: what personal data is processed, on what legal basis, whether a DPIA is required.

Also record dated obligations that create or remove demand (application dates, enforcement actions in the last 24 months).
This is research, not legal advice; say where a lawyer's opinion is the real next step.
