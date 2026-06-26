"use client";

import { useState, useEffect } from "react";
import { 
  Building2, 
  ArrowUpRight, 
  ArrowDownLeft, 
  Clock, 
  AlertTriangle, 
  Activity,
  Calendar,
  Compass,
  Wind
} from "lucide-react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from "recharts";

const API_BASE_URL = "http://localhost:8000/api/v1";

const AIRPORT_HUBS = [
  { icao: "KJFK", name: "JFK - New York", city: "New York", country: "United States" },
  { icao: "EGLL", name: "LHR - London", city: "London", country: "United Kingdom" },
  { icao: "OMDB", name: "DXB - Dubai", city: "Dubai", country: "United Arab Emirates" },
  { icao: "WSSS", name: "SIN - Singapore", city: "Singapore", country: "Singapore" },
  { icao: "RJTT", name: "HND - Tokyo", city: "Tokyo", country: "Japan" },
  { icao: "LFPG", name: "CDG - Paris", city: "Paris", country: "France" },
  { icao: "YSSY", name: "SYD - Sydney", city: "Sydney", country: "Australia" }
];

export default function AirportsDashboard() {
  const [selectedHub, setSelectedHub] = useState("KJFK");
  const [status, setStatus] = useState<any>({
    icao: "KJFK",
    name: "John F. Kennedy International Airport",
    active_arrivals: 2,
    active_departures: 3,
    delayed_count: 1,
    congestion_score: 45.0,
    runway_utilization: 60.0
  });

  const [flightBoard, setFlightBoard] = useState<any[]>([]);
  const [operationsHistory, setOperationsHistory] = useState<any[]>([]);
  const [weather, setWeather] = useState<any>({
    raw: "KJFK 261230Z 24012KT 10SM FEW030 BKN100 24/18 A2992",
    parsed: true,
    wind: { speed_kts: 12, direction: 240 },
    altimeter_in_hg: 29.92
  });

  useEffect(() => {
    async function fetchAirportStatus() {
      try {
        const res = await fetch(`${API_BASE_URL}/airports/${selectedHub}/status`);
        if (res.ok) {
          const data = await res.json();
          setStatus(data);
        }
      } catch (e) {
        console.warn("Backend status not available, using offline seeds.");
        const baseOffset = selectedHub.charCodeAt(1) * 3;
        setStatus({
          icao: selectedHub,
          name: AIRPORT_HUBS.find(h => h.icao === selectedHub)?.name || "International Airport",
          active_arrivals: (baseOffset % 4) + 1,
          active_departures: (baseOffset % 3) + 2,
          delayed_count: baseOffset % 2,
          congestion_score: (baseOffset % 60) + 25,
          runway_utilization: (baseOffset % 50) + 40
        });
      }
    }

    async function fetchAirportFlights() {
      try {
        const res = await fetch(`${API_BASE_URL}/airports/${selectedHub}/flights`);
        if (res.ok) {
          const data = await res.json();
          setFlightBoard(data);
        }
      } catch (e) {
        console.warn("Backend flights not available, using offline generation.");
        const carriers = ["UAE", "DAL", "BAW", "SIA", "ANA", "QFA"];
        const aircrafts = ["B77W", "A359", "B789", "A388"];
        const statuses = ["Scheduled", "Delayed", "Active", "Landed"];
        const board = Array.from({ length: 6 }, (_, idx) => {
          const isDep = idx % 2 === 0;
          const otherApt = AIRPORT_HUBS.filter(h => h.icao !== selectedHub)[idx % (AIRPORT_HUBS.length - 1)].icao;
          return {
            id: idx + 100,
            type: isDep ? "Departure" : "Arrival",
            callsign: `${carriers[idx % carriers.length]}${Math.floor(100 + Math.random() * 800)}`,
            aircraft: aircrafts[idx % aircrafts.length],
            airport: otherApt,
            time: new Date(Date.now() + (idx * 30 - 60) * 60000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            status: statuses[idx % statuses.length]
          };
        });
        setFlightBoard(board);
      }
    }

    async function fetchAirportHourlyOps() {
      try {
        const res = await fetch(`${API_BASE_URL}/airports/${selectedHub}/hourly-operations`);
        if (res.ok) {
          const data = await res.json();
          setOperationsHistory(data);
        }
      } catch (e) {
        console.warn("Backend hourly ops not available, using offline seeds.");
        setOperationsHistory([
          { hour: "08:00", Arrivals: 4, Departures: 6 },
          { hour: "09:00", Arrivals: 7, Departures: 8 },
          { hour: "10:00", Arrivals: 9, Departures: 5 },
          { hour: "11:00", Arrivals: 5, Departures: 9 },
          { hour: "12:00", Arrivals: 8, Departures: 7 },
          { hour: "13:00", Arrivals: 12, Departures: 6 },
          { hour: "14:00", Arrivals: 6, Departures: 8 }
        ]);
      }
    }

    async function fetchAirportWeather() {
      try {
        const res = await fetch(`${API_BASE_URL}/weather/metar/${selectedHub}`);
        if (res.ok) {
          const data = await res.json();
          setWeather(data);
        }
      } catch (e) {
        console.warn("Backend weather not available, using offline seeds.");
        setWeather({
          raw: `${selectedHub} 261230Z 24012KT 9999 FEW030 BKN100 24/18 Q1013 NOSIG`,
          parsed: true,
          wind: { speed_kts: 12, direction: 240 },
          altimeter_in_hg: 29.92
        });
      }
    }

    fetchAirportStatus();
    fetchAirportFlights();
    fetchAirportHourlyOps();
    fetchAirportWeather();

    const interval = setInterval(() => {
      fetchAirportStatus();
      fetchAirportFlights();
    }, 5000);
    return () => clearInterval(interval);
  }, [selectedHub]);

  return (
    <div className="p-8 space-y-8 flex-1">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between space-y-4 md:space-y-0">
        <div>
          <h2 className="text-3xl font-extrabold tracking-tight text-white flex items-center">
            <Building2 className="h-8 w-8 mr-3 text-[#00E5FF]" /> Airport Hub Monitor
          </h2>
          <p className="text-slate-400 text-sm mt-1">
            Real-time runway congestion indices, flight schedules, and weather conditions.
          </p>
        </div>

        {/* Airport Switcher dropdown */}
        <div className="bg-slate-900 border border-slate-800 p-2.5 rounded-xl">
          <label className="text-[10px] text-slate-500 uppercase tracking-widest font-bold block mb-1">
            Selected Control Center
          </label>
          <select
            value={selectedHub}
            onChange={(e) => setSelectedHub(e.target.value)}
            className="bg-transparent text-sm font-semibold text-[#00E5FF] focus:outline-none pr-8 cursor-pointer"
          >
            {AIRPORT_HUBS.map(h => (
              <option key={h.icao} value={h.icao} className="bg-slate-950 text-slate-200">
                {h.name} ({h.icao})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Stats Widgets */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        
        {/* Arrivals Counter */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Active Arrivals</p>
            <h3 className="text-3xl font-black text-white">{status.active_arrivals}</h3>
            <p className="text-[10px] text-[#00E5FF] font-mono">Inbound flight paths</p>
          </div>
          <div className="bg-emerald-500/10 p-3 rounded-xl border border-emerald-500/20">
            <ArrowDownLeft className="h-6 w-6 text-emerald-400" />
          </div>
        </div>

        {/* Departures Counter */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Active Departures</p>
            <h3 className="text-3xl font-black text-white">{status.active_departures}</h3>
            <p className="text-[10px] text-blue-400 font-mono">Outbound schedules</p>
          </div>
          <div className="bg-blue-500/10 p-3 rounded-xl border border-blue-500/20">
            <ArrowUpRight className="h-6 w-6 text-blue-400" />
          </div>
        </div>

        {/* Disrupted/Delayed Counter */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Delayed / Held</p>
            <h3 className={`text-3xl font-black ${status.delayed_count > 0 ? "text-red-400" : "text-white"}`}>
              {status.delayed_count}
            </h3>
            <p className="text-[10px] text-red-400 font-mono">Gate hold or holding pattern</p>
          </div>
          <div className="bg-red-500/10 p-3 rounded-xl border border-red-500/20">
            <AlertTriangle className="h-6 w-6 text-red-400" />
          </div>
        </div>

        {/* Congestion score circular dial */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Congestion Index</p>
            <h3 className="text-3xl font-black text-white">{status.congestion_score}%</h3>
            <p className="text-[10px] text-slate-500">Peak airspace capacity</p>
          </div>
          <div className="bg-slate-900 border border-slate-800 h-14 w-14 rounded-full flex items-center justify-center relative">
            <svg className="w-12 h-12 transform -rotate-90">
              <circle cx="24" cy="24" r="20" stroke="#1e293b" strokeWidth="3" fill="transparent" />
              <circle cx="24" cy="24" r="20" stroke="#00E5FF" strokeWidth="3" fill="transparent" 
                strokeDasharray="125" 
                strokeDashoffset={125 - (125 * status.congestion_score) / 100} 
              />
            </svg>
            <span className="text-[10px] font-bold text-[#00E5FF] absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2">
              IDX
            </span>
          </div>
        </div>
      </div>

      {/* Main Boards & Operations Log */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Operations schedule board (Columns 1 & 2) */}
        <div className="lg:col-span-2 glass-panel p-6 rounded-2xl shadow-xl">
          <div className="flex justify-between items-center mb-6 border-b border-slate-900 pb-4">
            <h4 className="font-bold text-base text-slate-100 flex items-center">
              <Calendar className="h-4 w-4 mr-2 text-[#00E5FF]" /> Live Airport Flight Board
            </h4>
            <span className="text-[10px] bg-slate-900 text-slate-400 px-2 py-0.5 rounded font-mono">
              Hub: {selectedHub}
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800/80 text-slate-500 font-bold uppercase tracking-wider">
                  <th className="pb-3">Type</th>
                  <th className="pb-3">Callsign</th>
                  <th className="pb-3">Equipment</th>
                  <th className="pb-3">Gate Route</th>
                  <th className="pb-3">Time</th>
                  <th className="pb-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-900 text-slate-300">
                {flightBoard.map((row) => (
                  <tr key={row.id} className="hover:bg-slate-900/30 transition-colors duration-150">
                    <td className="py-4 font-semibold">
                      <span className={`px-2 py-1 rounded-md text-[10px] font-bold uppercase tracking-wider ${
                        row.type === "Departure" ? "bg-blue-950 text-blue-400 border border-blue-900/20" : "bg-emerald-950 text-emerald-400 border border-emerald-900/20"
                      }`}>
                        {row.type}
                      </span>
                    </td>
                    <td className="py-4 font-mono font-bold text-slate-200">{row.callsign}</td>
                    <td className="py-4 font-mono text-slate-400">{row.aircraft}</td>
                    <td className="py-4 font-semibold text-slate-400">
                      {row.type === "Departure" ? `${selectedHub} → ${row.airport}` : `${row.airport} → ${selectedHub}`}
                    </td>
                    <td className="py-4 font-mono text-slate-300">{row.time}</td>
                    <td className="py-4">
                      <span className={`font-bold ${
                        row.status === "Delayed" ? "text-red-400" : row.status === "Active" ? "text-[#00E5FF]" : "text-slate-400"
                      }`}>
                        ● {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Airport Environmental & Runway Status (Column 3) */}
        <div className="space-y-8">
          {/* Runway Occupancy */}
          <div className="glass-panel p-6 rounded-2xl shadow-xl space-y-6">
            <h4 className="font-bold text-base text-slate-100 flex items-center border-b border-slate-900 pb-4">
              <Activity className="h-4 w-4 mr-2 text-purple-400" /> Runway Load Index
            </h4>
            
            <div className="space-y-4">
              <div>
                <div className="flex justify-between text-xs mb-1.5 font-medium">
                  <span className="text-slate-400">Runway 04R/22L</span>
                  <span className="text-emerald-400 font-bold">Clear (15% Utilization)</span>
                </div>
                <div className="w-full bg-slate-900 h-2.5 rounded-full overflow-hidden border border-slate-800">
                  <div className="bg-emerald-500 h-full rounded-full" style={{ width: "15%" }}></div>
                </div>
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1.5 font-medium">
                  <span className="text-slate-400">Runway 13L/31R</span>
                  <span className="text-[#00E5FF] font-bold">Optimal ({status.runway_utilization}%)</span>
                </div>
                <div className="w-full bg-slate-900 h-2.5 rounded-full overflow-hidden border border-slate-800">
                  <div className="bg-[#00E5FF] h-full rounded-full" style={{ width: `${status.runway_utilization}%` }}></div>
                </div>
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1.5 font-medium">
                  <span className="text-slate-400">Runway 13R/31L (Tops/Heavy)</span>
                  <span className="text-amber-400 font-bold">Busy (80%)</span>
                </div>
                <div className="w-full bg-slate-900 h-2.5 rounded-full overflow-hidden border border-slate-800">
                  <div className="bg-amber-500 h-full rounded-full" style={{ width: "80%" }}></div>
                </div>
              </div>
            </div>
          </div>

          {/* Meteorological Feed */}
          <div className="glass-panel p-6 rounded-2xl shadow-xl space-y-6">
            <h4 className="font-bold text-base text-slate-100 flex items-center border-b border-slate-900 pb-4">
              <Compass className="h-4 w-4 mr-2 text-blue-400" /> Meteorological Ingestion (METAR)
            </h4>
            
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-900">
                <p className="text-[10px] text-slate-500 uppercase tracking-widest font-bold">Wind Velocity</p>
                <div className="flex items-center space-x-2 mt-1">
                  <Wind className="h-4 w-4 text-[#00E5FF]" />
                  <p className="text-sm font-bold text-slate-200">
                    {weather.wind?.speed_kts || 12} kts ({weather.wind?.direction || 240}°)
                  </p>
                </div>
              </div>

              <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-900">
                <p className="text-[10px] text-slate-500 uppercase tracking-widest font-bold">Altimeter QNH</p>
                <p className="text-sm font-bold text-slate-200 mt-1">
                  {weather.altimeter_in_hg ? (weather.altimeter_in_hg * 33.8639).toFixed(1) : "1013.2"} hPa
                </p>
              </div>

              <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-900 col-span-2">
                <p className="text-[10px] text-slate-500 uppercase tracking-widest font-bold">METAR Raw Teleprinter</p>
                <p className="text-[10px] font-mono text-[#10B981] bg-slate-950/60 p-2.5 rounded mt-2 border border-slate-900 whitespace-pre-wrap overflow-x-auto">
                  {weather.raw}
                </p>
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
