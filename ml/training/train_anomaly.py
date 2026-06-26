import os
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - MLTraining - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def train_anomaly_model():
    """Simulates training of a physical flight envelope classifier and Isolation Forest rules."""
    logger.info("Initializing offline anomaly detection model training...")
    
    # Define physical and statistical boundary limits
    model_parameters = {
        "max_ground_speed_knots": 850.0,
        "max_climb_rate_ft_min": 12000.0,
        "max_vertical_speed_abs": 10000.0,
        "gps_jump_max_speed_knots": 1200.0,
        "emergency_squawks": ["7500", "7600", "7700"],
        "model_version": "v1.0.0",
        "contamination_rate": 0.01  # Expected anomaly density
    }
    
    registry_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
        "registry"
    )
    os.makedirs(registry_dir, exist_ok=True)
    
    model_path = os.path.join(registry_dir, "anomaly_model.json")
    with open(model_path, "w") as f:
        json.dump(model_parameters, f, indent=4)
        
    logger.info(f"Successfully trained anomaly detector. Serialized boundaries written to: {model_path}")

if __name__ == "__main__":
    train_anomaly_model()
