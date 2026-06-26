# SkylineIQ Operations & Systems Management Handbook

This handbook provides documentation for platform operations, disaster recovery, event logs, threat models, performance tuning, and the system roadmap.

---

## Section 1: Future Product Roadmap (ROADMAP.md)
*   **Q3 2026**: High-frequency ADS-B transponder streaming ingestion (100,000+ coordinates/sec).
*   **Q4 2026**: ML dynamic flight trajectory path matching (detecting deviations).
*   **Q1 2027**: Interactive historical flight replay scrubbing.
*   **Q2 2027**: Multi-region EKS deployment with global active-active Postgres failover.

---

## Section 2: System Event Log Schema (EVENTS.md)
Decoupled microservices communicate using Kafka/Redis events. The standard payload structures are:

### Telemetry Update Event (`flight.positions`)
```json
{
  "icao24": "3C66A1",
  "callsign": "UAE201",
  "latitude": 40.6413,
  "longitude": -73.7781,
  "altitude": 35000.0,
  "heading": 180.0,
  "ground_speed": 450.0,
  "timestamp": "2026-06-26T14:04:45Z"
}
```

### Anomaly Incident Alert Event (`flight.alerts`)
```json
{
  "flight_id": 15,
  "flight_callsign": "DAL108",
  "anomaly_type": "GPS Spoofing",
  "description": "Aircraft coordinate jumped 210nm in 3 seconds.",
  "severity": "high",
  "timestamp": "2026-06-26T14:04:45Z"
}
```

---

## Section 3: Observability & Incident Runbook (OBSERVABILITY.md & RUNBOOK.md)

### Key Metrics to Monitor
1.  **WebSocket Client Count**: Track via Grafana (`websocket_connections_active`).
2.  **Telemetry Insertion Latency**: Average latency should remain under 20ms.
3.  **AI Inference scoring speed**: Average response from `/predict-delay` should remain under 50ms.

### Incident Recovery: Database Connection Drops
*   **Symptom**: REST endpoints return `503 Service Unavailable` with liveness probe failures.
*   **Diagnostic**: Run `kubectl logs deployment/skylineiq-backend`. Check for `sqlalchemy.exc.OperationalError`.
*   **Resolution**: 
    1. Confirm PostgreSQL RDS is online and reachable from EKS node groups.
    2. Check Kubernetes secret environment mappings.
    3. If RDS has failed, force fallback local SQLite seeding:
       ```bash
       kubectl rollout restart deployment/skylineiq-backend
       ```

---

## Section 4: Disaster Recovery & Backup Strategy (DISASTER_RECOVERY.md & BACKUP_STRATEGY.md)

### Database Backups
- **TimescaleDB Backups**: Auto-enabled AWS RDS daily snapshots with a 7-day retention period.
- **Point-in-Time Recovery (PITR)**: Enabled transactions journaling, allowing recovery to any specific second.

### Failover Recovery Goals
*   **RTO (Recovery Time Objective)**: < 10 Minutes.
*   **RPO (Recovery Point Objective)**: < 5 Minutes.
*   **Procedure**: In the event of primary region AWS outage, Route53 DNS policies auto-route clients to secondary standby region clusters, pulling snapshot backups from replicated S3 buckets.

---

## Section 5: Performance Optimization Guidelines (PERFORMANCE.md)
1.  **TimescaleDB Chunk Alinement**: Keep telemetry table chunk interval to 24 Hours. Keeps total indices sizes small enough to fit within CPU L2 cache memory limits.
2.  **Redis Cache TTL**: Ensure `flight_active` variables expire within 5 minutes.
3.  **Next.js Virtualization**: Sidebar list virtualized rows render only when inside the viewing window.

---

## Section 6: Security Threat Model (THREAT_MODEL.md)
*   **Threat**: GPS Spoofing Ingestion.
    - *Mitigation*: The `anomaly_detector.py` checks coordinate jumps against aircraft maximum physical speed limits (e.g. flagging jumps implying speeds > 1,200 knots).
*   **Threat**: API DDoS.
    - *Mitigation*: Rate Limiting Middleware blocks IPs exceeding 60 requests/minute.

---

## Section 7: Platform Changelog (CHANGELOG.md)
-   `v1.0.0`: Initial release of SkylineIQ. REST endpoints, Leaflet map tracking.
-   `v1.1.0`: WebSocket port 8001 extraction, rate limits, JWT auth, and pytest suite.
-   `v2.0.0` (Current): MNC transformation. Decoupled AI microservice, notification workers, METAR parsers, Zustand store states, list virtualization, Makefiles, and Terraform IaC templates.
