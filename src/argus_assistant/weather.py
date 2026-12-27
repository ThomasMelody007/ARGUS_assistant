"""Explicit, coarse-location weather forecast from Open-Meteo."""
from dataclasses import dataclass
from datetime import date,datetime,timezone,timedelta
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
    forecast_day:str

    def fresh(self,now=None):
        now=now or datetime.now(timezone.utc)
        if now.tzinfo is None or now.utcoffset() is None:return False
        try:
            fetched=datetime.fromisoformat(self.fetched_at)
            model=datetime.fromisoformat(self.current_time)
            if fetched.tzinfo is None or model.tzinfo is None:return False
            age=now.astimezone(timezone.utc)-fetched.astimezone(timezone.utc)
            model_age=now.astimezone(timezone.utc)-model.astimezone(timezone.utc)
            return timedelta(0)<=age<=timedelta(minutes=30) and abs(model_age)<=timedelta(hours=2)
        except (TypeError,ValueError):return False

    def summary(self):
        return (f"Weather · Open-Meteo model forecast\nCurrent: {self.temperature:g} °C (feels {self.feels_like:g} °C), "
                f"wind {self.wind_kmh:g} km/h, precipitation {self.precipitation_mm:g} mm\n"
                f"UTC forecast day {self.forecast_day}: {self.low:g}–{self.high:g} °C · maximum precipitation probability {self.rain_probability:g}%\n"
                f"Model time (UTC): {self.current_time} · retrieved: {self.fetched_at}\nSource: https://open-meteo.com/")

def coordinates(lat,lon):
    lat,lon=float(lat),float(lon)
    if not math.isfinite(lat) or not math.isfinite(lon) or not -90<=lat<=90 or not -180<=lon<=180:
        raise ValueError("Invalid coordinates")
    # Two decimal places avoids transmitting building-level precision.
    return round(lat,2),round(lon,2)

def parse_weather(data):
    current=data["current"]
    daily=data["daily"]
    model=datetime.fromisoformat(current["time"])
    if model.tzinfo is None:model=model.replace(tzinfo=timezone.utc)
    elif model.utcoffset()!=timedelta(0):raise ValueError("Weather model time must be UTC")
    current_time=model.isoformat()
    forecast_day=date.fromisoformat(daily["time"][0])
    if forecast_day!=model.date():raise ValueError("Forecast day does not match model date")
    def metric(value,lower,upper):
        if type(value) not in (int,float) or not math.isfinite(value) or not lower<=value<=upper:
            raise ValueError("Missing or invalid weather reading")
        return float(value)
    weather=Weather(current_time,
        metric(current["temperature_2m"],-100,100),
        metric(current["apparent_temperature"],-150,150),
        metric(current["wind_speed_10m"],0,500),
        metric(current["precipitation"],0,1000),
        metric(daily["temperature_2m_max"][0],-100,100),
        metric(daily["temperature_2m_min"][0],-100,100),
        metric(daily["precipitation_probability_max"][0],0,100),
        datetime.now(timezone.utc).isoformat(),forecast_day.isoformat())
    if weather.low>weather.high:raise ValueError("Weather maximum below minimum")
    return weather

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
