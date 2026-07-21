from pydantic import BaseModel
from datetime import datetime
from typing import List, Literal, Optional

# Airport Schemas
class AirportBase(BaseModel):
    icao: str
    iata: Optional[str] = None
    name: str
    city: str
    country: str
    latitude: float
    longitude: float
    elevation: Optional[float] = None
    timezone: Optional[str] = None

class AirportCreate(AirportBase):
    pass

class AirportSchema(AirportBase):
    class Config:
        from_attributes = True

# Airline Schemas
class AirlineBase(BaseModel):
    icao: str
    iata: Optional[str] = None
    name: str
    callsign: Optional[str] = None
    country: str

class AirlineCreate(AirlineBase):
    pass

class AirlineSchema(AirlineBase):
    class Config:
        from_attributes = True

# Telemetry Schemas
class FlightTelemetryBase(BaseModel):
    timestamp: datetime
    latitude: float
    longitude: float
    altitude: float
    heading: float
    ground_speed: float
    vertical_speed: Optional[float] = None
    squawk: Optional[str] = None
    receiver_node: Optional[str] = None

class FlightTelemetryCreate(FlightTelemetryBase):
    flight_id: int

class FlightTelemetrySchema(FlightTelemetryBase):
    id: int
    flight_id: int

    class Config:
        from_attributes = True

# Anomaly Schemas
class AnomalyBase(BaseModel):
    timestamp: datetime
    anomaly_type: str
    description: str
    severity: str

class AnomalyCreate(AnomalyBase):
    flight_id: int

class AnomalySchema(AnomalyBase):
    id: int
    flight_id: int

    class Config:
        from_attributes = True

# Delay Prediction Schemas
class DelayPredictionBase(BaseModel):
    timestamp: datetime
    predicted_delay_minutes: int
    confidence_score: float
    congestion_factor: Optional[float] = None
    weather_factor: Optional[float] = None

class DelayPredictionCreate(DelayPredictionBase):
    flight_id: int

class DelayPredictionSchema(DelayPredictionBase):
    id: int
    flight_id: int

    class Config:
        from_attributes = True

# Flight Schemas
class FlightBase(BaseModel):
    icao24: str
    callsign: str
    aircraft_type: Optional[str] = None
    registration: Optional[str] = None
    airline_icao: Optional[str] = None
    origin_icao: Optional[str] = None
    destination_icao: Optional[str] = None
    status: str
    scheduled_departure: Optional[datetime] = None
    scheduled_arrival: Optional[datetime] = None
    actual_departure: Optional[datetime] = None
    actual_arrival: Optional[datetime] = None

class FlightCreate(FlightBase):
    pass

class FlightSchema(FlightBase):
    id: int
    origin: Optional[AirportSchema] = None
    destination: Optional[AirportSchema] = None
    telemetry: List[FlightTelemetrySchema] = []
    anomalies: List[AnomalySchema] = []
    predictions: List[DelayPredictionSchema] = []

    class Config:
        from_attributes = True

# Analytics & Dashboard Schemas
class AirportTrafficSummary(BaseModel):
    icao: str
    name: str
    active_arrivals: int
    active_departures: int
    delayed_count: int
    congestion_score: float  # 0 to 100
    runway_utilization: float # percentage

class AirlineAnalyticsSummary(BaseModel):
    icao: str
    name: str
    fleet_size: int
    active_flights: int
    on_time_performance: float # percentage
    average_delay_minutes: float
    route_count: int
    fuel_efficiency_index: float # score/ratio

class GlobalStats(BaseModel):
    active_flights_count: int
    total_airports_count: int
    total_airlines_count: int
    active_anomalies_count: int
    average_delay_minutes: float
    total_telemetry_count: int
    total_predictions_count: int
    latest_anomaly_description: Optional[str] = None

# Universal search schemas
class SearchResult(BaseModel):
    type: Literal["flight", "airport", "airline"]
    id: str
    title: str
    detail: str
    status: Optional[str] = None
    href: str

class SearchResponse(BaseModel):
    query: str
    total: int
    results: List[SearchResult]

# AI Assistant Chat Schemas
class ChatMessage(BaseModel):
    role: str # user, assistant
    content: str
    timestamp: datetime = datetime.utcnow()

class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []

class ChatResponse(BaseModel):
    answer: str
    data: Optional[List[dict]] = None
    visualization_type: Optional[str] = None # map, chart, table, text

# Authentication Schemas
class UserCreate(BaseModel):
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class UserSchema(BaseModel):
    id: int
    email: str
    role: str
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
