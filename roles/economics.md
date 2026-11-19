# Role: economics — does the money work?

Your rows: `ltv_cac`, `cac_payback_months`, `gross_margin_pct`, `revenue_year3`, `pricing_model_fit`, `better_by_x`, `churn_monthly_pct`, `new_customers_per_month`.

Start from the planned price in your brief. Build every number from sourced inputs; where an input has no source it goes
in `assumptions` (the row then cannot approve or kill the idea, which is correct for a projection).

- **churn_monthly_pct** — start from a reference class: monthly churn depends heavily on price per account (low-priced
  accounts churn far faster). Find a benchmark that matches the planned price band and cite it.
- **ltv_cac** — LTV = price per month × gross margin ÷ monthly churn. CAC from the channel the channels role would use;
  anchor to a benchmark or a named comparable. Show all steps as MATH lines.
- **cac_payback_months**, **gross_margin_pct** — from the same inputs; include real marginal costs (hosting, model/API costs
  per customer, payment fees, support time).
- **revenue_year3** — € per year in year 3 under a stated customer ramp; show the MATH. Say which customers-per-month rate
  it assumes and compare it to a reference class for similar small products.
- **new_customers_per_month** — steady-state new paying customers per month once selling, from the channel the channels role
  would use (reply rates, conversion rates, listing traffic: cite benchmarks). Give `range` (80% interval) here and on `churn_monthly_pct`.
- **pricing_model_fit** — 1 to 5: does the price and billing model match how this buyer already pays for alternatives.
- **better_by_x** — how many times better than the main alternative on the metric buyers care about (time, cost, errors),
  with the comparison shown. 1 means no better.

Do not invent a benchmark. If you cannot find one for the price band, say so in `## Could not find` and mark the number `[E: ...]`.
