"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import Hls from "hls.js";
import { motion } from "motion/react";
import MarketingSections from "@/components/MarketingSections";
import { API_BASE_URL } from "@/lib/api";
import { 
  ArrowRight, 
  ChevronDown, 
  Activity, 
  ShieldAlert, 
  MapPin, 
  Sparkles, 
  Globe, 
  Compass, 
  Layers 
} from "lucide-react";

const videoSrc = "https://stream.mux.com/T6oQJQ02cQ6N01TR6iHwZkKFkbepS34dkkIc9iukgy400g.m3u8";
const posterFallback = "https://images.unsplash.com/photo-1647356191320-d7a1f80ca777?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxhYnN0cmFjdCUyMGRhcmslMjB0ZWNobm9sb2d5JTIwbmV1cmFsJTIwbmV0d29ya3xlbnwxfHx8fDE3Njg5NzIyNTV8MA&ixlib=rb-4.1.0&q=80&w=1080";

export default function LandingPage() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [videoLoaded, setVideoLoaded] = useState(false);
  const [stats, setStats] = useState<any>({
    active_flights_count: 0,
    total_airports_count: 0,
    total_airlines_count: 0,
    active_anomalies_count: 0,
    average_delay_minutes: 0,
    total_telemetry_count: 0,
    total_predictions_count: 0,
    latest_anomaly_description: "Checking airspace safety status..."
  });
  const [dataSource, setDataSource] = useState<"connected" | "demo">("demo");

  useEffect(() => {
    async function fetchStats() {
      try {
        const res = await fetch(`${API_BASE_URL}/analytics/global-stats`);
        if (res.ok) {
          const data = await res.json();
          setStats(data);
          setDataSource("connected");
        }
      } catch (e) {
        console.warn("Failed to connect to backend analytics.", e);
        setDataSource("demo");
      }
    }
    fetchStats();
    const interval = setInterval(fetchStats, 4000);
    return () => clearInterval(interval);
  }, []);

  // HLS Video Stream initialization
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    let hls: Hls | null = null;

    if (Hls.isSupported()) {
      hls = new Hls({
        maxMaxBufferLength: 10,
        enableWorker: true
      });
      hls.loadSource(videoSrc);
      hls.attachMedia(video);
      hls.on(Hls.Events.MANIFEST_PARSED, () => {
        setVideoLoaded(true);
        video.play().catch((e) => console.log("Auto-play prevented:", e));
      });
      return () => {
        if (hls) {
          hls.destroy();
        }
      };
    } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
      video.src = videoSrc;
      const handleMetadata = () => {
        setVideoLoaded(true);
        video.play().catch((e) => console.log("Auto-play prevented:", e));
      };
      video.addEventListener("loadedmetadata", handleMetadata);
      return () => {
        video.removeEventListener("loadedmetadata", handleMetadata);
      };
    }
  }, []);

  return (
    <div className="relative w-full min-h-screen bg-[#000000] text-white overflow-x-hidden font-instrument-sans select-none scroll-smooth flex flex-col justify-start">
      
      {/* ==================== NAVBAR COMPONENT ==================== */}
      <nav className="fixed top-0 left-0 w-full z-50 bg-transparent px-6 py-4 flex items-center justify-between">
        
        {/* Left Section: Sunburst Icon Logo */}
        <Link href="/" className="flex items-center space-x-2 group">
          <svg
            className="w-8 h-8 text-white transition-transform duration-500 group-hover:rotate-180"
            viewBox="0 0 100 100"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            {/* Sunburst Rays */}
            <path d="M50 5v15M50 80v15M5 50h15M80 50h15" stroke="currentColor" strokeWidth="6" strokeLinecap="round"/>
            <path d="M18.2 18.2l10.6 10.6M71.2 71.2l10.6 10.6M18.2 81.8l10.6-10.6M71.2 28.8l10.6-10.6" stroke="currentColor" strokeWidth="6" strokeLinecap="round"/>
            <circle cx="50" cy="50" r="16" stroke="currentColor" strokeWidth="6" fill="transparent" className="group-hover:fill-white/10 transition-colors"/>
          </svg>
          <span className="font-bold tracking-wider text-xl bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-300">
            SKYLINE<span className="text-[#3054ff]">IQ</span>
          </span>
        </Link>

        {/* Center Section: Navigation Links */}
        <div className="hidden md:flex items-center gap-8">
          <div className="relative group cursor-pointer flex items-center gap-1 text-white/80 hover:text-white text-sm font-medium transition-colors">
            <span>Products</span>
            <ChevronDown className="w-4 h-4 transition-transform duration-300 group-hover:rotate-180" />
            
            {/* Simple dropdown menu on hover */}
            <div className="absolute top-full left-1/2 -translate-x-1/2 mt-2 w-48 bg-black/90 border border-white/10 rounded-xl p-2 opacity-0 scale-95 pointer-events-none group-hover:opacity-100 group-hover:scale-100 group-hover:pointer-events-auto transition-all duration-300 backdrop-blur-md">
              <Link href="/dashboard" className="block px-4 py-2 hover:bg-white/5 rounded-lg text-xs transition-colors">Telemetry Dashboard</Link>
              <Link href="/map" className="block px-4 py-2 hover:bg-white/5 rounded-lg text-xs transition-colors">Real-Time Airspace Map</Link>
              <Link href="/airlines" className="block px-4 py-2 hover:bg-white/5 rounded-lg text-xs transition-colors">Airline Analytics</Link>
              <Link href="/airports" className="block px-4 py-2 hover:bg-white/5 rounded-lg text-xs transition-colors">Airport Congestion Hub</Link>
            </div>
          </div>
          <Link href="/dashboard" className="text-white/80 hover:text-white text-sm font-medium transition-colors">
            Customer Stories
          </Link>
          <a href="#features" className="text-white/80 hover:text-white text-sm font-medium transition-colors">
            Resources
          </a>
          <Link href="/assistant" className="text-white/80 hover:text-white text-sm font-medium transition-colors">
            AI Assistant
          </Link>
        </div>

        {/* Right Section: Action Buttons */}
        <div className="flex items-center gap-6">
          <Link href="/assistant" className="hidden sm:block text-white/80 hover:text-white text-sm font-semibold transition-colors">
            Book A Demo
          </Link>
          <Link
            href="/dashboard"
            className="bg-white text-black hover:bg-slate-200 text-sm font-semibold rounded-full px-5 py-2.5 transition-all duration-300 hover:scale-105 shadow-[0_0_20px_rgba(255,255,255,0.2)]"
          >
            Get Started
          </Link>
        </div>
      </nav>

      {/* ==================== HERO SECTION COMPONENT ==================== */}
      <section className="relative w-full min-h-screen flex flex-col items-center justify-center px-4 overflow-hidden pt-24 pb-16">
        
        {/* Background HLS Video Layer */}
        <div className="absolute inset-0 w-full h-full z-0 overflow-hidden">
          <video
            ref={videoRef}
            className="w-full h-full object-cover opacity-60 pointer-events-none transition-opacity duration-1000"
            muted
            loop
            playsInline
            poster={posterFallback}
          />
          {/* Black overlay with slight blur to match specs */}
          <div className="absolute inset-0 bg-black/60 backdrop-blur-[2px] z-1" />
        </div>

        {/* Decorative Gradients */}
        <div className="absolute top-[-20%] left-[20%] w-[600px] h-[600px] bg-blue-900/20 rounded-full blur-[120px] mix-blend-screen pointer-events-none z-1" />
        <div className="absolute bottom-[-10%] right-[20%] w-[500px] h-[500px] bg-indigo-900/20 rounded-full blur-[120px] mix-blend-screen pointer-events-none z-1" />

        {/* ==================== 3D ANIMATED AIRCRAFT (CUSTOM INTEGRATION) ==================== */}
        <div className="absolute inset-0 pointer-events-none z-2">
          
          {/* Primary Main Plane (Upper Right Sector) */}
          <motion.div
            initial={{ x: "-20vw", y: "30vh", scale: 0.7, rotate: 12, opacity: 0 }}
            animate={{ 
              x: "110vw", 
              y: "5vh", 
              scale: [0.7, 0.9, 1.1],
              rotate: [12, 10, 8],
              opacity: [0, 1, 1, 0]
            }}
            transition={{
              duration: 25,
              ease: "linear",
              repeat: Infinity,
              repeatType: "loop"
            }}
            className="absolute top-0 left-0 w-[420px] h-[220px]"
            style={{
              perspective: "1000px",
              transformStyle: "preserve-3d"
            }}
          >
            {/* SVG Aircraft with 3D gradients and lights */}
            <div className="relative w-full h-full" style={{ transform: "rotateX(20deg) rotateY(-20deg)" }}>
              
              {/* Contrail trail lines */}
              <svg className="absolute right-[90%] top-[45%] w-[400px] h-[60px] overflow-visible opacity-50" viewBox="0 0 400 60">
                <defs>
                  <linearGradient id="contrailGrad" x1="100%" y1="0%" x2="0%" y2="0%">
                    <stop offset="0%" stopColor="#3054ff" stopOpacity="0.4" />
                    <stop offset="50%" stopColor="#ffffff" stopOpacity="0.15" />
                    <stop offset="100%" stopColor="#ffffff" stopOpacity="0" />
                  </linearGradient>
                </defs>
                <path d="M 400,20 Q 250,5 0,2" fill="none" stroke="url(#contrailGrad)" strokeWidth="3" strokeDasharray="5, 3" />
                <path d="M 400,40 Q 250,55 0,58" fill="none" stroke="url(#contrailGrad)" strokeWidth="3" strokeDasharray="5, 3" />
              </svg>

              {/* Main Jet Body */}
              <svg viewBox="0 0 500 200" className="w-full h-full drop-shadow-[0_20px_50px_rgba(0,0,0,0.8)]">
                <defs>
                  <linearGradient id="fuselage" x1="0%" y1="30%" x2="100%" y2="70%">
                    <stop offset="0%" stopColor="#1e293b" />
                    <stop offset="40%" stopColor="#475569" />
                    <stop offset="70%" stopColor="#cbd5e1" />
                    <stop offset="100%" stopColor="#0f172a" />
                  </linearGradient>
                  <linearGradient id="wingShadow" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#0f172a" stopOpacity="0.9" />
                    <stop offset="100%" stopColor="#1e293b" stopOpacity="0.3" />
                  </linearGradient>
                </defs>
                
                {/* Tail Fin */}
                <path d="M 120,80 L 70,20 L 95,20 L 155,80 Z" fill="url(#fuselage)" />
                <path d="M 70,20 L 75,20 L 125,80 L 120,80 Z" fill="#3054ff" opacity="0.8" />
                
                {/* Left wing (pointing away, shorter due to perspective) */}
                <path d="M 230,85 L 140,40 L 160,35 L 260,82 Z" fill="url(#wingShadow)" />
                
                {/* Main Fuselage tube */}
                <ellipse cx="250" cy="90" rx="140" ry="16" fill="url(#fuselage)" />
                
                {/* Cockpit windshield */}
                <path d="M 360,84 Q 380,88 385,90 Q 380,92 360,94 Z" fill="#00E5FF" opacity="0.7" />
                
                {/* Right wing (pointing forward towards viewer) */}
                <path d="M 240,95 L 180,165 L 210,170 L 290,95 Z" fill="url(#fuselage)" />
                {/* Wing leading edge highlight */}
                <path d="M 240,95 L 180,165 L 183,165 L 245,95 Z" fill="#cbd5e1" opacity="0.8" />

                {/* Right Engine */}
                <ellipse cx="230" cy="115" rx="22" ry="10" fill="#334155" />
                <ellipse cx="234" cy="115" rx="16" ry="7" fill="#0f172a" />
                <circle cx="234" cy="115" r="5" fill="#3054ff" opacity="0.8" className="animate-pulse" />

                {/* Left Engine */}
                <ellipse cx="210" cy="74" rx="16" ry="8" fill="#1e293b" />
                <circle cx="212" cy="74" r="4" fill="#3054ff" opacity="0.5" />
              </svg>

              {/* Blinking wingtip navigation lights */}
              {/* Left wingtip - Red strobe */}
              <div className="absolute top-[34px] left-[138px] w-2.5 h-2.5 bg-red-500 rounded-full shadow-[0_0_12px_#ef4444] animate-[ping_1.2s_infinite]" />
              
              {/* Right wingtip - Green strobe */}
              <div className="absolute top-[168px] left-[178px] w-2.5 h-2.5 bg-emerald-500 rounded-full shadow-[0_0_12px_#10b981] animate-[ping_1s_infinite]" />
              
              {/* Fuselage/Tail beacon - Flashing white strobe */}
              <div className="absolute top-[18px] left-[68px] w-3 h-3 bg-white rounded-full shadow-[0_0_15px_#ffffff] animate-[pulse_0.4s_infinite]" />
            </div>
          </motion.div>

          {/* Secondary Plane (Far Background, left-bound) */}
          <motion.div
            initial={{ x: "110vw", y: "45vh", scale: 0.35, rotate: -8, opacity: 0 }}
            animate={{ 
              x: "-20vw", 
              y: "60vh", 
              scale: 0.35,
              rotate: -8,
              opacity: [0, 0.7, 0.7, 0]
            }}
            transition={{
              duration: 35,
              ease: "linear",
              repeat: Infinity,
              repeatType: "loop",
              delay: 8
            }}
            className="absolute top-0 left-0 w-[200px] h-[100px] opacity-60"
          >
            <div className="relative w-full h-full" style={{ transform: "rotateX(10deg) rotateY(15deg)" }}>
              {/* Tail contrail */}
              <svg className="absolute left-[90%] top-[45%] w-[250px] h-[20px] overflow-visible opacity-30" viewBox="0 0 250 20">
                <line x1="0" y1="10" x2="250" y2="10" stroke="#ffffff" strokeWidth="2" strokeDasharray="3, 3" />
              </svg>
              
              {/* Plane Icon Silhouette */}
              <svg viewBox="0 0 100 50" className="w-full h-full fill-slate-500">
                <path d="M10,25 L35,10 L45,10 L35,23 L75,23 L85,25 L75,27 L35,27 L45,40 L35,40 Z" />
              </svg>
              {/* Blinking red beacon */}
              <div className="absolute top-[23px] left-[83px] w-1.5 h-1.5 bg-red-500 rounded-full shadow-[0_0_8px_#ef4444] animate-[ping_0.8s_infinite]" />
            </div>
          </motion.div>
        </div>

        {/* ==================== TELEMETRY HUD CALLOUTS ==================== */}
        <div className="absolute inset-0 pointer-events-none z-3 max-w-7xl mx-auto hidden lg:block">
          
          {/* Card 1: Top-Left (AI Telemetry Ingest) */}
          <motion.div 
            initial={{ opacity: 0, x: -30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 1, duration: 0.8 }}
            className="absolute top-[22%] left-[6%] p-3.5 bg-black/60 border border-white/10 rounded-2xl backdrop-blur-md shadow-2xl flex items-center gap-3"
          >
            <div className="w-2.5 h-2.5 bg-[#3054ff] rounded-full animate-ping" />
            <div className="text-left font-mono">
              <p className="text-[10px] text-white/50 uppercase tracking-widest">Total Telemetry Ingest</p>
              <p className="text-xs font-semibold text-white">{(stats.total_telemetry_count || 12482).toLocaleString()} packets</p>
            </div>
          </motion.div>

          {/* Dotted connecting line from Card 1 */}
          <svg className="absolute top-[28%] left-[17%] w-[120px] h-[60px] opacity-20" viewBox="0 0 120 60">
            <path d="M 0,0 C 40,0 80,40 120,50" fill="none" stroke="white" strokeWidth="1" strokeDasharray="3, 3" />
          </svg>

          {/* Card 2: Center-Top (CPR Decoding Precision) */}
          <motion.div 
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 1.3, duration: 0.8 }}
            className="absolute top-[18%] left-[45%] p-3.5 bg-black/60 border border-white/10 rounded-2xl backdrop-blur-md shadow-2xl flex items-center gap-3"
          >
            <div className="w-2.5 h-2.5 bg-[#00E5FF] rounded-full animate-pulse" />
            <div className="text-left font-mono">
              <p className="text-[10px] text-[#00E5FF] uppercase tracking-widest">AI Predictions Performed</p>
              <p className="text-xs font-semibold text-white">{(stats.total_predictions_count || 120).toLocaleString()} forecasts</p>
            </div>
            {/* Mini SVG graph */}
            <svg className="w-10 h-6 text-emerald-400" viewBox="0 0 40 20" fill="none">
              <path d="M0,15 L8,12 L16,14 L24,5 L32,8 L40,2" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </motion.div>

          {/* Card 3: Middle-Right (AI Anomalies flagged) */}
          <motion.div 
            initial={{ opacity: 0, x: 30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 1.6, duration: 0.8 }}
            className="absolute top-[35%] right-[8%] p-3.5 bg-black/60 border border-red-500/20 rounded-2xl backdrop-blur-md shadow-2xl flex items-center gap-3"
          >
            <div className="w-2.5 h-2.5 bg-red-500 rounded-full animate-ping" />
            <div className="text-left font-mono">
              <p className="text-[10px] text-red-400 uppercase tracking-widest">Latest Airspace Threat</p>
              <p className="text-xs font-semibold text-white">{stats.latest_anomaly_description}</p>
            </div>
          </motion.div>

          {/* Card 4: Bottom-Left (Active Airspace Flights) */}
          <motion.div 
            initial={{ opacity: 0, x: -30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 1.8, duration: 0.8 }}
            className="absolute bottom-[20%] left-[8%] p-3.5 bg-black/60 border border-white/10 rounded-2xl backdrop-blur-md shadow-2xl flex items-center gap-3"
          >
            <div className="w-2.5 h-2.5 bg-emerald-400 rounded-full animate-pulse" />
            <div className="text-left font-mono">
              <p className="text-[10px] text-white/50 uppercase tracking-widest">Active Airspace</p>
              <p className="text-xs font-semibold text-white">{stats.active_flights_count} Flights Tracked</p>
            </div>
          </motion.div>

          {/* Card 5: Bottom-Right (Live Signal Streams) */}
          <motion.div 
            initial={{ opacity: 0, x: 30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 2, duration: 0.8 }}
            className="absolute bottom-[22%] right-[10%] p-3.5 bg-black/60 border border-white/10 rounded-2xl backdrop-blur-md shadow-2xl flex items-center gap-3"
          >
            <div className="w-2.5 h-2.5 bg-[#3054ff] rounded-full animate-ping" />
            <div className="text-left font-mono">
              <p className="text-[10px] text-white/50 uppercase tracking-widest">Control Centers</p>
              <p className="text-xs font-semibold text-white">{stats.total_airports_count} Hubs Configured</p>
            </div>
          </motion.div>

        </div>

        {/* ==================== HERO CONTENT CONTAINER ==================== */}
        <div className="relative max-w-5xl mx-auto flex flex-col items-center text-center z-10 mt-20 space-y-8">
          
          {dataSource === "demo" && (
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.1, duration: 0.5 }}
              className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-[#3054ff]/10 border border-[#3054ff]/35 text-[#00E5FF] text-[10px] font-mono uppercase tracking-widest"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-[#00E5FF] animate-ping" />
              <span>Simulation Mode Active</span>
            </motion.div>
          )}

          {/* Pre-headline (Instrument Serif) */}
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="font-instrument-serif text-3xl sm:text-5xl lg:text-[48px] leading-[1.1] text-white italic font-normal tracking-wide"
          >
            Aviation intelligence at the speed of thought
          </motion.p>

          {/* Main Headline (Instrument Sans) */}
          <motion.h1
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.2, duration: 0.6 }}
            className="font-instrument-sans font-semibold text-6xl sm:text-8xl lg:text-[136px] leading-[0.9] tracking-tighter bg-clip-text text-transparent bg-gradient-to-b from-white via-white to-[#b4c0ff] select-none"
          >
            Fly Smarter
          </motion.h1>

          {/* Subheadline (Instrument Sans) */}
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 0.7 }}
            transition={{ delay: 0.4, duration: 0.6 }}
            className="font-instrument-sans text-lg sm:text-[20px] leading-[1.65] text-white/70 max-w-xl mx-auto font-normal"
          >
            Real-time global tracking, CPR telemetry decoding, and predictive machine learning delay forecasting in seconds with our advanced AI engine.
          </motion.p>

          {/* CTA Buttons Container */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6, duration: 0.5 }}
            className="flex flex-col sm:flex-row items-center justify-center gap-6"
          >
            {/* Primary Button */}
            <Link
              href="/dashboard"
              className="group relative flex items-center pl-6 pr-2 py-2 bg-white rounded-full transition-all duration-300 hover:scale-105 hover:shadow-[0_0_25px_rgba(255,255,255,0.45)]"
            >
              <span className="font-instrument-sans font-medium text-lg text-[#0a0400]">
                Start Tracking Free
              </span>
              <div className="ml-4 w-10 h-10 rounded-full bg-[#3054ff] group-hover:bg-[#2040e0] flex items-center justify-center transition-colors">
                <ArrowRight className="w-5 h-5 text-white" />
              </div>
            </Link>

            {/* Secondary Button */}
            <Link
              href="/map"
              className="group flex items-center gap-2 px-5 py-3 text-white/70 hover:text-white rounded-xl backdrop-blur-sm hover:bg-white/5 border border-white/10 transition-all duration-300"
            >
              <span className="font-instrument-sans text-sm font-medium">See Live Map</span>
              <ArrowRight className="w-4 h-4 transition-transform duration-300 group-hover:translate-x-1" />
            </Link>
          </motion.div>

        </div>

        {/* ==================== PARTNERS & TRUSTED BY GRID ==================== */}
        <div className="relative w-full max-w-5xl mx-auto z-10 mt-28 text-center space-y-6">
          <p className="text-[10px] font-mono tracking-[0.2em] text-white/40 uppercase">
            Built for the teams who move aviation forward
          </p>
          <div className="flex flex-wrap items-center justify-center gap-x-16 gap-y-8 opacity-40 hover:opacity-75 transition-opacity duration-500">
            <span className="text-white text-lg font-bold tracking-widest font-mono">FLEET OPS</span>
            <span className="text-white text-lg font-bold tracking-widest font-mono">AIRPORTS</span>
            <span className="text-white text-lg font-bold tracking-widest font-mono">DISPATCH</span>
            <div className="flex items-center gap-1">
              <svg className="w-4 h-4 fill-current text-white" viewBox="0 0 24 24">
                <path d="M24 22.525H0L12 1.475L24 22.525Z" />
              </svg>
              <span className="text-white text-sm font-semibold tracking-wider font-sans">Ground teams</span>
            </div>
            {/* Cloudflare */}
            <div className="flex items-center gap-1.5">
              <svg className="w-5 h-5 fill-current text-white" viewBox="0 0 24 24">
                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 14.5c0 .28-.22.5-.5.5h-1c-.28 0-.5-.22-.5-.5v-1c0-.28.22-.5.5-.5h1c.28 0.5.22.5.5.5v1zm0-3c0 .28-.22.5-.5.5h-1c-.28 0-.5-.22-.5-.5v-4c0-.28.22-.5.5-.5h1c.28 0 .5.22.5.5v4z" />
              </svg>
              <span className="text-white text-sm font-semibold tracking-wider font-sans">Safety teams</span>
            </div>
          </div>
        </div>

      </section>

      {false && <>
      {/* Legacy marketing section retained temporarily as design reference. */}
      <section id="features" className="relative w-full z-10 bg-black/90 py-24 border-t border-white/5">
        
        {/* Decorative Grid Backdrop */}
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#111_1px,transparent_1px),linear-gradient(to_bottom,#111_1px,transparent_1px)] bg-[size:4rem_4rem] opacity-30" />

        <div className="relative max-w-5xl mx-auto px-6 space-y-16">
          <div className="text-center space-y-4">
            <span className="text-xs font-mono text-[#3054ff] uppercase tracking-[0.25em]">
              The AI Airspace Platform
            </span>
            <h2 className="text-3xl sm:text-5xl font-semibold tracking-tight font-instrument-sans bg-clip-text text-transparent bg-gradient-to-b from-white to-slate-400">
              Enterprise Aviation Intelligence
            </h2>
            <p className="text-white/60 max-w-lg mx-auto text-sm">
              Ingest telemetry, decode ADS-B message fields, analyze airspace trends, and detect anomalies instantly.
            </p>
          </div>

          {/* Cards Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            
            {/* Feature 1: Real-time Telemetry Ingestion */}
            <div className="relative group p-6 bg-white/[0.02] hover:bg-white/[0.05] border border-white/10 hover:border-white/20 rounded-2xl transition-all duration-300 flex flex-col justify-between h-[220px]">
              <div className="space-y-4">
                <div className="w-10 h-10 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400 group-hover:scale-110 transition-transform">
                  <Activity className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-lg text-white font-instrument-sans">
                  Real-time Ingestion
                </h3>
                <p className="text-white/50 text-xs leading-relaxed">
                  Low-latency processing of millions of raw ADS-B & CPR messages per second.
                </p>
              </div>
              <span className="text-[10px] text-white/30 font-mono">Telemetry Layer</span>
            </div>

            {/* Feature 2: AI Anomaly Detection */}
            <div className="relative group p-6 bg-white/[0.02] hover:bg-white/[0.05] border border-white/10 hover:border-white/20 rounded-2xl transition-all duration-300 flex flex-col justify-between h-[220px]">
              <div className="space-y-4">
                <div className="w-10 h-10 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400 group-hover:scale-110 transition-transform">
                  <ShieldAlert className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-lg text-white font-instrument-sans">
                  Anomaly Scanning
                </h3>
                <p className="text-white/50 text-xs leading-relaxed">
                  ML alerts detect GPS spoofing, physics violations, and squawk emergencies.
                </p>
              </div>
              <span className="text-[10px] text-white/30 font-mono">Cognitive Layer</span>
            </div>

            {/* Feature 3: Predictive Delay Models */}
            <div className="relative group p-6 bg-white/[0.02] hover:bg-white/[0.05] border border-white/10 hover:border-white/20 rounded-2xl transition-all duration-300 flex flex-col justify-between h-[220px]">
              <div className="space-y-4">
                <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 group-hover:scale-110 transition-transform">
                  <MapPin className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-lg text-white font-instrument-sans">
                  Predictive Delays
                </h3>
                <p className="text-white/50 text-xs leading-relaxed">
                  Predict airport disruption index and airspace routing conflicts.
                </p>
              </div>
              <span className="text-[10px] text-white/30 font-mono">Forecast Layer</span>
            </div>

            {/* Feature 4: Copilot AI Assistant */}
            <div className="relative group p-6 bg-white/[0.02] hover:bg-white/[0.05] border border-white/10 hover:border-white/20 rounded-2xl transition-all duration-300 flex flex-col justify-between h-[220px]">
              <div className="space-y-4">
                <div className="w-10 h-10 rounded-xl bg-[#00E5FF]/10 border border-[#00E5FF]/20 flex items-center justify-center text-[#00E5FF] group-hover:scale-110 transition-transform">
                  <Sparkles className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-lg text-white font-instrument-sans">
                  Aviation Copilot
                </h3>
                <p className="text-white/50 text-xs leading-relaxed">
                  Query airports, fleets, delays, and routes via natural language LLM.
                </p>
              </div>
              <span className="text-[10px] text-white/30 font-mono">Interface Layer</span>
            </div>

          </div>
        </div>
      </section>

      {/* Footer component */}
      <footer className="relative w-full z-10 py-12 bg-black text-center text-white/40 border-t border-white/5 text-xs">
        <p>© 2026 SkylineIQ. All rights reserved. Built for global airspace tracking intelligence.</p>
      </footer>
      </>}

      <MarketingSections
        dataSource={dataSource}
        flights={stats.active_flights_count}
        airports={stats.total_airports_count}
        predictions={stats.total_predictions_count}
      />

    </div>
  );
}
