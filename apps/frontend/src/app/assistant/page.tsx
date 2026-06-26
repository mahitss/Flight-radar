"use client";

import { useState, useRef, useEffect } from "react";
import { 
  Sparkles, 
  Send, 
  User, 
  Bot, 
  MapPin, 
  AlertTriangle,
  Plane,
  Building2,
  Table,
  ArrowRight,
  TrendingDown
} from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
  data?: any[];
  visualization_type?: string;
  timestamp: Date;
}

const API_BASE_URL = "http://localhost:8000/api/v1";

const PROMPT_SUGGESTIONS = [
  "Show Emirates flights delayed more than 10 minutes",
  "Find all flights above 20,000 feet",
  "Show summary for JFK airport",
  "List active safety anomalies in the airspace"
];

export default function AIAssistantDashboard() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content: "Hello! I am your SkyPulse Aviation AI Assistant. I can parse natural language queries, fetch telemetry logs directly from TimescaleDB, and check active airspace anomalies. \n\nWhat details can I query for you today?",
      timestamp: new Date()
    }
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll chat to bottom
  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSendMessage = async (text: string) => {
    if (!text.trim()) return;
    
    // Add user message
    const userMsg: Message = {
      role: "user",
      content: text,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE_URL}/assistant/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          history: messages.map(m => ({ role: m.role, content: m.content }))
        })
      });

      if (res.ok) {
        const responseData = await res.json();
        
        const assistantMsg: Message = {
          role: "assistant",
          content: responseData.answer,
          data: responseData.data,
          visualization_type: responseData.visualization_type,
          timestamp: new Date()
        };
        
        setMessages(prev => [...prev, assistantMsg]);
      } else {
        throw new Error("Chat endpoint error");
      }
    } catch (e) {
      console.warn("AI endpoint unreachable. Rendering offline answer.");
      // Fallback answers for offline mock demonstration
      let answer = "**[SIMULATION RESULTS (OFFLINE)]**\n\nI'm having trouble connecting to the database API right now. Please verify that the FastAPI backend is running.";
      let data = undefined;
      let visType = "text";

      const query = text.toLowerCase();
      if (query.includes("emirates") || query.includes("delayed")) {
        answer = "**[SIMULATION RESULTS (OFFLINE)]**\n\nI searched the local flights cache and found **1** active Emirates (UAE) flight with a predicted delay threshold greater than 10 minutes.";
        data = [{ id: 101, callsign: "UAE201", icao24: "3C66A1", aircraft: "B77W", origin: "OMDB", destination: "KJFK", status: "delayed", predicted_delay: 24, confidence: 0.94 }];
        visType = "table";
      } else if (query.includes("feet") || query.includes("altitude") || query.includes("above")) {
        answer = "**[SIMULATION RESULTS (OFFLINE)]**\n\nI queried the TimescaleDB telemetry log. Here are the active flights currently cruising above the requested altitude threshold:";
        data = [
          { flight_id: 1, callsign: "UAE201", icao24: "3C66A1", aircraft: "B77W", altitude: 38000, ground_speed: 485, heading: 295 },
          { flight_id: 2, callsign: "DAL108", icao24: "A01A3C", aircraft: "A359", altitude: 35000, ground_speed: 450, heading: 82 }
        ];
        visType = "table";
      } else if (query.includes("jfk") || query.includes("airport")) {
        answer = "**[SIMULATION RESULTS (OFFLINE)]**\n\n### Airport Intelligence: **John F. Kennedy Intl Airport (KJFK)**\n- **City/Country**: New York, US\n- **Active Departures**: 3\n- **Active Arrivals**: 2\n- **Delayed Flights**: 1\n- **Congestion Index**: **45%** (Moderate operational load)";
        visType = "text";
      } else if (query.includes("anomaly") || query.includes("anomalies") || query.includes("alerts")) {
        answer = "**[SIMULATION RESULTS (OFFLINE)]**\n\nI scanned the security anomaly log and found **2** telemetry integrity flags in the past 60 minutes:";
        data = [
          { flight_callsign: "UAE201", timestamp: "12:30:15", type: "GPS Spoofing", description: "GPS coordinates jumped 210 nm in 3 seconds near OMDB airspace.", severity: "high" },
          { flight_callsign: "DAL108", timestamp: "11:45:02", type: "Physics Violation", description: "Impossible vertical speed rate of climb: 14,800 ft/min.", severity: "medium" }
        ];
        visType = "table";
      }

      setMessages(prev => [...prev, {
        role: "assistant",
        content: answer,
        data: data,
        visualization_type: visType,
        timestamp: new Date()
      }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-screen bg-[#0B0F17]">
      {/* Top Header */}
      <div className="p-6 border-b border-slate-900 bg-slate-950/40 flex justify-between items-center">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center">
            <Sparkles className="h-5 w-5 mr-2.5 text-[#00E5FF] animate-pulse" /> AI Aviation Assistant
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Query live databases, check airport statuses, and list flight alerts using natural language.
          </p>
        </div>
        <span className="text-[10px] bg-[#00E5FF]/10 text-[#00E5FF] px-3 py-1 rounded-full font-mono uppercase font-semibold border border-[#00E5FF]/20 shadow-[0_0_10px_rgba(0,229,255,0.05)]">
          NLP translation online
        </span>
      </div>

      {/* Messages Board Scroll View */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        <div className="max-w-4xl mx-auto space-y-6">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`flex items-start space-x-3.5 max-w-[85%] ${m.role === "user" ? "flex-row-reverse space-x-reverse" : ""}`}>
                {/* Bubble Avatar */}
                <div className={`p-2.5 rounded-xl border shrink-0 ${
                  m.role === "user" ? "bg-slate-900 border-slate-800" : "bg-[#00E5FF]/10 border-[#00E5FF]/20"
                }`}>
                  {m.role === "user" ? <User className="h-4 w-4 text-slate-300" /> : <Bot className="h-4 w-4 text-[#00E5FF]" />}
                </div>

                {/* Text Bubble */}
                <div className="space-y-4">
                  <div className={`px-5 py-3.5 rounded-2xl text-sm leading-relaxed border shadow-md ${
                    m.role === "user" 
                      ? "bg-slate-900 border-slate-800/80 text-slate-200 rounded-tr-none" 
                      : "bg-slate-950/80 border-slate-900 text-slate-300 rounded-tl-none"
                  }`}>
                    {/* Format markdown line breaks */}
                    {m.content.split("\n").map((line, lIdx) => (
                      <p key={lIdx} className={line.startsWith("-") || line.startsWith("###") ? "my-1" : "mb-2 last:mb-0"}>
                        {line.startsWith("###") ? (
                          <span className="font-bold text-slate-100 block text-base mt-2 mb-1">{line.replace("###", "")}</span>
                        ) : line.startsWith("-") ? (
                          <span className="flex items-start"><span className="text-[#00E5FF] mr-2">•</span> {line.replace("-", "").trim()}</span>
                        ) : (
                          line
                        )}
                      </p>
                    ))}
                  </div>

                  {/* Rendering visual charts/tables inside bubble if data is attached */}
                  {m.data && m.data.length > 0 && m.visualization_type === "table" && (
                    <div className="glass-panel p-4 rounded-xl border border-slate-900 shadow-lg max-w-xl">
                      <div className="flex items-center space-x-2 text-xs font-semibold text-slate-400 mb-3">
                        <Table className="h-3.5 w-3.5 text-[#00E5FF]" />
                        <span>Query Results ({m.data.length} records)</span>
                      </div>
                      
                      <div className="overflow-x-auto text-[11px] font-mono">
                        <table className="w-full text-left">
                          <thead>
                            <tr className="border-b border-slate-800 text-slate-500 font-bold uppercase pb-2">
                              {Object.keys(m.data[0]).filter(k => k !== "id" && k !== "flight_id").map(key => (
                                <th key={key} className="pb-2">{key.replace("_", " ")}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-900 text-slate-300">
                            {m.data.map((row, rIdx) => (
                              <tr key={rIdx} className="hover:bg-slate-900/40">
                                {Object.entries(row).filter(([k]) => k !== "id" && k !== "flight_id").map(([key, val]: any) => (
                                  <td key={key} className="py-2 pr-3 font-semibold">
                                    {key === "status" ? (
                                      <span className={`font-bold ${val === "delayed" ? "text-amber-400" : "text-emerald-400"}`}>
                                        {val}
                                      </span>
                                    ) : key === "severity" ? (
                                      <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold uppercase ${
                                        val === "high" ? "bg-red-950 text-red-400" : "bg-amber-950 text-amber-400"
                                      }`}>
                                        {val}
                                      </span>
                                    ) : typeof val === "number" && key.includes("delay") ? (
                                      <span className="text-amber-400 font-bold">{val} mins</span>
                                    ) : typeof val === "number" && key === "altitude" ? (
                                      <span>{val.toLocaleString()} ft</span>
                                    ) : (
                                      val
                                    )}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </div>

              </div>
            </div>
          ))}
          {loading && (
            <div className="flex justify-start">
              <div className="flex items-start space-x-3.5">
                <div className="p-2.5 rounded-xl bg-[#00E5FF]/10 border border-[#00E5FF]/20">
                  <Bot className="h-4 w-4 text-[#00E5FF]" />
                </div>
                <div className="bg-slate-950/80 border border-slate-900 px-5 py-3 rounded-2xl flex items-center space-x-2">
                  <div className="h-2 w-2 bg-[#00E5FF] rounded-full animate-bounce" style={{ animationDelay: "0ms" }}></div>
                  <div className="h-2 w-2 bg-[#00E5FF] rounded-full animate-bounce" style={{ animationDelay: "150ms" }}></div>
                  <div className="h-2 w-2 bg-[#00E5FF] rounded-full animate-bounce" style={{ animationDelay: "300ms" }}></div>
                </div>
              </div>
            </div>
          )}
          <div ref={scrollRef} />
        </div>
      </div>

      {/* Suggestion pills and Chat Input */}
      <div className="p-6 border-t border-slate-900 bg-slate-950/20">
        <div className="max-w-4xl mx-auto space-y-4">
          {/* Suggestion Pills */}
          <div className="flex flex-wrap gap-2.5">
            {PROMPT_SUGGESTIONS.map((s, idx) => (
              <button
                key={idx}
                onClick={() => handleSendMessage(s)}
                className="text-[11px] font-semibold text-slate-400 bg-slate-900 hover:text-white hover:bg-slate-800/80 border border-slate-800/80 px-3.5 py-1.5 rounded-full transition-all duration-300 flex items-center space-x-1"
              >
                <span>{s}</span>
                <ArrowRight className="h-3 w-3" />
              </button>
            ))}
          </div>

          {/* Form input */}
          <form 
            onSubmit={(e) => {
              e.preventDefault();
              handleSendMessage(input);
            }}
            className="flex items-center space-x-3"
          >
            <input
              type="text"
              placeholder="Ask SkyPulse AI assistant anything about global airspace status..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              className="flex-1 bg-slate-900 border border-slate-800/80 rounded-2xl px-5 py-3 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-[#00E5FF]"
            />
            <button
              type="submit"
              className="bg-[#00E5FF] hover:bg-[#00B4D8] text-slate-950 p-3 rounded-2xl font-bold transition-all duration-300 shadow-[0_0_15px_rgba(0,229,255,0.2)] hover:shadow-[0_0_20px_rgba(0,229,255,0.4)] hover:scale-105"
            >
              <Send className="h-4.5 w-4.5" />
            </button>
          </form>
        </div>
      </div>

    </div>
  );
}
