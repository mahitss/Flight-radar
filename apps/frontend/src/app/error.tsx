"use client";

import { useEffect, useState } from "react";
import { ErrorState } from "@/components/AppState";

export default function Error({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const [diagnosticId] = useState(() => error.digest ?? globalThis.crypto?.randomUUID?.() ?? `diag-${Date.now()}`);
  useEffect(() => {
    console.error("SkylineIQ route error", { error, diagnosticId });
  }, [diagnosticId, error]);
  return <ErrorState diagnosticId={diagnosticId} onRetry={reset} />;
}
