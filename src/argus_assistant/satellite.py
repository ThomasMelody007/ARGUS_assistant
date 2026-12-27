"""NASA EPIC natural colour imagery; explicitly requested public archival images."""
from dataclasses import dataclass
from datetime import datetime, timezone
import http.client
import json
import re

HOST = "epic.gsfc.nasa.gov"
PATH = "/api/natural"
ATTRIBUTION = "Imagery: NASA EPIC Team / DSCOVR · https://epic.gsfc.nasa.gov/about"
MAX_IMAGE = 4 * 1024 * 1024


@dataclass(frozen=True)
class EarthImage:
    name: str
    captured_at: str

    @property
    def path(self):
        captured = datetime.fromisoformat(self.captured_at)
        if (captured.utcoffset() is None or
                not re.fullmatch(r"epic_1b_[0-9]{14}", self.name) or
                not self.name.startswith("epic_1b_" + captured.strftime("%Y%m%d"))):
            raise ValueError("Invalid NASA archive image identifier")
        return f"/archive/natural/{captured:%Y/%m/%d}/jpg/{self.name}.jpg"


@dataclass(frozen=True)
class EarthImages:
    images: tuple[EarthImage, ...]
    retrieved_at: str


def parse_images(data, now=None):
    now = now or datetime.now(timezone.utc)
    if not isinstance(data, list) or len(data) > 100:
        raise ValueError("Invalid EPIC metadata collection")
    images = {}
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("image"), str) or not isinstance(item.get("date"), str):
            raise ValueError("Missing EPIC metadata")
        captured = datetime.strptime(item["date"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        if captured > now:
            raise ValueError("Future EPIC timestamp")
        image = EarthImage(item["image"], captured.isoformat())
        _ = image.path
        if image.name in images and images[image.name] != image:
            raise ValueError("Conflicting image metadata")
        images[image.name] = image
    return EarthImages(tuple(sorted(images.values(), key=lambda x: x.captured_at, reverse=True)), now.isoformat())


def _get(path, accept, limit, *, approved):
    if approved is not True:
        raise PermissionError("Explicit NASA lookup consent required")
    connection = http.client.HTTPSConnection(HOST, timeout=20)
    try:
        connection.request("GET", path, headers={"Accept": accept, "User-Agent": "ARGUS-Assistant"})
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"NASA EPIC unavailable (HTTP {response.status})")
        body = response.read(limit + 1)
        if len(body) > limit:
            raise ValueError("NASA response exceeds size limit")
        return body
    finally:
        connection.close()


class SatelliteClient:
    def fetch(self, *, approved=False):
        return parse_images(json.loads(_get(PATH, "application/json", 512 * 1024, approved=approved)))

    def image(self, selection, *, approved=False):
        if approved is not True:
            raise PermissionError("Explicit image retrieval consent required")
        if not isinstance(selection, EarthImage):
            raise ValueError("Select validated NASA metadata")
        body = _get(selection.path, "image/jpeg", MAX_IMAGE, approved=approved)
        if not body.startswith(b"\xff\xd8") or not body.endswith(b"\xff\xd9"):
            raise ValueError("Invalid JPEG response")
        return body
