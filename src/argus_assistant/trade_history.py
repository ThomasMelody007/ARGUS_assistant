"""Published annual World Development Indicators; no live logistics inference."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import http.client
import json

HOST = "api.worldbank.org"
LIMIT = 256 * 1024
COUNTRIES = {
    "WLD": "World", "GBR": "United Kingdom", "USA": "United States",
    "CHN": "China", "DEU": "Germany", "NLD": "Netherlands", "SGP": "Singapore",
    "JPN": "Japan", "IND": "India", "KOR": "South Korea",
    "BRA": "Brazil", "AUS": "Australia",
}
INDICATORS = {
    "IS.SHP.GOOD.TU": ("Container port traffic", "TEU", "UNCTAD via World Bank"),
    "TG.VAL.TOTL.GD.ZS": ("Merchandise trade", "% of GDP", "WTO and World Bank"),
}


@dataclass(frozen=True)
class TradeYear:
    year: int
    value: Decimal


@dataclass(frozen=True)
class TradeHistory:
    country: str
    indicator: str
    retrieved_at: str
    first_year: int
    last_year: int
    observations: tuple[TradeYear, ...]

    @property
    def missing(self):
        return self.last_year - self.first_year + 1 - len(self.observations)

    def difference(self):
        latest = self.observations[-1]
        previous = next((item.value for item in self.observations if item.year == latest.year - 1), None)
        return None if previous is None else latest.value - previous


def parse_history(payload, country, indicator, now=None):
    if country not in COUNTRIES or indicator not in INDICATORS:
        raise ValueError("Unsupported economy or indicator")
    if not isinstance(payload, bytes) or len(payload) > LIMIT:
        raise ValueError("Response exceeds limit")
    now = now or datetime.now(timezone.utc)
    first, last = now.year - 10, now.year - 1
    def reject_constant(_):
        raise ValueError("Nonfinite JSON value")
    document = json.loads(payload, parse_float=Decimal, parse_constant=reject_constant)
    if not isinstance(document, list) or len(document) != 2:
        raise ValueError("Unexpected World Bank response")
    metadata, records = document
    if not isinstance(metadata, dict) or not isinstance(records, list) or str(metadata.get("pages")) != "1" or len(records) > 10:
        raise ValueError("Unexpected or incomplete World Bank page")
    visited, observations = set(), []
    for row in records:
        if not isinstance(row, dict) or row.get("countryiso3code") != country:
            raise ValueError("Mismatched economy")
        identity = row.get("indicator")
        if not isinstance(identity, dict) or identity.get("id") != indicator:
            raise ValueError("Mismatched indicator")
        year = row.get("date")
        if not isinstance(year, str) or not year.isascii() or not year.isdigit() or len(year) != 4:
            raise ValueError("Invalid year")
        year = int(year)
        if not first <= year <= last or year in visited:
            raise ValueError("Duplicate or out-of-range year")
        visited.add(year)
        value = row.get("value")
        if value is None:
            continue
        if type(value) not in (int, Decimal) or not Decimal(value).is_finite() or not 0 <= value <= 10**15:
            raise ValueError("Invalid observation")
        observations.append(TradeYear(year, Decimal(value)))
    if not observations:
        raise ValueError("No published observations in the selected period")
    return TradeHistory(country, indicator, now.isoformat(), first, last,
                        tuple(sorted(observations, key=lambda item: item.year)))


class TradeClient:
    def fetch(self, country, indicator, *, approved=False):
        if approved is not True:
            raise PermissionError("Explicit public indicator request approval required")
        if country not in COUNTRIES or indicator not in INDICATORS:
            raise ValueError("Unsupported economy or indicator")
        now = datetime.now(timezone.utc)
        path = f"/v2/country/{country}/indicator/{indicator}?source=2&format=json&date={now.year-10}:{now.year-1}&per_page=20"
        conn = http.client.HTTPSConnection(HOST, timeout=20)
        try:
            conn.request("GET", path, headers={"Accept": "application/json", "User-Agent": "ARGUS-Assistant"})
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError(f"World Bank data unavailable (HTTP {response.status})")
            return parse_history(response.read(LIMIT + 1), country, indicator, now)
        finally:
            conn.close()
