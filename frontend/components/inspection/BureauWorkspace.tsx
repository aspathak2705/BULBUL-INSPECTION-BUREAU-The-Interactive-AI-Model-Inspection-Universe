"use client";

import { useState } from "react";
import { BulbulInspector } from "@/components/inspection/BulbulInspector";
import { BureauDivisions } from "@/components/inspection/BureauDivisions";
import { CentralAuthorityPanel } from "@/components/inspection/CentralAuthorityPanel";

export function BureauWorkspace() {
  const [prefill, setPrefill] = useState<{
    text: string;
    languageCode?: string;
    nonce: number;
  } | null>(null);

  function handleSendToBulbul(text: string, languageCode?: string) {
    setPrefill({ text, languageCode, nonce: Date.now() });
    if (typeof window !== "undefined") {
      document
        .getElementById("bulbul-inspector-heading")
        ?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  return (
    <>
      <BulbulInspector prefill={prefill} />
      <BureauDivisions onSendToBulbul={handleSendToBulbul} />
      <CentralAuthorityPanel />
    </>
  );
}
