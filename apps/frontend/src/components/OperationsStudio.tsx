"use client";

import { useMemo, useState } from "react";
import SearchExperience from "@/components/SearchExperience";
import Link from "next/link";
import {
  Activity,
  ArrowLeft,
  Bell,
  Check,
  CheckCheck,
  CircleAlert,
  Clock3,
  Database,
  Pause,
  Play,
  Search,
  Server,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";

type Mode = "search" | "replay" | "notifications" | "health";

const searchRecords = [
  { type: "Flight", title: "EK 203", detail: "Dubai (OMDB) → New York (KJFK)", tag: "Active · 34,000 ft" },
  { type: "Flight", title: "BA 117", detail: "London Heathrow (EGLL) → New York (KJFK)", tag: "Active · 36,000 ft" },
  { type: "Airport", title: "KJFK", detail: "John F. Kennedy International", tag: "Elevated arrivals" },
  { type: "Airport", title: "EGLL", detail: "London Heathrow", tag: "Normal operations" },
  { type: "Airline", title: "Emirates", detail: "Global network performance", tag: "12 active flights" },
  { type: "Airline", title: "British Airways", detail: "Global network performance", tag: "8 active flights" },
];

const notifications = [
  { id: 1, severity: "High", title: "Delay pressure rising at KJFK", body: "Arrival flow is trending above the configured operating threshold.", time: "4m ago", tone: "rose" },
  { id: 2, severity: "Review", title: "Flight EK 203 changed altitude", body: "A monitored flight has updated its flight level. Review route context.", time: "12m ago", tone: "amber" },
  { id: 3, severity: "Info", title: "Daily network brief is ready", body: "The last 24 hours of activity are available in Historical replay.", time: "38m ago", tone: "cyan" },
];

export default function OperationsStudio({ mode }: { mode: Mode }) {
  if (mode === "search") return <SearchExperience />;
  if (mode === "replay") return <ReplayView />;
  if (mode === "notifications") return <NotificationsView />;
  return <HealthView />;
}

function Frame({ eyebrow, title, description, children }: { eyebrow: string; title: string; description: string; children: React.ReactNode }) {
  return <div className="min-h-full bg-[#0b0f17] p-5 sm:p-8 lg:p-10"><div className="mx-auto max-w-6xl"><Link href="/dashboard" className="mb-10 inline-flex items-center gap-2 text-xs text-slate-500 transition hover:text-slate-200"><ArrowLeft className="h-3.5 w-3.5" />Command center</Link><div className="mb-9 flex flex-col gap-4 border-b border-slate-800 pb-7 md:flex-row md:items-end md:justify-between"><div><p className="mb-2 text-[11px] font-mono uppercase tracking-[.2em] text-cyan-300">{eyebrow}</p><h1 className="text-3xl font-semibold tracking-tight text-slate-100 sm:text-4xl">{title}</h1><p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-400">{description}</p></div><span className="inline-flex w-fit items-center gap-2 rounded-full border border-slate-700 bg-slate-900 px-3 py-1.5 text-[10px] font-mono uppercase tracking-wider text-slate-400"><span className="h-1.5 w-1.5 rounded-full bg-amber-300" />Workspace demo data</span></div>{children}</div></div>;
}

function SearchView() {
  const [query, setQuery] = useState("");
  const results = useMemo(() => searchRecords.filter(record => `${record.title} ${record.detail} ${record.type}`.toLowerCase().includes(query.toLowerCase())), [query]);
  return <Frame eyebrow="Universal search" title="Find the signal, not the menu." description="Search flights, airports and airlines from one keyboard-first entry point. This workspace is populated with example records until a provider is connected."><div className="grid gap-6 lg:grid-cols-[1.35fr_.65fr]"><div><label className="flex items-center gap-3 rounded-2xl border border-cyan-300/30 bg-slate-900 px-5 py-4 shadow-[0_0_35px_rgba(34,211,238,.06)]"><Search className="h-5 w-5 text-cyan-300"/><input autoFocus value={query} onChange={event => setQuery(event.target.value)} placeholder="Search a flight, airport, airline or ICAO…" className="w-full bg-transparent text-sm text-slate-100 outline-none placeholder:text-slate-500"/><kbd className="hidden rounded border border-slate-700 px-1.5 py-0.5 text-[10px] text-slate-500 sm:block">ESC</kbd></label><div className="mt-5 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/50">{results.length ? results.map(record => <Link href={record.type === "Flight" ? "/map" : record.type === "Airport" ? "/airports" : "/airlines"} key={record.title} className="flex items-center justify-between gap-4 border-b border-slate-800 p-5 last:border-0 hover:bg-slate-800/70"><div className="flex min-w-0 items-center gap-4"><span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-cyan-300/10 text-[10px] font-mono text-cyan-300">{record.type.slice(0, 2).toUpperCase()}</span><div className="min-w-0"><p className="font-medium text-slate-100">{record.title}</p><p className="truncate text-sm text-slate-400">{record.detail}</p></div></div><span className="hidden text-xs text-slate-500 sm:block">{record.tag}</span></Link>) : <p className="p-10 text-center text-sm text-slate-500">No matching records in this workspace.</p>}</div></div><aside className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6"><SlidersHorizontal className="mb-6 h-5 w-5 text-violet-300"/><h2 className="font-medium">Search with intent</h2><p className="mt-2 text-sm leading-relaxed text-slate-400">Use a callsign, airport code, airline, registration or route. Connected providers can extend this index without changing the interface.</p><div className="mt-7 space-y-2">{["EK203", "KJFK", "Emirates", "Dubai → New York"].map(item => <button key={item} onClick={() => setQuery(item)} className="mr-2 rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:border-cyan-300/50 hover:text-cyan-200">{item}</button>)}</div></aside></div></Frame>;
}

function ReplayView() {
  const [position, setPosition] = useState(62);
  const [playing, setPlaying] = useState(false);
  const events = ["Network snapshot loaded", "KJFK arrival pressure increased", "EK 203 changed altitude", "Forecast confidence recalculated"];
  return <Frame eyebrow="Historical replay" title="Move through an operation with its context intact." description="Replay keeps flight motion, operational events and explanatory context on the same timeline. The records shown here are an illustrative workspace sequence."><div className="overflow-hidden rounded-3xl border border-slate-800 bg-slate-900/50"><div className="relative min-h-[300px] overflow-hidden bg-[radial-gradient(ellipse_at_50%_45%,rgba(24,83,141,.32),transparent_55%),linear-gradient(135deg,#111827,#080c14)] p-7"><div className="absolute inset-0 opacity-30 [background-image:linear-gradient(rgba(148,163,184,.12)_1px,transparent_1px),linear-gradient(90deg,rgba(148,163,184,.12)_1px,transparent_1px)] [background-size:46px_46px]"/><div className="relative flex items-center justify-between"><div><p className="text-sm font-medium">North Atlantic operation</p><p className="mt-1 text-xs text-slate-400">14 July 2026 · 09:00–12:00 UTC</p></div><span className="rounded-full border border-slate-700 bg-slate-950/50 px-3 py-1 text-xs text-cyan-200">{String(Math.floor(position / 8) + 9).padStart(2, "0")}:42 UTC</span></div><svg viewBox="0 0 800 260" className="relative mt-8 h-44 w-full"><path d="M90 190 C190 30 350 240 470 120 S680 40 740 96" fill="none" stroke="rgba(34,211,238,.8)" strokeWidth="3" strokeDasharray="7 8"/><path d="M110 58 C280 188 394 35 690 190" fill="none" stroke="rgba(129,140,248,.55)" strokeWidth="2"/><circle cx={90 + position * 5.4} cy={190 - Math.sin(position / 17) * 75} r="7" fill="#f8fafc"/><circle cx={90 + position * 5.4} cy={190 - Math.sin(position / 17) * 75} r="15" fill="rgba(34,211,238,.15)"/></svg></div><div className="border-t border-slate-800 p-6"><div className="flex items-center gap-4"><button onClick={() => setPlaying(!playing)} className="grid h-10 w-10 place-items-center rounded-full bg-cyan-300 text-slate-950 hover:bg-cyan-200">{playing ? <Pause className="h-4 w-4"/> : <Play className="ml-0.5 h-4 w-4"/>}</button><input aria-label="Replay position" type="range" min="0" max="100" value={position} onChange={event => setPosition(Number(event.target.value))} className="h-1 flex-1 accent-cyan-300"/><span className="font-mono text-xs text-slate-400">{position}%</span></div><div className="mt-6 grid gap-2 md:grid-cols-4">{events.map((event, index) => <div key={event} className={`rounded-xl border p-3 text-xs ${position >= (index + 1) * 20 ? "border-cyan-300/30 bg-cyan-300/5 text-slate-200" : "border-slate-800 text-slate-500"}`}><Clock3 className="mb-2 h-3.5 w-3.5 text-cyan-300"/>{event}</div>)}</div></div></div></Frame>;
}

function NotificationsView() {
  const [acknowledged, setAcknowledged] = useState<number[]>([]);
  return <Frame eyebrow="Operational notifications" title="Alerts should arrive with enough context to act." description="Route meaningful events to the right team, then acknowledge them with a visible operating trail. These are example events for the local workspace."><div className="grid gap-6 lg:grid-cols-[1.4fr_.6fr]"><div className="space-y-3">{notifications.map(notification => { const done = acknowledged.includes(notification.id); const tone = notification.tone === "rose" ? "border-rose-400/25 bg-rose-400/[.045]" : notification.tone === "amber" ? "border-amber-300/25 bg-amber-300/[.04]" : "border-cyan-300/25 bg-cyan-300/[.04]"; return <article key={notification.id} className={`rounded-2xl border p-5 transition ${done ? "border-slate-800 bg-slate-900/30 opacity-55" : tone}`}><div className="flex gap-4"><CircleAlert className={`mt-0.5 h-5 w-5 shrink-0 ${notification.tone === "rose" ? "text-rose-300" : notification.tone === "amber" ? "text-amber-200" : "text-cyan-300"}`}/><div className="min-w-0 flex-1"><div className="flex flex-wrap items-center justify-between gap-2"><p className="font-medium text-slate-100">{notification.title}</p><span className="text-xs text-slate-500">{notification.time}</span></div><p className="mt-2 text-sm leading-relaxed text-slate-400">{notification.body}</p><div className="mt-4 flex items-center gap-3"><span className="rounded-full border border-slate-700 px-2 py-1 text-[10px] font-mono uppercase tracking-wider text-slate-400">{notification.severity}</span><button onClick={() => setAcknowledged(items => done ? items.filter(id => id !== notification.id) : [...items, notification.id])} className="inline-flex items-center gap-1.5 text-xs text-slate-300 hover:text-white">{done ? <><CheckCheck className="h-3.5 w-3.5 text-emerald-300"/>Acknowledged</> : <><Check className="h-3.5 w-3.5"/>Acknowledge</>}</button></div></div></div></article>})}</div><aside className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6"><Bell className="mb-6 h-5 w-5 text-cyan-300"/><h2 className="font-medium">Notification policy</h2><p className="mt-2 text-sm leading-relaxed text-slate-400">Policies should be attached to an owner, threshold and escalation rule. Connecting the notification service will replace this illustrative list with delivered events.</p><div className="mt-8 rounded-xl border border-slate-800 bg-slate-950/50 p-4"><p className="text-2xl font-semibold">{acknowledged.length}/{notifications.length}</p><p className="mt-1 text-xs text-slate-500">example events acknowledged</p></div></aside></div></Frame>;
}

function HealthView() {
  const services = [["API gateway", "Healthy", "Responding locally", "emerald"],["Telemetry processor", "Ready", "Awaiting provider connection", "amber"],["Event stream", "Healthy", "Consumer lag: 0", "emerald"],["AI service", "Ready", "Workspace endpoint available", "cyan"]];
  return <Frame eyebrow="System health" title="Know the health of the system behind the screen." description="This workspace-level view separates service readiness from provider connectivity. It deliberately does not represent a production SLA."><div className="grid gap-4 md:grid-cols-2">{services.map(([name, status, note, color]) => <article key={name} className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6"><div className="flex items-start justify-between"><span className="grid h-10 w-10 place-items-center rounded-xl bg-slate-800"><Server className="h-5 w-5 text-slate-300"/></span><span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[10px] font-mono uppercase tracking-wider ${color === "emerald" ? "bg-emerald-300/10 text-emerald-300" : color === "amber" ? "bg-amber-300/10 text-amber-200" : "bg-cyan-300/10 text-cyan-300"}`}><span className="h-1.5 w-1.5 rounded-full bg-current"/>{status}</span></div><h2 className="mt-6 font-medium">{name}</h2><p className="mt-1 text-sm text-slate-400">{note}</p><div className="mt-6 h-1 overflow-hidden rounded-full bg-slate-800"><div className={`h-full rounded-full ${color === "amber" ? "w-[58%] bg-amber-300" : "w-[92%] bg-emerald-300"}`}/></div></article>)}</div><div className="mt-6 grid gap-4 lg:grid-cols-3"><div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6"><Activity className="mb-5 h-5 w-5 text-cyan-300"/><p className="text-sm font-medium">Telemetry freshness</p><p className="mt-2 text-sm text-slate-400">Provider connection determines freshness. Configure a feed to see measured age.</p></div><div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6"><Database className="mb-5 h-5 w-5 text-violet-300"/><p className="text-sm font-medium">Data retention</p><p className="mt-2 text-sm text-slate-400">Historical replay uses the events retained by the configured database.</p></div><div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6"><ShieldCheck className="mb-5 h-5 w-5 text-emerald-300"/><p className="text-sm font-medium">Operational boundary</p><p className="mt-2 text-sm text-slate-400">For real deployment, publish measured SLOs, incident history and provider status.</p></div></div></Frame>;
}
