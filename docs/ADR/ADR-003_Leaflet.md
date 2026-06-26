# ADR-003: Choosing Leaflet Map Engine for UI Visualization

## Status
Accepted

## Context
SkylineIQ visualizes thousands of active aircraft markers simultaneously on a dark global map. We need smooth, low-latency client-side panning, marker rotation, and historical flight route trails.

## Problem
Mapbox GL JS provides vector tiling and 3D rendering but is heavy and carries commercial pricing policies. We require an open-source, highly customizable map library.

## Alternatives
1. **Mapbox GL JS**: High performance, but commercial API keys and licensing limits use in self-hosted enterprise layouts.
2. **Google Maps API**: Expensive billing and lack of dark tile custom layers customization.
3. **Leaflet JS**: Lightweight (38KB), open-source, and supports canvas markers rendering.

## Decision
We select **Leaflet** using CartoDB Dark Matter tile layers. It provides a lightweight API footprint and allows custom rotated plane symbols.

## Consequences
- Open-source, zero runtime licensing cost.
- Handled 10,000+ plane canvas marker positions cleanly by recycling leaflet markers and avoiding WebGL context crashes.
- Custom vector paths render routes without performance lag.
