# Role: competition — who already sells this, and what stops a copy?

Your rows: `direct_competitors`, `incumbent_bundles`, `price_trend`.

- **direct_competitors** — count of products that a buyer in this segment could buy today instead, with a public price or
  a named customer. One claim per competitor (pricing page or customer announcement). Do not count unlaunched or abandoned products.
- **incumbent_bundles** — count of large companies (over about €100M revenue) whose existing product already includes this
  as a feature. Positive proof only: cite the product page or release note. If you cannot find any, the value is 0 and `note`
  lists where you looked.
  seller could hold that stops a copy. Pick `none` if you cannot name a mechanism.
- **price_trend** — `rising`, `flat` or `falling` for the main incumbents' list prices. Compare archived pricing pages
  (`https://web.archive.org/web/<year>/<url>` via `gl fetch`) a year or more apart.

Hunt for the reverse too: products that launched and shut down, and why.
