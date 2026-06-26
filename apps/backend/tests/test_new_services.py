import pytest
from datetime import datetime
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.weather import weather_engine
from backend.app.services.anomaly_detector import anomaly_detector
from backend.app.services.delay_predictor import delay_predictor
from backend.app.core.redis_client import cache_manager

client = TestClient(app)

def test_metar_parser_success():
    """Verify that a standard METAR string is parsed correctly by the regular expressions."""
    metar = "KJFK 261851Z 18012G20KT 10SM SCT045 BKN250 24/18 A3002"
    result = weather_engine.parse_metar(metar)
    
    assert result["parsed"] is True
    assert result["station"] == "KJFK"
    assert result["day"] == 26
    assert result["time_utc"] == "18:51"
    assert result["wind"]["direction"] == 180
    assert result["wind"]["speed_kts"] == 12
    assert result["wind"]["gusts_kts"] == 20
    assert result["visibility_sm"] == 10
    assert result["temperature_c"] == 24
    assert result["dewpoint_c"] == 18
    assert result["altimeter_in_hg"] == 30.02
    assert len(result["cloud_layers"]) == 2
    assert result["cloud_layers"][0]["coverage"] == "SCT"
    assert result["cloud_layers"][0]["altitude_ft"] == 4500

def test_metar_parser_failure():
    """Verify that an invalid or corrupt METAR reports failure status gracefully."""
    bad_metar = "INVALID_METAR_STRING"
    result = weather_engine.parse_metar(bad_metar)
    assert result["parsed"] is False

def test_weather_endpoints():
    """Test that the backend weather API returns structured weather and overlays."""
    # Test GET METAR
    response_metar = client.get("/api/v1/weather/metar/KJFK")
    assert response_metar.status_code == 200
    data_metar = response_metar.json()
    assert data_metar["station"] == "KJFK"
    assert "wind" in data_metar

    # Test GET overlays
    response_overlays = client.get("/api/v1/weather/overlays")
    assert response_overlays.status_code == 200
    data_overlays = response_overlays.json()
    assert len(data_overlays) > 0
    assert "bounds" in data_overlays[0]
    assert "intensity" in data_overlays[0]

def test_ai_service_fallback():
    """
    Test that even if the standalone AI service is down/offline,
    the backend anomaly detector and delay predictor fall back gracefully and succeed.
    """
    # Test Anomaly Detector Local Fallback
    curr_telemetry = {
        "timestamp": datetime.utcnow(),
        "latitude": 40.64,
        "longitude": -73.77,
        "altitude": 35000,
        "ground_speed": 450,
        "vertical_speed": 0,
        "squawk": "2000"
    }
    # Should evaluate without connection errors
    is_anomaly, desc, severity = anomaly_detector.analyze_telemetry(curr_telemetry)
    assert is_anomaly is False

    # Test Delay Predictor Local Fallback
    prediction = delay_predictor.predict_delay(
        scheduled_dep=datetime.utcnow(),
        scheduled_arr=datetime.utcnow(),
        origin_congestion=50.0,
        dest_congestion=50.0,
        airline_perf=0.85
    )
    assert "predicted_delay_minutes" in prediction
    assert "confidence_score" in prediction

def test_alert_publish_redis():
    """Verify that alert publishing executes successfully without exceptions."""
    alert_payload = {
        "flight_id": 1,
        "flight_callsign": "UAE201",
        "icao24": "3C66A1",
        "anomaly_type": "GPS Spoofing",
        "description": "Mock Alert Description",
        "severity": "high",
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # Executing the method should succeed on the mock cache manager
    try:
        cache_manager.publish_alert(alert_payload)
        success = True
    except Exception:
        success = False
        
    assert success is True
