"use client";

import { useEffect, useState } from "react";
import {
  analyzeEmotionFadeSaaras,
  createCase,
  fetchCaseDossier,
  fetchCases,
  fetchOrchestratorRuns,
  fetchVoiceInvestigations,
  formatApiError,
  generateCaseDossierPdf,
  getDossierPdfDownloadUrl,
  runDepartmentInspection,
  runEmotionFadeInvestigation,
  runSaarasTranscribe,
  runTranslationSpeechChain,
  submitHumanReview,
  type CaseDossierSummary,
  type VoiceInvestigationRecord,
} from "@/lib/api";
import type { CaseRecord } from "@/types/inspection";

export function CentralAuthorityPanel({ onClose }: { onClose?: () => void } = {}) {
  const [cases, setCases] = useState<CaseRecord[]>([]);
  const [caseId, setCaseId] = useState("");
  const [dossier, setDossier] = useState<CaseDossierSummary | null>(null);
  const [investigations, setInvestigations] = useState<VoiceInvestigationRecord[]>([]);
  const [runs, setRuns] = useState<Array<Record<string, unknown>>>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Emotion Fade inputs
  const [passage, setPassage] = useState(
    "Welcome to the Bureau. Please review the evidence carefully."
  );
  const [reviewPref, setReviewPref] = useState("method_a");
  const [reviewNotes, setReviewNotes] = useState("");
  const [reviewRating, setReviewRating] = useState(4);

  // Cross-model chain inputs
  const [chainText, setChainText] = useState("The inspection report is ready.");
  const [chainTarget, setChainTarget] = useState("hi-IN");

  useEffect(() => {
    let cancelled = false;
    fetchCases(30)
      .then((list) => {
        if (cancelled) return;
        setCases(list);
        if (list.length > 0) setCaseId(list[0].id);
      })
      .catch((err) => {
        if (!cancelled) setErrorMsg(formatApiError(err, "Failed to load cases."));
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function refreshCase(id: string) {
    if (!id) return;
    setErrorMsg(null);
    try {
      const [d, invs, r] = await Promise.all([
        fetchCaseDossier(id),
        fetchVoiceInvestigations(id),
        fetchOrchestratorRuns(id),
      ]);
      setDossier(d);
      setInvestigations(invs);
      setRuns(r);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not load case dossier.");
    }
  }

  useEffect(() => {
    if (caseId) refreshCase(caseId);
  }, [caseId]);

  async function handleRunQuickDemo() {
    setBusy("quickdemo");
    setErrorMsg(null);
    setStatusMsg("Creating live showcase case…");
    try {
      const created = await createCase({
        title: "Chief Inspector Live Quick Demo",
        description:
          "Real end-to-end inspection: Bulbul V4 Pro TTS → Saaras V4 STT (WER/CER) → PDF dossier.",
        model: "bulbul:v4-pro",
      });
      setStatusMsg("Running real Bulbul V4 Pro generation…");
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
        setStatusMsg("Running real Saaras V4 transcription & WER/CER…");
        await runSaarasTranscribe(ins.id, "transcribe");
      }
      setStatusMsg("Generating official ReportLab PDF dossier…");
      const rep = await generateCaseDossierPdf(created.id);
      setCases((prev) => [created, ...prev]);
      setCaseId(created.id);
      await refreshCase(created.id);
      setStatusMsg(
        `Live Quick Demo complete: verdict ${rep.verdict}, PDF v${rep.version} ready.`
      );
    } catch (err) {
      setErrorMsg(formatApiError(err, "Quick Demo failed."));
    } finally {
      setBusy(null);
    }
  }

  async function handleGeneratePdf() {
    if (!caseId) return;
    setBusy("pdf");
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const rep = await generateCaseDossierPdf(caseId);
      setStatusMsg(`Generated PDF Dossier v${rep.version} (${rep.pdf_size_bytes} bytes).`);
      await refreshCase(caseId);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "PDF generation failed.");
    } finally {
      setBusy(null);
    }
  }

  async function handleRunEmotionFade() {
    if (!caseId) return;
    setBusy("fade");
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const inv = await runEmotionFadeInvestigation({
        passage,
        language_code: "en-IN",
        speaker: "simran_en_customer",
        pace: 1.0,
        case_id: caseId,
      });
      setStatusMsg(`Emotion Fade saved (${inv.status}).`);
      await refreshCase(caseId);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Emotion Fade run failed.");
    } finally {
      setBusy(null);
    }
  }

  async function handleAnalyzeSaaras(invId: string) {
    setBusy(`saaras-${invId}`);
    setErrorMsg(null);
    try {
      await analyzeEmotionFadeSaaras(invId);
      setStatusMsg("Saaras V4 analysis attached.");
      await refreshCase(caseId);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Saaras analysis failed.");
    } finally {
      setBusy(null);
    }
  }

  async function handleSubmitReview(invId: string) {
    setBusy(`rev-${invId}`);
    setErrorMsg(null);
    try {
      await submitHumanReview(invId, {
        method_reviewed: "comparison",
        emotional_consistency: reviewRating,
        naturalness: reviewRating,
        continuity: reviewRating,
        delivery_change: 3,
        preference: reviewPref,
        notes: reviewNotes || undefined,
      });
      setReviewNotes("");
      setStatusMsg("Human listener rating saved separately from automated metrics.");
      await refreshCase(caseId);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to save human review.");
    } finally {
      setBusy(null);
    }
  }

  async function handleRunChain() {
    if (!caseId) return;
    setBusy("chain");
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await runTranslationSpeechChain({
        source_text: chainText,
        source_language_code: "en-IN",
        target_language_code: chainTarget,
        case_id: caseId,
      });
      setStatusMsg(`Cross-model chain completed (${String(res.status)}).`);
      await refreshCase(caseId);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Cross-model chain failed.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <section
      className={onClose ? "terminal-card" : "panel"}
      style={onClose ? { maxHeight: "82vh", overflowY: "auto" } : { marginTop: "1.5rem" }}
      role={onClose ? "dialog" : undefined}
      aria-labelledby="central-authority-heading"
    >
      <div className="panel-header">
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/ui/icon_folder.png"
            alt=""
            className="pixel-art"
            style={{ width: 42, height: 42, objectFit: "contain" }}
          />
          <div>
            <span className="pixel-label">CENTRAL INSPECTION AUTHORITY</span>
            <h2 id="central-authority-heading" className="panel-title">
              Case Dossier, Emotion Fade & Multi-Model Chain
            </h2>
          </div>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem", alignItems: "center", width: "100%" }}>
          <select
            className="field-input"
            value={caseId}
            onChange={(e) => setCaseId(e.target.value)}
            aria-label="Select inspection case"
            style={{ flex: "1 1 180px", minWidth: "150px", maxWidth: "100%" }}
          >
            {cases.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title} ({c.id.slice(0, 8)})
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn-primary"
            disabled={!caseId || busy === "pdf"}
            onClick={handleGeneratePdf}
          >
            {busy === "pdf" ? "Generating…" : "Generate PDF Dossier"}
          </button>
          {onClose && (
            <button type="button" className="btn-secondary" onClick={onClose}>
              Close (Esc)
            </button>
          )}
        </div>
      </div>

      {errorMsg && <div className="status-banner status-failed">{errorMsg}</div>}
      {!errorMsg && cases.length === 0 && (
        <div className="callout callout-blocked" style={{ marginTop: "0.5rem", display: "grid", gap: "0.45rem" }}>
          <span>
            <strong>No cases registered yet.</strong> Start a real end-to-end showcase
            case (Bulbul V4 Pro → Saaras V4 → PDF dossier) in one click.
          </span>
          <button
            type="button"
            className="btn-primary"
            disabled={busy === "quickdemo"}
            onClick={handleRunQuickDemo}
            style={{ justifySelf: "start" }}
          >
            {busy === "quickdemo"
              ? "Running Real APIs…"
              : "Run Live Quick Demo (Real APIs)"}
          </button>
        </div>
      )}
      {statusMsg && (
        <div
          style={{
            position: "relative",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: "0.45rem 1.25rem",
            marginTop: "0.4rem",
            backgroundImage: "url(/assets/ui/banner_sakura.png)",
            backgroundSize: "100% 100%",
            backgroundRepeat: "no-repeat",
            color: "#2c140e",
            fontWeight: 700,
            fontSize: "0.82rem",
            minHeight: "42px",
            textAlign: "center",
          }}
          role="status"
        >
          {statusMsg}
        </div>
      )}

      {dossier && (
        <div style={{ display: "grid", gap: "1rem", marginTop: "0.75rem" }}>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", alignItems: "center" }}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={
                dossier.verdict === "FAILURE"
                  ? "/assets/ui/badge_fail.png"
                  : dossier.verdict === "PASS"
                    ? "/assets/ui/badge_pass.png"
                    : "/assets/ui/badge_info.png"
              }
              alt=""
              className="pixel-art"
              style={{ width: 26, height: 26, objectFit: "contain" }}
            />
            <span className="pixel-label">VERDICT: {dossier.verdict}</span>
            <span className="meta-sub">Rule: {dossier.rule_version}</span>
            <span className="meta-sub">{dossier.rationale}</span>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
            {dossier.department_tracker.map((d) => (
              <span
                key={d.department_id}
                className="meta-sub"
                style={{
                  border: "1px solid rgba(180,150,100,0.35)",
                  padding: "0.2rem 0.45rem",
                  borderRadius: "4px",
                }}
              >
                {d.label}: <strong>{d.status.toUpperCase()}</strong>
              </span>
            ))}
          </div>

          {dossier.prior_reports.length > 0 && (
            <div>
              <span className="pixel-label">Saved PDF Dossier Versions ({dossier.prior_reports.length})</span>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "0.3rem" }}>
                {dossier.prior_reports.map((r) => (
                  <a
                    key={r.id}
                    href={getDossierPdfDownloadUrl(r.id)}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-secondary"
                    style={{ fontSize: "0.75rem", padding: "0.25rem 0.6rem" }}
                  >
                    Download v{r.version} ({r.verdict})
                  </a>
                ))}
              </div>
            </div>
          )}

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem" }}>
            {/* Emotion Fade Runner */}
            <div style={{ border: "1px solid rgba(180,150,100,0.3)", padding: "0.75rem", borderRadius: "4px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src="/assets/ui/icon_equalizer.png" alt="" className="pixel-art" style={{ width: 32, height: 16, objectFit: "contain" }} />
                <span className="pixel-label">EMOTION FADE INVESTIGATION (METHOD A VS B)</span>
              </div>
              <textarea
                className="field-input"
                rows={2}
                value={passage}
                onChange={(e) => setPassage(e.target.value)}
                style={{ width: "100%", marginTop: "0.4rem" }}
              />
              <button
                type="button"
                className="btn-primary"
                disabled={busy === "fade"}
                onClick={handleRunEmotionFade}
                style={{ marginTop: "0.45rem" }}
              >
                {busy === "fade" ? "Running Method A & B…" : "Run Emotion Fade"}
              </button>

              <div style={{ marginTop: "0.6rem", display: "grid", gap: "0.4rem" }}>
                {investigations.slice(0, 3).map((inv) => (
                  <div key={inv.id} style={{ fontSize: "0.76rem", borderTop: "1px solid rgba(180,150,100,0.2)", paddingTop: "0.35rem" }}>
                    <strong>{inv.investigation_type}</strong> · {inv.status}
                    <div className="meta-sub">{inv.conclusion}</div>
                    {inv.investigation_type === "emotion_fade" && (
                      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginTop: "0.3rem" }}>
                        <button
                          type="button"
                          className="btn-secondary"
                          disabled={busy === `saaras-${inv.id}`}
                          onClick={() => handleAnalyzeSaaras(inv.id)}
                          style={{ fontSize: "0.7rem", padding: "0.18rem 0.45rem" }}
                        >
                          {busy === `saaras-${inv.id}` ? "Analyzing…" : "Run Saaras Analysis"}
                        </button>
                        <select
                          className="field-input"
                          value={reviewPref}
                          onChange={(e) => setReviewPref(e.target.value)}
                          style={{ fontSize: "0.7rem", padding: "0.15rem" }}
                        >
                          <option value="method_a">Prefer Method A</option>
                          <option value="method_b">Prefer Method B</option>
                          <option value="inconclusive">Inconclusive</option>
                        </select>
                        <select
                          className="field-input"
                          value={reviewRating}
                          onChange={(e) => setReviewRating(Number(e.target.value))}
                          style={{ fontSize: "0.7rem", padding: "0.15rem" }}
                        >
                          {[1, 2, 3, 4, 5].map((n) => (
                            <option key={n} value={n}>{n}/5</option>
                          ))}
                        </select>
                        <input
                          className="field-input"
                          placeholder="Listener notes…"
                          value={reviewNotes}
                          onChange={(e) => setReviewNotes(e.target.value)}
                          style={{ fontSize: "0.7rem", padding: "0.15rem 0.35rem", flex: 1 }}
                        />
                        <button
                          type="button"
                          className="btn-secondary"
                          disabled={busy === `rev-${inv.id}`}
                          onClick={() => handleSubmitReview(inv.id)}
                          style={{ fontSize: "0.7rem", padding: "0.18rem 0.45rem" }}
                        >
                          Save Review
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Cross-Model Chain Runner */}
            <div style={{ border: "1px solid rgba(180,150,100,0.3)", padding: "0.75rem", borderRadius: "4px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src="/assets/ui/icon_flask.png" alt="" className="pixel-art" style={{ width: 22, height: 22, objectFit: "contain" }} />
                <span className="pixel-label">CROSS-MODEL CHAIN (TRANSLATE → BULBUL → SAARAS)</span>
              </div>
              <input
                className="field-input"
                value={chainText}
                onChange={(e) => setChainText(e.target.value)}
                style={{ width: "100%", marginTop: "0.4rem" }}
              />
              <div style={{ display: "flex", gap: "0.4rem", marginTop: "0.45rem" }}>
                <select
                  className="field-input"
                  value={chainTarget}
                  onChange={(e) => setChainTarget(e.target.value)}
                >
                  <option value="hi-IN">Hindi (hi-IN)</option>
                  <option value="bn-IN">Bengali (bn-IN)</option>
                  <option value="ta-IN">Tamil (ta-IN)</option>
                  <option value="te-IN">Telugu (te-IN)</option>
                  <option value="ml-IN">Malayalam (ml-IN · Translate only)</option>
                  <option value="od-IN">Odia (od-IN · Translate only)</option>
                </select>
                <button
                  type="button"
                  className="btn-primary"
                  disabled={busy === "chain"}
                  onClick={handleRunChain}
                >
                  {busy === "chain" ? "Running Chain…" : "Run Chain"}
                </button>
              </div>
              <div style={{ marginTop: "0.6rem", display: "grid", gap: "0.35rem" }}>
                {runs.slice(0, 3).map((r, idx) => (
                  <div key={String(r.id ?? idx)} className="meta-sub" style={{ borderTop: "1px solid rgba(180,150,100,0.2)", paddingTop: "0.3rem" }}>
                    <strong>{String(r.objective)}</strong> · [{String(r.status).toUpperCase()}]
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="meta-sub" style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "0.5rem" }}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/assets/ui/icon_alert.png" alt="" className="pixel-art" style={{ width: 16, height: 16, objectFit: "contain" }} />
            <span>Warnings: {dossier.evidence_layers.heuristics_and_warnings.length}</span>
            <span>· Missing notes: {dossier.evidence_layers.missing_evidence_and_limitations.length}</span>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/assets/ui/icon_speech.png" alt="" className="pixel-art" style={{ width: 16, height: 16, objectFit: "contain" }} />
            <span>Human reviews: {dossier.evidence_layers.human_assessments.length}</span>
            <span>· Model assessments: {dossier.evidence_layers.model_generated_assessments.length}</span>
          </div>
        </div>
      )}
    </section>
  );
}
