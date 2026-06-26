from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Index, text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.core.db import Base, engine

class Airport(Base):
    __tablename__ = "airports"
    
    icao = Column(String(4), primary_key=True, index=True)
    iata = Column(String(3), index=True, nullable=True)
    name = Column(String(255), nullable=False)
    city = Column(String(255), nullable=False)
    country = Column(String(255), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    elevation = Column(Float, nullable=True)
    timezone = Column(String(50), nullable=True)
    
    # Relationships
    departures = relationship("Flight", foreign_keys="Flight.origin_icao", back_populates="origin")
    arrivals = relationship("Flight", foreign_keys="Flight.destination_icao", back_populates="destination")

class Airline(Base):
    __tablename__ = "airlines"
    
    icao = Column(String(3), primary_key=True, index=True)
    iata = Column(String(2), index=True, nullable=True)
    name = Column(String(255), nullable=False)
    callsign = Column(String(100), nullable=True)
    country = Column(String(255), nullable=False)

class Flight(Base):
    __tablename__ = "flights"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    icao24 = Column(String(6), nullable=False, index=True)
    callsign = Column(String(8), nullable=False, index=True)
    aircraft_type = Column(String(20), nullable=True)
    registration = Column(String(20), nullable=True)
    
    airline_icao = Column(String(3), ForeignKey("airlines.icao"), nullable=True)
    origin_icao = Column(String(4), ForeignKey("airports.icao"), nullable=True)
    destination_icao = Column(String(4), ForeignKey("airports.icao"), nullable=True)
    
    status = Column(String(50), default="scheduled")  # scheduled, active, landed, delayed
    scheduled_departure = Column(DateTime, nullable=True)
    scheduled_arrival = Column(DateTime, nullable=True)
    actual_departure = Column(DateTime, nullable=True)
    actual_arrival = Column(DateTime, nullable=True)
    
    # Relationships
    origin = relationship("Airport", foreign_keys=[origin_icao], back_populates="departures")
    destination = relationship("Airport", foreign_keys=[destination_icao], back_populates="arrivals")
    telemetry = relationship("FlightTelemetry", back_populates="flight", cascade="all, delete-orphan")
    anomalies = relationship("Anomaly", back_populates="flight", cascade="all, delete-orphan")
    predictions = relationship("DelayPrediction", back_populates="flight", cascade="all, delete-orphan")

class FlightTelemetry(Base):
    __tablename__ = "flight_telemetry"
    
    # TimescaleDB requires timestamp to be part of the primary key if using composite PK,
    # or we can use a composite key / no strict DB-level PK, or standard auto-increment with index.
    id = Column(Integer, primary_key=True, autoincrement=True)
    flight_id = Column(Integer, ForeignKey("flights.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    altitude = Column(Float, nullable=False)  # in feet
    heading = Column(Float, nullable=False)    # degrees 0-359
    ground_speed = Column(Float, nullable=False) # knots
    vertical_speed = Column(Float, nullable=True) # feet per minute
    squawk = Column(String(4), nullable=True)
    receiver_node = Column(String(50), nullable=True)
    
    # Relationship
    flight = relationship("Flight", back_populates="telemetry")

class Anomaly(Base):
    __tablename__ = "anomalies"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    flight_id = Column(Integer, ForeignKey("flights.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    anomaly_type = Column(String(100), nullable=False)  # GPS spoofing, impossible velocity, phantom aircraft
    description = Column(String(500), nullable=False)
    severity = Column(String(20), default="medium")  # low, medium, high
    
    flight = relationship("Flight", back_populates="anomalies")

class DelayPrediction(Base):
    __tablename__ = "delay_predictions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    flight_id = Column(Integer, ForeignKey("flights.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    predicted_delay_minutes = Column(Integer, nullable=False)
    confidence_score = Column(Float, nullable=False)
    congestion_factor = Column(Float, nullable=True)
    weather_factor = Column(Float, nullable=True)
    
    flight = relationship("Flight", back_populates="predictions")

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="user") # guest, user, premium, enterprise, admin
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(String(255), unique=True, index=True, nullable=False)
    ip_address = Column(String(100), nullable=True)
    user_agent = Column(String(255), nullable=True)
    login_time = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="sessions")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(255), nullable=False)
    ip_address = Column(String(100), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="audit_logs")

# Helper to initialize database tables and convert telemetry table into a TimescaleDB hypertable
def init_db():
    Base.metadata.create_all(bind=engine)
    
    # Try converting to hypertable if PostgreSQL
    if "postgresql" in engine.url.drivername:
        try:
            with engine.connect() as conn:
                # 1. Check if it's already a hypertable to prevent error
                result = conn.execute(text(
                    "SELECT * FROM timescaledb_information.hypertables WHERE hypertable_name = 'flight_telemetry'"
                )).fetchone()
                
                if not result:
                    conn.execute(text("SELECT create_hypertable('flight_telemetry', 'timestamp');"))
                    conn.commit()
                    logger.info("Successfully converted flight_telemetry to TimescaleDB hypertable.")
                
                # 2. Add Compression Policy (older than 7 days)
                try:
                    conn.execute(text("ALTER TABLE flight_telemetry SET (timescaledb.compress, timescaledb.compress_segmentby = 'flight_id');"))
                    conn.execute(text("SELECT add_compression_policy('flight_telemetry', INTERVAL '7 days', if_not_exists => true);"))
                    conn.commit()
                    logger.info("Enabled TimescaleDB compression policy (7 days) for flight_telemetry.")
                except Exception as comp_err:
                    logger.warning(f"Failed to enable TimescaleDB compression policy: {comp_err}")
                
                # 3. Add Retention Policy (older than 30 days)
                try:
                    conn.execute(text("SELECT add_retention_policy('flight_telemetry', INTERVAL '30 days', if_not_exists => true);"))
                    conn.commit()
                    logger.info("Enabled TimescaleDB retention policy (30 days) for flight_telemetry.")
                except Exception as ret_err:
                    logger.warning(f"Failed to enable TimescaleDB retention policy: {ret_err}")

                # 4. Create Continuous Aggregate for Hourly Stats
                try:
                    conn.execute(text("""
                        CREATE MATERIALIZED VIEW IF NOT EXISTS airport_traffic_hourly
                        WITH (timescaledb.continuous) AS
                        SELECT 
                            time_bucket(INTERVAL '1 hour', timestamp) AS bucket,
                            receiver_node,
                            count(*) AS total_pings
                        FROM flight_telemetry
                        GROUP BY bucket, receiver_node;
                    """))
                    conn.execute(text("""
                        SELECT add_continuous_aggregate_policy('airport_traffic_hourly',
                            start_offset => INTERVAL '3 hours',
                            end_offset => INTERVAL '1 hour',
                            schedule_interval => INTERVAL '1 hour',
                            if_not_exists => true);
                    """))
                    conn.commit()
                    logger.info("Created TimescaleDB continuous aggregate and aggregate policy for airport_traffic_hourly.")
                except Exception as agg_err:
                    logger.warning(f"Failed to enable TimescaleDB continuous aggregate policy: {agg_err}")
                    
        except Exception as e:
            logger.warning(f"Could not configure TimescaleDB database policies: {e}")
