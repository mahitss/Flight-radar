import Link from "next/link";

export default async function DocumentationRedirect({ params }: { params: Promise<{ slug: string[] }> }) {
  const { slug } = await params;
  return <main className="min-h-full bg-[#0b0f17] px-6 py-14 text-slate-100"><div className="mx-auto max-w-3xl"><p className="text-xs font-mono uppercase tracking-[.22em] text-cyan-300">SkylineIQ documentation</p><h1 className="mt-4 text-4xl font-semibold">{slug.join(" / ").replace(".md", "")}</h1><p className="mt-5 leading-relaxed text-slate-400">This documentation page is maintained in the repository source. Open the documentation index to find the architecture, deployment, API, data and security guides.</p><Link href="/documentation" className="mt-8 inline-flex rounded-xl bg-white px-4 py-2.5 text-sm font-medium text-slate-950 hover:bg-slate-200">Open documentation index</Link></div></main>;
}
