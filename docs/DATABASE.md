# Database Schema & Caching Architecture

SkylineIQ uses TimescaleDB (Postgres extension) for telemetry data and Redis for real-time cache lookups.

## 1. TimescaleDB Hypertables & Indexes
- **`flight_telemetry`**: Partitioned as a hypertable based on the `timestamp` column.
  - Chunk Interval: 24 Hours.
  - Index: `flight_telemetry_timestamp_idx` and `flight_telemetry_flight_id_idx`.
  - Retention: Chunks older than 30 days are dropped using a database drop policy.
  - Compression: Chunks older than 7 days are compressed to save storage space.

## 2. Materialized Continuous Aggregations
- **`airport_traffic_hourly`**: Calculates hourly arrivals, departures, and flight throughput per airport.
  - Refreshed automatically every 30 minutes in the background.

## 3. Redis Cache schema
- **`active_positions` (Hash map)**: Stores the latest coordinate profiles indexed by `icao24`. Used to seed active flight lists on map load.
- **`flight_active:{icao24}` (String)**: Individual coordinate variables with a 5-minute TTL. Used to trace update frequencies.
- **`session:{session_id}` (String)**: User authentication profiles with 1-hour expiration.
