"use client";

import { useEffect, useState } from "react";
import { BetaFeedbackCard } from "@/components/inspection/BetaFeedbackCard";
import { BulbulInspector } from "@/components/inspection/BulbulInspector";
import { BureauDivisions } from "@/components/inspection/BureauDivisions";
import { CentralAuthorityPanel } from "@/components/inspection/CentralAuthorityPanel";
import { VoiceAgentPanel } from "@/components/inspection/VoiceAgentPanel";
import {
  createCase,
  fetchCaseDossier,
  fetchCases,
  formatApiError,
  generateCaseDossierPdf,
  getDossierPdfDownloadUrl,
  runDepartmentInspection,
  runSaarasTranscribe,
  type CaseDossierSummary,
} from "@/lib/api";

type DivisionTab = "flagship" | "multi" | "authority" | "voice" | "feedback";

const NAV_ITEMS: Array<{
  id: DivisionTab;
  label: string;
  desc: string;
  icon: string;
}> = [
  {
    id: "flagship",
    label: "FLAGSHIP DIVISION",
    desc: "Bulbul V4 Pro TTS, waveform & audio evidence.",
    icon: "/assets/ui/icon_mic.png",
  },
  {
    id: "multi",
    label: "MULTI-PRODUCT ENGINE",
    desc: "Registry, Saaras diff, Mayura/Translate, 105B, Prism, Vision.",
    icon: "/assets/ui/icon_flask.png",
  },
  {
    id: "authority",
    label: "CENTRAL AUTHORITY",
    desc: "Case dossier, verdicts, chains & PDF reports.",
    icon: "/assets/ui/icon_folder.png",
  },
];

export function BureauWorkspace() {
  const [openSection, setOpenSection] = useState<DivisionTab | null>(null);
  const [prefill, setPrefill] = useState<{
    text: string;
    languageCode?: string;
    nonce: number;
  } | null>(null);

  // Hero showcase summary (keeps the #1 action above the fold at 1280x800)
  const [heroLoading, setHeroLoading] = useState(true);
  const [heroBusy, setHeroBusy] = useState(false);
  const [heroMsg, setHeroMsg] = useState<string | null>(null);
  const [heroErr, setHeroErr] = useState<string | null>(null);
  const [activeDossier, setActiveDossier] = useState<CaseDossierSummary | null>(null);

  async function refreshHero() {
    setHeroLoading(true);
    setHeroErr(null);
    try {
      const list = await fetchCases(1);
      if (list.length > 0) {
        const d = await fetchCaseDossier(list[0].id);
        setActiveDossier(d);
      } else {
        setActiveDossier(null);
      }
    } catch (err) {
      setHeroErr(formatApiError(err, "Backend unreachable."));
    } finally {
      setHeroLoading(false);
    }
  }

  useEffect(() => {
    void refreshHero();
  }, []);

  async function handleQuickDemo() {
    setHeroBusy(true);
    setHeroErr(null);
    setHeroMsg("Creating live case…");
    try {
      const created = await createCase({
        title: "Chief Inspector Live Showcase",
        description: "End-to-end real API inspection: Bulbul V4 Pro -> Saaras V4 -> PDF.",
        model: "bulbul:v4-pro",
      });
      setHeroMsg("Running real Bulbul V4 Pro…");
      const ins = await runDepartmentInspection("bulbul_breaker", {
        case_id: created.id,
        text: "Welcome to the Sarvam AI Inspection Bureau. Every model deserves a careful inspection.",
        target_language_code: "en-IN",
        speaker: "simran_en_customer",
        speech_sample_rate: 22050,
        output_audio_codec: "wav",
        scenario_id: "baseline",
      });
      if (ins.status === "succeeded") {
        setHeroMsg("Running real Saaras V4 (WER/CER)…");
        await runSaarasTranscribe(ins.id, "transcribe");
      }
      setHeroMsg("Generating PDF dossier…");
      await generateCaseDossierPdf(created.id);
      await refreshHero();
      if (typeof window !== "undefined") {
        window.dispatchEvent(new Event("bureau:beacons-refresh"));
      }
      setHeroMsg("Live showcase ready — play audio or download PDF below.");
    } catch (err) {
      setHeroErr(formatApiError(err, "Quick Demo failed."));
      setHeroMsg(null);
    } finally {
      setHeroBusy(false);
    }
  }

  function toggleSection(tab: DivisionTab) {
    setOpenSection((prev) => (prev === tab ? null : tab));
  }

  function handleSendToBulbul(text: string, languageCode?: string) {
    setPrefill({ text, languageCode, nonce: Date.now() });
    setOpenSection("flagship");
  }

  const latestReport = activeDossier?.prior_reports?.[0] ?? null;

  return (
    <>
      {/* Hero Showcase Card — always above the fold, 1 clear primary action */}
      <section className="panel" aria-label="Active Bureau Showcase">
        <div style={{ display: "grid", gap: "0.45rem" }}>
          <span className="pixel-label">
            {activeDossier ? "ACTIVE CASE VERDICT" : "START HERE · 1-CLICK SHOWCASE"}
          </span>

          {heroLoading && (
            <p className="meta-sub" style={{ margin: 0 }}>
              Connecting to Bureau API…
            </p>
          )}

          {heroErr && (
            <div className="callout callout-failed" style={{ margin: 0 }}>
              {heroErr}
            </div>
          )}

          {!heroLoading && activeDossier && (
            <>
              <strong style={{ fontSize: "0.95rem", color: "var(--parchment)" }}>
                {activeDossier.case.title}
              </strong>
              <span className="meta-sub">
                Verdict: <strong>{activeDossier.verdict}</strong> ·{" "}
                {activeDossier.department_tracker.filter((d) => d.status === "completed").length}/
                {activeDossier.department_tracker.length} departments complete
              </span>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                {latestReport && (
                  <a
                    href={getDossierPdfDownloadUrl(latestReport.id)}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-primary"
                    style={{ fontSize: "0.78rem", padding: "0.35rem 0.7rem" }}
                  >
                    Download PDF v{latestReport.version}
                  </a>
                )}
                <button
                  type="button"
                  className="btn-secondary"
                  style={{ fontSize: "0.78rem", padding: "0.35rem 0.7rem" }}
                  onClick={() => toggleSection("authority")}
                >
                  Open Dossier
                </button>
              </div>
            </>
          )}

          {!heroLoading && !activeDossier && !heroErr && (
            <>
              <p className="meta-sub" style={{ margin: 0 }}>
                Walk to any room and press <code>E</code>, or run one real end-to-end
                showcase (Bulbul V4 Pro → Saaras V4 → PDF dossier).
              </p>
              <button
                type="button"
                className="btn-primary"
                disabled={heroBusy}
                onClick={handleQuickDemo}
                style={{ justifySelf: "start" }}
              >
                {heroBusy ? "Running Real APIs…" : "Run Live Quick Demo (Real APIs)"}
              </button>
            </>
          )}

          {heroMsg && (
            <span className="meta-sub" style={{ color: "var(--brass)" }}>
              {heroMsg}
            </span>
          )}
        </div>
      </section>

      {/* Clean 3-division navigation toggles */}
      <nav className="bureau-division-nav" aria-label="Bureau Divisions">
        {NAV_ITEMS.map((item) => {
          const active = openSection === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => toggleSection(item.id)}
              className={`bureau-nav-card ${active ? "bureau-nav-card-active" : ""}`}
              aria-expanded={active}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={item.icon}
                alt=""
                className="bureau-nav-icon pixel-art"
              />
              <span className="bureau-nav-copy">
                <strong className="bureau-nav-label">
                  {item.label} {active ? "▾" : "▸"}
                </strong>
                <span className="bureau-nav-desc">{item.desc}</span>
              </span>
            </button>
          );
        })}
      </nav>

      {/* Extra compact toggles: Voice Agent & Beta Feedback */}
      <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
        <button
          type="button"
          className={`btn-secondary ${openSection === "voice" ? "tab-active" : ""}`}
          style={{ fontSize: "0.75rem", flex: 1 }}
          onClick={() => toggleSection("voice")}
          aria-expanded={openSection === "voice"}
        >
          Voice Agent {openSection === "voice" ? "▾" : "▸"}
        </button>
        <button
          type="button"
          className={`btn-secondary ${openSection === "feedback" ? "tab-active" : ""}`}
          style={{ fontSize: "0.75rem", flex: 1 }}
          onClick={() => toggleSection("feedback")}
          aria-expanded={openSection === "feedback"}
        >
          Sarvam Beta Feedback {openSection === "feedback" ? "▾" : "▸"}
        </button>
      </div>

      {/* Collapsible drawers — only 1 mounted at a time for calm UX */}
      {openSection === "flagship" && <BulbulInspector prefill={prefill} />}
      {openSection === "multi" && <BureauDivisions onSendToBulbul={handleSendToBulbul} />}
      {openSection === "authority" && <CentralAuthorityPanel />}
      {openSection === "voice" && <VoiceAgentPanel />}
      {openSection === "feedback" && <BetaFeedbackCard />}
    </>
  );
}
