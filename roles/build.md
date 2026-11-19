# Role: build — what does it cost to build and run, alone?

Your rows: `mvp_cash_eur`, `cash_to_breakeven_eur`, `mvp_weeks`, `support_load`, `platform_dependency`, `data_access`, `ops_hours_per_week`, `fixed_monthly_eur`.

Assume one capable developer working alone with current AI coding tools; no hiring. No technology is "too hard": the
constraints are time, cash, data access and platform risk.

- **mvp_weeks** — founder weeks to a version a paying customer would accept; list capability blocks with weeks each (MATH sum).
- **mvp_cash_eur** — cash for infra, data, licences, legal templates, domain, ads for tests. Use public prices (cite them).
- **cash_to_breakeven_eur** — cumulative cash until revenue covers running costs, including the sales or marketing spend
  from a stated plan; show the MATH.
- **data_access** — `open`, `licensed`, `partner` or `proprietary_unobtainable`: can the data or API the product needs be
  obtained at the planned price? Check the provider's terms and prices.
- **platform_dependency** — 1 to 5 (5 = no single point of failure). Name each vendor/API the product cannot work without,
  and whether its terms allow this use.
- **fixed_monthly_eur** — recurring cash per month once live (hosting, API and data fees, tools, insurance, accountant); give `range`.
  Also give `range` on `mvp_cash_eur` and `mvp_weeks`.
- **support_load**, **ops_hours_per_week** — what running it takes after launch (support, data refresh, compliance upkeep).
