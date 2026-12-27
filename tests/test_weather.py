import unittest
from unittest.mock import patch
from argus_assistant.weather import coordinates,parse_weather,WeatherClient

class WeatherTests(unittest.TestCase):
    def test_coarse_coordinates_and_consent(self):
        self.assertEqual(coordinates(53.802345,-1.548123),(53.8,-1.55))
        with self.assertRaises(ValueError):coordinates(float("nan"),0)
        with patch("argus_assistant.weather.http.client.HTTPSConnection") as conn:
            with self.assertRaises(PermissionError):WeatherClient().fetch(53.8,-1.55)
            conn.assert_not_called()
    def test_forecast_normalisation(self):
        data={"current":{"time":"2026-12-26T12:00","temperature_2m":4,"apparent_temperature":1,"wind_speed_10m":10,"precipitation":0},
              "daily":{"time":["2026-12-26"],"temperature_2m_max":[6],"temperature_2m_min":[1],"precipitation_probability_max":[20]}}
        weather=parse_weather(data)
        self.assertIn("4 °C",weather.summary())
        self.assertEqual(weather.rain_probability,20)
        data["current"]["temperature_2m"]=None
        with self.assertRaises(ValueError):parse_weather(data)

    def test_freshness_and_utc_day(self):
        from datetime import datetime,timezone,timedelta
        from dataclasses import replace
        data={"current":{"time":"2026-12-26T12:00","temperature_2m":4,"apparent_temperature":1,"wind_speed_10m":10,"precipitation":0},
              "daily":{"time":["2026-12-26"],"temperature_2m_max":[6],"temperature_2m_min":[1],"precipitation_probability_max":[20]}}
        now=datetime(2026,12,26,12,15,tzinfo=timezone.utc)
        weather=replace(parse_weather(data),fetched_at=now.isoformat())
        self.assertTrue(weather.fresh(now))
        self.assertFalse(weather.fresh(now-timedelta(seconds=1)))
        self.assertFalse(weather.fresh(now+timedelta(minutes=31)))
        self.assertIn("UTC forecast day 2026-12-26",weather.summary())
        data["daily"]["time"]=["2026-12-27"]
        with self.assertRaises(ValueError):parse_weather(data)
