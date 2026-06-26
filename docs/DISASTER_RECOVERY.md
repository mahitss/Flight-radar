# Disaster Recovery (DR) Plan

This plan defines recovery actions to minimize downtime and prevent data loss in the event of active region failures, cluster compromise, or primary database corruption.

---

## 1. RPO & RTO Objectives

* **Recovery Point Objective (RPO)**:
  - Relational Configuration: **1 hour** (max data loss window).
  - Telemetry Logs: **5 minutes** (replayable from Redpanda offset logs).
* **Recovery Time Objective (RTO)**:
  - Critical Airspace Tracking services: **15 minutes** failover target.
  - Historical analytics dashboards: **2 hours**.

---

## 2. Multi-Region Active-Standby Failover

SkylineIQ runs primary services in AWS region `us-east-1` (Primary Cluster) with a backup replication cluster configured in `us-west-2` (Standby Cluster).

```mermaid
graph TD
    User([Browser Client]) --> Route53[AWS Route 53 DNS]
    Route53 -- Primary: Active --> Region1[us-east-1 Cluster]
    Route53 -- Standby: Passive --> Region2[us-west-2 Cluster]
    Region1 -- Telemetry Database Replication --> Region2
```

### Failover Trigger Process (Region Outage)
In the event that AWS `us-east-1` suffers an outage:
1. **Health Check Failure**: Route 53 latency and HTTPS probes fail for `us-east-1`.
2. **DNS Routing Shift**: Route 53 automatically updates DNS records to resolve to the public load balancer in `us-west-2`.
3. **Database Promotion**: SRE executes database failover script promoting the read-replica in `us-west-2` to primary read-write node:
   ```bash
   touch /var/lib/postgresql/data/trigger_file
   ```
4. **Replay Streams**: Stream processors in `us-west-2` connect to Redpanda offsets matching the last processed event stamp.
5. **Session Re-handshake**: Connected client web sockets automatically retry and establish persistent channels with gateway endpoints in the standby region.
