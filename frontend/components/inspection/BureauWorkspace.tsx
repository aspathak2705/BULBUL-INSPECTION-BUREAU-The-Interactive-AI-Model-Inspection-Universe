"use client";

import { useState } from "react";
import { BulbulInspector } from "@/components/inspection/BulbulInspector";
import { BureauDivisions } from "@/components/inspection/BureauDivisions";
import { CentralAuthorityPanel } from "@/components/inspection/CentralAuthorityPanel";
import { VoiceAgentPanel } from "@/components/inspection/VoiceAgentPanel";

type DivisionTab = "flagship" | "multi" | "authority";

const NAV_ITEMS: Array<{
  id: DivisionTab;
  targetId: string;
  label: string;
  desc: string;
  icon: string;
}> = [
  {
    id: "flagship",
    targetId: "bulbul-inspector-heading",
    label: "FLAGSHIP DIVISION",
    desc: "Bulbul V4 Pro voice-model inspection & audio evidence.",
    icon: "/assets/ui/icon_mic.png",
  },
  {
    id: "multi",
    targetId: "bureau-divisions-heading",
    label: "MULTI-PRODUCT ENGINE",
    desc: "Saaras, Mayura, Translate, 105B, Prism, Vision & more.",
    icon: "/assets/ui/icon_flask.png",
  },
  {
    id: "authority",
    targetId: "central-authority-heading",
    label: "CENTRAL AUTHORITY",
    desc: "Consolidated evidence, verdicts & PDF dossiers.",
    icon: "/assets/ui/icon_folder.png",
  },
];

export function BureauWorkspace() {
  const [activeTab, setActiveTab] = useState<DivisionTab>("flagship");
  const [prefill, setPrefill] = useState<{
    text: string;
    languageCode?: string;
    nonce: number;
  } | null>(null);

  function jumpTo(tab: DivisionTab, targetId: string) {
    setActiveTab(tab);
    if (typeof window !== "undefined") {
      document
        .getElementById(targetId)
        ?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function handleSendToBulbul(text: string, languageCode?: string) {
    setPrefill({ text, languageCode, nonce: Date.now() });
    jumpTo("flagship", "bulbul-inspector-heading");
  }

  return (
    <>
      <nav className="bureau-division-nav" aria-label="Bureau Divisions">
        {NAV_ITEMS.map((item) => {
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => jumpTo(item.id, item.targetId)}
              className={`bureau-nav-card ${active ? "bureau-nav-card-active" : ""}`}
              aria-current={active ? "true" : undefined}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={item.icon}
                alt=""
                className="bureau-nav-icon pixel-art"
              />
              <span className="bureau-nav-copy">
                <strong className="bureau-nav-label">{item.label}</strong>
                <span className="bureau-nav-desc">{item.desc}</span>
              </span>
            </button>
          );
        })}
      </nav>

      <BulbulInspector prefill={prefill} />
      <BureauDivisions onSendToBulbul={handleSendToBulbul} />
      <CentralAuthorityPanel />
      <VoiceAgentPanel />
    </>
  );
}
