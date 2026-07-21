"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowLeft, LoaderCircle, Search, SlidersHorizontal } from "lucide-react";
import { apiUrl } from "@/lib/api";

type SearchResult = { type: "flight" | "airport" | "airline"; id: string; title: string; detail: string; status?: string; href: string };
type SearchResponse = { query: string; total: number; results: SearchResult[] };

export default function SearchExperience() {
  const [query, setQuery] = useState("");
  const [data, setData] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); inputRef.current?.focus(); }
      if (event.key === "Escape") { setQuery(""); setData(null); inputRef.current?.blur(); }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  useEffect(() => {
    const normalized = query.trim();
    if (normalized.length < 2) {
      const clearTimer = window.setTimeout(() => { setData(null); setError(""); setLoading(false); }, 0);
      return () => window.clearTimeout(clearTimer);
    }
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setLoading(true); setError("");
      try {
        const response = await fetch(`${apiUrl("/search")}?q=${encodeURIComponent(normalized)}`, { signal: controller.signal, headers: { Accept: "application/json" } });
        if (!response.ok) throw new Error(`Search service returned ${response.status}`);
        setData(await response.json() as SearchResponse);
      } catch (cause) {
        if ((cause as Error).name !== "AbortError") { setError("Search is temporarily unavailable. Check your connection and retry."); setData(null); }
      } finally { if (!controller.signal.aborted) setLoading(false); }
    }, 220);
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [query]);

  return <main className="min-h-full bg-[#0b0f17] p-5 sm:p-8 lg:p-10"><div className="mx-auto max-w-5xl"><Link href="/dashboard" className="mb-10 inline-flex items-center gap-2 text-xs text-slate-500 transition hover:text-slate-200"><ArrowLeft className="h-3.5 w-3.5" />Command center</Link><div className="mb-9 border-b border-slate-800 pb-7"><p className="mb-2 text-[11px] font-mono uppercase tracking-[.2em] text-cyan-300">Universal search</p><h1 className="text-3xl font-semibold tracking-tight text-slate-100 sm:text-4xl">Find the signal, not the menu.</h1><p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-400">Search the connected SkylineIQ aviation index by callsign, airport, airline, registration, route, country or city.</p></div><div className="grid gap-6 lg:grid-cols-[1.35fr_.65fr]"><section><label className="flex items-center gap-3 rounded-2xl border border-cyan-300/30 bg-slate-900 px-5 py-4 shadow-[0_0_35px_rgba(34,211,238,.06)]"><Search className="h-5 w-5 text-cyan-300"/><input ref={inputRef} autoFocus value={query} onChange={event => setQuery(event.target.value)} placeholder="Search a flight, airport, airline or ICAO…" className="w-full bg-transparent text-sm text-slate-100 outline-none placeholder:text-slate-500" aria-label="Search aviation records"/><kbd className="hidden rounded border border-slate-700 px-1.5 py-0.5 text-[10px] text-slate-500 sm:block">⌘ K</kbd></label><div className="mt-5 overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/50" aria-live="polite">{loading ? <div className="flex items-center gap-3 p-8 text-sm text-slate-400"><LoaderCircle className="h-4 w-4 animate-spin text-cyan-300"/>Searching aviation index…</div> : error ? <div className="p-8"><p className="text-sm text-rose-300">{error}</p><button onClick={() => setQuery(`${query} `)} className="mt-3 text-xs text-cyan-300 hover:text-cyan-100">Retry search</button></div> : data?.results.length ? data.results.map(record => <Link href={record.href} key={`${record.type}-${record.id}`} className="flex items-center justify-between gap-4 border-b border-slate-800 p-5 last:border-0 hover:bg-slate-800/70"><div className="flex min-w-0 items-center gap-4"><span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-cyan-300/10 text-[10px] font-mono text-cyan-300">{record.type.slice(0, 2).toUpperCase()}</span><div className="min-w-0"><p className="font-medium text-slate-100">{record.title}</p><p className="truncate text-sm text-slate-400">{record.detail}</p></div></div>{record.status && <span className="hidden rounded-full border border-slate-700 px-2 py-1 text-[10px] font-mono uppercase text-slate-400 sm:block">{record.status}</span>}</Link>) : data ? <p className="p-10 text-center text-sm text-slate-500">No aviation records match “{data.query}”. Try an ICAO code, callsign, city or airline.</p> : <p className="p-10 text-center text-sm text-slate-500">Start typing to search the connected aviation index.</p>}</div></section><aside className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6"><SlidersHorizontal className="mb-6 h-5 w-5 text-violet-300"/><h2 className="font-medium">Search with intent</h2><p className="mt-2 text-sm leading-relaxed text-slate-400">The service queries flights, airports and airlines from the backend database. Results remain provider-backed when demo data is disabled.</p><div className="mt-7 flex flex-wrap gap-2">{["EK203", "KJFK", "Emirates", "London"].map(item => <button key={item} onClick={() => setQuery(item)} className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:border-cyan-300/50 hover:text-cyan-200">{item}</button>)}</div></aside></div></div></main>;
}
