import Link from "next/link";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Check,
  Database,
  Map,
  Network,
  Plane,
  Search,
  ShieldAlert,
  Sparkles,
} from "lucide-react";

type MarketingSectionsProps = {
  dataSource: "connected" | "demo";
  flights: number;
  airports: number;
  predictions: number;
};

const featureCards = [
  { icon: Map, title: "Airspace, in context", text: "Track routes, altitude, velocity and operational signals on one focused global canvas.", href: "/map", color: "text-cyan-300" },
  { icon: Activity, title: "Airport operations", text: "Turn arrivals, departures and delay pressure into a clear airport-level operating picture.", href: "/airports", color: "text-emerald-300" },
  { icon: Plane, title: "Airline intelligence", text: "Compare fleet utilization and network performance before a disruption becomes a headline.", href: "/airlines", color: "text-blue-300" },
  { icon: Sparkles, title: "Ask the copilot", text: "Find flights, interrogate anomalies and translate telemetry into a decisive next action.", href: "/assistant", color: "text-violet-300" },
  { icon: Search, title: "Find anything fast", text: "Search by flight, airport, airline, registration or ICAO with keyboard-first speed.", href: "/search", color: "text-orange-300" },
  { icon: ShieldAlert, title: "Stay ahead of risk", text: "Route meaningful events to the right team with signal, context and a durable audit trail.", href: "/notifications", color: "text-rose-300" },
];

export default function MarketingSections({ dataSource, flights, airports, predictions }: MarketingSectionsProps) {
  const sourceLabel = dataSource === "connected" ? "Workspace feed connected" : "Demo dataset — connect a provider to go live";

  return (
    <>
      <section className="relative overflow-hidden border-y border-white/10 bg-[#070b14] py-24">
        <div className="absolute inset-0 opacity-30 [background-image:radial-gradient(circle_at_50%_0%,rgba(48,84,255,.3),transparent_38%)]" />
        <div className="relative mx-auto max-w-6xl px-6">
          <div className="mb-12 flex flex-col justify-between gap-5 md:flex-row md:items-end">
            <div>
              <p className="mb-3 text-xs font-mono uppercase tracking-[.24em] text-cyan-300">The operating picture</p>
              <h2 className="max-w-xl text-3xl font-semibold tracking-tight text-white sm:text-5xl">Built for decisions, not dashboards.</h2>
            </div>
            <Link href="/dashboard" className="group inline-flex items-center gap-2 text-sm text-white/70 transition hover:text-white">
              Open the command center <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" />
            </Link>
          </div>

          <div className="overflow-hidden rounded-3xl border border-white/10 bg-[#0b1220] p-4 shadow-2xl shadow-blue-950/30 md:p-6">
            <div className="mb-6 flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-4">
              <div className="flex items-center gap-3"><span className="grid h-8 w-8 place-items-center rounded-lg bg-blue-500/15"><Activity className="h-4 w-4 text-blue-300" /></span><div><p className="text-sm font-semibold">Global operations</p><p className="text-[10px] font-mono uppercase tracking-wider text-white/40">Aviation command center</p></div></div>
              <span className="inline-flex items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-400/10 px-3 py-1 text-[10px] font-mono uppercase tracking-wider text-emerald-300"><span className="h-1.5 w-1.5 rounded-full bg-emerald-300" />{sourceLabel}</span>
            </div>
            <div className="grid gap-4 lg:grid-cols-[1.45fr_.9fr]">
              <div className="relative min-h-[280px] overflow-hidden rounded-2xl border border-white/10 bg-[radial-gradient(ellipse_at_center,rgba(35,103,190,.28),transparent_55%),linear-gradient(130deg,#0a1327,#080d18)] p-5">
                <div className="absolute inset-0 opacity-30 [background-image:linear-gradient(rgba(148,163,184,.12)_1px,transparent_1px),linear-gradient(90deg,rgba(148,163,184,.12)_1px,transparent_1px)] [background-size:42px_42px]" />
                <div className="relative flex items-center justify-between"><p className="text-xs font-mono uppercase tracking-[.2em] text-white/50">Live airspace mesh</p><span className="text-xs text-cyan-200">24.8 fps</span></div>
                <svg viewBox="0 0 620 280" className="relative mt-3 h-52 w-full" aria-label="Stylized global flight paths">
                  <defs><linearGradient id="flight-line" x1="0" x2="1"><stop stopColor="#38bdf8" stopOpacity="0"/><stop offset=".5" stopColor="#a5f3fc"/><stop offset="1" stopColor="#6366f1" stopOpacity="0"/></linearGradient></defs>
                  <ellipse cx="310" cy="140" rx="250" ry="91" fill="none" stroke="rgba(125,211,252,.23)"/><ellipse cx="310" cy="140" rx="160" ry="91" fill="none" stroke="rgba(125,211,252,.15)"/><path d="M86 162 C180 26 355 242 548 82" fill="none" stroke="url(#flight-line)" strokeWidth="2"/><path d="M96 74 C262 228 361 20 530 181" fill="none" stroke="url(#flight-line)" strokeWidth="2"/><path d="M150 206 C270 82 389 192 494 111" fill="none" stroke="url(#flight-line)" strokeWidth="2"/>
                  {[[86,162],[220,96],[334,140],[453,155],[548,82],[96,74],[530,181]].map(([cx,cy], i) => <g key={i}><circle cx={cx} cy={cy} r="7" fill="rgba(34,211,238,.12)"/><circle cx={cx} cy={cy} r="2.5" fill="#a5f3fc"/></g>)}
                </svg>
                <div className="relative grid grid-cols-3 gap-2 text-center"><div className="rounded-xl bg-black/25 p-2"><p className="text-lg font-semibold">{flights}</p><p className="text-[9px] uppercase tracking-wider text-white/40">Flights</p></div><div className="rounded-xl bg-black/25 p-2"><p className="text-lg font-semibold">{airports}</p><p className="text-[9px] uppercase tracking-wider text-white/40">Airports</p></div><div className="rounded-xl bg-black/25 p-2"><p className="text-lg font-semibold">{predictions}</p><p className="text-[9px] uppercase tracking-wider text-white/40">Forecasts</p></div></div>
              </div>
              <div className="space-y-4">
                <div className="rounded-2xl border border-white/10 bg-white/[.035] p-5"><div className="mb-5 flex items-center justify-between"><p className="text-sm font-medium">Copilot brief</p><Sparkles className="h-4 w-4 text-violet-300" /></div><p className="rounded-xl border border-violet-300/15 bg-violet-300/[.06] p-3 text-sm leading-relaxed text-white/75">“Summarize the highest-impact delay pressure across the active network.”</p><div className="mt-3 flex items-start gap-2 text-xs leading-relaxed text-cyan-100/70"><span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-cyan-300" />I&apos;ll correlate active flights, airport congestion and recent operational events.</div></div>
                <div className="rounded-2xl border border-white/10 bg-white/[.035] p-5"><div className="mb-3 flex items-center justify-between"><p className="text-sm font-medium">Network signal</p><span className="text-xs text-emerald-300">stable</span></div><svg viewBox="0 0 280 46" className="h-12 w-full"><path d="M0 38 L38 31 L72 34 L110 15 L146 24 L184 10 L216 18 L280 4" fill="none" stroke="#5eead4" strokeWidth="2"/><path d="M0 46 L0 38 L38 31 L72 34 L110 15 L146 24 L184 10 L216 18 L280 4 L280 46" fill="url(#fade)" opacity=".1"/></svg><p className="mt-2 text-[11px] text-white/40">Telemetry freshness and processing health</p></div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="bg-black py-24">
        <div className="mx-auto max-w-6xl px-6"><div className="mb-12 max-w-2xl"><p className="mb-3 text-xs font-mono uppercase tracking-[.24em] text-[#6e8aff]">One coherent workspace</p><h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">Every view answers a different operational question.</h2></div><div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">{featureCards.map(({ icon: Icon, title, text, href, color }) => <Link key={title} href={href} className="group min-h-56 rounded-2xl border border-white/10 bg-gradient-to-br from-white/[.055] to-transparent p-6 transition duration-300 hover:-translate-y-1 hover:border-white/25 hover:bg-white/[.07]"><Icon className={`mb-12 h-6 w-6 ${color}`} /><h3 className="mb-2 text-lg font-semibold">{title}</h3><p className="text-sm leading-relaxed text-white/55">{text}</p><span className="mt-5 inline-flex items-center gap-1 text-xs text-white/55 group-hover:text-white">Explore <ArrowRight className="h-3.5 w-3.5" /></span></Link>)}</div></div>
      </section>

      <section className="border-y border-white/10 bg-[#090d16] py-24"><div className="mx-auto max-w-6xl px-6"><div className="mb-12 text-center"><p className="mb-3 text-xs font-mono uppercase tracking-[.24em] text-cyan-300">Designed for real systems</p><h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">From a signal to a decision in one continuous flow.</h2></div><div className="grid gap-3 md:grid-cols-4">{[[Database,"Ingest","Provider & receiver adapters"],[Network,"Stream","Normalize and enrich events"],[ShieldAlert,"Understand","Detect the signal that matters"],[Sparkles,"Act","Explain and route the next step"]].map(([Icon, title, text]) => { const Glyph = Icon as typeof Database; return <div key={title as string} className="relative rounded-2xl border border-white/10 bg-white/[.025] p-6 md:after:absolute md:after:-right-3 md:after:top-1/2 md:after:z-10 md:after:h-px md:after:w-3 md:after:bg-cyan-300/50 last:after:hidden"><Glyph className="mb-8 h-6 w-6 text-cyan-300"/><p className="mb-1 text-sm font-semibold">{title as string}</p><p className="text-xs leading-relaxed text-white/45">{text as string}</p></div>})}</div></div></section>

      <section id="pricing" className="bg-black py-24"><div className="mx-auto max-w-6xl px-6"><div className="mb-12 text-center"><p className="mb-3 text-xs font-mono uppercase tracking-[.24em] text-[#6e8aff]">Pricing that scales with clarity</p><h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">Start with an operating picture. Expand when it earns its place.</h2></div><div className="grid gap-5 lg:grid-cols-3">{[["Explorer","For evaluating a workflow","Free","Live map workspace","Airport & airline views","Community documentation"],["Operations","For teams on the clock","Let’s talk","Everything in Explorer","Saved alert policies","Historical replay and exports"],["Enterprise","For connected networks","Custom","Private data connections","SSO, audit controls and support","Architecture and rollout partnership"]].map(([name, subtitle, price, ...items], index) => <div key={name} className={`rounded-3xl border p-7 ${index === 1 ? "border-[#6e8aff] bg-[#11183a] shadow-[0_0_60px_rgba(48,84,255,.15)]" : "border-white/10 bg-white/[.025]"}`}><p className="text-lg font-semibold">{name}</p><p className="mt-2 min-h-10 text-sm text-white/50">{subtitle}</p><p className="my-7 text-3xl font-semibold">{price}</p><Link href="/assistant" className={`mb-7 flex items-center justify-center rounded-xl px-4 py-3 text-sm font-medium transition ${index === 1 ? "bg-white text-black hover:bg-slate-200" : "border border-white/15 hover:bg-white/10"}`}>{index === 0 ? "Open workspace" : "Talk to us"}</Link><ul className="space-y-3">{items.map(item => <li key={item} className="flex gap-2 text-sm text-white/65"><Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-300"/>{item}</li>)}</ul></div>)}</div></div></section>

      <section id="faq" className="border-t border-white/10 bg-[#070b14] py-24"><div className="mx-auto grid max-w-6xl gap-12 px-6 lg:grid-cols-[.7fr_1.3fr]"><div><p className="mb-3 text-xs font-mono uppercase tracking-[.24em] text-cyan-300">FAQ</p><h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">The useful questions, answered plainly.</h2></div><div className="divide-y divide-white/10">{[["Is the flight data live?","The workspace labels its source clearly. It currently shows connected backend telemetry when available, and explicitly identifies demo data when no provider feed is configured."],["Can we connect our own data provider?","Yes. Provider adapters belong behind the backend ingestion boundary, keeping credentials out of the browser and allowing a provider to be swapped without redesigning the product."],["What is the AI copilot for?","It is an operational interface for finding, summarizing and explaining aviation data. It should cite the telemetry and events it used rather than presenting unsupported conclusions."],["Where can engineers find the API and architecture?","The repository documentation covers the API, events, database, architecture, security and operating runbooks. The links below take you to the relevant source material."]].map(([question, answer], index) => <details key={question} className="group py-5" open={index === 0}><summary className="cursor-pointer list-none pr-8 text-base font-medium marker:hidden">{question}<span className="float-right text-cyan-300 transition group-open:rotate-45">+</span></summary><p className="pt-3 pr-8 text-sm leading-relaxed text-white/55">{answer}</p></details>)}</div></div></section>

      <footer className="border-t border-white/10 bg-black py-12"><div className="mx-auto flex max-w-6xl flex-col gap-8 px-6 md:flex-row md:items-end md:justify-between"><div><p className="text-lg font-bold tracking-wider">SKYLINE<span className="text-[#3054ff]">IQ</span></p><p className="mt-2 max-w-sm text-sm text-white/45">A calm, precise operating surface for the complexity of global aviation.</p></div><div className="flex flex-wrap gap-x-6 gap-y-3 text-sm text-white/55"><Link href="/map" className="hover:text-white">Flight map</Link><Link href="/health" className="hover:text-white">System health</Link><Link href="/replay" className="hover:text-white">Replay</Link><a href="https://github.com" className="hover:text-white">GitHub</a><a href="/docs/ARCHITECTURE.md" className="inline-flex items-center gap-1 hover:text-white"><BookOpen className="h-3.5 w-3.5"/>Documentation</a></div></div><p className="mx-auto mt-10 max-w-6xl px-6 text-xs text-white/30">© 2026 SkylineIQ. Product telemetry is labeled by source; no demonstration metric is presented as a live provider feed.</p></footer>
    </>
  );
}
