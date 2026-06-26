from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
from backend.app.services.weather import weather_engine

router = APIRouter(prefix="/weather", tags=["Weather"])

@router.get("/metar/{icao}", response_model=Dict[str, Any])
def get_metar(icao: str):
    """Retrieve parsed METAR meteorological report data for an airport."""
    if len(icao) != 4:
        raise HTTPException(status_code=400, detail="Invalid airport ICAO identifier. Must be 4 characters.")
    try:
        parsed_weather = weather_engine.get_airport_weather(icao)
        return parsed_weather
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch weather: {str(e)}")

@router.get("/overlays", response_model=List[Dict[str, Any]])
def get_weather_overlays():
    """
    Get active precipitation radar grids and storm cells.
    Returns lat/lon bounding box grids with intensity values.
    """
    # Simulate active weather cells on standard global flight paths
    # (e.g., North Atlantic paths, East Coast US, Europe, Middle East)
    return [
        {
            "id": 1,
            "bounds": [[35.0, -75.0], [38.0, -72.0]], # Bounding box
            "intensity": "heavy",                       # heavy, medium, light
            "precipitation": "rain_storm",
            "dbz_level": 45
        },
        {
            "id": 2,
            "bounds": [[48.0, -5.0], [51.0, -2.0]],
            "intensity": "medium",
            "precipitation": "drizzle",
            "dbz_level": 30
        },
        {
            "id": 3,
            "bounds": [[22.0, 52.0], [25.0, 55.0]],
            "intensity": "light",
            "precipitation": "sand_storm",
            "dbz_level": 15
        }
    ]
