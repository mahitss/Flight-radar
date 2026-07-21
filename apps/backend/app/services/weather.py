import re
import logging
from urllib.request import Request, urlopen
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Standard METAR regex patterns
METAR_REGEX = re.compile(
    r"^(?P<station>[A-Z]{4})\s+"                  # Station identifier (e.g., KJFK)
    r"(?P<day>\d{2})(?P<time>\d{4})Z\s+"          # Day and time (e.g., 261851Z)
    r"(?P<wind_dir>\d{3}|VRB)"                    # Wind direction (e.g., 180 or VRB)
    r"(?P<wind_speed>\d{2,3})"                    # Wind speed (e.g., 12)
    r"(?:G(?P<wind_gust>\d{2,3}))?KT\s+"          # Optional Wind gust (e.g., G20KT)
    r"(?P<vis>\d+)(?:(?P<vis_frac>/\d+)?)SM\s+"   # Visibility in SM (e.g., 10SM or 1/2SM)
    r"(?P<clouds>(?:[A-Z]{3}\d{3}\s*)*)"          # Cloud layers (e.g., SCT045 BKN250)
    r"(?P<temp>M?\d{2})/(?P<dewpoint>M?\d{2})\s+" # Temperature/Dewpoint (e.g., 24/18)
    r"A(?P<altimeter>\d{4})"                      # Altimeter setting (e.g., A3002)
)

class WeatherEngine:
    """Parses METAR reports and retrieves them from the public aviation feed."""

    @staticmethod
    def parse_metar(metar_str: str) -> Dict[str, Any]:
        """
        Parses a standard METAR string into a structured dictionary.
        Example string: "KJFK 261851Z 18012G20KT 10SM SCT045 BKN250 24/18 A3002"
        """
        match = METAR_REGEX.match(metar_str.strip())
        if not match:
            logger.warning(f"Failed to match METAR string layout: {metar_str}")
            return {"raw": metar_str, "parsed": False}

        data = match.groupdict()
        
        # Parse integers and format temperature
        temp_val = data["temp"]
        if temp_val.startswith("M"):
            temp = -int(temp_val[1:])
        else:
            temp = int(temp_val)

        dp_val = data["dewpoint"]
        if dp_val.startswith("M"):
            dewpoint = -int(dp_val[1:])
        else:
            dewpoint = int(dp_val)

        altimeter_in_hg = float(data["altimeter"]) / 100.0

        # Parse cloud layers
        cloud_layers = []
        if data["clouds"]:
            layers = data["clouds"].strip().split()
            for layer in layers:
                if len(layer) >= 6:
                    cov = layer[:3]
                    hft = int(layer[3:]) * 100
                    cloud_layers.append({"coverage": cov, "altitude_ft": hft})

        wind_dir = 0 if data["wind_dir"] == "VRB" else int(data["wind_dir"])
        wind_speed = int(data["wind_speed"])
        wind_gust = int(data["wind_gust"]) if data["wind_gust"] else None

        return {
            "raw": metar_str,
            "parsed": True,
            "station": data["station"],
            "day": int(data["day"]),
            "time_utc": f"{data['time'][:2]}:{data['time'][2:]}",
            "wind": {
                "direction": wind_dir,
                "speed_kts": wind_speed,
                "gusts_kts": wind_gust,
                "vrb": data["wind_dir"] == "VRB"
            },
            "visibility_sm": int(data["vis"]),
            "cloud_layers": cloud_layers,
            "temperature_c": temp,
            "dewpoint_c": dewpoint,
            "altimeter_in_hg": altimeter_in_hg,
            "relative_humidity": round(100.0 - 5.0 * (temp - dewpoint), 1)  # standard approximation
        }

    @classmethod
    def get_airport_weather(cls, icao: str) -> Dict[str, Any]:
        """Fetch the latest METAR; report an explicit unavailable state on outage."""
        station = icao.upper().strip()
        request = Request(
            f"https://aviationweather.gov/api/data/metar?ids={station}&format=raw&hours=2",
            headers={"User-Agent": "SkylineIQ/1.0 aviation-intelligence"},
        )
        try:
            with urlopen(request, timeout=5) as response:
                raw_metar = response.read().decode("utf-8").strip().splitlines()[0]
            parsed = cls.parse_metar(raw_metar)
            parsed["source"] = "aviationweather.gov"
            parsed["available"] = parsed.get("parsed", False)
            return parsed
        except Exception as exc:
            logger.warning("Weather provider unavailable for %s: %s", station, exc)
            return {
                "station": station,
                "parsed": False,
                "available": False,
                "source": "aviationweather.gov",
                "error": "Weather data is temporarily unavailable.",
                "wind": None,
                "cloud_layers": [],
            }

weather_engine = WeatherEngine()
