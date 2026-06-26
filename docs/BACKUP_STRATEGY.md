# Backup Strategy & Data Retention Policy

SkylineIQ aggregates high-volume time-series telemetry (TimescaleDB) along with operational configurations (PostgreSQL) and cache indices (Elasticsearch/Redis). This document specifies backup schedules, retention policies, and restoration processes.

---

## 1. Backups Schedule

| Target Data | Type | Tool | Interval | Destination |
| :--- | :--- | :--- | :--- | :--- |
| **Relational Data** (Users, Auth, Config) | Logical Dump | `pg_dump` | Daily at 01:00 UTC | AWS S3 (`s3://skylineiq-backups/relational/`) |
| **Telemetry Hypertables** (Flight paths, speed logs) | Continuous Archiving | Timescale WAL-G | Continuous WAL stream | AWS S3 Glacier (`s3://skylineiq-backups/telemetry/`) |
| **ML Training Datasets** | File Sync | `rclone` | Weekly | AWS S3 (`s3://skylineiq-backups/ml-data/`) |

---

## 2. Retention Policy

To manage storage expenses and optimize query performance, the database follows a strict tiering protocol:

* **Hot Storage** (TimescaleDB Hypertables - CPU/RAM optimized): 
  - Kept inside active database for **30 days**.
  - High-frequency queries (CPR paths, speed analytics) are processed directly on this tier.
* **Warm Storage** (Compressed Hypertable Chunks):
  - Data older than 30 days is automatically compressed using TimescaleDB chunk compression (up to 90% space reduction).
  - Kept for **180 days**.
* **Cold Storage** (Archive Tier):
  - Data older than 180 days is exported to CSV/Parquet files and moved to S3 Glacier.
  - Purged from active Postgres instance.

---

## 3. Restoration Procedure

### A. Restore Logical Configuration Dump
1. Download database snapshot from S3:
   ```bash
   aws s3 cp s3://skylineiq-backups/relational/db_snapshot_latest.sql .
   ```
2. Re-create schema and load configurations:
   ```bash
   psql -h localhost -U postgres -d skylineiq -f db_snapshot_latest.sql
   ```

### B. Restore Time-Series Telemetry
1. Initialize WAL-G target restore:
   ```bash
   wal-g backup-fetch /var/lib/postgresql/data LATEST
   ```
2. Restart Postgres and let it catch up via WAL replay logs.
