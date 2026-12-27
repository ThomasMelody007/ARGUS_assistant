# US equity quote preview
Alpha Vantage supports a registered API key, with separate quota/entitlement
terms. This integration makes at most two approved requests: SYMBOL_SEARCH
for exact matching US/USD instrument identity and GLOBAL_QUOTE without a
realtime/delayed entitlement parameter. It treats the latest trading-day value
as an end-of-day recorded snapshot, not an executable or real-time price.
Only provider-confirmed USD US stocks and ETFs are supported here; UK-priced
stocks, other currencies and funds continue to use manual prices. A mismatch,
unavailable key, quota response or stale quote never overwrites a holding.
No quantity, cost basis or brokerage data is sent. Keys are not stored.
The date and local retrieval timestamp are recorded separately; no invented
market time is used. No trades, FX conversion or investment recommendations.

Register and review terms at https://www.alphavantage.co/support/ and
https://www.alphavantage.co/documentation/. Live account/provider verification
requires an actual authorized key and remains outstanding.
