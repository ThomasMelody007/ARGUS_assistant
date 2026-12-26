"""Explicit, coarse-location weather forecast from Open-Meteo."""
from dataclasses import dataclass
from datetime import datetime,timezone
import http.client,json,math
from urllib.parse import urlencode

@dataclass(frozen=True)
class Weather:
    current_time:str
    temperature:float
    feels_like:float
    wind_kmh:float
    precipitation_mm:float
    high:float
    low:float
    rain_probability:float
    fetched_at:str

    def summary(self):
        return (f"Weather · Open-Meteo model forecast\nCurrent: {self.temperature:g} °C (feels {self.feels_like:g} °C), "
                f"wind {self.wind_kmh:g} km/h, precipitation {self.precipitation_mm:g} mm\n"
                f"Today: {self.low:g}–{self.high:g} °C · maximum precipitation probability {self.rain_probability:g}%\n"
                f"Model time (UTC): {self.current_time} · retrieved: {self.fetched_at}")

def coordinates(lat,lon):
    lat,lon=float(lat),float(lon)
    if not math.isfinite(lat) or not math.isfinite(lon) or not -90<=lat<=90 or not -180<=lon<=180:
        raise ValueError("Invalid coordinates")
    # Two decimal places avoids transmitting building-level precision.
    return round(lat,2),round(lon,2)

def parse_weather(data):
    current=data["current"]
    daily=data["daily"]
    current_time=datetime.fromisoformat(current["time"]).isoformat()
    def metric(value,lower,upper):
        if type(value) not in (int,float) or not math.isfinite(value) or not lower<=value<=upper:
            raise ValueError("Missing or invalid weather reading")
        return float(value)
    return Weather(current_time,
        metric(current["temperature_2m"],-100,100),
        metric(current["apparent_temperature"],-150,150),
        metric(current["wind_speed_10m"],0,500),
        metric(current["precipitation"],0,1000),
        metric(daily["temperature_2m_max"][0],-100,100),
        metric(daily["temperature_2m_min"][0],-100,100),
        metric(daily["precipitation_probability_max"][0],0,100),
        datetime.now(timezone.utc).isoformat())

class WeatherClient:
    def fetch(self,lat,lon,approved=False):
        if approved is not True:
            raise PermissionError("Weather lookup requires approval")
        lat,lon=coordinates(lat,lon)
        query=urlencode({"latitude":lat,"longitude":lon,
          "current":"temperature_2m,apparent_temperature,wind_speed_10m,precipitation",
          "daily":"temperature_2m_max,temperature_2m_min,precipitation_probability_max",
          "timezone":"GMT","forecast_days":1})
        conn=http.client.HTTPSConnection("api.open-meteo.com",timeout=15)
        try:
            conn.request("GET","/v1/forecast?"+query)
            response=conn.getresponse()
            if response.status!=200:
                raise RuntimeError("Weather service unavailable")
            raw=response.read(262145)
            if len(raw)>262144:
                raise ValueError("Oversized weather response")
            return parse_weather(json.loads(raw))
        finally:
            conn.close()
