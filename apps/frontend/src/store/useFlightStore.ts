import { create } from "zustand";
import { API_BASE_URL } from "@/lib/api";

export interface FlightData {
  id: number;
  icao24: string;
  callsign: string;
  airline_icao: string;
  origin_icao: string;
  destination_icao: string;
  latitude: number;
  longitude: number;
  altitude: number;
  heading: number;
  ground_speed: number;
  vertical_speed: number;
  squawk: string;
  timestamp: string;
  status: string;
}

export interface WeatherOverlay {
  id: number;
  bounds: [[number, number], [number, number]];
  intensity: "heavy" | "medium" | "light";
  precipitation: string;
  dbz_level: number;
}

interface FlightStoreState {
  flights: { [icao24: string]: FlightData };
  selectedFlight: FlightData | null;
  flightTrail: [number, number][];
  isConnected: boolean;
  weatherOverlays: WeatherOverlay[];
  showWeather: boolean;
  
  // Search & Filters
  searchQuery: string;
  airlineFilter: string;
  altitudeFilter: string;
  statusFilter: string;
  
  // Playback / Replay States
  isReplaying: boolean;
  playbackData: any[];
  playbackIndex: number;
  playbackSpeed: number;

  // Actions
  setFlights: (flights: { [icao24: string]: FlightData }) => void;
  updateFlight: (icao24: string, data: Partial<FlightData>) => void;
  setSelectedFlight: (flight: FlightData | null) => void;
  setFlightTrail: (trail: [number, number][]) => void;
  setConnected: (connected: boolean) => void;
  setShowWeather: (show: boolean) => void;
  setSearchQuery: (query: string) => void;
  setAirlineFilter: (filter: string) => void;
  setAltitudeFilter: (filter: string) => void;
  setStatusFilter: (filter: string) => void;
  
  // Replay Actions
  setIsReplaying: (replaying: boolean) => void;
  setPlaybackData: (data: any[]) => void;
  setPlaybackIndex: (index: number) => void;
  setPlaybackSpeed: (speed: number) => void;

  // Async Thunks
  fetchActiveFlights: () => Promise<void>;
  fetchWeatherOverlays: () => Promise<void>;
}

const BACKEND_API = API_BASE_URL;

export const useFlightStore = create<FlightStoreState>((set, get) => ({
  flights: {},
  selectedFlight: null,
  flightTrail: [],
  isConnected: false,
  weatherOverlays: [],
  showWeather: false,
  
  searchQuery: "",
  airlineFilter: "ALL",
  altitudeFilter: "ALL",
  statusFilter: "ALL",
  
  isReplaying: false,
  playbackData: [],
  playbackIndex: 0,
  playbackSpeed: 1,

  setFlights: (flights) => set({ flights }),
  updateFlight: (icao24, data) => 
    set((state) => {
      const current = state.flights[icao24];
      if (!current) return {};
      const updated = { ...current, ...data };
      
      // Update selected flight details in real time if it matches the current update ICAO
      const selectedUpdate = state.selectedFlight?.icao24 === icao24 ? updated : state.selectedFlight;
      
      return {
        flights: { ...state.flights, [icao24]: updated },
        selectedFlight: selectedUpdate
      };
    }),
  setSelectedFlight: (flight) => {
    set({ selectedFlight: flight, flightTrail: [] });
  },
  setFlightTrail: (flightTrail) => set({ flightTrail }),
  setConnected: (isConnected) => set({ isConnected }),
  setShowWeather: (showWeather) => set({ showWeather }),
  setSearchQuery: (searchQuery) => set({ searchQuery }),
  setAirlineFilter: (airlineFilter) => set({ airlineFilter }),
  setAltitudeFilter: (altitudeFilter) => set({ altitudeFilter }),
  setStatusFilter: (statusFilter) => set({ statusFilter }),

  setIsReplaying: (isReplaying) => set({ isReplaying }),
  setPlaybackData: (playbackData) => set({ playbackData }),
  setPlaybackIndex: (playbackIndex) => set({ playbackIndex }),
  setPlaybackSpeed: (playbackSpeed) => set({ playbackSpeed }),

  fetchActiveFlights: async () => {
    try {
      const res = await fetch(`${BACKEND_API}/flights/active`);
      if (res.ok) {
        const list: FlightData[] = await res.json();
        const map: { [icao24: string]: FlightData } = {};
        list.forEach((f) => {
          if (f.icao24) {
            map[f.icao24.toUpperCase()] = f;
          }
        });
        set({ flights: map });
      }
    } catch (e) {
      console.warn("Failed to load active flights from API. Falling back to local cache states.", e);
    }
  },

  fetchWeatherOverlays: async () => {
    try {
      const res = await fetch(`${BACKEND_API}/weather/overlays`);
      if (res.ok) {
        const overlays = await res.json();
        set({ weatherOverlays: overlays });
      }
    } catch (e) {
      console.warn("Failed to load weather overlays.", e);
    }
  }
}));
