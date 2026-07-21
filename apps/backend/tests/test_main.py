import pytest
from fastapi.testclient import TestClient
from datetime import datetime

from backend.app.main import app, seed_data
from backend.app.core.db import SessionLocal
from backend.app.models.models import init_db, Flight, Airport, Airline, FlightTelemetry

# Ensure the database tables are created and seeded before testing starts
init_db()
_db = SessionLocal()
try:
    seed_data(_db)
finally:
    _db.close()

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"

def test_get_active_flights():
    response = client.get("/api/v1/flights/active")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    # Since we seeded flights on startup, there should be seeded data
    assert len(response.json()) > 0
    assert "callsign" in response.json()[0]

def test_universal_search_returns_typed_aviation_results():
    response = client.get("/api/v1/search", params={"q": "KJFK"})
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "KJFK"
    assert data["total"] >= 1
    assert any(item["type"] == "airport" and item["id"] == "KJFK" for item in data["results"])
    assert all({"type", "id", "title", "detail", "href"}.issubset(item) for item in data["results"])

def test_universal_search_validates_short_queries():
    response = client.get("/api/v1/search", params={"q": "x"})
    assert response.status_code == 422

def test_get_airport_status():
    # Test seeded JFK
    response = client.get("/api/v1/airports/KJFK/status")
    assert response.status_code == 200
    data = response.json()
    assert data["icao"] == "KJFK"
    assert "congestion_score" in data
    assert "runway_utilization" in data

def test_get_airline_analytics():
    # Test seeded Emirates (UAE)
    response = client.get("/api/v1/airlines/UAE/analytics")
    assert response.status_code == 200
    data = response.json()
    assert data["icao"] == "UAE"
    assert "on_time_performance" in data
    assert "fuel_efficiency_index" in data

def test_chat_assistant():
    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Show Emirates flights delayed more than 10 minutes", "history": []}
    )
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "visualization_type" in data

def test_decode_ingestion_pipeline():
    from ingestion.simulator import ADSBTransponder
    
    # Generate matching hex frames using encoder to prevent mock collisions
    ident_hex = ADSBTransponder.create_identification_frame("3C66A1", "UAE201")
    pos_even_hex = ADSBTransponder.create_position_frame("3C66A1", 40.64, -73.77, 35000, False)
    pos_odd_hex = ADSBTransponder.create_position_frame("3C66A1", 40.65, -73.76, 35100, True)
    vel_hex = ADSBTransponder.create_velocity_frame("3C66A1", 485, 290, 0)
    
    payload_even = {
        "receiver_node": "Pi5-Node-TEST",
        "timestamp": datetime.utcnow().isoformat(),
        "frames": [ident_hex, pos_even_hex, vel_hex],
        "squawk": "2000"
    }
    
    # Post even frame
    response_even = client.post("/api/v1/flights/ingest", json=payload_even)
    assert response_even.status_code == 200
    data_even = response_even.json()
    assert data_even["callsign"] == "UAE201"
    assert data_even["icao24"] == "3C66A1"
    
    # Post odd frame to trigger CPR global coordinates calculation
    payload_odd = {
        "receiver_node": "Pi5-Node-TEST",
        "timestamp": datetime.utcnow().isoformat(),
        "frames": [ident_hex, pos_odd_hex, vel_hex],
        "squawk": "2000"
    }
    response_odd = client.post("/api/v1/flights/ingest", json=payload_odd)
    assert response_odd.status_code == 200
    data_odd = response_odd.json()
    # Confirm latitude/longitude have resolved (non-zero)
    assert data_odd["latitude"] != 0
    assert data_odd["longitude"] != 0

def test_user_authentication_flow():
    import uuid
    test_email = f"pilot_{uuid.uuid4().hex[:6]}@skylineiq.com"
    
    # 1. Register a new user
    reg_payload = {
        "email": test_email,
        "password": "supersecurepassword123"
    }
    response_reg = client.post("/api/v1/auth/register", json=reg_payload)
    assert response_reg.status_code == 201
    data_reg = response_reg.json()
    assert data_reg["email"] == test_email
    assert data_reg["role"] == "user"
    
    # 2. Login
    login_payload = {
        "email": test_email,
        "password": "supersecurepassword123"
    }
    response_login = client.post("/api/v1/auth/login", json=login_payload)
    assert response_login.status_code == 200
    data_login = response_login.json()
    assert "access_token" in data_login
    assert "refresh_token" in data_login
    assert data_login["role"] == "user"
    
    # 3. Retrieve user profile (using bearer token)
    headers = {"Authorization": f"Bearer {data_login['access_token']}"}
    response_me = client.get("/api/v1/auth/me", headers=headers)
    assert response_me.status_code == 200
    data_me = response_me.json()
    assert data_me["email"] == test_email
