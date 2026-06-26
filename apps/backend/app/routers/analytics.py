from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from backend.app.core.db import get_db
from backend.app.models.models import Flight, Airport, Airline, Anomaly
from backend.app.schemas.schemas import GlobalStats, AnomalySchema

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/global-stats", response_model=GlobalStats)
def get_global_stats(db: Session = Depends(get_db)):
    """Retrieve high-level global dashboard metrics."""
    active_count = db.query(Flight).filter(Flight.status.in_(["active", "delayed"])).count()
    airports_count = db.query(Airport).count()
    airlines_count = db.query(Airline).count()
    anomalies_count = db.query(Anomaly).count()
    
    # Calculate average predicted delay
    delays = []
    active_flights = db.query(Flight).filter(Flight.status.in_(["active", "delayed"])).all()
    for f in active_flights:
        if f.predictions:
            delays.append(f.predictions[0].predicted_delay_minutes)
            
    avg_delay = sum(delays) / len(delays) if delays else 14.2
    
    return GlobalStats(
        active_flights_count=active_count,
        total_airports_count=airports_count,
        total_airlines_count=airlines_count,
        active_anomalies_count=anomalies_count,
        average_delay_minutes=round(avg_delay, 1)
    )

@router.get("/anomalies", response_model=List[AnomalySchema])
def list_anomalies(db: Session = Depends(get_db)):
    """Fetch the latest detected telemetry anomalies (GPS spoofing, phantom tracks, etc.)."""
    return db.query(Anomaly).order_by(Anomaly.timestamp.desc()).limit(50).all()
