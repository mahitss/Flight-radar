import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from backend.app.core.db import get_db
from backend.app.core.redis_client import cache_manager
from backend.app.models.models import Flight, FlightTelemetry
from backend.app.schemas.schemas import FlightSchema, FlightTelemetrySchema
from backend.app.services.decoder import adsb_decoder

router = APIRouter(prefix="/flights", tags=["Flights"])

@router.get("/active", response_model=List[dict])
def get_active_flights(
    db: Session = Depends(get_db),
    airline: Optional[str] = Query(None, description="Filter by Airline ICAO"),
    aircraft: Optional[str] = Query(None, description="Filter by Aircraft Type")
):
    """
    Get all active flights. 
    First attempts to retrieve coordinates from the Redis cache.
    Falls back to the database for active/delayed flights if Redis cache is empty.
    """
    active_flights = []
    
    # Try fetching from Redis (active flights cache)
    try:
        cached_list = cache_manager.get_all_flight_positions()
        for flight_data in cached_list:
            # Apply filters
            if airline and flight_data.get("airline_icao") != airline.upper():
                continue
            if aircraft and flight_data.get("aircraft_type") != aircraft.upper():
                continue
                
            active_flights.append(flight_data)
    except Exception as e:
        # Fail silently and fall back to database
        pass
        
    # Fallback to Database if cache is empty or failed
    if not active_flights:
        db_flights = db.query(Flight).filter(Flight.status.in_(["active", "delayed"])).all()
        for f in db_flights:
            # Get latest telemetry
            latest_telemetry = db.query(FlightTelemetry).filter(
                FlightTelemetry.flight_id == f.id
            ).order_by(FlightTelemetry.timestamp.desc()).first()
            
            if latest_telemetry:
                flight_data = {
                    "id": f.id,
                    "icao24": f.icao24,
                    "callsign": f.callsign,
                    "aircraft_type": f.aircraft_type,
                    "registration": f.registration,
                    "airline_icao": f.airline_icao,
                    "origin_icao": f.origin_icao,
                    "destination_icao": f.destination_icao,
                    "latitude": latest_telemetry.latitude,
                    "longitude": latest_telemetry.longitude,
                    "altitude": latest_telemetry.altitude,
                    "heading": latest_telemetry.heading,
                    "ground_speed": latest_telemetry.ground_speed,
                    "vertical_speed": latest_telemetry.vertical_speed,
                    "squawk": latest_telemetry.squawk,
                    "timestamp": latest_telemetry.timestamp.isoformat(),
                    "status": f.status
                }
                
                # Apply filters
                if airline and f.airline_icao != airline.upper():
                    continue
                if aircraft and f.aircraft_type != aircraft.upper():
                    continue
                    
                active_flights.append(flight_data)

    return active_flights

@router.get("/{flight_id}", response_model=FlightSchema)
def get_flight_details(flight_id: int, db: Session = Depends(get_db)):
    """Fetch full details of a specific flight, including its route, predictions, anomalies, and history."""
    flight = db.query(Flight).filter(Flight.id == flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")
    return flight

@router.get("/{flight_id}/trail", response_model=List[FlightTelemetrySchema])
def get_flight_trail(flight_id: int, db: Session = Depends(get_db)):
    """Fetch the coordinates trail for mapping a specific flight path."""
    telemetry = db.query(FlightTelemetry).filter(
        FlightTelemetry.flight_id == flight_id
    ).order_by(FlightTelemetry.timestamp.asc()).all()
    return telemetry

@router.get("/{flight_id}/playback", response_model=List[FlightTelemetrySchema])
def get_flight_playback(
    flight_id: int, 
    start_time: Optional[datetime] = None, 
    end_time: Optional[datetime] = None, 
    db: Session = Depends(get_db)
):
    """Retrieve historical coordinates within a specific time window for flight replay."""
    query = db.query(FlightTelemetry).filter(FlightTelemetry.flight_id == flight_id)
    if start_time:
        query = query.filter(FlightTelemetry.timestamp >= start_time)
    if end_time:
        query = query.filter(FlightTelemetry.timestamp <= end_time)
    
    telemetry = query.order_by(FlightTelemetry.timestamp.asc()).all()
    return telemetry

@router.post("/ingest")
def ingest_telemetry(payload: dict, db: Session = Depends(get_db)):
    """
    Ingest endpoint to receive edge-processed ADS-B frame bundles.
    Decodes the hex data on the fly, runs CPR lat/lon reconstruction,
    updates telemetry DB, caches state in Redis, and broadcasts live.
    """
    return adsb_decoder.process_bundle(payload, db)

