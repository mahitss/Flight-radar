import Link from "next/link";
import { ArrowLeft, ArrowUpRight, BookOpen, Database, LockKeyhole, Network, Rocket } from "lucide-react";

const docs = [
  ["Architecture", "How ingestion, processing, APIs and the frontend fit together.", "ARCHITECTURE.md", Network],
  ["Deployment", "Environment setup, containers, Kubernetes and operational rollout.", "DEPLOYMENT.md", Rocket],
  ["API reference", "HTTP endpoints, authentication and event contracts.", "API_REFERENCE.md", BookOpen],
  ["Data and events", "Database shape, retention decisions and stream semantics.", "DATABASE.md · EVENTS.md", Database],
  ["Security", "Authentication, secrets, threat boundaries and incident response.", "SECURITY.md", LockKeyhole],
];

export default function DocumentationPage() {
  return <main className="min-h-full bg-[#0b0f17] px-6 py-10 text-slate-100 sm:px-10"><div className="mx-auto max-w-5xl"><Link href="/" className="mb-16 inline-flex items-center gap-2 text-xs text-slate-500 hover:text-white"><ArrowLeft className="h-3.5 w-3.5"/>Back to SkylineIQ</Link><p className="mb-3 text-xs font-mono uppercase tracking-[.22em] text-cyan-300">Engineering documentation</p><h1 className="max-w-3xl text-4xl font-semibold tracking-tight sm:text-6xl">A system you can understand before you operate it.</h1><p className="mt-6 max-w-2xl text-base leading-relaxed text-slate-400">The repository documentation is the source of truth for building, deploying and operating SkylineIQ.</p><div className="mt-14 grid gap-4 md:grid-cols-2">{docs.map(([title, description, files, Icon]) => { const Glyph = Icon as typeof Network; return <a key={title as string} href={`/docs/${String(files).split(" · ")[0]}`} className="group rounded-2xl border border-slate-800 bg-slate-900/40 p-6 transition hover:-translate-y-0.5 hover:border-cyan-300/40"><Glyph className="mb-10 h-5 w-5 text-cyan-300"/><div className="flex items-end justify-between gap-4"><div><h2 className="font-medium">{title as string}</h2><p className="mt-2 text-sm leading-relaxed text-slate-400">{description as string}</p><p className="mt-4 text-[10px] font-mono uppercase tracking-wider text-slate-600">{files as string}</p></div><ArrowUpRight className="h-4 w-4 shrink-0 text-slate-500 transition group-hover:text-cyan-300"/></div></a>})}</div></div></main>;
}
