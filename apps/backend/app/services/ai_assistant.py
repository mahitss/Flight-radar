import re
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.models.models import Flight, Airport, Airline, FlightTelemetry, Anomaly

logger = logging.getLogger(__name__)

class AIAssistant:
    """Parses natural language queries into structured database operations and summarizes flight/airport intelligence."""

    def __init__(self):
        logger.info("Initialized Natural Language Query Parser & AI Assistant.")

    def parse_and_execute(self, query: str, db: Session) -> dict:
        """
        Parses the user prompt, determines database filters, queries the database, 
        and builds a conversational response.
        """
        query_lower = query.lower().strip()
        data = []
        visualization_type = "text"
        answer = "I'm sorry, I couldn't understand your query. Try asking something like: 'Show Emirates flights delayed by more than 15 minutes' or 'List anomalies for flights above 10,000 feet'."

        # 1. Query: Emirates/Delta/etc. flights delayed by X minutes
        delay_match = re.search(r'(?:show|find|list|get)\s+([\w\s]+)\s+flights\s+delayed\s+(?:more than|by more than|greater than|>)?\s*(\d+)\s*(?:minutes|mins)', query_lower)
        if delay_match:
            airline_name_or_code = delay_match.group(1).strip()
            delay_threshold = int(delay_match.group(2))
            
            # Find the airline
            airline = db.query(Airline).filter(
                (Airline.name.ilike(f"%{airline_name_or_code}%")) | 
                (Airline.icao.ilike(airline_name_or_code)) | 
                (Airline.iata.ilike(airline_name_or_code))
            ).first()
            
            if airline:
                # Query flights for this airline that have active/delayed status and predicted or actual delays
                # Join with delay_predictions or calculate delay
                results = db.query(Flight).filter(
                    Flight.airline_icao == airline.icao,
                    Flight.status.in_(["active", "delayed"])
                ).all()
                
                # Filter by prediction or mock check
                matching_flights = []
                for f in results:
                    # Check predictions
                    pred_delay = 0
                    if f.predictions:
                        pred_delay = f.predictions[0].predicted_delay_minutes
                    
                    if pred_delay >= delay_threshold:
                        matching_flights.append(f)
                
                data = [
                    {
                        "id": f.id,
                        "callsign": f.callsign,
                        "icao24": f.icao24,
                        "aircraft": f.aircraft_type,
                        "origin": f.origin_icao,
                        "destination": f.destination_icao,
                        "status": f.status,
                        "predicted_delay": f.predictions[0].predicted_delay_minutes if f.predictions else 0,
                        "confidence": f.predictions[0].confidence_score if f.predictions else 0
                    }
                    for f in matching_flights
                ]
                visualization_type = "table"
                if data:
                    answer = f"I found {len(data)} active flight(s) for **{airline.name}** ({airline.icao}) delayed by {delay_threshold} minutes or more."
                else:
                    answer = f"There are currently no active flights for **{airline.name}** ({airline.icao}) delayed by more than {delay_threshold} minutes."
            else:
                answer = f"I couldn't find an airline matching '{airline_name_or_code}'."
            return {"answer": answer, "data": data, "visualization_type": visualization_type}

        # 2. Query: Flights above X altitude
        altitude_match = re.search(r'flights\s+(?:above|over|>)\s*(\d+[\d,]*)\s*(?:feet|ft)', query_lower)
        if altitude_match:
            alt_val = int(altitude_match.group(1).replace(",", ""))
            
            # Find flights with last telemetry altitude > alt_val
            # In our system we check current cached coordinates or telemetry
            subquery = db.query(text(
                "SELECT t.flight_id, t.altitude, t.latitude, t.longitude, t.ground_speed, f.callsign, f.icao24, f.aircraft_type "
                "FROM flight_telemetry t "
                "JOIN flights f ON t.flight_id = f.id "
                "WHERE t.id IN (SELECT MAX(id) FROM flight_telemetry GROUP BY flight_id) "
                f"AND t.altitude > {alt_val}"
            )).all()
            
            data = [
                {
                    "flight_id": row[0],
                    "altitude": row[1],
                    "latitude": row[2],
                    "longitude": row[3],
                    "ground_speed": row[4],
                    "callsign": row[5],
                    "icao24": row[6],
                    "aircraft": row[7]
                }
                for row in subquery
            ]
            visualization_type = "map"
            if data:
                answer = f"I found {len(data)} flights currently cruising above {alt_val:,} feet."
            else:
                answer = f"There are no flights currently reported above {alt_val:,} feet."
            return {"answer": answer, "data": data, "visualization_type": visualization_type}

        # 3. Query: Summary for airport XXX
        airport_match = re.search(r'airport\s+([\w]{3,4})', query_lower)
        if airport_match:
            apt_code = airport_match.group(1).upper()
            airport = db.query(Airport).filter(
                (Airport.icao == apt_code) | (Airport.iata == apt_code)
            ).first()
            
            if airport:
                departures = db.query(Flight).filter(Flight.origin_icao == airport.icao, Flight.status == "active").count()
                arrivals = db.query(Flight).filter(Flight.destination_icao == airport.icao, Flight.status == "active").count()
                delayed = db.query(Flight).filter(
                    (Flight.origin_icao == airport.icao) | (Flight.destination_icao == airport.icao),
                    Flight.status == "delayed"
                ).count()
                
                # Mock a congestion score
                congestion = min(100.0, round((departures + arrivals) * 8.5 + (delayed * 12.0), 1))
                
                data = [{
                    "icao": airport.icao,
                    "iata": airport.iata,
                    "name": airport.name,
                    "city": airport.city,
                    "country": airport.country,
                    "active_departures": departures,
                    "active_arrivals": arrivals,
                    "delayed_flights": delayed,
                    "congestion_score": congestion
                }]
                visualization_type = "table"
                answer = (
                    f"### Airport Intelligence: **{airport.name} ({airport.icao}/{airport.iata})**\n"
                    f"- **Location**: {airport.city}, {airport.country}\n"
                    f"- **Active Departures**: {departures}\n"
                    f"- **Active Arrivals**: {arrivals}\n"
                    f"- **Delayed/Disrupted Flights**: {delayed}\n"
                    f"- **Traffic Congestion Index**: **{congestion}%**"
                )
            else:
                answer = f"I couldn't find any airport with code '{apt_code}'."
            return {"answer": answer, "data": data, "visualization_type": visualization_type}

        # 4. Query: Show anomalies/alerts
        if "anomaly" in query_lower or "anomalies" in query_lower or "alerts" in query_lower or "warnings" in query_lower:
            anomalies = db.query(Anomaly).order_by(Anomaly.timestamp.desc()).limit(10).all()
            data = [
                {
                    "flight_callsign": a.flight.callsign if a.flight else "UNKNOWN",
                    "timestamp": a.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "type": a.anomaly_type,
                    "description": a.description,
                    "severity": a.severity
                }
                for a in anomalies
            ]
            visualization_type = "table"
            if data:
                answer = f"I retrieved the last {len(data)} anomaly warnings flagged by the edge processing layer. These include GPS deviations, rate-of-climb errors, and emergency squawk reports."
            else:
                answer = "No anomalies have been recorded in the database recently. The global airspace looks secure."
            return {"answer": answer, "data": data, "visualization_type": visualization_type}

        # 5. Query: General stats
        if "stats" in query_lower or "status" in query_lower or "overview" in query_lower:
            flights_count = db.query(Flight).filter(Flight.status.in_(["active", "delayed"])).count()
            airports_count = db.query(Airport).count()
            airlines_count = db.query(Airline).count()
            anomalies_count = db.query(Anomaly).count()
            
            answer = (
                f"### System Status Overview:\n"
                f"- **Active Tracked Flights**: {flights_count}\n"
                f"- **Registered Airports**: {airports_count}\n"
                f"- **Registered Airlines**: {airlines_count}\n"
                f"- **Detected Anomalies (Total)**: {anomalies_count}\n"
                f"\nLet me know if you'd like details on any specific airline, flight, or airport!"
            )
            return {"answer": answer, "data": [], "visualization_type": "text"}

        return {"answer": answer, "data": data, "visualization_type": visualization_type}

ai_assistant = AIAssistant()
