# Event-Driven Architecture & Event Schemas

SkylineIQ uses an asynchronous event-driven model backed by Redpanda (or Kafka) for ingestion and telemetry parsing, and Redis Pub/Sub for live state broadcast to users.

---

## 1. Event Pipeline Topology

```mermaid
graph TD
    Ingestion[apps/ingestion] -- Raw Hex Frames --> TopicRaw[Topic: telemetry.raw]
    TopicRaw --> StreamProcessor[apps/stream-processor]
    StreamProcessor -- Decoded Position --> TopicDecoded[Topic: telemetry.decoded]
    TopicDecoded --> AIService[apps/ai-service]
    TopicDecoded --> RedisPubSub[Redis: flight_positions]
    AIService -- Anomaly Detected --> TopicAnomalies[Topic: telemetry.anomalies]
    TopicAnomalies --> Notification[apps/notification-service]
    RedisPubSub --> WebSocket[apps/websocket-gateway]
    WebSocket --> ClientBrowser[Frontend Browser]
```

---

## 2. Event Schemas

### A. Raw Telemetry Event (`telemetry.raw`)
Pushed by sensors/receivers.
```json
{
  "sensor_id": "receiver-jfk-01",
  "raw_frame": "8D40621D58C382D690C8E3",
  "timestamp": "2026-06-26T09:00:00.123456Z"
}
```

### B. Decoded Position Event (`telemetry.decoded`)
Emitted by `apps/stream-processor` after Compact Position Reporting (CPR) decoding.
```json
{
  "icao24": "3c6622",
  "callsign": "DLH123",
  "latitude": 40.6397,
  "longitude": -73.7789,
  "altitude": 32000,
  "heading": 85.5,
  "ground_speed": 450,
  "vertical_speed": 0,
  "squawk": "1200",
  "timestamp": "2026-06-26T09:00:01.002135Z"
}
```

### C. Anomaly Flagged Event (`telemetry.anomalies`)
Emitted by `apps/ai-service` when telemetry violates physics or GPS patterns.
```json
{
  "anomaly_id": "anom-9872134",
  "flight_callsign": "UAE201",
  "icao24": "8960c8",
  "anomaly_type": "GPS Spoofing",
  "severity": "high",
  "description": "GPS coordinates shifted 210 nm in under 3 seconds near flight corridor.",
  "telemetry_snapshot": {
    "prev_coords": [25.2532, 55.3658],
    "curr_coords": [28.1254, 57.0125]
  },
  "timestamp": "2026-06-26T09:00:02.145890Z"
}
```

### D. Alert Event (`telemetry.alerts`)
Emitted by `apps/notification-service` to target channels.
```json
{
  "alert_id": "alert-00234",
  "channel": "slack",
  "payload": {
    "text": "CRITICAL ANOMALY: GPS Spoofing flagged on flight UAE201 near Dubai Airspace."
  },
  "status": "sent",
  "timestamp": "2026-06-26T09:00:02.890123Z"
}
```
