"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { 
  Plane, 
  AlertTriangle, 
  Clock, 
  MapPin, 
  ShieldAlert, 
  TrendingUp, 
  Activity, 
  Compass, 
  Search,
  ArrowRight
} from "lucide-react";
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell, 
  AreaChart, 
  Area 
} from "recharts";

const API_BASE_URL = "http://localhost:8000/api/v1";

export default function OverviewDashboard() {
  const [stats, setStats] = useState({
    active_flights_count: 6,
    total_airports_count: 7,
    total_airlines_count: 6,
    active_anomalies_count: 0,
    average_delay_minutes: 15.0
  });
  
  const [anomalies, setAnomalies] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // Dynamic state declarations for charts
  const [delayChartData, setDelayChartData] = useState<any[]>([
    { name: "KJFK (New York)", Delay: 18 },
    { name: "EGLL (London)", Delay: 24 },
    { name: "OMDB (Dubai)", Delay: 12 },
    { name: "WSSS (Singapore)", Delay: 8 },
    { name: "RJTT (Tokyo)", Delay: 15 },
    { name: "LFPG (Paris)", Delay: 21 },
    { name: "YSSY (Sydney)", Delay: 6 }
  ]);

  const [airlineData, setAirlineData] = useState<any[]>([
    { name: "Emirates", value: 30, color: "#10B981" },
    { name: "Delta", value: 25, color: "#00E5FF" },
    { name: "British Airways", value: 18, color: "#3B82F6" },
    { name: "Singapore Airlines", value: 15, color: "#8B5CF6" },
    { name: "Others", value: 12, color: "#64748B" }
  ]);

  const [activityData, setActivityData] = useState<any[]>([
    { time: "09:00", active: 4 },
    { time: "10:00", active: 5 },
    { time: "11:00", active: 6 },
    { time: "12:00", active: 7 },
    { time: "13:00", active: 6 },
    { time: "14:00", active: 8 },
    { time: "15:00", active: 9 }
  ]);

  useEffect(() => {
    async function fetchData() {
      try {
        const statsRes = await fetch(`${API_BASE_URL}/analytics/global-stats`);
        if (statsRes.ok) {
          const statsData = await statsRes.json();
          setStats(statsData);
        }
        
        const anomaliesRes = await fetch(`${API_BASE_URL}/analytics/anomalies`);
        if (anomaliesRes.ok) {
          const anomaliesData = await anomaliesRes.json();
          setAnomalies(anomaliesData);
        }

        const delayChartRes = await fetch(`${API_BASE_URL}/analytics/delay-chart`);
        if (delayChartRes.ok) {
          const delayData = await delayChartRes.json();
          setDelayChartData(delayData);
        }

        const airlineChartRes = await fetch(`${API_BASE_URL}/analytics/airline-chart`);
        if (airlineChartRes.ok) {
          const airData = await airlineChartRes.json();
          setAirlineData(airData);
        }

        const activityChartRes = await fetch(`${API_BASE_URL}/analytics/activity-chart`);
        if (activityChartRes.ok) {
          const actData = await activityChartRes.json();
          setActivityData(actData);
        }
      } catch (error) {
        console.warn("Backend API not reachable. Using seeded mock/cache values.");
        // Seed default anomalies for display if backend is offline/fresh
        setAnomalies([
          {
            flight_callsign: "UAE201",
            anomaly_type: "GPS Spoofing",
            description: "GPS Coordinates jumped 210 nm in 3 seconds near Dubai Airspace.",
            severity: "high",
            timestamp: new Date().toISOString()
          },
          {
            flight_callsign: "DAL108",
            anomaly_type: "Physics Violation",
            description: "Impossible vertical speed rate of climb: 14,800 ft/min.",
            severity: "medium",
            timestamp: new Date(Date.now() - 3600000).toISOString()
          }
        ]);
      } finally {
        setLoading(false);
      }
    }
    
    fetchData();
    const interval = setInterval(fetchData, 4000); // Poll every 4s
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="p-8 space-y-8 flex-1">
      {/* Top Banner Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between space-y-4 md:space-y-0">
        <div>
          <h2 className="text-3xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-slate-50 to-slate-200">
            Aviation Dashboard
          </h2>
          <p className="text-slate-400 text-sm mt-1">
            Global airspace summary, streaming receiver logs, and machine learning telemetry analytics.
          </p>
        </div>
        <div className="flex items-center space-x-3 bg-slate-900/80 px-4 py-2 rounded-xl border border-slate-800/80">
          <Clock className="h-4 w-4 text-[#00E5FF] animate-pulse" />
          <span className="text-xs font-mono font-medium text-slate-300">
            System Local Time: {new Date().toLocaleTimeString()}
          </span>
        </div>
      </div>

      {/* Grid of Key Performance Counters */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6">
        {/* Card: Active Flights */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-lg relative overflow-hidden group hover:border-[#00E5FF]/30 transition-all duration-300">
          <div className="space-y-2">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Active Flights</p>
            <h3 className="text-3xl font-black text-white tracking-tight">{stats.active_flights_count}</h3>
            <p className="text-[10px] text-emerald-400 flex items-center">
              <TrendingUp className="h-3 w-3 mr-1" /> Auto-updating
            </p>
          </div>
          <div className="bg-[#00E5FF]/10 p-3 rounded-xl border border-[#00E5FF]/20 group-hover:scale-110 transition-transform duration-300">
            <Plane className="h-6 w-6 text-[#00E5FF]" />
          </div>
        </div>

        {/* Card: Registered Airports */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-lg relative overflow-hidden group hover:border-blue-500/30 transition-all duration-300">
          <div className="space-y-2">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Airports Tracked</p>
            <h3 className="text-3xl font-black text-white tracking-tight">{stats.total_airports_count}</h3>
            <p className="text-[10px] text-slate-500">Major global hubs</p>
          </div>
          <div className="bg-blue-500/10 p-3 rounded-xl border border-blue-500/20 group-hover:scale-110 transition-transform duration-300">
            <MapPin className="h-6 w-6 text-blue-400" />
          </div>
        </div>

        {/* Card: Registered Airlines */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-lg relative overflow-hidden group hover:border-purple-500/30 transition-all duration-300">
          <div className="space-y-2">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Airlines Listed</p>
            <h3 className="text-3xl font-black text-white tracking-tight">{stats.total_airlines_count}</h3>
            <p className="text-[10px] text-slate-500">Intl carrier codes</p>
          </div>
          <div className="bg-purple-500/10 p-3 rounded-xl border border-purple-500/20 group-hover:scale-110 transition-transform duration-300">
            <Activity className="h-6 w-6 text-purple-400" />
          </div>
        </div>

        {/* Card: Average System Delay */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-lg relative overflow-hidden group hover:border-amber-500/30 transition-all duration-300">
          <div className="space-y-2">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Avg Sys Delay</p>
            <h3 className="text-3xl font-black text-white tracking-tight">{stats.average_delay_minutes}m</h3>
            <p className="text-[10px] text-amber-400">Congested departures</p>
          </div>
          <div className="bg-amber-500/10 p-3 rounded-xl border border-amber-500/20 group-hover:scale-110 transition-transform duration-300">
            <Clock className="h-6 w-6 text-amber-400" />
          </div>
        </div>

        {/* Card: Security Alerts */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between shadow-lg relative overflow-hidden group hover:border-red-500/30 transition-all duration-300">
          <div className="space-y-2">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Active Anomalies</p>
            <h3 className={`text-3xl font-black tracking-tight ${stats.active_anomalies_count > 0 ? "text-red-400" : "text-white"}`}>
              {stats.active_anomalies_count}
            </h3>
            <p className="text-[10px] text-red-400 font-semibold">Edge radar warnings</p>
          </div>
          <div className="bg-red-500/10 p-3 rounded-xl border border-red-500/20 group-hover:scale-110 transition-transform duration-300">
            <ShieldAlert className="h-6 w-6 text-red-400" />
          </div>
        </div>
      </div>

      {/* Main Charts & Logs Columns */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Column 1 & 2: Primary Analytics Charts */}
        <div className="lg:col-span-2 space-y-8">
          {/* Chart Section: Airport Delay Profiles */}
          <div className="glass-panel p-6 rounded-2xl shadow-xl">
            <div className="flex justify-between items-center mb-6">
              <h4 className="font-bold text-base text-slate-100 flex items-center">
                <Clock className="h-4 w-4 mr-2 text-[#00E5FF]" /> Airport Disruption Index (Average delays in mins)
              </h4>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={delayChartData}>
                  <XAxis dataKey="name" stroke="#64748B" fontSize={10} tickLine={false} />
                  <YAxis stroke="#64748B" fontSize={10} tickLine={false} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }}
                    labelStyle={{ color: "#94a3b8", fontWeight: "bold" }}
                  />
                  <Bar dataKey="Delay" fill="#00E5FF" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {/* Chart: Fleet Distribution by Airline */}
            <div className="glass-panel p-6 rounded-2xl shadow-xl">
              <h4 className="font-bold text-base text-slate-100 mb-6 flex items-center">
                <Compass className="h-4 w-4 mr-2 text-emerald-400" /> Traffic Distribution
              </h4>
              <div className="h-56 flex items-center justify-center">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={airlineData}
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={70}
                      paddingAngle={4}
                      dataKey="value"
                    >
                      {airlineData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip 
                      contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                
                {/* Legend list */}
                <div className="w-1/2 space-y-2">
                  {airlineData.map((entry) => (
                    <div key={entry.name} className="flex items-center space-x-2 text-xs">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: entry.color }}></span>
                      <span className="text-slate-400 truncate">{entry.name}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Chart: Cruising Traffic Trends */}
            <div className="glass-panel p-6 rounded-2xl shadow-xl">
              <h4 className="font-bold text-base text-slate-100 mb-6 flex items-center">
                <Activity className="h-4 w-4 mr-2 text-purple-400" /> Hourly Active Flights Trend
              </h4>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={activityData}>
                    <XAxis dataKey="time" stroke="#64748B" fontSize={10} tickLine={false} />
                    <YAxis stroke="#64748B" fontSize={10} tickLine={false} />
                    <Tooltip 
                      contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }}
                    />
                    <Area type="monotone" dataKey="active" stroke="#8B5CF6" fillOpacity={0.1} fill="#8B5CF6" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>

        {/* Column 3: Live Cybersecurity / Anomaly Ticker */}
        <div className="space-y-8">
          <div className="glass-panel p-6 rounded-2xl shadow-xl flex flex-col h-full max-h-[595px]">
            <div className="flex justify-between items-center mb-6">
              <h4 className="font-bold text-base text-slate-100 flex items-center">
                <ShieldAlert className="h-4 w-4 mr-2 text-red-500" /> Active Anomaly Log
              </h4>
              <span className="text-[10px] bg-red-950 text-red-400 px-2 py-0.5 rounded-full font-mono uppercase tracking-wider font-semibold border border-red-500/20">
                Sec Scan
              </span>
            </div>
            
            <div className="flex-1 overflow-y-auto space-y-4 pr-1">
              {anomalies.length === 0 ? (
                <div className="text-center py-8 text-slate-500 text-xs">
                  No active safety anomalies or spoofing warnings flagged in global airspace.
                </div>
              ) : (
                anomalies.map((a, idx) => (
                  <div 
                    key={idx} 
                    className={`p-4 rounded-xl border transition-all duration-300 ${
                      a.severity === "high" 
                        ? "bg-red-500/5 border-red-500/20 hover:border-red-500/40" 
                        : "bg-amber-500/5 border-amber-500/20 hover:border-amber-500/40"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-mono font-bold text-slate-200 flex items-center">
                        <AlertTriangle className={`h-3 w-3 mr-1 ${a.severity === "high" ? "text-red-400" : "text-amber-400"}`} />
                        FLIGHT: {a.flight_callsign}
                      </span>
                      <span className={`text-[9px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${
                        a.severity === "high" ? "bg-red-950 text-red-400" : "bg-amber-950 text-amber-400"
                      }`}>
                        {a.severity}
                      </span>
                    </div>
                    <p className="text-xs font-mono text-slate-400 leading-relaxed mb-3">
                      {a.description}
                    </p>
                    <span className="text-[9px] text-slate-500 block font-mono">
                      Detected: {new Date(a.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                ))
              )}
            </div>

            <Link 
              href="/map"
              className="mt-6 flex items-center justify-center space-x-2 text-xs font-bold text-[#00E5FF] bg-[#00E5FF]/5 border border-[#00E5FF]/20 hover:bg-[#00E5FF]/10 py-3 rounded-xl transition-all duration-300"
            >
              <span>View Interactive Spoofing Logs on Map</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

      </div>
    </div>
  );
}
