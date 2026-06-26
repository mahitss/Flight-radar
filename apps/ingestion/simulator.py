import time
import json
import math
import random
import requests
import logging
from datetime import datetime
from backend.app.core.cpr import encode_cpr

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - IngestionSimulator - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Kafka imports with fallback
KAFKA_AVAILABLE = False
try:
    from confluent_kafka import Producer
    KAFKA_AVAILABLE = True
except ImportError:
    logger.warning("confluent_kafka not installed. Running in HTTP Fallback Mode.")

class ADSBTransponder:
    """Simulates an aircraft's transponder, encoding flight dynamics into Mode S DF17 hex frames."""

    @staticmethod
    def encode_callsign(callsign: str) -> str:
        """Encode a callsign into a 48-bit string of 6-bit chars, returning a 12-character hex payload."""
        # Char mapping: space=0, A-Z=1-26, 0-9=48-57 (simplified)
        char_map = {chr(i): i - 64 for i in range(65, 91)}  # A-Z
        for idx, char in enumerate("0123456789"):
            char_map[char] = 48 + idx
        char_map[" "] = 0
        
        # Pad callsign to 8 chars
        callsign = callsign.ljust(8)[:8]
        bits = ""
        for char in callsign:
            code = char_map.get(char.upper(), 0)
            bits += f"{code:06b}"
        
        # Convert 48 bits to 12 hex characters
        val = int(bits, 2)
        return f"{val:012X}"

    @classmethod
    def create_identification_frame(cls, icao24: str, callsign: str) -> str:
        """TC = 4 (Identification Message)"""
        # Format: DF(5 bits = 17) | CA(3 bits = 5) | ICAO(24 bits) | TC(5 bits = 4) | Callsign(48 bits) | PI(24 bits = dummy CRC)
        df_ca = 0x8D  # DF=17, CA=5 is binary 10001 101 => 0x8D
        tc = 0x04     # Type Code 4
        callsign_hex = cls.encode_callsign(callsign)
        
        # Assemble message body
        msg_body = f"{df_ca:02X}{icao24.upper()}{tc:02X}{callsign_hex}"
        # Pad to 112 bits (28 hex chars)
        msg_body += "AA55BB"  # Dummy CRC
        return msg_body

    @classmethod
    def create_position_frame(cls, icao24: str, lat: float, lon: float, alt: float, is_odd: bool) -> str:
        """TC = 11 (Airborne Position Message)"""
        df_ca = 0x8D
        tc = 0x0B  # Type Code 11 (Position)
        
        # CPR Encode
        cpr_lat, cpr_lon = encode_cpr(lat, lon, is_odd)
        
        # Encode altitude (12 bits) - standard division by 25 feet
        alt_code = int(alt / 25.0) & 0xFFF
        
        # Construct ME field (56 bits): TC (5b) | SS (2b = 0) | SAF (1b = 0) | Alt (12b) | T (1b = 0) | F (1b = even/odd) | Lat (17b) | Lon (17b)
        f_bit = 1 if is_odd else 0
        me_bits = f"{tc:05b}000{alt_code:012b}0{f_bit:1b}{cpr_lat:017b}{cpr_lon:017b}"
        me_hex = f"{int(me_bits, 2):014X}"
        
        msg_body = f"{df_ca:02X}{icao24.upper()}{me_hex}CCDD22"  # Dummy CRC
        return msg_body

    @classmethod
    def create_velocity_frame(cls, icao24: str, speed: float, heading: float, vertical_rate: float) -> str:
        """TC = 19 (Airborne Velocity Message)"""
        df_ca = 0x8D
        tc = 0x13  # Type Code 19 (Velocity)
        
        # Encode inputs (10 bits each)
        speed_code = int(speed) & 0x3FF
        heading_code = int(heading) & 0x3FF
        v_speed_code = int(vertical_rate + 5000) & 0x3FF  # offset to prevent negative values
        
        # Construct ME field (56 bits): TC (5b) | Subtype (3b = 1) | Intent (1b) | Res (3b) | Speed (10b) | Heading (10b) | VSpeed (10b) | Res (14b)
        me_bits = f"{tc:05b}0010000{speed_code:010b}{heading_code:010b}{v_speed_code:010b}00000000000000"
        me_hex = f"{int(me_bits, 2):014X}"
        
        msg_body = f"{df_ca:02X}{icao24.upper()}{me_hex}EEFFAA"  # Dummy CRC
        return msg_body

class FlightSimulator:
    """Manages active simulated flights, updates their positions, and streams ADS-B frames."""

    def __init__(self, backend_url: str = "http://localhost:8000"):
        self.backend_url = backend_url
        self.kafka_producer = None
        self.active_flights = []
        
        # Try initializing Kafka
        if KAFKA_AVAILABLE:
            try:
                self.kafka_producer = Producer({'bootstrap.servers': 'localhost:19092'})
                logger.info("Connected to Redpanda/Kafka broker.")
            except Exception as e:
                logger.warning(f"Could not connect to Kafka: {e}. Defaulting to HTTP Ingestion.")
                self.kafka_producer = None

        # Predefined airport coordinates
        self.airports = {
            "KJFK": (40.6413, -73.7781, "New York"),
            "EGLL": (51.4700, -0.4543, "London"),
            "OMDB": (25.2532, 55.3657, "Dubai"),
            "WSSS": (1.3644, 103.9915, "Singapore"),
            "RJTT": (35.5494, 139.7798, "Tokyo"),
            "LFPG": (49.0097, 2.5479, "Paris"),
            "YSSY": (-33.9461, 151.1772, "Sydney")
        }
        
        # Seeding flights
        self.flight_definitions = [
            {"callsign": "UAE201", "icao24": "3C66A1", "origin": "OMDB", "dest": "KJFK", "alt_target": 38000, "speed": 485, "aircraft": "B77W"},
            {"callsign": "DAL108", "icao24": "A01A3C", "origin": "KJFK", "dest": "EGLL", "alt_target": 35000, "speed": 450, "aircraft": "A359"},
            {"callsign": "BAW015", "icao24": "4006C2", "origin": "EGLL", "dest": "WSSS", "alt_target": 34000, "speed": 470, "aircraft": "B789"},
            {"callsign": "SIA022", "icao24": "76CD31", "origin": "WSSS", "dest": "KJFK", "alt_target": 41000, "speed": 490, "aircraft": "A35K"},
            {"callsign": "ANA006", "icao24": "862A5B", "origin": "RJTT", "dest": "KJFK", "alt_target": 37000, "speed": 475, "aircraft": "B777"},
            {"callsign": "QFA001", "icao24": "7C0001", "origin": "YSSY", "dest": "EGLL", "alt_target": 39000, "speed": 480, "aircraft": "A388"}
        ]
        
        self.initialize_flights()

    def initialize_flights(self):
        """Pre-generate initial position values for active flights."""
        for fd in self.flight_definitions:
            lat_o, lon_o, _ = self.airports[fd["origin"]]
            lat_d, lon_d, _ = self.airports[fd["dest"]]
            
            # Start flight at a random progress percentage (10% to 90%) to show active tracks immediately
            progress = random.uniform(0.1, 0.8)
            
            # Compute current coordinate
            lat = lat_o + (lat_d - lat_o) * progress
            lon = lon_o + (lon_d - lon_o) * progress
            
            self.active_flights.append({
                "callsign": fd["callsign"],
                "icao24": fd["icao24"],
                "origin": fd["origin"],
                "dest": fd["dest"],
                "lat": lat,
                "lon": lon,
                "altitude": random.randint(15000, fd["alt_target"]),
                "alt_target": fd["alt_target"],
                "speed": fd["speed"],
                "heading": self.calculate_bearing(lat, lon, lat_d, lon_d),
                "vertical_rate": random.choice([-128, 0, 128]),
                "squawk": random.choice(["2000", "2000", "2000", "7700", "2000"]), # Introduce occasional emergency
                "is_odd": False,
                "progress": progress
            })

    def calculate_bearing(self, lat1, lon1, lat2, lon2):
        """Calculate heading angle between two coordinates."""
        d_lon = math.radians(lon2 - lon1)
        lat1 = math.radians(lat1)
        lat2 = math.radians(lat2)
        
        y = math.sin(d_lon) * math.cos(lat2)
        x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(d_lon)
        brng = math.atan2(y, x)
        return (math.degrees(brng) + 360) % 360

    def step_flights(self):
        """Advance each flight's position by 1 step (simulating ~15 seconds of physical flight in 1 step)."""
        for f in self.active_flights:
            lat_d, lon_d, _ = self.airports[f["dest"]]
            lat_o, lon_o, _ = self.airports[f["origin"]]
            
            # Incremental progress
            f["progress"] += 0.005  # Steps along the route
            if f["progress"] >= 1.0:
                # Reset flight to start
                f["progress"] = 0.0
                f["lat"] = lat_o
                f["lon"] = lon_o
                f["altitude"] = 0
                f["vertical_rate"] = 1500
            else:
                # Interpolate coordinate
                # Introduce slight turbulence variations for realism
                jitter_lat = random.uniform(-0.02, 0.02)
                jitter_lon = random.uniform(-0.02, 0.02)
                
                # Check for spoofing trigger (e.g. UAE201 suddenly jumps to simulate GPS spoofing)
                if f["callsign"] == "UAE201" and random.random() < 0.02:
                    logger.warning("Simulating sudden GPS Spoofing anomaly on UAE201!")
                    f["lat"] += 3.5  # Large position jump
                    f["lon"] -= 3.5
                else:
                    f["lat"] = lat_o + (lat_d - lat_o) * f["progress"] + jitter_lat
                    f["lon"] = lon_o + (lon_d - lon_o) * f["progress"] + jitter_lon
                
                # Adjust altitude
                if f["altitude"] < f["alt_target"]:
                    f["altitude"] += random.randint(300, 1000)
                    f["vertical_rate"] = 800
                elif f["altitude"] > f["alt_target"]:
                    f["altitude"] -= random.randint(300, 1000)
                    f["vertical_rate"] = -800
                else:
                    f["vertical_rate"] = 0
                    
                f["heading"] = self.calculate_bearing(f["lat"], f["lon"], lat_d, lon_d)
                
            # Alternate Odd/Even CPR frames
            f["is_odd"] = not f["is_odd"]

    def emit_telemetry(self):
        """Encode each flight's variables into DF17 frames and send them to the backend."""
        self.step_flights()
        
        for f in self.active_flights:
            # Create the 3 standard frames representing real transponder signals
            ident = ADSBTransponder.create_identification_frame(f["icao24"], f["callsign"])
            pos = ADSBTransponder.create_position_frame(f["icao24"], f["lat"], f["lon"], f["altitude"], f["is_odd"])
            vel = ADSBTransponder.create_velocity_frame(f["icao24"], f["speed"], f["heading"], f["vertical_rate"])
            
            # Combine into an edge-processed payload
            payload = {
                "receiver_node": f"Pi5-Node-{f['origin']}",
                "timestamp": datetime.utcnow().isoformat(),
                "frames": [ident, pos, vel],
                "squawk": f["squawk"]
            }
            
            # Send payload
            self.send_payload(payload)

    def send_payload(self, payload: dict):
        """Send the Edge decoded frame bundle to Kafka (or HTTP endpoint if down)."""
        payload_bytes = json.dumps(payload).encode('utf-8')
        
        if self.kafka_producer:
            try:
                self.kafka_producer.produce('flight.raw', value=payload_bytes)
                self.kafka_producer.flush()
                logger.info(f"Published telemetry bundle for ICAO24 {payload['frames'][1][2:8]} to Kafka.")
            except Exception as e:
                logger.error(f"Kafka publish failed: {e}. Attempting HTTP fallback.")
                self.send_http(payload)
        else:
            self.send_http(payload)

    def send_http(self, payload: dict):
        """Fallback HTTP ingestion endpoint."""
        url = f"{self.backend_url}/api/v1/flights/ingest"
        try:
            # We will create this POST endpoint in backend/app/main.py or backend/app/routers/flights.py
            response = requests.post(url, json=payload, timeout=2.0)
            if response.status_code == 200:
                logger.info(f"Successfully posted telemetry frame bundle to HTTP fallback endpoint.")
            else:
                logger.warning(f"HTTP fallback endpoint returned status {response.status_code}.")
        except Exception as e:
            logger.error(f"Failed to send telemetry bundle via HTTP: {e}")

if __name__ == "__main__":
    logger.info("Starting Ingestion Simulator. Emitting Mode S frames every 3 seconds...")
    simulator = FlightSimulator()
    while True:
        try:
            simulator.emit_telemetry()
            time.sleep(3)
        except KeyboardInterrupt:
            logger.info("Simulator stopped.")
            break
        except Exception as e:
            logger.error(f"Error in simulation loop: {e}")
            time.sleep(5)
