from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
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

@router.get("/{icao}/flights", response_model=List[dict])
def get_airport_flights(icao: str, db: Session = Depends(get_db)):
    """Fetch live flight schedules board (arrivals and departures) for an airport hub."""
    icao_clean = icao.upper().strip()
    airport = db.query(Airport).filter(Airport.icao == icao_clean).first()
    if not airport:
        raise HTTPException(status_code=404, detail="Airport not found")
        
    # Get active/scheduled flights involving this airport
    flights = db.query(Flight).filter(
        (Flight.origin_icao == icao_clean) | (Flight.destination_icao == icao_clean)
    ).all()
    
    board = []
    for f in flights:
        is_dep = f.origin_icao == icao_clean
        other_apt = f.destination_icao if is_dep else f.origin_icao
        
        # Determine time
        time_val = f.scheduled_departure if is_dep else f.scheduled_arrival
        time_str = time_val.strftime("%H:%M") if time_val else "--:--"
        
        board.append({
            "id": f.id,
            "type": "Departure" if is_dep else "Arrival",
            "callsign": f.callsign,
            "aircraft": f.aircraft_type or "A320",
            "airport": other_apt,
            "time": time_str,
            "status": f.status.capitalize()
        })
        
    # Sorted by time
    board.sort(key=lambda x: x["time"])
    
    return board

@router.get("/{icao}/hourly-operations", response_model=List[dict])
def get_airport_hourly_operations(icao: str, db: Session = Depends(get_db)):
    """Calculate hourly operations from scheduled/actual flight timestamps."""
    icao_clean = icao.upper().strip()
    airport = db.query(Airport).filter(Airport.icao == icao_clean).first()
    if not airport:
        raise HTTPException(status_code=404, detail="Airport not found")

    now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    start = now - timedelta(hours=23)
    results = [{"hour": (start + timedelta(hours=i)).strftime("%H:%M"), "Arrivals": 0, "Departures": 0} for i in range(24)]
    flights = db.query(Flight).filter((Flight.origin_icao == icao_clean) | (Flight.destination_icao == icao_clean)).all()
    for flight in flights:
        if flight.origin_icao == icao_clean:
            timestamp = flight.actual_departure or flight.scheduled_departure
            key = "Departures"
        else:
            timestamp = flight.actual_arrival or flight.scheduled_arrival
            key = "Arrivals"
        if timestamp and start <= timestamp <= now + timedelta(hours=1):
            index = int((timestamp - start).total_seconds() // 3600)
            if 0 <= index < len(results):
                results[index][key] += 1
    return results
