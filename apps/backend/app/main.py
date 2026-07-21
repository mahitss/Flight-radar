import json
import logging
import asyncio
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from backend.app.core.config import settings
from backend.app.core.db import SessionLocal
from backend.app.core.redis_client import redis_client
from backend.app.core.auth_utils import rate_limiter
from backend.app.models.models import init_db, Airport, Airline, Flight, DelayPrediction, FlightTelemetry
from backend.app.routers import flights, airports, airlines, analytics, assistant, auth, weather, health, search

# Configure logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO), format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"New client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"Client disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        # Clean list in case of send errors
        closed_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                closed_connections.append(connection)
                
        for conn in closed_connections:
            self.disconnect(conn)

manager = ConnectionManager()

# Background Redis subscriber for WebSocket streaming
async def redis_position_subscriber():
    """Listens to Redis Pub/Sub positions channel and broadcasts to WebSocket clients."""
    pubsub = redis_client.pubsub()
    
    # Callback to handle incoming messages
    def handle_message(msg):
        if msg and msg.get("type") == "message":
            try:
                data = json.loads(msg["data"])
                # We run this in the event loop thread
                asyncio.run_coroutine_threadsafe(manager.broadcast(data), asyncio.get_event_loop())
            except Exception as ex:
                logger.error(f"Error broadcasting WebSocket message: {ex}")

    pubsub.subscribe(**{"flight_positions": handle_message})
    
    logger.info("Started background WebSocket Pub/Sub subscriber.")
    
    # Thread polling or event loop execution
    while True:
        try:
            # Let the subscriber run and check for messages
            pubsub.get_message(ignore_subscribe_messages=True)
            await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Error in Redis subscriber loop: {e}")
            await asyncio.sleep(2.0)

# Database seeding function
def seed_data(db: Session):
    # Seed Airports
    airports = [
        Airport(icao="KJFK", iata="JFK", name="John F. Kennedy International Airport", city="New York", country="United States", latitude=40.6413, longitude=-73.7781, elevation=13, timezone="EST"),
        Airport(icao="EGLL", iata="LHR", name="London Heathrow Airport", city="London", country="United Kingdom", latitude=51.4700, longitude=-0.4543, elevation=83, timezone="GMT"),
        Airport(icao="OMDB", iata="DXB", name="Dubai International Airport", city="Dubai", country="United Arab Emirates", latitude=25.2532, longitude=55.3657, elevation=62, timezone="GST"),
        Airport(icao="WSSS", iata="SIN", name="Singapore Changi Airport", city="Singapore", country="Singapore", latitude=1.3644, longitude=103.9915, elevation=22, timezone="SGT"),
        Airport(icao="RJTT", iata="HND", name="Tokyo Haneda Airport", city="Tokyo", country="Japan", latitude=35.5494, longitude=139.7798, elevation=21, timezone="JST"),
        Airport(icao="LFPG", iata="CDG", name="Paris Charles de Gaulle Airport", city="Paris", country="France", latitude=49.0097, longitude=2.5479, elevation=392, timezone="CET"),
        Airport(icao="YSSY", iata="SYD", name="Sydney Kingsford Smith Airport", city="Sydney", country="Australia", latitude=-33.9461, longitude=151.1772, elevation=21, timezone="AEST")
    ]
    for apt in airports:
        if not db.query(Airport).filter(Airport.icao == apt.icao).first():
            db.add(apt)
            
    # Seed Airlines
    airlines = [
        Airline(icao="UAE", iata="EK", name="Emirates", callsign="EMIRATES", country="United Arab Emirates"),
        Airline(icao="DAL", iata="DL", name="Delta Air Lines", callsign="DELTA", country="United States"),
        Airline(icao="BAW", iata="BA", name="British Airways", callsign="SPEEDBIRD", country="United Kingdom"),
        Airline(icao="SIA", iata="SQ", name="Singapore Airlines", callsign="SINGAPORE", country="Singapore"),
        Airline(icao="ANA", iata="NH", name="All Nippon Airways", callsign="ALL NIPPON", country="Japan"),
        Airline(icao="QFA", iata="QF", name="Qantas", callsign="QANTAS", country="Australia")
    ]
    for al in airlines:
        if not db.query(Airline).filter(Airline.icao == al.icao).first():
            db.add(al)
            
    db.commit()
    logger.info("Static databases seeded successfully.")

    # Seed mock initial active flights so pages aren't blank before simulator starts
    mock_flights = [
        ("UAE201", "3c66a1", "B77W", "A6-EQD", "UAE", "OMDB", "KJFK"),
        ("DAL108", "a01a3c", "A359", "N501DN", "DAL", "KJFK", "EGLL"),
        ("BAW015", "4006c2", "B789", "G-ZBKB", "BAW", "EGLL", "WSSS"),
        ("SIA022", "76cd31", "A35K", "9V-SGA", "SIA", "WSSS", "KJFK"),
        ("ANA006", "862a5b", "B777", "JA784A", "ANA", "RJTT", "KJFK"),
        ("QFA001", "7c0001", "A388", "VH-OQA", "QFA", "YSSY", "EGLL")
    ]
    for callsign, icao24, aircraft, reg, airline, origin, dest in mock_flights:
        existing = db.query(Flight).filter(Flight.callsign == callsign, Flight.status == "active").first()
        if not existing:
            flight = Flight(
                callsign=callsign,
                icao24=icao24,
                aircraft_type=aircraft,
                registration=reg,
                airline_icao=airline,
                origin_icao=origin,
                destination_icao=dest,
                status="active",
                scheduled_departure=datetime.utcnow() - timedelta(hours=2),
                scheduled_arrival=datetime.utcnow() + timedelta(hours=6)
            )
            db.add(flight)
            db.commit()
            db.refresh(flight)
            
            # Predict delay
            pred = DelayPrediction(
                flight_id=flight.id,
                predicted_delay_minutes=15,
                confidence_score=0.88,
                congestion_factor=0.35,
                weather_factor=0.10
            )
            db.add(pred)
            
            # Seed matching coordinate record so active flights endpoint resolves them
            origin_apt = db.query(Airport).filter(Airport.icao == origin).first()
            lat = origin_apt.latitude if origin_apt else 40.64
            lon = origin_apt.longitude if origin_apt else -73.77
            
            telemetry = FlightTelemetry(
                flight_id=flight.id,
                timestamp=datetime.utcnow(),
                latitude=lat,
                longitude=lon,
                altitude=35000.0,
                heading=90.0,
                ground_speed=450.0,
                vertical_speed=0.0,
                squawk="2000"
            )
            db.add(telemetry)
            db.commit()
            
    logger.info("Active mock flights seeded.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info("Starting up Aviation Platform Backend...")
    init_db()
    
    db = SessionLocal()
    try:
        if settings.ENABLE_DEMO_DATA:
            seed_data(db)
        else:
            logger.info("Demo seed disabled; waiting for a configured provider feed.")
    finally:
        db.close()
        
    # Start WebSocket background subscriber
    subscriber_task = asyncio.create_task(redis_position_subscriber())
    
    yield
    # Shutdown actions
    logger.info("Shutting down Aviation Platform Backend...")
    subscriber_task.cancel()

# Initialize FastAPI App
app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
    dependencies=[Depends(rate_limiter)]
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def error_payload(request: Request, code: str, message: str, details=None) -> dict:
    return {"error": {"code": code, "message": message, "request_id": getattr(request.state, "request_id", "unknown"), **({"details": details} if details else {})}}

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    message = exc.detail if isinstance(exc.detail, str) else "Request could not be completed."
    return JSONResponse(status_code=exc.status_code, content=error_payload(request, f"HTTP_{exc.status_code}", message), headers=exc.headers)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content=error_payload(request, "VALIDATION_ERROR", "Request validation failed.", exc.errors()))

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled request exception")
    return JSONResponse(status_code=500, content=error_payload(request, "INTERNAL_ERROR", "An unexpected internal error occurred."))

@app.middleware("http")
async def security_headers(request, call_next):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response

# Register Routers
app.include_router(flights.router, prefix=settings.API_V1_STR)
app.include_router(airports.router, prefix=settings.API_V1_STR)
app.include_router(airlines.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)
app.include_router(assistant.router, prefix=settings.API_V1_STR)
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(weather.router, prefix=settings.API_V1_STR)
app.include_router(search.router, prefix=settings.API_V1_STR)
app.include_router(health.router)

@app.get("/")
def read_root():
    return {"service": settings.PROJECT_NAME, "version": settings.API_VERSION, "environment": settings.ENVIRONMENT, "status": "running"}

# Real-time WebSocket Endpoint
@app.websocket("/api/v1/ws/positions")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; discard any client messages
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"Error on WebSocket connection: {e}")
        manager.disconnect(websocket)
