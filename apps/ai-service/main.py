import os
import sys
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# Adjust Python path to resolve ml modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.inference.predict import score_delay, score_anomaly
from ml.training.train_delay import train_delay_model
from ml.training.train_anomaly import train_anomaly_model

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - AIService - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="SkylineIQ AI Service", version="1.0.0")

# Request / Response Schemas
class DelayRequest(BaseModel):
    scheduled_departure: str = Field(..., description="ISO 8601 formatted datetime string")
    scheduled_arrival: str = Field(..., description="ISO 8601 formatted datetime string")
    origin_congestion: float = Field(..., ge=0.0, le=100.0)
    dest_congestion: float = Field(..., ge=0.0, le=100.0)
    airline_performance: float = Field(..., ge=0.0, le=1.0)

class DelayResponse(BaseModel):
    predicted_delay_minutes: int
    confidence_score: float
    congestion_factor: float
    weather_factor: float
    model_version: str

class TelemetryPoint(BaseModel):
    timestamp: str
    latitude: float
    longitude: float
    altitude: float
    ground_speed: float
    vertical_speed: Optional[float] = None
    squawk: Optional[str] = None

class AnomalyRequest(BaseModel):
    current_telemetry: TelemetryPoint
    previous_telemetry: Optional[TelemetryPoint] = None

class AnomalyResponse(BaseModel):
    is_anomaly: bool
    description: Optional[str]
    severity: str

class TrainResponse(BaseModel):
    status: str
    message: str

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "skylineiq-ai-service"}

@app.post("/api/v1/ai/predict-delay", response_model=DelayResponse)
def predict_delay_endpoint(payload: DelayRequest):
    """Predict delay minutes based on congestion, schedule, and airline performance indices."""
    try:
        dep_dt = datetime.fromisoformat(payload.scheduled_departure.replace("Z", "+00:00"))
        arr_dt = datetime.fromisoformat(payload.scheduled_arrival.replace("Z", "+00:00"))
        
        result = score_delay(
            scheduled_dep=dep_dt,
            scheduled_arr=arr_dt,
            origin_congestion=payload.origin_congestion,
            dest_congestion=payload.dest_congestion,
            airline_perf=payload.airline_performance
        )
        return result
    except Exception as e:
        logger.error(f"Error predicting delay: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/ai/analyze-telemetry", response_model=AnomalyResponse)
def analyze_telemetry_endpoint(payload: AnomalyRequest):
    """Evaluate telemetry points against aerodynamical physics envelope and statistical limits."""
    try:
        curr_dict = payload.current_telemetry.dict()
        prev_dict = payload.previous_telemetry.dict() if payload.previous_telemetry else None
        
        is_anomaly, description, severity = score_anomaly(curr_dict, prev_dict)
        return {
            "is_anomaly": is_anomaly,
            "description": description,
            "severity": severity
        }
    except Exception as e:
        logger.error(f"Error evaluating telemetry anomaly: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/ai/train", response_model=TrainResponse)
def train_endpoint():
    """Trigger offline model retraining pipelines and save new parameters to registry."""
    try:
        train_delay_model()
        train_anomaly_model()
        return {
            "status": "success",
            "message": "Both delay prediction and anomaly detection models retrained successfully."
        }
    except Exception as e:
        logger.error(f"Error executing retraining pipelines: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
