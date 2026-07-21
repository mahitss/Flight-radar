"""Fast, typed universal search across aviation entities."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.core.db import get_db
from backend.app.models.models import Airline, Airport, Flight
from backend.app.schemas.schemas import SearchResponse, SearchResult

router = APIRouter(prefix="/search", tags=["Search"])

@router.get("", response_model=SearchResponse, summary="Search flights, airports and airlines")
def universal_search(
    q: str = Query(..., min_length=2, max_length=80, description="Calls sign, airport code, airline, route, city or registration"),
    limit: int = Query(20, ge=1, le=50, description="Maximum results returned"),
    db: Session = Depends(get_db),
) -> SearchResponse:
    query = q.strip()
    pattern = f"%{query}%"
    results: list[SearchResult] = []

    flights = db.query(Flight).filter(or_(
        Flight.callsign.ilike(pattern), Flight.icao24.ilike(pattern), Flight.registration.ilike(pattern),
        Flight.origin_icao.ilike(pattern), Flight.destination_icao.ilike(pattern), Flight.airline_icao.ilike(pattern),
    )).order_by(Flight.status.asc(), Flight.callsign.asc()).limit(limit).all()
    for flight in flights:
        route = " → ".join(part for part in [flight.origin_icao, flight.destination_icao] if part) or "Route unavailable"
        results.append(SearchResult(type="flight", id=str(flight.id), title=flight.callsign.strip() or flight.icao24, detail=route, status=flight.status, href=f"/map?flight={flight.id}"))

    remaining = limit - len(results)
    if remaining:
        airports = db.query(Airport).filter(or_(
            Airport.icao.ilike(pattern), Airport.iata.ilike(pattern), Airport.name.ilike(pattern), Airport.city.ilike(pattern), Airport.country.ilike(pattern),
        )).order_by(Airport.icao.asc()).limit(remaining).all()
        for airport in airports:
            results.append(SearchResult(type="airport", id=airport.icao, title=airport.icao, detail=f"{airport.name} · {airport.city}", href=f"/airports?airport={airport.icao}"))

    remaining = limit - len(results)
    if remaining:
        airlines = db.query(Airline).filter(or_(
            Airline.icao.ilike(pattern), Airline.iata.ilike(pattern), Airline.name.ilike(pattern), Airline.callsign.ilike(pattern), Airline.country.ilike(pattern),
        )).order_by(Airline.name.asc()).limit(remaining).all()
        for airline in airlines:
            results.append(SearchResult(type="airline", id=airline.icao, title=airline.name, detail=f"{airline.icao} · {airline.country}", href=f"/airlines?airline={airline.icao}"))

    return SearchResponse(query=query, total=len(results), results=results)
