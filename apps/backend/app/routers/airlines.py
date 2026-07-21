from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.app.core.db import get_db
from backend.app.models.models import Airline, Flight
from backend.app.schemas.schemas import AirlineSchema, AirlineAnalyticsSummary

router = APIRouter(prefix="/airlines", tags=["Airlines"])

@router.get("/", response_model=List[AirlineSchema])
def list_airlines(db: Session = Depends(get_db)):
    """List all supported airlines."""
    return db.query(Airline).all()

@router.get("/{icao}/analytics", response_model=AirlineAnalyticsSummary)
def get_airline_analytics(icao: str, db: Session = Depends(get_db)):
    """Fetch live operational performance analytics, delay profiles, and fuel metrics for an airline."""
    airline = db.query(Airline).filter(Airline.icao == icao.upper()).first()
    if not airline:  # Quick check
        raise HTTPException(status_code=404, detail="Airline not found")
        
    # Get flights associated with this airline
    flights = db.query(Flight).filter(Flight.airline_icao == airline.icao).all()
    
    fleet_size = len(set(f.registration for f in flights if f.registration))
        
    active_flights = sum(1 for f in flights if f.status in ["active", "delayed"])
    
    # Calculate on-time performance (OTP) and average delays
    landed_flights = [f for f in flights if f.status == "landed"]
    delayed_count = sum(1 for f in landed_flights if f.actual_arrival and f.scheduled_arrival and (f.actual_arrival - f.scheduled_arrival).total_seconds() > 900) # > 15m delay
    
    total_landed = len(landed_flights)
    if total_landed > 0:
        otp = ((total_landed - delayed_count) / total_landed) * 100.0
    else:
        otp = 0.0
        
    # Average delay calculation
    delays = []
    for f in flights:
        if f.predictions:
            delays.append(f.predictions[0].predicted_delay_minutes)
    avg_delay = sum(delays) / len(delays) if delays else 0.0
    
    # Simple route count
    routes = len(set((f.origin_icao, f.destination_icao) for f in flights if f.origin_icao and f.destination_icao))
        
    # No fuel-burn sensor exists in the current schema; report unavailable as zero.
    fuel_index = 0.0
    
    return AirlineAnalyticsSummary(
        icao=airline.icao,
        name=airline.name,
        fleet_size=fleet_size,
        active_flights=active_flights,
        on_time_performance=round(otp, 1),
        average_delay_minutes=round(avg_delay, 1),
        route_count=routes,
        fuel_efficiency_index=fuel_index
    )

@router.get("/{icao}/route-delays", response_model=List[dict])
def get_airline_route_delays(icao: str, db: Session = Depends(get_db)):
    """Calculate the average delay profile for an airline grouped by destination hub."""
    airline = db.query(Airline).filter(Airline.icao == icao.upper()).first()
    if not airline:
        raise HTTPException(status_code=404, detail="Airline not found")
        
    flights = db.query(Flight).filter(Flight.airline_icao == airline.icao).all()
    
    # Calculate average delay per destination
    dest_delays = {}
    for f in flights:
        if f.destination_icao and f.predictions:
            dest = f.destination_icao
            delay = f.predictions[0].predicted_delay_minutes
            if dest not in dest_delays:
                dest_delays[dest] = []
            dest_delays[dest].append(delay)
            
    # Format result
    results = []
    for dest, mins_list in dest_delays.items():
        results.append({
            "destination": dest,
            "Mins": round(sum(mins_list) / len(mins_list), 1)
        })
        
    return results

@router.get("/{icao}/carbon-trends", response_model=List[dict])
def get_airline_carbon_trends(icao: str, db: Session = Depends(get_db)):
    """Return historical fuel/CO2 emissions weekly trend data for an airline."""
    airline = db.query(Airline).filter(Airline.icao == icao.upper()).first()
    if not airline:
        raise HTTPException(status_code=404, detail="Airline not found")
        
    # Carbon telemetry is not present in the current data model. Returning an
    # empty typed series is safer than inventing emissions numbers.
    return []
