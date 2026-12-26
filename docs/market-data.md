# Public cryptocurrency market price research

ARGUS records holdings locally. It does not connect to trading accounts,
access balances from Coinbase, place orders or execute transactions. To use
the optional public-data feature, enable external requests in Settings, select
a cryptocurrency holding, and open **Public crypto price**. Only the public
symbol/currency pair is sent to Coinbase. The quantity, cost basis, account
data and keys stay local.

- **Fetch public last-trade price** requests the official [ticker endpoint](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-ticker).
  It shows market and retrieval times; a last-trade price is not an
  executable quotation or guaranteed transaction value.
- **Save snapshot as recorded valuation price** is a separate, explicit
  action. Mismatched or stale (over five minutes old) snapshots are rejected.
  Price source and market time are retained in encrypted local records.
- **Fetch previous seven days of completed hourly closes** uses the
  [historical candle endpoint](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles).
  Up to 168 completed UTC hourly periods are returned. Missing intervals
  are not filled, and timestamps refer to candle end, not start. Historical
  published values can be revised.
- **Export historical prices to new CSV** writes the selected local file
  only; existing files are not overwritten. The CSV can be used in Global
  Intelligence → Open stored observation history → Align price CSV.

Actual BTC-USD last-trade snapshot verification passed on 26 December 2026 in
[public CI run 52011808501](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52011808501).
Actual completed hourly price retrieval also passed in [public CI run 52011975573](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52011975573). Not every pair is guaranteed to
be available. Coinbase [market data terms](https://docs.cdp.coinbase.com/exchange/introduction/welcome)
apply; do not assume redistribution rights. No continuous polling, stock/ETF
provider, broker account connection, advice or trading functionality is included.
