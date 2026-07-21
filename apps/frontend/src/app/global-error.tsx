"use client";

import { useEffect } from "react";

export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error("SkylineIQ global runtime error");
  }, []);
  return <html lang="en"><body className="bg-[#0b0f17] text-slate-100"><main className="grid min-h-screen place-items-center p-8 text-center"><div><h1 className="text-2xl font-semibold">SkylineIQ needs a restart</h1><p className="mt-3 text-sm text-slate-400">The application shell encountered an unexpected runtime error.</p><button type="button" onClick={() => reset()} className="mt-6 rounded-xl bg-white px-4 py-2.5 text-sm font-medium text-slate-950">Restart workspace</button></div></main></body></html>;
}
