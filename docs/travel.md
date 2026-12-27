# Travel preview
Transport for London provides road-corridor and Underground status in London.
Register for an application key at https://api.tfl.gov.uk/ and comply with
the [Transport Data Service terms](https://tfl.gov.uk/corporate/terms-and-conditions/transport-data-service).
Select one service and explicitly approve the lookup. The key is held in memory
for the request and cleared from the field; no location or route is sent.
There is no automatic refresh or journey-time prediction. Statuses are
session-only, include retrieval time and become stale after five minutes for
briefing use. The feed is limited to Greater London; England-wide road closure
and current National Highways links are provided as external sources, not
integrated data. Other areas and actual live TfL credential verification remain
outstanding.

API catalogue: https://www.api.gov.uk/tfl/transport-for-london-unified-api/
and https://content.tfl.gov.uk/example-api-requests.pdf.
Powered by TfL Open Data.
