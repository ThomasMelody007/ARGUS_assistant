"""ECB published daily reference rates, for information-only local conversions."""
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, localcontext
import http.client
import re
import xml.etree.ElementTree as ET

HOST = "www.ecb.europa.eu"
PATH = "/stats/eurofxref/eurofxref-hist-90d.xml"
SOURCE = "https://" + HOST + PATH
LIMIT = 512 * 1024
NS = "{http://www.ecb.int/vocabulary/2002-08-01/eurofxref}"


@dataclass(frozen=True)
class ExchangeDay:
    day: str
    rates: tuple[tuple[str, Decimal], ...]

    def cross_rate(self, source, target):
        values = dict(self.rates)
        if source not in values or target not in values:
            raise ValueError("Currency not published on this date")
        with localcontext() as ctx:
            ctx.prec = 28
            return values[target] / values[source]

    def convert(self, amount, source, target):
        if not isinstance(amount, str) or not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", amount):
            raise ValueError("Enter a decimal amount with up to six decimal places")
        with localcontext() as ctx:
            ctx.prec = 28
            return Decimal(amount) * self.cross_rate(source, target)


@dataclass(frozen=True)
class ExchangeHistory:
    days: tuple[ExchangeDay, ...]
    retrieved_at: str


def parse_rates(payload, now=None):
    now = now or datetime.now(timezone.utc)
    if len(payload) > LIMIT:
        raise ValueError("Reference-rate feed too large")
    text = payload.decode("utf-8-sig")
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper() or "\x00" in text:
        raise ValueError("Unsafe XML")
    root = ET.fromstring(text)
    if root.tag != "{http://www.gesmes.org/xml/2002-08-01}Envelope":
        raise ValueError("Unexpected ECB XML format")
    container = root.find(NS + "Cube")
    if container is None:
        raise ValueError("Missing currency rates")
    days = []
    seen = set()
    for row in container:
        if row.tag != NS + "Cube" or "time" not in row.attrib:
            raise ValueError("Invalid ECB daily record")
        day = date.fromisoformat(row.attrib["time"])
        age = (now.date() - day).days
        if day.isoformat() != row.attrib["time"] or not 0 <= age <= 100 or day in seen:
            raise ValueError("Invalid or duplicate ECB day")
        seen.add(day)
        rates = {"EUR": Decimal(1)}
        for item in row:
            currency, rate = item.get("currency"), item.get("rate")
            if item.tag != NS + "Cube" or not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency) or currency in rates:
                raise ValueError("Invalid or duplicate currency")
            if not isinstance(rate, str) or not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,12})?", rate):
                raise ValueError("Invalid reference rate")
            value = Decimal(rate)
            if not Decimal("0.000000001") <= value <= Decimal("1000000000"):
                raise ValueError("Reference rate outside supported bounds")
            rates[currency] = value
        if len(rates) < 2 or len(rates) > 100:
            raise ValueError("Invalid published currency count")
        days.append(ExchangeDay(day.isoformat(), tuple(sorted(rates.items()))))
    if not 1 <= len(days) <= 90:
        raise ValueError("Unexpected ECB daily history size")
    return ExchangeHistory(tuple(sorted(days, key=lambda day: day.day, reverse=True)), now.isoformat())


class ExchangeRateClient:
    def fetch(self, *, approved=False):
        if approved is not True:
            raise PermissionError("Explicit ECB lookup approval required")
        connection = http.client.HTTPSConnection(HOST, timeout=15)
        try:
            connection.request("GET", PATH, headers={"Accept": "application/xml, text/xml", "User-Agent": "ARGUS-Assistant"})
            response = connection.getresponse()
            if response.status != 200:
                raise RuntimeError(f"ECB rates unavailable (HTTP {response.status})")
            return parse_rates(response.read(LIMIT + 1))
        except (ValueError, InvalidOperation, ET.ParseError, OSError, http.client.HTTPException) as exc:
            raise RuntimeError("ECB rates unavailable or invalid") from exc
        finally:
            connection.close()
