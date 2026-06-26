# ADR-002: Choosing TimescaleDB for Telemetry Datastore

## Status
Accepted

## Context
SkylineIQ processes millions of flight telemetry records daily. Traditional relational databases (like standard PostgreSQL or MySQL) suffer from write performance degradation as index trees grow. NoSQL solutions (like MongoDB or Cassandra) lack native SQL queries and join interfaces for airport and airline metadata tables.

## Problem
We need high-frequency writes (telemetry updates every 1-3 seconds per flight) and low-latency timeseries calculations (e.g. continuous hourly airport traffic trends) while maintaining complete SQL capabilities.

## Alternatives
1. **Standard PostgreSQL**: Suffers index bloat and insert performance drop beyond 50M records.
2. **InfluxDB / NoSQL Timeseries**: Lack of SQL support makes relational joins with flight schedules complex.
3. **TimescaleDB**: PostgreSQL extension optimizing SQL for time-series data using hypertables.

## Decision
We select **TimescaleDB**. It automatically partitions data into time-based chunks (hypertables) and supports auto-compression, continuous aggregations, and drop-chunk retention policies.

## Consequences
- Insert rates remain flat regardless of database size.
- Query performance for hourly aggregates is accelerated by 10x using materialized continuous aggregates.
- Storage overhead is reduced by up to 90% using TimescaleDB chunk compression.
