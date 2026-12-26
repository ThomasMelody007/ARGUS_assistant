# OSIRIS global intelligence

The public platform documentation at https://www.osirisai.live/docs describes the read-only JSON endpoints used here. Response shapes were cross-checked against the current upstream route implementation at https://github.com/simplifaisoul/osiris (src/app/api/stats, flights and maritime). ARGUS uses hosted HTTPS or a loopback self-hosted instance. No account credentials are sent.

- /api/stats: reported aggregate counts.
- /api/flights: count commercial aircraft only; individual records are discarded.
- /api/maritime: reported ship and port totals; individual records are discarded.

Counts are observations of a feed, not verified totals for the real world. Missing counts are omitted rather than imputed, timestamps and stale data are labelled. Provider coverage, licensing and real API reachability still need live verification. Do not use the feed as a trading signal without validated historical analysis.
