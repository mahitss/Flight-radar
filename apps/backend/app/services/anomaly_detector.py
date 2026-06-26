import logging
from datetime import datetime
from typing import Tuple, Dict, Any, Optional

logger = logging.getLogger(__name__)

class AnomalyDetector:
    """Detects anomalies in flight telemetry using physical flight dynamics constraints and statistical filters."""
    
    def __init__(self):
        logger.info("Initialized Real-Time Anomaly Detection Engine.")

    def analyze_telemetry(
        self, 
        current_telemetry: Dict[str, Any], 
        previous_telemetry: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, Optional[str], str]:
        """
        Analyze a telemetry point against physics limits and previous state.
        
        Returns:
            is_anomaly (bool)
            description (str or None)
            severity (str: 'low', 'medium', 'high')
        """
        # Try calling the standalone ai-service on port 8002
        try:
            curr_serial = {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in current_telemetry.items()}
            prev_serial = None
            if previous_telemetry:
                prev_serial = {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in previous_telemetry.items()}
                
            import requests
            response = requests.post(
                "http://localhost:8002/api/v1/ai/analyze-telemetry",
                json={"current_telemetry": curr_serial, "previous_telemetry": prev_serial},
                timeout=1.0
            )
            if response.status_code == 200:
                data = response.json()
                return data["is_anomaly"], data["description"], data["severity"]
        except Exception as ex:
            logger.debug(f"AI-Service not reachable for anomaly analysis. Falling back to local filters. Error: {ex}")

        alt = current_telemetry.get("altitude", 0)
        speed = current_telemetry.get("ground_speed", 0)
        v_speed = current_telemetry.get("vertical_speed", 0)
        squawk = current_telemetry.get("squawk", "")

        # 1. Check absolute aircraft speed thresholds (e.g., commercial airliner going supersonic at low altitude)
        if speed > 850:  # Knots (~970 mph / Mach 1.3 for high altitudes, impossible for standard airliners)
            return True, f"Extreme ground speed detected: {speed} kts (exceeds physical limits of commercial aviation).", "high"
        
        # 2. Check emergency Squawk codes
        if squawk in ["7500", "7600", "7700"]:
            desc = ""
            if squawk == "7500":
                desc = "Aircraft hijacking alert (Squawk 7500)"
            elif squawk == "7600":
                desc = "Radio communication failure (Squawk 7600)"
            elif squawk == "7700":
                desc = "General emergency declared (Squawk 7700)"
            return True, desc, "high"

        # 3. Compare with previous coordinate state if available
        if previous_telemetry:
            dt = (current_telemetry["timestamp"] - previous_telemetry["timestamp"]).total_seconds()
            
            if dt > 0:
                # 3a. Altitude change rate check
                alt_diff = abs(alt - previous_telemetry.get("altitude", 0))
                climb_rate_per_min = (alt_diff / dt) * 60
                
                # Extreme vertical speeds (>12,000 ft/min is physically impossible for passenger aircraft)
                if climb_rate_per_min > 12000:
                    return (
                        True, 
                        f"Impossible altitude rate of change: {climb_rate_per_min:.0f} ft/min (exceeds performance envelope).", 
                        "high"
                    )

                # 3b. GPS Spoofing / Jump detection
                # Convert lat/lon difference to rough nautical miles (1 degree ~= 60 nm)
                lat_diff = abs(current_telemetry["latitude"] - previous_telemetry.get("latitude", 0))
                lon_diff = abs(current_telemetry["longitude"] - previous_telemetry.get("longitude", 0))
                approx_dist_nm = (lat_diff**2 + lon_diff**2)**0.5 * 60.0
                
                # Max speed calculated from position change: distance / hours
                implied_speed = approx_dist_nm / (dt / 3600.0)
                
                # If the implied speed is extremely high (e.g., > 1200 knots over a short period), it's likely a GPS jump
                if dt < 60 and implied_speed > 1200:
                    return (
                        True, 
                        f"GPS Spoofing/Telemetry Jump: Aircraft jumped {approx_dist_nm:.1f} nm in {dt:.0f}s (Implied speed: {implied_speed:.0f} kts).", 
                        "high"
                    )

        # 4. Check impossible vertical speeds in the packet itself
        if v_speed and abs(v_speed) > 10000:
            return True, f"Telemetry vertical speed {v_speed} ft/min violates aerodynamics standards.", "medium"

        return False, None, "low"

anomaly_detector = AnomalyDetector()
