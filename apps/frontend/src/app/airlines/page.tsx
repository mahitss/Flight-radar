"use client";

import { useState, useEffect } from "react";
import { 
  LineChart, 
  Users, 
  Plane, 
  Activity, 
  Clock, 
  Percent, 
  Flame, 
  Globe,
  Compass
} from "lucide-react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, BarChart, Bar } from "recharts";

const API_BASE_URL = "http://localhost:8000/api/v1";

const AIRLINES = [
  { icao: "UAE", name: "Emirates", callsign: "EMIRATES", color: "#10B981" },
  { icao: "DAL", name: "Delta Air Lines", callsign: "DELTA", color: "#00E5FF" },
  { icao: "BAW", name: "British Airways", callsign: "SPEEDBIRD", color: "#3B82F6" },
  { icao: "SIA", name: "Singapore Airlines", callsign: "SINGAPORE", color: "#8B5CF6" },
  { icao: "ANA", name: "All Nippon Airways", callsign: "ALL NIPPON", color: "#EC4899" },
  { icao: "QFA", name: "Qantas", callsign: "QANTAS", color: "#EF4444" }
];

export default function AirlinesDashboard() {
  const [selectedAirline, setSelectedAirline] = useState("UAE");
  const [analytics, setAnalytics] = useState<any>({
    icao: "UAE",
    name: "Emirates",
    fleet_size: 15,
    active_flights: 1,
    on_time_performance: 82.5,
    average_delay_minutes: 12.5,
    route_count: 8,
    fuel_efficiency_index: 0.78
  });
  
  const [carbonTrends, setCarbonTrends] = useState<any[]>([]);
  const [routeDelays, setRouteDelays] = useState<any[]>([]);
  const [loadingCharts, setLoadingCharts] = useState(true);

  useEffect(() => {
    async function fetchAirlineAnalytics() {
      try {
        const res = await fetch(`${API_BASE_URL}/airlines/${selectedAirline}/analytics`);
        if (res.ok) {
          const data = await res.json();
          setAnalytics(data);
        }
      } catch (e) {
        console.warn("Backend not active, using fallback seeds.");
        const seedMultiplier = selectedAirline.charCodeAt(1) * 2;
        setAnalytics({
          icao: selectedAirline,
          name: AIRLINES.find(al => al.icao === selectedAirline)?.name || "Global Carrier",
          fleet_size: (seedMultiplier % 40) + 12,
          active_flights: (seedMultiplier % 8) + 2,
          on_time_performance: 75.0 + (seedMultiplier % 20),
          average_delay_minutes: 8.5 + (seedMultiplier % 15),
          route_count: (seedMultiplier % 30) + 10,
          fuel_efficiency_index: 0.65 + (seedMultiplier % 20) / 100
        });
      }
    }

    async function fetchChartsData() {
      setLoadingCharts(true);
      try {
        const delaysRes = await fetch(`${API_BASE_URL}/airlines/${selectedAirline}/route-delays`);
        if (delaysRes.ok) {
          const delaysData = await delaysRes.json();
          setRouteDelays(delaysData);
        }
        
        const carbonRes = await fetch(`${API_BASE_URL}/airlines/${selectedAirline}/carbon-trends`);
        if (carbonRes.ok) {
          const carbonData = await carbonRes.json();
          setCarbonTrends(carbonData);
        }
      } catch (e) {
        console.warn("Backend charts load failed, using fallbacks.");
        setRouteDelays([
          { destination: "JFK", Mins: 14 },
          { destination: "LHR", Mins: 22 },
          { destination: "DXB", Mins: 9 },
          { destination: "SIN", Mins: 6 },
          { destination: "HND", Mins: 12 },
          { destination: "CDG", Mins: 18 }
        ]);
        
        const seedMultiplier = selectedAirline.charCodeAt(1) * 2;
        setCarbonTrends([
          { label: "Mon", co2: 200 + (seedMultiplier % 50) },
          { label: "Tue", co2: 220 + (seedMultiplier % 70) },
          { label: "Wed", co2: 240 + (seedMultiplier % 90) },
          { label: "Thu", co2: 210 + (seedMultiplier % 40) },
          { label: "Fri", co2: 270 + (seedMultiplier % 80) },
          { label: "Sat", co2: 300 + (seedMultiplier % 120) },
          { label: "Sun", co2: 250 + (seedMultiplier % 60) }
        ]);
      } finally {
        setLoadingCharts(false);
      }
    }

    fetchAirlineAnalytics();
    fetchChartsData();
  }, [selectedAirline]);

  const carbonScore = Math.round(analytics.fleet_size * 22.4 * analytics.fuel_efficiency_index);

  return (
    <div className="p-8 space-y-8 flex-1">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between space-y-4 md:space-y-0">
        <div>
          <h2 className="text-3xl font-extrabold tracking-tight text-white flex items-center">
            <LineChart className="h-8 w-8 mr-3 text-[#00E5FF]" /> Airline Fleet Analytics
          </h2>
          <p className="text-slate-400 text-sm mt-1">
            Global carrier fleet utilization, delay metrics, and environmental footprint indexes.
          </p>
        </div>

        {/* Airline Switcher */}
        <div className="bg-slate-900 border border-slate-800 p-2.5 rounded-xl">
          <label className="text-[10px] text-slate-500 uppercase tracking-widest font-bold block mb-1">
            Active Airline Carrier
          </label>
          <select
            value={selectedAirline}
            onChange={(e) => setSelectedAirline(e.target.value)}
            className="bg-transparent text-sm font-semibold text-[#00E5FF] focus:outline-none pr-8 cursor-pointer"
          >
            {AIRLINES.map(al => (
              <option key={al.icao} value={al.icao} className="bg-slate-950 text-slate-200">
                {al.name} ({al.icao})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Grid of counters */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        
        {/* Fleet size */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Fleet Utilization</p>
            <h3 className="text-3xl font-black text-white">
              {analytics.active_flights} <span className="text-xs font-normal text-slate-400">/ {analytics.fleet_size} active</span>
            </h3>
            <p className="text-[10px] text-[#00E5FF] font-mono">Assigned registration codes</p>
          </div>
          <div className="bg-[#00E5FF]/10 p-3 rounded-xl border border-[#00E5FF]/20">
            <Plane className="h-6 w-6 text-[#00E5FF]" />
          </div>
        </div>

        {/* On-Time Performance (OTP) */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">On-Time Index (OTP)</p>
            <h3 className="text-3xl font-black text-white">{analytics.on_time_performance}%</h3>
            <p className="text-[10px] text-emerald-400 font-mono">Arrived within 15 minutes of schedule</p>
          </div>
          <div className="bg-emerald-500/10 p-3 rounded-xl border border-emerald-500/20">
            <Percent className="h-6 w-6 text-emerald-400" />
          </div>
        </div>

        {/* Average Delay */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Avg Delay Minutes</p>
            <h3 className="text-3xl font-black text-white">{analytics.average_delay_minutes}m</h3>
            <p className="text-[10px] text-amber-400 font-mono">Predicted route schedule deviation</p>
          </div>
          <div className="bg-amber-500/10 p-3 rounded-xl border border-amber-500/20">
            <Clock className="h-6 w-6 text-amber-400" />
          </div>
        </div>

        {/* Routes Operated */}
        <div className="glass-panel p-6 rounded-2xl flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-slate-400 font-semibold tracking-widest uppercase">Active Routes</p>
            <h3 className="text-3xl font-black text-white">{analytics.route_count}</h3>
            <p className="text-[10px] text-purple-400 font-mono">Unique airport connections</p>
          </div>
          <div className="bg-purple-500/10 p-3 rounded-xl border border-purple-500/20">
            <Compass className="h-6 w-6 text-purple-400" />
          </div>
        </div>
      </div>

      {/* Analytics Charts & ESG Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Route average delay chart (Columns 1 & 2) */}
        <div className="lg:col-span-2 glass-panel p-6 rounded-2xl shadow-xl">
          <h4 className="font-bold text-base text-slate-100 mb-6 flex items-center">
            <Clock className="h-4 w-4 mr-2 text-[#00E5FF]" /> Average Delay Profile by Hub (minutes)
          </h4>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={routeDelays}>
                <XAxis dataKey="destination" stroke="#64748B" fontSize={10} tickLine={false} />
                <YAxis stroke="#64748B" fontSize={10} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }}
                />
                <Bar dataKey="Mins" fill="#00E5FF" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Environmental Footprint & Carbon calculations (Column 3) */}
        <div className="space-y-8">
          {/* Carbon emission calculator */}
          <div className="glass-panel p-6 rounded-2xl shadow-xl space-y-6">
            <h4 className="font-bold text-base text-slate-100 flex items-center border-b border-slate-900 pb-4">
              <Globe className="h-4 w-4 mr-2 text-emerald-400" /> Environmental Impact Index (ESG)
            </h4>
            
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-900">
                <p className="text-[10px] text-slate-500 uppercase tracking-widest font-bold">CO2 Burn/Hour</p>
                <div className="flex items-center space-x-2 mt-1">
                  <Flame className="h-4 w-4 text-amber-500" />
                  <p className="text-sm font-bold text-slate-200">{carbonScore} tons</p>
                </div>
              </div>

              <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-900">
                <p className="text-[10px] text-slate-500 uppercase tracking-widest font-bold">Fuel Index</p>
                <p className="text-sm font-bold text-slate-200 mt-1">{analytics.fuel_efficiency_index} SFC</p>
              </div>

              <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-900 col-span-2">
                <p className="text-[10px] text-slate-500 uppercase tracking-widest font-bold">Offset Index</p>
                <p className="text-xs text-slate-400 leading-relaxed mt-1">
                  Calculated based on fleet age, type distribution (A380/B77W vs A359/B789), and delay hold times. Lower values represent newer, more carbon-efficient fleets.
                </p>
              </div>
            </div>
          </div>

          {/* Area chart of emissions */}
          <div className="glass-panel p-6 rounded-2xl shadow-xl">
            <h4 className="font-bold text-xs text-slate-400 uppercase tracking-widest font-bold mb-4">
              Weekly Fleet CO2 Profile (k-tons)
            </h4>
            <div className="h-32">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={carbonTrends}>
                  <XAxis dataKey="label" stroke="#64748B" fontSize={8} tickLine={false} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }}
                  />
                  <Area type="monotone" dataKey="co2" stroke="#10B981" fillOpacity={0.1} fill="#10B981" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
