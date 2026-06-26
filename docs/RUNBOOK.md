# Operations Runbook: Service Triage & Incident Response

This runbook defines recovery procedures for common alerts, scaling issues, and database degradation incidents on the SkylineIQ production cluster.

---

## Incident 1: WebSocket Connection Saturation
* **Alert Trigger**: `active_websocket_connections > 50000` per gateway instance or Memory utilization exceeds 85%.
* **Symptom**: New users experience slow loading maps or connection handshake timeouts.
* **Triage**:
  1. Inspect the gateway CPU/RAM profile:
     ```bash
     kubectl top pods -n skylineiq -l app=websocket-gateway
     ```
  2. Scale the replication deployment to handle socket distribution load:
     ```bash
     kubectl scale deployment websocket-gateway -n skylineiq --replicas=8
     ```
  3. Verify Redis connection pooling isn't bottlenecked by inspecting `redis_connected_clients`.

---

## Incident 2: Telemetry Ingest Backlog / Kafka Lag
* **Alert Trigger**: Redpanda consumer group `stream-processor-group` lag exceeds 50,000 offsets.
* **Symptom**: Real-time airplane icons on the frontend map update with delay (latency >5 seconds).
* **Triage**:
  1. Check CPU load of the stream parser:
     ```bash
     kubectl logs -n skylineiq -l app=stream-processor --tail=100
     ```
  2. Scale the parser consumer replicas to parallelize topic partition read:
     ```bash
     kubectl scale deployment stream-processor -n skylineiq --replicas=6
     ```
  3. Ensure Redis cache is responding under 2ms to prevent lookup bottlenecks.

---

## Incident 3: GPS Anomaly Detector Crash Loop
* **Alert Trigger**: `ai-service` container restart rate >5 times in 10 minutes.
* **Symptom**: Flights are displayed but safety anomaly flags do not trigger.
* **Triage**:
  1. Inspect crash log output:
     ```bash
     kubectl logs -n skylineiq -l app=ai-service --previous
     ```
  2. If crash is due to `OutOfMemoryError`, temporarily modify resource limits inside Helm `values.yaml`:
     ```yaml
     resources:
       limits:
         memory: 2Gi
         cpu: 1000m
     ```
  3. Force apply model update configurations:
     ```bash
     helm upgrade skylineiq ./infrastructure/helm --set ai.resources.limits.memory=2Gi
     ```
