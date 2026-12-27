# OSIRIS global intelligence

The public platform documentation at https://www.osirisai.live/docs describes the read-only JSON endpoints used here. Response shapes were cross-checked against the current upstream route implementation at https://github.com/simplifaisoul/osiris (src/app/api/stats, flights and maritime). ARGUS uses hosted HTTPS or a loopback self-hosted instance. No account credentials are sent.

- /api/stats: reported aggregate counts.
- /api/flights: count commercial aircraft only; individual records are discarded.
- /api/maritime: reported ship and port totals; individual records are discarded.

Counts are observations of a feed, not verified totals for the real world. Missing counts are omitted rather than imputed, timestamps and stale data are labelled. Provider coverage and licensing still need verification. Hosted API reachability for all three supported endpoints was verified on 26 December 2026 in run 52011238236; a real self-hosted OSIRIS installation has not been verified. Do not use the feed as a trading signal without validated historical analysis.

## Independent public feeds

Enable optional external provider requests in Settings and use the separate
collection buttons. These calls send no personal data or account credentials.
Each button is rate-limited to one request per minute; there is no background
network collection.

- USGS [GeoJSON summary format](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php):
  rolling past-day M2.5+ feed, with M2.5+ and M4.5+ earthquake counts,
  release timestamp, stale-state validation and no individual event storage.
- CISA [official KEV mirror](https://github.com/cisagov/kev-data):
  known exploited vulnerability catalog size and entries added in the last
  seven calendar days. These are catalog changes, not measured active attacks.
  Catalog publication time is displayed and marked old after 14 days.
- Global Disaster Awareness and Coordination System (GDACS): [public multi-hazard feed quick start](https://www.gdacs.org/Documents/2025/GDACS_API_quickstart_v2.pdf). Counts of unique returned cyclone, flood, wildfire, earthquake, volcano and drought events, plus orange/red events. The response is limited to the provider's recent event list (maximum 100), not worldwide totals. Review [GDACS terms](https://www.gdacs.org/documents/2025/GDACS_Terms_of_use_Mar_25.pdf). Actual live schema verification passed in [52012251016](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52012251016).
- Actual public service smoke run [52010301081](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52010301081)
  passed both endpoint checks on 26 December 2026. This is point-in-time
  verification, not a promise of continuous availability or coverage.

Observation history filters by both metric and source. The optional daily
briefing reads the latest stored values only, including their age and provenance.
No live requests occur during briefing generation. The source-filtered history dialog opens on demand from Global Intelligence. For physical emergencies,
use the relevant official warning services, not this aggregate desktop view.

## Native seismic intelligence map

Open Global Intelligence → Open local seismic intelligence map. The basemap
works offline; USGS points are downloaded only after explicit approval and
never persisted. Toggle the two magnitude bands, scroll to zoom, drag to pan
or use the adjacent keyboard-accessible event list. Counts distinguish visible
points from reported events and records omitted for missing or invalid data.
The rolling 24-hour feed may be incomplete or stale; this is not an alert
system or a prediction service. Other OSIRIS layers remain in the external map.

Basemap: [Natural Earth 1:110m land](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/),
[public domain](https://www.naturalearthdata.com/about/terms-of-use/).
Derived from [ne_110m_land.geojson](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson)
(blob SHA 04811d72fff2701ec67587e30ad8942675b511e3), with coordinates rounded
to 0.01 degrees and only polygon rings retained. This is a schematic
equirectangular view, not a navigation-grade map.

The separate native GDACS multi-hazard map offers six independent event-type
layers (cyclone, flood, wildfire, earthquake, volcano, drought), with marker
colour and size indicating the provider's green/orange/red alert categories.
Only actual valid GeoJSON Point geometries are displayed; duplicate events
retain the highest returned alert and unsupported geometry is omitted.
Counts reflect the returned supported events, not global completeness.
Provider publication time may be unavailable. USGS and GDACS are distinct
feeds; their earthquake counts must not be added together.

The **Search CISA defensive vulnerability catalogue** dialog retrieves the public catalogue from the same fixed source and filters locally by CVE, vendor and product. It shows up to 200 matches, release/retrieval timestamps, CISA remediation text and federal due dates. It does not scan devices, find exploit code or infer compromise. Missing fields are explicitly marked; consult vendor guidance for affected versions.

A session count-change watch can compare successive manually collected observations for one exact metric/source and an absolute count-change threshold. No additional collection, automatic background network access or alert persistence occurs. Clear/stop the watch or lock the workspace to disable it. A change in count may reflect provider coverage, timing or classification; these are descriptive review notices, not real-world incident or financial alerts.
