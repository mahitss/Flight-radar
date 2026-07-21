"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { 
  Plane, 
  Map, 
  Building2, 
  LineChart, 
  Sparkles, 
  LayoutDashboard,
  History,
  Bell,
  HeartPulse,
  Search
} from "lucide-react";

export default function SidebarNav() {
  const pathname = usePathname();

  if (pathname === "/") return null;

  const navItems = [
    { name: "Overview", href: "/dashboard", icon: LayoutDashboard },
    { name: "Live Tracking", href: "/map", icon: Map },
    { name: "Search", href: "/search", icon: Search },
    { name: "Airports", href: "/airports", icon: Building2 },
    { name: "Airlines", href: "/airlines", icon: LineChart },
    { name: "AI Assistant", href: "/assistant", icon: Sparkles },
    { name: "Historical replay", href: "/replay", icon: History },
    { name: "Notifications", href: "/notifications", icon: Bell },
    { name: "System health", href: "/health", icon: HeartPulse },
  ];

  return (
    <>
    <aside className="hidden md:flex w-64 bg-slate-950/80 border-r border-slate-800/60 flex-col justify-between h-screen shrink-0 backdrop-blur-md">
      {/* Header / Brand */}
      <div className="p-6 border-b border-slate-900">
        <Link href="/" className="flex items-center space-x-3 group">
          <div className="bg-[#00E5FF]/10 p-2 rounded-lg border border-[#00E5FF]/20 group-hover:border-[#00E5FF]/50 transition-all duration-300">
            <Plane className="h-6 w-6 text-[#00E5FF] animate-pulse" />
          </div>
          <div>
            <h1 className="font-bold text-lg tracking-wider bg-clip-text text-transparent bg-gradient-to-r from-slate-100 to-slate-300">
              SKYLINE<span className="text-[#00E5FF]">IQ</span>
            </h1>
            <span className="text-[10px] text-slate-500 tracking-widest font-mono uppercase block -mt-1">
              Aviation Intelligence
            </span>
          </div>
        </Link>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-4 py-6 space-y-2 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = pathname === item.href;
          
          return (
            <Link
              key={item.name}
              href={item.href}
              className={`flex items-center space-x-3 px-4 py-3 rounded-xl transition-all duration-300 group ${
                isActive
                  ? "bg-[#00E5FF]/10 text-[#00E5FF] border border-[#00E5FF]/20 shadow-[0_0_15px_rgba(0,229,255,0.05)]"
                  : "text-slate-400 hover:text-slate-100 hover:bg-slate-900/60"
              }`}
            >
              <Icon className={`h-5 w-5 transition-transform duration-300 group-hover:scale-110 ${
                isActive ? "text-[#00E5FF]" : "text-slate-400 group-hover:text-slate-300"
              }`} />
              <span className="text-sm font-medium">{item.name}</span>
            </Link>
          );
        })}
      </nav>

      {/* Footer Status Panel */}
      <div className="p-4 border-t border-slate-900 bg-slate-950/40">
        <div className="flex items-center space-x-3 px-2 py-2 rounded-lg bg-emerald-500/5 border border-emerald-500/10">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
          </span>
          <div className="min-w-0">
            <p className="text-xs font-semibold text-emerald-400 tracking-wider">LIVE INGESTION</p>
            <p className="text-[9px] text-slate-500 font-mono overflow-hidden text-ellipsis whitespace-nowrap">
              Feed status verified in workspace
            </p>
          </div>
        </div>
      </div>
    </aside>
    <nav aria-label="Mobile navigation" className="fixed inset-x-0 bottom-0 z-50 flex items-center justify-around border-t border-slate-800/80 bg-slate-950/95 px-2 py-2 backdrop-blur-xl md:hidden">
      {navItems.slice(0, 5).map((item) => {
        const Icon = item.icon;
        const isActive = pathname === item.href;
        return <Link key={item.name} href={item.href} aria-current={isActive ? "page" : undefined} className={`flex min-w-0 flex-1 flex-col items-center gap-1 rounded-lg px-1 py-1.5 text-[10px] ${isActive ? "text-cyan-300" : "text-slate-500"}`}><Icon className="h-4 w-4"/><span className="max-w-full truncate">{item.name}</span></Link>;
      })}
    </nav>
    </>
  );
}
