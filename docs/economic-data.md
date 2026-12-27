# Official macroeconomic releases

ARGUS retrieves the UK Office for National Statistics public, published time-series JSON via fixed website endpoints, not the retired beta API. No credentials or personal inputs are sent. Enable external providers and explicitly choose a collection.

- [CPI annual inflation, D7G7 / MM23](https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23) — monthly, percentage.
- [Real GDP quarter-on-quarter growth, IHYQ / UKEA](https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ihyq/ukea) — quarterly, seasonally adjusted, percentage.
- [ONS time-series JSON documentation](https://digitalblog.ons.gov.uk/2017/07/13/api-an-introduction/), [terms](https://www.ons.gov.uk/help/terms-conditions).

Source: Office for National Statistics, Open Government Licence v3.0. No logos or third-party media are included.

The local database retains up to 24 published periods per fetched release snapshot, plus the official release timestamp and actual retrieval timestamp. Historical values from a current release can be revised. They are **not** the historical values a trader knew at the time of the underlying observations. Do not align them to the period as if they were available then, and do not use such a series for point-in-time backtests without corresponding vintage availability. No trades, forecast or recommendations are made.

Network/schema failures are explicitly unavailable. The last stored snapshot, if any, is clearly labelled not refreshed.

The ONS selector also supports electricity, gas and other fuels annual CPI
(D7GT/MM23, monthly percentage change from a year earlier) and unemployment
rate for ages 16+ (MGSX/LMS, seasonally adjusted calendar-quarter percentage).
These are official economic statistics, not commodity spot prices, household
tariffs or individually measured employment conditions. Latest retrieved
vintages can appear in the briefing with source and release time.

Series references:
- https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7gt/mm23
- https://www.ons.gov.uk/employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/mgsx
