"use client";

import dynamic from "next/dynamic";
import { Clock } from "lucide-react";

// Dynamically import the Map component with server-side rendering disabled
const AviationMap = dynamic(() => import("@/components/AviationMap"), {
  ssr: false,
  loading: () => (
    <div className="flex-1 h-screen flex flex-col items-center justify-center bg-[#0B0F17] space-y-4">
      <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-[#00E5FF]"></div>
      <div className="flex items-center space-x-2 text-slate-400 text-sm">
        <Clock className="h-4 w-4 text-[#00E5FF] animate-pulse" />
        <span>Initializing SkyPulse Global Map Canvas...</span>
      </div>
    </div>
  ),
});

export default function MapPage() {
  return <AviationMap />;
}
