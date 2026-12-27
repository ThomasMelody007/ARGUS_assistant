"""USGS seismicity aggregates and explicitly requested transient map events."""
from datetime import datetime, timezone
import http.client
import json
import math
from .osiris import Observation, IntelligenceUnavailable

HOST = "earthquake.usgs.gov"
PATH = "/earthquakes/feed/v1.0/summary/2.5_day.geojson"
SOURCE = "https://" + HOST + PATH


def parse_feed(data, now=None):
    now = now or datetime.now(timezone.utc)
    if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
        raise ValueError("Invalid USGS collection")
    metadata, features = data.get("metadata"), data.get("features")
    if not isinstance(metadata, dict) or not isinstance(features, list):
        raise ValueError("Missing USGS metadata or events")
    if type(metadata.get("count")) is not int or metadata["count"] != len(features) or metadata.get("status") != 200:
        raise ValueError("Inconsistent USGS count/status")
    generated = metadata.get("generated")
    if type(generated) is not int:
        raise ValueError("Missing USGS feed time")
    provider = datetime.fromtimestamp(generated / 1000, timezone.utc)
    ids = set()
    count = large = 0
    for row in features:
        if not isinstance(row, dict) or row.get("type") != "Feature":
            raise ValueError("Invalid USGS feature")
        ident, properties = row.get("id"), row.get("properties")
        if not isinstance(ident, str) or not ident or ident in ids or not isinstance(properties, dict):
            raise ValueError("Invalid or duplicated USGS event")
        ids.add(ident)
        if properties.get("type") != "earthquake":
            continue
        magnitude = properties.get("mag")
        if type(magnitude) not in (float,int) or not math.isfinite(magnitude):
            raise ValueError("Missing earthquake magnitude")
        if magnitude >= 2.5:
            count += 1
        if magnitude >= 4.5:
            large += 1
    quality = "USGS reported · rolling 24h; coverage varies"
    if abs((now-provider).total_seconds()) > 300:
        quality = "Stale or clock mismatch · USGS rolling 24h"
    return [Observation(metric, value, now.isoformat(), provider.isoformat(), SOURCE, quality)
            for metric,value in (("USGS M2.5+ earthquakes (24h)",count),("USGS M4.5+ earthquakes (24h)",large))]


class EarthquakeClient:
    def fetch(self, *, approved=False):
        return self._fetch(parse_feed, approved=approved)

    def fetch_map(self, *, approved=False):
        from .earthquake_map import parse_map
        return self._fetch(parse_map, approved=approved)

    def _fetch(self, parser, *, approved=False):
        if approved is not True:
            raise PermissionError("Public seismicity lookup requires approval")
        connection = http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET",PATH,headers={"Accept":"application/geo+json, application/json","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status != 200:
                raise IntelligenceUnavailable("USGS feed unavailable")
            limit=2*1024*1024
            payload=response.read(limit+1)
            if len(payload)>limit:
                raise IntelligenceUnavailable("USGS feed exceeds response limit")
            return parser(json.loads(payload))
        except (ValueError, OSError, OverflowError, http.client.HTTPException) as exc:
            raise IntelligenceUnavailable("USGS feed unreachable or invalid") from exc
        finally:
            connection.close()
