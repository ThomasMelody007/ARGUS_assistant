"""Source-linked official Council releases, separate from independent news indexing."""
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import http.client
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

HOST = "www.consilium.europa.eu"
PATH = "/en/rss/pressreleases.ashx"
TOPIC = "EU Council official releases"
ATTRIBUTION = ("Source: Council of the European Union / European Council · © European Union "
               "· https://www.consilium.europa.eu/en/about-site/rss/ · official institutional statements, not independent reporting.")
LIMIT = 512 * 1024
MAX_ARTICLES = 20


@dataclass(frozen=True)
class CouncilHeadline:
    title: str
    url: str
    indexed_at: str  # Common preview field; for this provider the value is publication time.
    publisher: str = "Council of the EU / European Council"
    country: str = "European Union"
    language: str = "English"


@dataclass(frozen=True)
class CouncilPreview:
    topic: str
    retrieved_at: str
    headlines: tuple[CouncilHeadline, ...]
    omitted: int
    timestamp_label: str = "published"

    def summary(self, now=None, compact=False):
        now = now or datetime.now(timezone.utc)
        age = (now - datetime.fromisoformat(self.retrieved_at)).total_seconds()
        if not 0 <= age <= 3600:
            return "EU Council official releases: preview expired. Approve a new lookup."
        lines = [f"EU Council official releases · collected {self.retrieved_at}",
                 f"{len(self.headlines)} retained links · {self.omitted} omitted · official statements only."]
        for row in self.headlines[:3 if compact else 10]:
            lines.append(f"• {row.title} · published {row.indexed_at}\n  {row.url}")
        if not self.headlines:
            lines.append("No supported recent release links returned.")
        lines.append(ATTRIBUTION)
        return "\n".join(lines)


def release_url(value):
    if not isinstance(value, str) or len(value) > 1500 or any(ord(ch) < 33 or ord(ch) > 126 for ch in value):
        raise ValueError("Invalid Council release URL")
    if value.startswith("/en/press/press-releases/"):
        value = "https://" + HOST + value
    parts = urlsplit(value)
    if (parts.scheme not in ("http", "https") or parts.netloc != HOST or parts.query or parts.fragment
            or not re.fullmatch(r"/en/press/press-releases/[a-zA-Z0-9_/-]+/?", parts.path)):
        raise ValueError("Unexpected Council release URL")
    return "https://" + HOST + parts.path


def parse_council(payload, now=None):
    now = now or datetime.now(timezone.utc)
    if not isinstance(payload, bytes) or len(payload) > LIMIT:
        raise ValueError("Unsupported RSS payload")
    # Require UTF-8 (including optional BOM) before inspecting XML declarations.
    document=payload.decode("utf-8-sig")
    if "<!DOCTYPE" in document.upper() or "<!ENTITY" in document.upper() or "\x00" in document:
        raise ValueError("Unsupported RSS declaration")
    root = ET.fromstring(document)
    channel = root.find("channel")
    if root.tag != "rss" or channel is None:
        raise ValueError("Expected Council RSS channel")
    nodes = channel.findall("item")
    if len(nodes) > 200:
        raise ValueError("Excessive RSS item count")
    rows, seen = [], set()
    for item in nodes:
        try:
            title = item.findtext("title")
            if not title or len(title) > 700 or not title.strip() or any(ord(ch) < 32 and ch not in "\t\r\n" for ch in title):
                raise ValueError("Unsupported release title")
            url = release_url(item.findtext("link"))
            stamp = parsedate_to_datetime(item.findtext("pubDate"))
            if stamp.utcoffset() is None or not 0 <= (now-stamp).total_seconds() <= 30*86400 or url in seen:
                continue
        except (TypeError, ValueError, OverflowError):
            continue
        seen.add(url)
        rows.append(CouncilHeadline(" ".join(title.split()), url, stamp.astimezone(timezone.utc).isoformat()))
    rows = sorted(rows, key=lambda item: item.indexed_at, reverse=True)[:MAX_ARTICLES]
    return CouncilPreview(TOPIC, now.isoformat(), tuple(rows), len(nodes)-len(rows))


class CouncilClient:
    def fetch(self, *, approved=False):
        if approved is not True:
            raise PermissionError("Explicit Council news lookup approval required")
        conn = http.client.HTTPSConnection(HOST, timeout=20)
        try:
            conn.request("GET", PATH, headers={"Accept":"application/rss+xml, application/xml, text/xml",
                                                "User-Agent":"ARGUS-Assistant"})
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError(f"Council releases unavailable (HTTP {response.status})")
            return parse_council(response.read(LIMIT + 1))
        finally:
            conn.close()
