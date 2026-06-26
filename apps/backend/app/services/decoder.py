import time
import json
import logging
from datetime import datetime
from sqlalchemy.orm import Session

from backend.app.core.cpr import decode_cpr
from backend.app.core.redis_client import redis_client, cache_manager
from backend.app.models.models import Flight, FlightTelemetry, Anomaly, DelayPrediction
from backend.app.services.anomaly_detector import anomaly_detector
from backend.app.services.delay_predictor import delay_predictor

logger = logging.getLogger(__name__)

class ADSBDecoder:
    """Decodes raw Mode S DF17 hex frames, correlates flights, and triggers analytics/alerts."""

    @staticmethod
    def decode_callsign(payload_hex: str) -> str:
        """Decode 12-char hex payload (48 bits) into 8-char callsign string."""
        try:
            bits = f"{int(payload_hex, 16):048b}"
            chars = []
            for idx in range(0, 48, 6):
                code = int(bits[idx : idx + 6], 2)
                if code == 0:
                    chars.append(" ")
                elif 1 <= code <= 26:
                    chars.append(chr(code + 64))  # A-Z
                elif 48 <= code <= 57:
                    chars.append(chr(code))       # 0-9
                else:
                    chars.append(" ")
            return "".join(chars).strip()
        except Exception as e:
            logger.error(f"Error decoding callsign hex: {e}")
            return "UNKNOWN"

    @staticmethod
    def parse_position_frame(payload_hex: str) -> tuple[int, int, float, bool]:
        """Extract CPR values and altitude from Position frame ME payload."""
        # 14 hex chars = 56 bits
        bits = f"{int(payload_hex, 16):056b}"
        
        # TC (5b) | SS (2b) | SAF (1b) | Alt (12b) | T (1b) | F (1b = odd/even) | Lat (17b) | Lon (17b)
        alt_code = int(bits[8:20], 2)
        f_bit = int(bits[21], 2)
        cpr_lat = int(bits[22:39], 2)
        cpr_lon = int(bits[39:56], 2)
        
        # Altitude calculation: scale by 25
        altitude = float(alt_code * 25)
        is_odd = bool(f_bit)
        
        return cpr_lat, cpr_lon, altitude, is_odd

    @staticmethod
    def parse_velocity_frame(payload_hex: str) -> tuple[float, float, float]:
        """Extract speed, heading, and vertical rate from Velocity frame ME payload."""
        bits = f"{int(payload_hex, 16):056b}"
        
        # TC (5b) | Subtype (3b) | Intent (1b) | Res (3b) | Speed (10b) | Heading (10b) | VSpeed (10b) | Res (14b)
        speed_code = int(bits[12:22], 2)
        heading_code = int(bits[22:32], 2)
        v_speed_code = int(bits[32:42], 2)
        
        speed = float(speed_code)
        heading = float(heading_code)
        vertical_speed = float(v_speed_code - 5000)  # remove offset
        
        return speed, heading, vertical_speed

    def process_bundle(self, payload: dict, db: Session) -> dict:
        """
        Process incoming bundle from a receiver node:
        1. Decode aircraft identification (callsign)
        2. Decode coordinates using Even/Odd frames and CPR Cache
        3. Extract speed, heading, and altitude
        4. Trigger anomaly checks and delay predictions
        5. Write telemetry to database, cache active values, and publish coordinates
        """
        frames = payload.get("frames", [])
        receiver_node = payload.get("receiver_node", "Pi5-Node")
        timestamp = datetime.fromisoformat(payload.get("timestamp", datetime.utcnow().isoformat()))
        squawk = payload.get("squawk", "2000")
        
        if len(frames) < 3:
            return {"status": "error", "message": "Insufficient frames in bundle"}
            
        ident_frame = frames[0]
        pos_frame = frames[1]
        vel_frame = frames[2]
        
        # Extract ICAO (chars 2-8 in DF17 frame: e.g. 8D3C66A1...)
        icao24 = pos_frame[2:8].upper()
        
        # 1. Decode Identification
        # ME payload starts at character 10 (bits 33-88) in DF17 hex string
        callsign = self.decode_callsign(ident_frame[10:22])
        
        # 2. Decode Velocity
        speed, heading, v_speed = self.parse_velocity_frame(vel_frame[10:22])
        
        # 3. Decode Position CPR
        cpr_lat, cpr_lon, alt, is_odd = self.parse_position_frame(pos_frame[10:22])
        
        # State tracking in Cache for CPR global resolution
        lat, lon = None, None
        cache_key = f"cpr_cache:{icao24}"
        
        try:
            # Load previous frame state from Redis/Mock
            cached_str = redis_client.get(cache_key)
            cache_data = json.loads(cached_str) if cached_str else {}
        except Exception:
            cache_data = {}
            
        # Update cache data
        if is_odd:
            cache_data["odd"] = {"lat": cpr_lat, "lon": cpr_lon, "ts": time.time()}
        else:
            cache_data["even"] = {"lat": cpr_lat, "lon": cpr_lon, "ts": time.time()}
            
        try:
            redis_client.set(cache_key, json.dumps(cache_data), ex=10) # 10s TTL
        except Exception:
            pass
            
        # Perform Global CPR decode if both frames are available
        if "even" in cache_data and "odd" in cache_data:
            dt = abs(cache_data["even"]["ts"] - cache_data["odd"]["ts"])
            if dt < 10.0:  # Frames must be within 10 seconds of each other
                coords = decode_cpr(
                    cache_data["even"]["lat"], cache_data["even"]["lon"],
                    cache_data["odd"]["lat"], cache_data["odd"]["lon"],
                    is_last_odd=is_odd
                )
                if coords:
                    lat, lon = coords

        # Fallback to a default coordinate if CPR fails (e.g. startup mismatch)
        if lat is None or lon is None:
            # Read previous coordinates from DB if present
            db_flight = db.query(Flight).filter(Flight.icao24 == icao24, Flight.status == "active").first()
            if db_flight and db_flight.telemetry:
                lat = db_flight.telemetry[-1].latitude
                lon = db_flight.telemetry[-1].longitude
            else:
                # Seed route approximate defaults if database is blank
                lat, lon = 40.64, -73.77  # Default JFK vicinity
                
        # 4. Save/Update DB Records
        flight = db.query(Flight).filter(Flight.icao24 == icao24, Flight.status == "active").first()
        if not flight:
            flight = Flight(
                icao24=icao24,
                callsign=callsign,
                status="active",
                scheduled_departure=datetime.utcnow(),
                scheduled_arrival=datetime.utcnow() + timedelta(hours=4)
            )
            db.add(flight)
            db.commit()
            db.refresh(flight)
            
        # Write Telemetry Record
        telemetry = FlightTelemetry(
            flight_id=flight.id,
            timestamp=timestamp,
            latitude=lat,
            longitude=lon,
            altitude=alt,
            heading=heading,
            ground_speed=speed,
            vertical_speed=v_speed,
            squawk=squawk,
            receiver_node=receiver_node
        )
        db.add(telemetry)
        db.commit()
        db.refresh(telemetry)

        # 5. ML Anomaly Detection Check
        prev_telemetry = None
        if len(flight.telemetry) > 1:
            prev_db = flight.telemetry[-2]
            prev_telemetry = {
                "timestamp": prev_db.timestamp,
                "latitude": prev_db.latitude,
                "longitude": prev_db.longitude,
                "altitude": prev_db.altitude
            }
            
        curr_telemetry_dict = {
            "timestamp": timestamp,
            "latitude": lat,
            "longitude": lon,
            "altitude": alt,
            "ground_speed": speed,
            "vertical_speed": v_speed,
            "squawk": squawk
        }
        
        is_anomaly, description, severity = anomaly_detector.analyze_telemetry(curr_telemetry_dict, prev_telemetry)
        alert_triggered = False
        alert_payload = {}

        if is_anomaly and description:
            # Record Anomaly in DB
            anomaly = Anomaly(
                flight_id=flight.id,
                timestamp=timestamp,
                anomaly_type="GPS Spoofing" if "GPS" in description else "Physics Violation",
                description=description,
                severity=severity
            )
            db.add(anomaly)
            db.commit()
            logger.warning(f"Recorded Anomaly for {callsign}: {description}")

            alert_triggered = True
            alert_payload = {
                "flight_id": flight.id,
                "flight_callsign": callsign,
                "icao24": icao24,
                "anomaly_type": anomaly.anomaly_type,
                "description": description,
                "severity": severity,
                "timestamp": timestamp.isoformat()
            }

        # Check emergency squawk alert even if anomaly_detector returned False (or as backup)
        if squawk in ["7500", "7600", "7700"] and not alert_triggered:
            desc = ""
            if squawk == "7500":
                desc = "Aircraft hijacking alert (Squawk 7500)"
            elif squawk == "7600":
                desc = "Radio communication failure (Squawk 7600)"
            elif squawk == "7700":
                desc = "General emergency declared (Squawk 7700)"

            alert_triggered = True
            alert_payload = {
                "flight_id": flight.id,
                "flight_callsign": callsign,
                "icao24": icao24,
                "anomaly_type": "Emergency Squawk",
                "description": desc,
                "severity": "high",
                "timestamp": timestamp.isoformat()
            }

        if alert_triggered:
            try:
                cache_manager.publish_alert(alert_payload)
                # Attempt to publish to Kafka if a Kafka producer is locally importable
                # (e.g., when running inside stream-processor with confluent_kafka)
                try:
                    from confluent_kafka import Producer
                    from backend.app.core.config import settings
                    kafka_producer = Producer({'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS})
                    kafka_producer.produce('flight.alerts', value=json.dumps(alert_payload).encode('utf-8'))
                    kafka_producer.flush()
                    logger.info(f"Published alert for {callsign} to Kafka topic flight.alerts")
                except ImportError:
                    pass  # confluent_kafka not available in current process environment
                except Exception as k_ex:
                    logger.error(f"Failed to publish alert to Kafka: {k_ex}")
            except Exception as e:
                logger.error(f"Failed to publish alert payload: {e}")
            
        # 6. ML Delay Prediction Update (run periodically or per frame)
        # Mock origin/dest load statistics
        origin_congestion = 35.0
        dest_congestion = 45.0
        airline_perf = 0.82
        
        prediction_data = delay_predictor.predict_delay(
            flight.scheduled_departure or datetime.utcnow(),
            flight.scheduled_arrival or datetime.utcnow(),
            origin_congestion,
            dest_congestion,
            airline_perf
        )
        
        # Update or create prediction
        if flight.predictions:
            pred = flight.predictions[0]
            pred.predicted_delay_minutes = prediction_data["predicted_delay_minutes"]
            pred.confidence_score = prediction_data["confidence_score"]
            pred.congestion_factor = prediction_data["congestion_factor"]
            pred.weather_factor = prediction_data["weather_factor"]
            pred.timestamp = datetime.utcnow()
        else:
            pred = DelayPrediction(
                flight_id=flight.id,
                predicted_delay_minutes=prediction_data["predicted_delay_minutes"],
                confidence_score=prediction_data["confidence_score"],
                congestion_factor=prediction_data["congestion_factor"],
                weather_factor=prediction_data["weather_factor"],
                timestamp=datetime.utcnow()
            )
            db.add(pred)
        db.commit()

        # 7. Update Cache for UI map loading
        flight_active_data = {
            "id": flight.id,
            "icao24": icao24,
            "callsign": callsign,
            "airline_icao": flight.airline_icao or (callsign[:3] if len(callsign) > 3 else "UNK"),
            "origin_icao": flight.origin_icao or "OMDB",
            "destination_icao": flight.destination_icao or "KJFK",
            "latitude": lat,
            "longitude": lon,
            "altitude": alt,
            "heading": heading,
            "ground_speed": speed,
            "vertical_speed": v_speed,
            "squawk": squawk,
            "timestamp": timestamp.isoformat(),
            "status": "delayed" if prediction_data["predicted_delay_minutes"] > 15 else "active",
            "predicted_delay": prediction_data["predicted_delay_minutes"]
        }
        
        try:
            # Cache coordinate using domain-specific TTL cache helper
            cache_manager.cache_flight_position(icao24, flight_active_data)
            
            # Pub/Sub publish coordinates to notify WebSocket gateway
            cache_manager.publish_position_update(flight_active_data)
        except Exception as e:
            logger.error(f"Error updating cache / pubsub: {e}")
            
        return flight_active_data

adsb_decoder = ADSBDecoder()
from datetime import timedelta
