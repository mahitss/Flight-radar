"use client";

import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { 
  Play, 
  Pause, 
  FastForward, 
  RotateCcw, 
  Filter, 
  Info,
  Clock,
  ShieldAlert,
  Search,
  CloudRain,
  Activity,
  ChevronLeft,
  ChevronRight,
  Plane
} from "lucide-react";
import { useFlightStore, FlightData } from "@/store/useFlightStore";
import { apiUrl } from "@/lib/api";

export default function AviationMap() {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  
  // Trackers
  const markersRef = useRef<{ [icao24: string]: L.Marker }>({});
  const weatherLayersRef = useRef<L.Rectangle[]>([]);
  const trailPolylineRef = useRef<L.Polyline | null>(null);
  const socketRef = useRef<WebSocket | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);

  // Zustand State hooks
  const {
    flights,
    selectedFlight,
    flightTrail,
    isConnected,
    weatherOverlays,
    showWeather,
    searchQuery,
    airlineFilter,
    altitudeFilter,
    statusFilter,
    isReplaying,
    playbackData,
    playbackIndex,
    playbackSpeed,
    
    setFlights,
    updateFlight,
    setSelectedFlight,
    setFlightTrail,
    setConnected,
    setShowWeather,
    setSearchQuery,
    setAirlineFilter,
    setAltitudeFilter,
    setStatusFilter,
    setIsReplaying,
    setPlaybackData,
    setPlaybackIndex,
    setPlaybackSpeed,
    fetchActiveFlights,
    fetchWeatherOverlays
  } = useFlightStore();

  // Local UI States
  const [showFlightList, setShowFlightList] = useState(true);
  const [scrollTop, setScrollTop] = useState(0);
  const [containerHeight, setContainerHeight] = useState(400);
  
  const listContainerRef = useRef<HTMLDivElement>(null);
  const playbackIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // Initialize Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;

    // Create Leaflet map instance
    const map = L.map(mapContainerRef.current, {
      center: [30.0, 10.0],
      zoom: 3,
      zoomControl: false,
      maxBounds: [[-85, -180], [85, 180]]
    });
    mapRef.current = map;

    // Add CartoDB Dark Matter tile layer
    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
      subdomains: "abcd",
      maxZoom: 19
    }).addTo(map);

    // Zoom buttons position
    L.control.zoom({ position: "bottomright" }).addTo(map);

    // Load initial data
    fetchActiveFlights().then(() => {
      // Trigger initial markers draw
      const currentFlights = useFlightStore.getState().flights;
      Object.values(currentFlights).forEach(f => {
        if (passesFilters(f)) {
          updateMarkerOnMap(f);
        }
      });
    });
    
    fetchWeatherOverlays();
    setupWebSocket();

    return () => {
      teardownConnection();
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, []);

  // Setup WebSocket connection via dedicated port 8001 gateway
  const websocketUrl = process.env.NEXT_PUBLIC_WEBSOCKET_URL || "ws://localhost:8001/ws/positions";
  const sseUrl = process.env.NEXT_PUBLIC_SSE_URL || "http://localhost:8001/sse/positions";
  const reconnectAttempts = useRef(0);
  const reconnectTimer = useRef<NodeJS.Timeout | null>(null);

  const backoffDelay = (attempt: number) => {
    const base = Math.min(30000, 500 * Math.pow(2, Math.min(attempt, 6)));
    const jitter = Math.floor(Math.random() * 1000);
    return base + jitter;
  };

  const teardownConnection = () => {
    if (reconnectTimer.current) {
      clearTimeout(reconnectTimer.current);
      reconnectTimer.current = null;
    }
    if (socketRef.current) {
      socketRef.current.close();
      socketRef.current = null;
    }
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
  };

  const handleMessage = (payload: string) => {
    try {
      const msg = JSON.parse(payload);

      if (msg.type === "init") {
        const flightsMap: { [icao24: string]: FlightData } = {};
        msg.data.forEach((f: FlightData) => {
          flightsMap[f.icao24.toUpperCase()] = f;
        });
        setFlights(flightsMap);
        return;
      }

      if (msg.type === "ping") {
        socketRef.current?.send("pong");
        return;
      }

      if (msg.type === "update") {
        const flightUpdate: FlightData = msg.data;
        const icao = flightUpdate.icao24.toUpperCase();
        updateFlight(icao, flightUpdate);
      }
    } catch (e) {
      console.error("Error parsing WebSocket message:", e);
    }
  };

  const maxWebSocketAttempts = 4;

  const scheduleReconnect = (useSSE = false) => {
    if (reconnectTimer.current) {
      clearTimeout(reconnectTimer.current);
      reconnectTimer.current = null;
    }
    reconnectAttempts.current += 1;
    const delay = backoffDelay(reconnectAttempts.current);
    reconnectTimer.current = setTimeout(() => {
      reconnectTimer.current = null;
      if (useSSE || reconnectAttempts.current >= maxWebSocketAttempts) {
        connectSSE();
      } else {
        setupWebSocket();
      }
    }, delay);
  };

  const connectSSE = () => {
    try {
      const eventSource = new EventSource(sseUrl);
      eventSource.onopen = () => {
        setConnected(true);
        reconnectAttempts.current = 0;
      };
      eventSource.onmessage = (event) => {
        handleMessage(event.data);
      };
      eventSource.onerror = () => {
        setConnected(false);
        eventSource.close();
        eventSourceRef.current = null;
        scheduleReconnect(true);
      };
      socketRef.current = null;
      eventSourceRef.current = eventSource;
      return eventSource;
    } catch (error) {
      console.error("Failed to connect SSE fallback:", error);
      setConnected(false);
      scheduleReconnect(true);
      return null;
    }
  };

  const setupWebSocket = () => {
    teardownConnection();

    try {
      const ws = new WebSocket(websocketUrl);
      socketRef.current = ws;

      ws.onopen = () => {
        setConnected(true);
        reconnectAttempts.current = 0;
      };

      ws.onmessage = (event) => {
        handleMessage(event.data);
      };

      ws.onclose = () => {
        setConnected(false);
        scheduleReconnect();
      };

      ws.onerror = () => {
        setConnected(false);
        ws.close();
      };
    } catch (e) {
      console.error("Failed to connect websocket:", e);
      setConnected(false);
      scheduleReconnect();
    }
  };

  // Helper to verify filters match
  const passesFilters = (f: FlightData) => {
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      const matchCallsign = f.callsign.toLowerCase().includes(query);
      const matchIcao = f.icao24.toLowerCase().includes(query);
      if (!matchCallsign && !matchIcao) return false;
    }
    if (airlineFilter !== "ALL" && f.airline_icao !== airlineFilter) {
      return false;
    }
    if (statusFilter !== "ALL" && f.status !== statusFilter) {
      return false;
    }
    if (altitudeFilter !== "ALL") {
      if (altitudeFilter === "LOW" && f.altitude >= 10000) return false;
      if (altitudeFilter === "MID" && (f.altitude < 10000 || f.altitude > 30000)) return false;
      if (altitudeFilter === "HIGH" && f.altitude <= 30000) return false;
    }
    return true;
  };

  // Synchronize Markers on Map based on current flights state and filters
  useEffect(() => {
    const flightList = Object.values(flights);
    
    // Clear dead markers
    Object.keys(markersRef.current).forEach(icao => {
      const match = flightList.find(fl => fl.icao24.toUpperCase() === icao.toUpperCase());
      if (!match || !passesFilters(match)) {
        removeMarkerFromMap(icao);
      }
    });

    // Draw active markers
    flightList.forEach(f => {
      if (passesFilters(f)) {
        updateMarkerOnMap(f);
      }
    });
  }, [flights, airlineFilter, altitudeFilter, statusFilter, searchQuery]);

  // Synchronize Weather layers
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    // Clear old weather shapes
    weatherLayersRef.current.forEach(rect => rect.remove());
    weatherLayersRef.current = [];

    if (showWeather && weatherOverlays.length > 0) {
      weatherOverlays.forEach(overlay => {
        let color = "#10B981"; // green (light)
        let opacity = 0.2;
        
        if (overlay.intensity === "heavy") {
          color = "#EF4444"; // red
          opacity = 0.4;
        } else if (overlay.intensity === "medium") {
          color = "#F59E0B"; // orange
          opacity = 0.3;
        }

        const rect = L.rectangle(overlay.bounds as L.LatLngBoundsExpression, {
          color: color,
          weight: 1,
          fillColor: color,
          fillOpacity: opacity,
          interactive: false
        }).addTo(map);
        
        weatherLayersRef.current.push(rect);
      });
    }
  }, [showWeather, weatherOverlays, flights]);

  // Remove marker
  const removeMarkerFromMap = (icao24: string) => {
    const key = icao24.toUpperCase();
    if (markersRef.current[key]) {
      markersRef.current[key].remove();
      delete markersRef.current[key];
    }
  };

  // Draw aircraft marker
  const updateMarkerOnMap = (f: FlightData) => {
    const map = mapRef.current;
    if (!map) return;

    const key = f.icao24.toUpperCase();

    // Define color class based on status/anomaly
    let colorClass = "text-[#10B981]"; // Normal
    if (f.status === "delayed") colorClass = "text-amber-400";
    if (f.squawk === "7700" || f.status === "anomaly" || f.status === "hijack") colorClass = "text-red-500";

    const icon = L.divIcon({
      html: `
        <div style="transform: rotate(${f.heading}deg); transition: transform 0.3s ease, left 0.3s ease, top 0.3s ease;" class="relative cursor-pointer">
          <svg viewBox="0 0 24 24" class="w-8 h-8 ${colorClass} fill-current drop-shadow-[0_0_8px_currentColor]">
            <path d="M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L14 19v-5.5l8 2.5z"/>
          </svg>
        </div>
      `,
      className: "bg-transparent border-transparent",
      iconSize: [32, 32],
      iconAnchor: [16, 16]
    });

    const latLng = L.latLng(f.latitude, f.longitude);

    if (markersRef.current[key]) {
      markersRef.current[key].setLatLng(latLng);
      markersRef.current[key].setIcon(icon);
    } else {
      const marker = L.marker(latLng, { icon }).addTo(map);
      marker.on("click", () => {
        handleFlightClick(f);
      });
      markersRef.current[key] = marker;
    }
  };

  // Handle click on flight
  const handleFlightClick = async (f: FlightData) => {
    setSelectedFlight(f);
    setIsReplaying(false);
    
    if (mapRef.current) {
      mapRef.current.panTo([f.latitude, f.longitude]);
    }

    try {
      const res = await fetch(apiUrl(`/flights/${f.id}/trail`));
      if (res.ok) {
        const trail = await res.json();
        setFlightTrail(trail);
        drawTrailOnMap(trail);
      }
    } catch (e) {
      console.error("Error fetching flight trail:", e);
    }
  };

  // Draw trail
  const drawTrailOnMap = (trail: any[]) => {
    const map = mapRef.current;
    if (!map) return;

    if (trailPolylineRef.current) {
      trailPolylineRef.current.remove();
    }

    if (trail.length === 0) return;

    const coordinates = trail.map(pt => [pt.latitude, pt.longitude] as [number, number]);
    
    const polyline = L.polyline(coordinates, {
      color: "#00E5FF",
      weight: 3,
      opacity: 0.8,
      dashArray: "4, 6",
      className: "drop-shadow-[0_0_4px_#00E5FF]"
    }).addTo(map);

    trailPolylineRef.current = polyline;
  };

  // Historical replay trigger
  const handleReplayClick = async () => {
    if (!selectedFlight) return;
    setIsReplaying(true);
    setPlaybackIndex(0);

    try {
      const res = await fetch(apiUrl(`/flights/${selectedFlight.id}/playback`));
      if (res.ok) {
        const data = await res.json();
        if (data.length > 0) {
          setPlaybackData(data);
          drawTrailOnMap(data);
        }
      }
    } catch (e) {
      console.error("Error loading playback data:", e);
    }
  };

  // Replay Loop
  useEffect(() => {
    if (!isReplaying || playbackData.length === 0) {
      if (playbackIntervalRef.current) clearInterval(playbackIntervalRef.current);
      return;
    }

    if (playbackIntervalRef.current) clearInterval(playbackIntervalRef.current);

    playbackIntervalRef.current = setInterval(() => {
      setPlaybackIndex(playbackIndex + 1);
    }, 1000 / playbackSpeed);

    return () => {
      if (playbackIntervalRef.current) clearInterval(playbackIntervalRef.current);
    };
  }, [isReplaying, playbackData, playbackSpeed, playbackIndex]);

  // Update marker position on playback index change
  useEffect(() => {
    if (isReplaying && playbackData[playbackIndex] && selectedFlight) {
      const pt = playbackData[playbackIndex];
      const key = selectedFlight.icao24.toUpperCase();
      
      if (markersRef.current[key]) {
        markersRef.current[key].setLatLng([pt.latitude, pt.longitude]);
        const icon = L.divIcon({
          html: `
            <div style="transform: rotate(${pt.heading}deg);" class="relative">
              <svg viewBox="0 0 24 24" class="w-8 h-8 text-[#00E5FF] fill-current drop-shadow-[0_0_8px_#00E5FF]">
                <path d="M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L14 19v-5.5l8 2.5z"/>
              </svg>
            </div>
          `,
          className: "bg-transparent border-transparent",
          iconSize: [32, 32],
          iconAnchor: [16, 16]
        });
        markersRef.current[key].setIcon(icon);
      }
    }
  }, [playbackIndex]);

  // Track height of virtualization list container
  useEffect(() => {
    if (listContainerRef.current) {
      setContainerHeight(listContainerRef.current.clientHeight || 400);
    }
  }, [showFlightList]);

  // Compute filtered flights for the virtualization list
  const filteredFlightsList = Object.values(flights).filter(passesFilters);

  // Virtualization calculations
  const itemHeight = 64; // height of each list row in px
  const totalHeight = filteredFlightsList.length * itemHeight;
  const visibleCount = Math.ceil(containerHeight / itemHeight);
  const startIndex = Math.floor(scrollTop / itemHeight);
  const endIndex = Math.min(filteredFlightsList.length, startIndex + visibleCount + 2); // Buffer of 2 items
  
  const visibleFlights = filteredFlightsList.slice(startIndex, endIndex);

  return (
    <div className="flex-1 flex h-screen relative overflow-hidden bg-[#0A0D14]">
      
      {/* Search & Filters Overlay Card (Top Left) */}
      <div className="absolute top-6 left-6 z-[1000] w-80 glass-panel p-5 rounded-2xl shadow-2xl space-y-4">
        {/* Connection status indicator */}
        <div className="flex items-center justify-between border-b border-slate-900 pb-2">
          <span className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold flex items-center">
            <Activity className="h-3 w-3 mr-1 text-[#00E5FF]" /> Live Feed
          </span>
          <span className="flex items-center space-x-1.5">
            <span className={`h-2 w-2 rounded-full ${isConnected ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
            <span className="text-[9px] font-mono text-slate-400">{isConnected ? 'STREAMING' : 'OFFLINE'}</span>
          </span>
        </div>

        {/* Search */}
        <div className="relative">
          <input
            type="text"
            placeholder="Search by Callsign / ICAO..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-slate-900/90 border border-slate-800 rounded-xl py-2.5 pl-10 pr-4 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-[#00E5FF] focus:ring-1 focus:ring-[#00E5FF]"
          />
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-3.5" />
        </div>

        {/* Dropdowns */}
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1">
            <label className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold">Airline</label>
            <select
              value={airlineFilter}
              onChange={(e) => setAirlineFilter(e.target.value)}
              className="w-full bg-slate-900 border border-slate-800 rounded-lg p-2 text-xs text-slate-300"
            >
              <option value="ALL">All Carriers</option>
              <option value="UAE">Emirates</option>
              <option value="DAL">Delta Air Lines</option>
              <option value="BAW">British Airways</option>
              <option value="SIA">Singapore Airlines</option>
              <option value="ANA">All Nippon</option>
              <option value="QFA">Qantas</option>
            </select>
          </div>
          
          <div className="space-y-1">
            <label className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold">Altitude</label>
            <select
              value={altitudeFilter}
              onChange={(e) => setAltitudeFilter(e.target.value)}
              className="w-full bg-slate-900 border border-slate-800 rounded-lg p-2 text-xs text-slate-300"
            >
              <option value="ALL">All Altitudes</option>
              <option value="LOW">Low (&lt; 10k ft)</option>
              <option value="MID">Cruise (10k-30k)</option>
              <option value="HIGH">High cruise (&gt; 30k)</option>
            </select>
          </div>
        </div>

        {/* Toggle Weather radar */}
        <div className="flex items-center justify-between border-t border-slate-900 pt-3">
          <span className="text-xs text-slate-400 flex items-center font-medium">
            <CloudRain className="h-4 w-4 mr-2 text-[#00E5FF]" /> Weather Radar Overlay
          </span>
          <button
            onClick={() => setShowWeather(!showWeather)}
            className={`w-10 h-5.5 rounded-full p-0.5 transition-colors duration-300 focus:outline-none ${
              showWeather ? "bg-[#00E5FF]" : "bg-slate-800"
            }`}
          >
            <div className={`h-4.5 w-4.5 rounded-full bg-white transition-transform duration-300 ${
              showWeather ? "translate-x-4.5" : "translate-x-0"
            }`} />
          </button>
        </div>
      </div>

      {/* Virtualized Flight List Panel (Left Side Overlay - Slides Out) */}
      <div className={`absolute top-64 left-6 z-[1000] w-80 glass-panel flex flex-col transition-all duration-300 shadow-2xl rounded-2xl ${
        showFlightList ? "h-[calc(100vh-18rem)] opacity-100" : "h-12 opacity-90 overflow-hidden"
      }`}>
        <button 
          onClick={() => setShowFlightList(!showFlightList)}
          className="p-3.5 border-b border-slate-900 flex justify-between items-center text-xs font-bold text-slate-300 focus:outline-none bg-slate-950/20"
        >
          <span className="flex items-center">
            <Plane className="h-4 w-4 mr-2 text-[#00E5FF] rotate-45" /> Active Tracks ({filteredFlightsList.length})
          </span>
          {showFlightList ? <ChevronRight className="h-4 w-4 rotate-90" /> : <ChevronRight className="h-4 w-4" />}
        </button>

        {showFlightList && (
          <div 
            ref={listContainerRef}
            onScroll={(e) => setScrollTop((e.target as HTMLDivElement).scrollTop)}
            className="flex-1 overflow-y-auto relative p-2"
          >
            <div style={{ height: `${totalHeight}px`, width: "100%", position: "relative" }}>
              {visibleFlights.map((f, idx) => {
                const globalIndex = startIndex + idx;
                const topOffset = globalIndex * itemHeight;
                const isSelected = selectedFlight?.icao24 === f.icao24;
                
                let textClass = "text-emerald-400";
                if (f.status === "delayed") textClass = "text-amber-400";
                if (f.squawk === "7700" || f.status === "anomaly") textClass = "text-red-500 animate-pulse";

                return (
                  <div
                    key={f.icao24}
                    onClick={() => handleFlightClick(f)}
                    style={{ 
                      position: "absolute", 
                      top: `${topOffset}px`, 
                      left: 0, 
                      right: 0, 
                      height: `${itemHeight - 4}px` 
                    }}
                    className={`flex items-center justify-between p-3 rounded-xl border cursor-pointer transition-all duration-200 ${
                      isSelected 
                        ? "bg-[#00E5FF]/10 border-[#00E5FF]/40 text-white" 
                        : "bg-slate-900/60 border-slate-800/80 hover:bg-slate-800/50 text-slate-300"
                    }`}
                  >
                    <div>
                      <div className="flex items-center space-x-1.5">
                        <span className="text-sm font-bold tracking-wide">{f.callsign}</span>
                        <span className="text-[9px] font-mono text-slate-500">({f.icao24.toUpperCase()})</span>
                      </div>
                      <div className="text-[10px] text-slate-400 mt-0.5">
                        {f.origin_icao} ➔ {f.destination_icao}
                      </div>
                    </div>
                    
                    <div className="text-right">
                      <div className={`text-[10px] font-bold ${textClass}`}>
                        {f.altitude.toLocaleString()} FT
                      </div>
                      <div className="text-[9px] text-slate-500 mt-0.5">
                        {f.ground_speed} KT | {f.heading}°
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* Map Element Container */}
      <div ref={mapContainerRef} className="flex-1 h-full w-full z-10" />

      {/* Sidebar Details Panel (Right Side) */}
      {selectedFlight && (
        <div className="w-96 bg-slate-950/90 border-l border-slate-800/80 z-[1000] flex flex-col h-full shadow-2xl backdrop-blur-md">
          {/* Header */}
          <div className="p-6 border-b border-slate-900 flex justify-between items-start">
            <div>
              <span className="text-[10px] font-mono tracking-widest bg-slate-900 px-2 py-0.5 rounded text-slate-400">
                ICAO24: {selectedFlight.icao24.toUpperCase()}
              </span>
              <h3 className="text-2xl font-black text-white mt-1">{selectedFlight.callsign}</h3>
              <p className="text-xs text-slate-400">{selectedFlight.airline_icao} Operations</p>
            </div>
            <button 
              onClick={() => {
                setSelectedFlight(null);
                if (trailPolylineRef.current) trailPolylineRef.current.remove();
              }}
              className="text-slate-500 hover:text-slate-100 text-xs p-1"
            >
              ✕
            </button>
          </div>

          {/* Details Content Scroll Area */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            
            {/* Origin & Destination board */}
            <div className="flex justify-between items-center bg-slate-900/50 p-4 rounded-xl border border-slate-900 text-center">
              <div>
                <p className="text-2xl font-bold text-white tracking-wider">{selectedFlight.origin_icao}</p>
                <p className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold mt-1">Origin</p>
              </div>
              <div className="flex-1 flex flex-col items-center px-4">
                <div className="w-full border-t border-slate-700/80 border-dashed relative">
                  <Plane className="h-4 w-4 text-[#00E5FF] absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 rotate-90" />
                </div>
              </div>
              <div>
                <p className="text-2xl font-bold text-white tracking-wider">{selectedFlight.destination_icao}</p>
                <p className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold mt-1">Dest</p>
              </div>
            </div>

            {/* Live Telemetry Attributes Grid */}
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-slate-900/30 p-3.5 rounded-xl border border-slate-900/60">
                <p className="text-[9px] text-slate-500 uppercase tracking-widest font-bold">Altitude</p>
                <p className="text-base font-bold text-slate-200 mt-1">{selectedFlight.altitude.toLocaleString()} ft</p>
              </div>
              <div className="bg-slate-900/30 p-3.5 rounded-xl border border-slate-900/60">
                <p className="text-[9px] text-slate-500 uppercase tracking-widest font-bold">Ground Speed</p>
                <p className="text-base font-bold text-slate-200 mt-1">{selectedFlight.ground_speed} kts</p>
              </div>
              <div className="bg-slate-900/30 p-3.5 rounded-xl border border-slate-900/60">
                <p className="text-[9px] text-slate-500 uppercase tracking-widest font-bold">Heading</p>
                <p className="text-base font-bold text-slate-200 mt-1">{selectedFlight.heading}°</p>
              </div>
              <div className="bg-slate-900/30 p-3.5 rounded-xl border border-slate-900/60">
                <p className="text-[9px] text-slate-500 uppercase tracking-widest font-bold">Vertical Speed</p>
                <p className="text-base font-bold text-slate-200 mt-1">
                  {selectedFlight.vertical_speed > 0 ? "+" : ""}{selectedFlight.vertical_speed} fpm
                </p>
              </div>
              <div className="bg-slate-900/30 p-3.5 rounded-xl border border-slate-900/60">
                <p className="text-[9px] text-slate-500 uppercase tracking-widest font-bold">Squawk</p>
                <p className="text-base font-bold text-slate-200 mt-1">{selectedFlight.squawk}</p>
              </div>
              <div className="bg-slate-900/30 p-3.5 rounded-xl border border-slate-900/60">
                <p className="text-[9px] text-slate-500 uppercase tracking-widest font-bold">Status</p>
                <p className={`text-base font-bold mt-1 uppercase ${
                  selectedFlight.status === "delayed" ? "text-amber-400" : "text-emerald-400"
                }`}>
                  {selectedFlight.status}
                </p>
              </div>
            </div>

            {/* Playback Controls widget */}
            <div className="border-t border-slate-900 pt-6">
              <h4 className="text-sm font-semibold text-slate-300 flex items-center mb-4">
                <Clock className="h-4 w-4 mr-2 text-[#00E5FF]" /> Historical Playback Controller
              </h4>
              
              {!isReplaying ? (
                <button
                  onClick={handleReplayClick}
                  className="w-full bg-[#00E5FF]/10 text-[#00E5FF] hover:bg-[#00E5FF]/20 border border-[#00E5FF]/20 font-bold text-xs py-3 rounded-xl transition-all duration-300"
                >
                  Load Historic Replay
                </button>
              ) : (
                <div className="space-y-4">
                  {/* Slider Progress bar */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-[10px] text-slate-500 font-mono">
                      <span>Start Point</span>
                      <span>Index: {playbackIndex} / {playbackData.length - 1}</span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={playbackData.length - 1}
                      value={playbackIndex}
                      onChange={(e) => setPlaybackIndex(parseInt(e.target.value))}
                      className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-[#00E5FF]"
                    />
                  </div>

                  {/* Playback action buttons */}
                  <div className="flex items-center justify-between">
                    <button
                      onClick={() => setIsReplaying(false)}
                      className="p-2.5 bg-slate-900 rounded-lg border border-slate-800 hover:text-slate-100 text-slate-400"
                      title="Stop Replay"
                    >
                      <RotateCcw className="h-4 w-4" />
                    </button>
                    
                    <button
                      onClick={() => setIsReplaying(true)}
                      className="p-2.5 bg-[#00E5FF]/10 border border-[#00E5FF]/20 rounded-lg text-[#00E5FF]"
                      title="Resume"
                    >
                      <Play className="h-4 w-4" />
                    </button>

                    <div className="flex items-center space-x-1.5">
                      <FastForward className="h-3.5 w-3.5 text-slate-500" />
                      <select
                        value={playbackSpeed}
                        onChange={(e) => setPlaybackSpeed(parseInt(e.target.value))}
                        className="bg-slate-900 border border-slate-800 rounded p-1.5 text-[10px] text-slate-300 font-mono"
                      >
                        <option value={1}>1x Speed</option>
                        <option value={3}>3x Speed</option>
                        <option value={5}>5x Speed</option>
                      </select>
                    </div>
                  </div>
                </div>
              )}
            </div>

          </div>
        </div>
      )}

    </div>
  );
}
