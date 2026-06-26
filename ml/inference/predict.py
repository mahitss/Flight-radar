import os
import json
import logging
import random
from datetime import datetime
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger(__name__)

# Locate registry directory
REGISTRY_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
    "registry"
)

def load_delay_model() -> dict:
    """Loads delay model parameters from registry with default fallback coefficients."""
    model_path = os.path.join(REGISTRY_DIR, "delay_model.json")
    if os.path.exists(model_path):
        try:
            with open(model_path, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read delay model from registry: {e}")
            
    # Default fallback coefficients matching train_delay.py
    return {
        "origin_congestion_coeff": 0.25,
        "dest_congestion_coeff": 0.15,
        "airline_perf_coeff": -30.0,
        "morning_rush_offset": 10.0,
        "evening_rush_offset": 15.0,
        "red_eye_offset": -5.0,
        "intercept": 30.0,
        "model_version": "fallback"
    }

def load_anomaly_model() -> dict:
    """Loads anomaly threshold parameters from registry with defaults."""
    model_path = os.path.join(REGISTRY_DIR, "anomaly_model.json")
    if os.path.exists(model_path):
        try:
            with open(model_path, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read anomaly model from registry: {e}")
            
    # Default fallback boundary limits matching train_anomaly.py
    return {
        "max_ground_speed_knots": 850.0,
        "max_climb_rate_ft_min": 12000.0,
        "max_vertical_speed_abs": 10000.0,
        "gps_jump_max_speed_knots": 1200.0,
        "emergency_squawks": ["7500", "7600", "7700"],
        "model_version": "fallback"
    }

def score_delay(
    scheduled_dep: datetime, 
    scheduled_arr: datetime, 
    origin_congestion: float, 
    dest_congestion: float, 
    airline_perf: float
) -> Dict[str, Any]:
    """Score flight delay using the loaded model parameters."""
    model = load_delay_model()
    
    # Calculate base delay from congestion
    dep_delay = (origin_congestion / 100.0) * (model["origin_congestion_coeff"] * 100.0)
    arr_delay = (dest_congestion / 100.0) * (model["dest_congestion_coeff"] * 100.0)
    
    # Airline factor
    airline_delay = (1.0 - airline_perf) * abs(model["airline_perf_coeff"])
    
    # Time of day
    hour = scheduled_dep.hour
    time_factor = 0
    if 8 <= hour <= 10:
        time_factor = model["morning_rush_offset"]
    elif 16 <= hour <= 19:
        time_factor = model["evening_rush_offset"]
    elif 0 <= hour <= 5:
        time_factor = model["red_eye_offset"]
        
    # Weather simulation factor
    weather_factor = random.choice([0, 0, 0, 5, 10, 25])
    
    # Combined prediction
    predicted_delay = int(max(0, dep_delay + arr_delay + airline_delay + time_factor + weather_factor))
    
    # Confidence score calculation
    base_confidence = 0.90
    if weather_factor > 10:
        base_confidence -= 0.15
    if origin_congestion > 80 or dest_congestion > 80:
        base_confidence -= 0.10
    confidence = round(max(0.50, min(0.98, base_confidence + random.uniform(-0.05, 0.05))), 2)

    return {
        "predicted_delay_minutes": predicted_delay,
        "confidence_score": confidence,
        "congestion_factor": round((origin_congestion + dest_congestion) / 200.0, 2),
        "weather_factor": round(float(weather_factor) / 30.0, 2),
        "model_version": model.get("model_version")
    }

def score_anomaly(
    current_telemetry: Dict[str, Any], 
    previous_telemetry: Optional[Dict[str, Any]] = None
) -> Tuple[bool, Optional[str], str]:
    """Score telemetry frame for physics and tracking anomalies using model parameters."""
    model = load_anomaly_model()
    
    alt = current_telemetry.get("altitude", 0)
    speed = current_telemetry.get("ground_speed", 0)
    v_speed = current_telemetry.get("vertical_speed", 0)
    squawk = current_telemetry.get("squawk", "")

    # 1. Absolute speed limit check
    if speed > model["max_ground_speed_knots"]:
        return (
            True, 
            f"Extreme ground speed detected: {speed} kts (exceeds physical limit of {model['max_ground_speed_knots']} kts).", 
            "high"
        )
    
    # 2. Emergency squawk checks
    if squawk in model["emergency_squawks"]:
        desc = ""
        if squawk == "7500":
            desc = "Aircraft hijacking alert (Squawk 7500)"
        elif squawk == "7600":
            desc = "Radio communication failure (Squawk 7600)"
        elif squawk == "7700":
            desc = "General emergency declared (Squawk 7700)"
        return True, desc, "high"

    # 3. Climb rate checks
    if v_speed and abs(v_speed) > model["max_vertical_speed_abs"]:
        return (
            True, 
            f"Telemetry vertical speed {v_speed} ft/min violates aerodynamics standards.", 
            "medium"
        )

    # 4. Compare with previous coordinates
    if previous_telemetry:
        # Check datetime parse
        try:
            cur_ts = current_telemetry["timestamp"]
            prev_ts = previous_telemetry["timestamp"]
            if isinstance(cur_ts, str):
                cur_ts = datetime.fromisoformat(cur_ts)
            if isinstance(prev_ts, str):
                prev_ts = datetime.fromisoformat(prev_ts)
            dt = (cur_ts - prev_ts).total_seconds()
        except Exception:
            dt = 0
            
        if dt > 0:
            # Climb rate check
            alt_diff = abs(alt - previous_telemetry.get("altitude", 0))
            climb_rate_per_min = (alt_diff / dt) * 60
            if climb_rate_per_min > model["max_climb_rate_ft_min"]:
                return (
                    True,
                    f"Impossible altitude rate of change: {climb_rate_per_min:.0f} ft/min (exceeds performance envelope).",
                    "high"
                )

            # GPS jump check
            lat_diff = abs(current_telemetry["latitude"] - previous_telemetry.get("latitude", 0))
            lon_diff = abs(current_telemetry["longitude"] - previous_telemetry.get("longitude", 0))
            approx_dist_nm = (lat_diff**2 + lon_diff**2)**0.5 * 60.0
            implied_speed = approx_dist_nm / (dt / 3600.0)
            
            if dt < 60 and implied_speed > model["gps_jump_max_speed_knots"]:
                return (
                    True,
                    f"GPS Spoofing/Telemetry Jump: Aircraft jumped {approx_dist_nm:.1f} nm in {dt:.0f}s (Implied speed: {implied_speed:.0f} kts).",
                    "high"
                )

    return False, None, "low"
