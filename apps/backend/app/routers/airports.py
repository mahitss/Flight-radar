from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.app.core.db import get_db
from backend.app.models.models import Airport, Flight
from backend.app.schemas.schemas import AirportSchema, AirportTrafficSummary

router = APIRouter(prefix="/airports", tags=["Airports"])

@router.get("/", response_model=List[AirportSchema])
def list_airports(db: Session = Depends(get_db)):
    """List all supported airports."""
    return db.query(Airport).all()

@router.get("/{icao}/status", response_model=AirportTrafficSummary)
def get_airport_status(icao: str, db: Session = Depends(get_db)):
    """Fetch live traffic board, delay statistics, and runway metrics for an airport."""
    airport = db.query(Airport).filter(Airport.icao == icao.upper()).first()
    if not airport:
        raise HTTPException(status_code=404, detail="Airport not found")
        
    # Query live arrivals and departures (status active or delayed)
    active_departures = db.query(Flight).filter(
        Flight.origin_icao == airport.icao,
        Flight.status.in_(["active", "delayed"])
    ).count()
    
    active_arrivals = db.query(Flight).filter(
        Flight.destination_icao == airport.icao,
        Flight.status.in_(["active", "delayed"])
    ).count()
    
    delayed_flights = db.query(Flight).filter(
        (Flight.origin_icao == airport.icao) | (Flight.destination_icao == airport.icao),
        Flight.status == "delayed"
    ).count()
    
    # Calculate congestion score (scale of 0-100) based on load
    total_active = active_departures + active_arrivals
    congestion_score = min(100.0, max(15.0, total_active * 7.5 + delayed_flights * 10.0))
    
    # Runway utilization (percentage)
    runway_utilization = min(100.0, max(5.0, total_active * 12.5))
    
    return AirportTrafficSummary(
        icao=airport.icao,
        name=airport.name,
        active_arrivals=active_arrivals,
        active_departures=active_departures,
        delayed_count=delayed_flights,
        congestion_score=round(congestion_score, 1),
        runway_utilization=round(runway_utilization, 1)
    )
