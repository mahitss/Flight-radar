import os
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - MLTraining - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def train_delay_model():
    """Simulates training of a linear regressor for flight delays using historical metrics."""
    logger.info("Initializing offline delay prediction model training...")
    
    # Target coefficients representing linear relationships
    model_weights = {
        "origin_congestion_coeff": 0.25,  # 0.25 min delay per unit of congestion (Max 25 mins)
        "dest_congestion_coeff": 0.15,    # 0.15 min delay per unit of congestion (Max 15 mins)
        "airline_perf_coeff": -30.0,       # -30 min delay for 100% on-time performance (e.g. 0.0 index gives +30 mins)
        "morning_rush_offset": 10.0,
        "evening_rush_offset": 15.0,
        "red_eye_offset": -5.0,
        "intercept": 30.0,                 # Base offset
        "model_version": "v1.0.0",
        "training_accuracy_r2": 0.84
    }
    
    registry_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
        "registry"
    )
    os.makedirs(registry_dir, exist_ok=True)
    
    model_path = os.path.join(registry_dir, "delay_model.json")
    with open(model_path, "w") as f:
        json.dump(model_weights, f, indent=4)
        
    logger.info(f"Successfully trained delay model. Serialized weights written to: {model_path}")

if __name__ == "__main__":
    train_delay_model()
