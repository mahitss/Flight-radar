import { AlertTriangle, LoaderCircle, Plane, SearchX } from "lucide-react";
import Link from "next/link";

export function LoadingState({ label = "Loading workspace" }: { label?: string }) {
  return <main className="grid min-h-[70vh] place-items-center bg-[#0b0f17] p-8"><div role="status" aria-live="polite" className="flex flex-col items-center gap-4 text-center"><span className="grid h-14 w-14 place-items-center rounded-2xl border border-cyan-300/20 bg-cyan-300/10"><LoaderCircle className="h-6 w-6 animate-spin text-cyan-300" /></span><p className="text-sm text-slate-300">{label}</p><div className="h-1 w-36 overflow-hidden rounded-full bg-slate-800"><span className="block h-full w-1/2 animate-pulse rounded-full bg-cyan-300" /></div></div></main>;
}

export function ErrorState({ title = "The workspace could not load", message = "The service may be temporarily unavailable. Retry the request or check system health.", diagnosticId, onRetry }: { title?: string; message?: string; diagnosticId?: string; onRetry?: () => void }) {
  return <main className="grid min-h-[70vh] place-items-center bg-[#0b0f17] p-8"><section role="alert" className="max-w-md rounded-3xl border border-rose-300/20 bg-rose-300/[.04] p-8 text-center"><span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-rose-300/10"><AlertTriangle className="h-6 w-6 text-rose-300" /></span><h1 className="mt-5 text-xl font-semibold text-slate-100">{title}</h1><p className="mt-3 text-sm leading-relaxed text-slate-400">{message}</p>{diagnosticId && <p className="mt-4 font-mono text-[10px] text-slate-600">Diagnostic ID: {diagnosticId}</p>}{onRetry && <button type="button" onClick={onRetry} className="mt-6 rounded-xl bg-white px-4 py-2.5 text-sm font-medium text-slate-950 transition hover:bg-slate-200 focus:outline-none focus:ring-2 focus:ring-cyan-300 focus:ring-offset-2 focus:ring-offset-rose-950">Retry request</button>}</section></main>;
}

export function NotFoundState() {
  return <main className="grid min-h-screen place-items-center bg-[#0b0f17] p-8"><section className="text-center"><span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl border border-slate-700 bg-slate-900"><SearchX className="h-6 w-6 text-slate-400" /></span><h1 className="mt-5 text-3xl font-semibold text-slate-100">Airspace not found</h1><p className="mt-3 text-sm text-slate-400">That route is outside the current operating picture.</p><Link href="/" className="mt-6 inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-medium text-slate-950 hover:bg-slate-200"><Plane className="h-4 w-4" />Return to SkylineIQ</Link></section></main>;
}
