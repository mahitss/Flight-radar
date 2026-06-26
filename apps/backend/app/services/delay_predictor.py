import random
import logging
from datetime import datetime
from typing import Dict, Any

logger = logging.getLogger(__name__)

class DelayPredictor:
    """Predicts flight delays and arrival times using flight schedule, airport congestion, and weather indices."""

    def __init__(self):
        logger.info("Initialized Predictive Analytics & Delay Forecasting Engine.")

    def predict_delay(
        self, 
        scheduled_dep: datetime, 
        scheduled_arr: datetime, 
        origin_congestion: float, 
        dest_congestion: float, 
        airline_perf: float
    ) -> Dict[str, Any]:
        """
        Estimate delay minutes based on scheduled timing, airport loads, and airline performance.
        
        Args:
            scheduled_dep: Scheduled departure time
            scheduled_arr: Scheduled arrival time
            origin_congestion: Origin airport congestion score (0 to 100)
            dest_congestion: Destination airport congestion score (0 to 100)
            airline_perf: Airline on-time performance index (0.0 to 1.0, e.g. 0.85 = 85% on time)
        """
        # Try calling the standalone ai-service on port 8002
        try:
            import requests
            response = requests.post(
                "http://localhost:8002/api/v1/ai/predict-delay",
                json={
                    "scheduled_departure": scheduled_dep.isoformat(),
                    "scheduled_arrival": scheduled_arr.isoformat(),
                    "origin_congestion": origin_congestion,
                    "dest_congestion": dest_congestion,
                    "airline_performance": airline_perf
                },
                timeout=1.0
            )
            if response.status_code == 200:
                return response.json()
        except Exception as ex:
            logger.debug(f"AI-Service not reachable for delay prediction. Falling back to local calculator. Error: {ex}")

        # Base delay influenced by congestion scores (higher congestion increases delay)
        dep_delay_factor = (origin_congestion / 100.0) * 25.0  # Max 25 mins base from origin
        arr_delay_factor = (dest_congestion / 100.0) * 15.0   # Max 15 mins base from destination
        
        # Airline factor (lower performance index = higher delays)
        airline_delay_factor = (1.0 - airline_perf) * 30.0    # Max 30 mins from airline history
        
        # Time of day factor (evening/rush hours have higher delays)
        hour = scheduled_dep.hour
        time_factor = 0
        if 8 <= hour <= 10:    # Morning rush
            time_factor = 10
        elif 16 <= hour <= 19: # Evening rush
            time_factor = 15
        elif 0 <= hour <= 5:   # Late night/red-eye (fewer delays)
            time_factor = -5
            
        # Add a random weather simulation factor (representing wind/thunderstorms)
        weather_factor = random.choice([0, 0, 0, 5, 10, 25])  # 33% chance of weather influence
        
        # Combine parameters to get predicted delay
        predicted_delay = int(max(0, dep_delay_factor + arr_delay_factor + airline_delay_factor + time_factor + weather_factor))
        
        # Generate a confidence score (decreases if weather factor is high or congestion is extreme)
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
            "weather_factor": round(float(weather_factor) / 30.0, 2)
        }

delay_predictor = DelayPredictor()
