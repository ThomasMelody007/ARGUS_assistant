# Public weather and space-weather sources

ARGUS retrieves only explicitly requested public data with external connections
enabled; the live sources do not receive personal files, coordinates (except the
separate approved Open-Meteo weather forecast), or API keys.

## Met Office warning RSS

- Official guidance and RSS terms: https://weather.metoffice.gov.uk/guides/rss
- Website terms: https://www.metoffice.gov.uk/policies/tandc
- UK feed: https://weather.metoffice.gov.uk/public/data/PWSCache/WarningsRSS/Region/UK
- Yorkshire & Humber feed: https://weather.metoffice.gov.uk/public/data/PWSCache/WarningsRSS/Region/yh

Source: Met Office website. The app displays headline text only with direct
official HTTPS links to the corresponding full article. It stores no RSS content,
does not use Met Office logos, and does not derive an active-warning count or
all-clear. Current RSS terms require attribution and functional direct links.
The endpoint may redirect; ARGUS allows up to three official HTTPS redirects,
with no external-domain redirects. Requests are bounded to 512 KiB and reject
DTD/entity declarations.

Actual live public smoke [52115360252](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52115360252)
passed both RSS regions, which returned zero entries at that retrieval. This
does not demonstrate behavior for nonempty live feeds or emergency reliability.
Nonempty title/link handling is tested using synthetic fixtures.

## NOAA SWPC planetary K-index

- Official product documentation: https://www.spaceweather.gov/products/planetary-k-index
- Observed three-hour JSON: https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json

Source: NOAA National Weather Service Space Weather Prediction Center. ARGUS
shows the most recent 24 published estimates, their UTC period times, original
fractional Kp values and contributing station counts; the newest estimate is
labelled stale if its period time is more than six hours old. An estimate is
not a local impact prediction or a forecast and ARGUS does not assign a NOAA
storm warning class. The app does not generate aurora forecasts or infer
satellite outages from the index.

Actual public smoke [52115360252](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52115360252)
verified observed Kp JSON schema and freshness. Actual provider outage or schema
changes remain possible and are shown as unavailable.

## Safety and coverage

Neither integration is an emergency notification service. For current weather
warnings and space-weather alerts, use the responsible official provider.
No data is automatically collected, no alarm is automatically triggered, and
successful schema parsing is not proof of comprehensive or reliable coverage.
