import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from backend.app.core.db import get_db
from backend.app.models.models import Flight, Airport, Airline, Anomaly, FlightTelemetry, DelayPrediction
from backend.app.schemas.schemas import GlobalStats, AnomalySchema

router = APIRouter(prefix="/analytics", tags=["Analytics"])
logger = logging.getLogger(__name__)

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
            
    avg_delay = sum(delays) / len(delays) if delays else 0.0
    
    # Calculate new stats
    total_telemetry = db.query(FlightTelemetry).count()
    total_predictions = db.query(DelayPrediction).count()
    
    latest_anomaly = db.query(Anomaly).order_by(Anomaly.timestamp.desc()).first()
    latest_anomaly_desc = f"{latest_anomaly.anomaly_type}: {latest_anomaly.flight.callsign if latest_anomaly.flight else 'Unknown'}" if latest_anomaly else "No active airspace threats detected"

    return GlobalStats(
        active_flights_count=active_count,
        total_airports_count=airports_count,
        total_airlines_count=airlines_count,
        active_anomalies_count=anomalies_count,
        average_delay_minutes=round(avg_delay, 1),
        total_telemetry_count=total_telemetry,
        total_predictions_count=total_predictions,
        latest_anomaly_description=latest_anomaly_desc
    )

@router.get("/anomalies", response_model=List[AnomalySchema])
def list_anomalies(db: Session = Depends(get_db)):
    """Fetch the latest detected telemetry anomalies (GPS spoofing, phantom tracks, etc.)."""
    return db.query(Anomaly).order_by(Anomaly.timestamp.desc()).limit(50).all()

@router.get("/delay-chart", response_model=List[dict])
def get_delay_chart(db: Session = Depends(get_db)):
    """Calculate average predicted delay per airport hub using actual database records."""
    results = []
    try:
        airports = db.query(Airport).all()
        apt_map = {a.icao: a.city for a in airports}
        
        query = db.query(
            Flight.origin_icao,
            func.avg(DelayPrediction.predicted_delay_minutes)
        ).join(
            DelayPrediction, Flight.id == DelayPrediction.flight_id
        ).group_by(
            Flight.origin_icao
        ).all()
        
        for origin, avg_delay in query:
            if origin:
                city = apt_map.get(origin, origin)
                results.append({
                    "name": f"{origin} ({city})",
                    "Delay": round(avg_delay, 1)
                })
    except Exception as e:
        logger.warning(f"Error querying delay-chart: {e}")
        
    return results

@router.get("/airline-chart", response_model=List[dict])
def get_airline_chart(db: Session = Depends(get_db)):
    """Calculate traffic share by airline from actual database flights."""
    results = []
    try:
        query = db.query(
            Airline.name,
            func.count(Flight.id)
        ).join(
            Flight, Airline.icao == Flight.airline_icao
        ).group_by(
            Airline.name
        ).all()
        
        colors = ["#10B981", "#00E5FF", "#3B82F6", "#8B5CF6", "#64748B"]
        for idx, (name, count) in enumerate(query):
            results.append({
                "name": name,
                "value": count,
                "color": colors[idx % len(colors)]
            })
    except Exception as e:
        logger.warning(f"Error querying airline-chart: {e}")
        
    return results

@router.get("/activity-chart", response_model=List[dict])
def get_activity_chart(db: Session = Depends(get_db)):
    """Calculate hourly active flights trends for the dashboard chart."""
    results = []
    try:
        now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
        start = now - timedelta(hours=6)
        telemetry = db.query(FlightTelemetry.flight_id, FlightTelemetry.timestamp).filter(
            FlightTelemetry.timestamp >= start,
            FlightTelemetry.timestamp < now + timedelta(hours=1),
        ).all()
        counts = {start + timedelta(hours=i): set() for i in range(7)}
        for flight_id, timestamp in telemetry:
            bucket = timestamp.replace(minute=0, second=0, microsecond=0)
            if bucket in counts:
                counts[bucket].add(flight_id)
        results = [{"time": bucket.strftime("%H:00"), "active": len(counts[bucket])} for bucket in counts]
    except Exception as exc:
        logger.warning("Error querying activity-chart: %s", exc)
    return results
