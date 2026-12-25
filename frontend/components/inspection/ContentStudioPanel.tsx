"use client";

import { useEffect, useMemo, useState } from "react";
import { DEPARTMENTS, DEPARTMENT_IDS } from "@/game/world/departments";
import {
  createDubbingJob,
  fetchDubbingConfig,
  fetchDubbingJobs,
  fetchDubbingSources,
  getDubbingExportAudioUrl,
  refreshDubbingJob,
  type DubbingConfig,
  type DubbingJobRecord,
  type DubbingSource,
} from "@/lib/api";

const ACTIVE_CASE_STORAGE_KEY = "sarvam_bureau_active_case_id";
const TERMINAL_STATES = new Set(["completed", "partial_failure", "failed", "deleted"]);

interface ContentStudioPanelProps {
  onClose: () => void;
}

export function ContentStudioPanel({ onClose }: ContentStudioPanelProps) {
  const dept = DEPARTMENTS[DEPARTMENT_IDS.CONTENT_STUDIO];
  const [config, setConfig] = useState<DubbingConfig | null>(null);
  const [sources, setSources] = useState<DubbingSource[]>([]);
  const [jobs, setJobs] = useState<DubbingJobRecord[]>([]);
  const [selectedInspectionId, setSelectedInspectionId] = useState("");
  const [targetLangs, setTargetLangs] = useState<string[]>(["hi-IN"]);
  const [voiceCloning, setVoiceCloning] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [refreshingId, setRefreshingId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [cfg, srcList, jobList] = await Promise.all([
          fetchDubbingConfig(),
          fetchDubbingSources(25),
          fetchDubbingJobs(),
        ]);
        if (cancelled) return;
        setConfig(cfg);
        setSources(srcList);
        setJobs(jobList);
        if (srcList.length > 0) setSelectedInspectionId(srcList[0].inspection_id);
      } catch (err) {
        if (!cancelled) {
          setErrorMsg(
            err instanceof Error ? err.message : "Could not load Content Studio data."
          );
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const selectedSource = useMemo(
    () => sources.find((s) => s.inspection_id === selectedInspectionId) ?? null,
    [sources, selectedInspectionId]
  );

  const estimatedCost = useMemo(() => {
    if (!selectedSource?.duration_seconds || !config || targetLangs.length === 0) return null;
    const secs = Math.max(1, Math.round(selectedSource.duration_seconds));
    return ((secs / 60) * config.rate_inr_per_minute_per_language * targetLangs.length).toFixed(2);
  }, [selectedSource, config, targetLangs]);

  function toggleTargetLang(code: string) {
    setTargetLangs((prev) =>
      prev.includes(code)
        ? prev.length > 1
          ? prev.filter((c) => c !== code)
          : prev
        : prev.length < 3
          ? [...prev, code]
          : prev
    );
  }

  async function handleStartDubbing() {
    if (!selectedInspectionId) {
      setErrorMsg("Select a saved Bureau audio evidence file first.");
      return;
    }
    setErrorMsg(null);
    setSubmitting(true);
    try {
      const activeCaseId =
        typeof window !== "undefined"
          ? window.localStorage.getItem(ACTIVE_CASE_STORAGE_KEY) || undefined
          : undefined;
      const created = await createDubbingJob({
        inspection_id: selectedInspectionId,
        target_language_codes: targetLangs,
        source_language_code: selectedSource?.source_language_code || "en-IN",
        export_options: ["audio"],
        voice_cloning: voiceCloning,
        case_id: activeCaseId,
      });
      setJobs((prev) => [created, ...prev]);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to start dubbing job.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRefresh(recordId: string) {
    setErrorMsg(null);
    setRefreshingId(recordId);
    try {
      const updated = await refreshDubbingJob(recordId);
      setJobs((prev) => prev.map((j) => (j.id === recordId ? updated : j)));
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to refresh job status.");
    } finally {
      setRefreshingId(null);
    }
  }

  return (
    <div
      className="terminal-card"
      role="dialog"
      aria-modal="false"
      aria-label={dept.title}
    >
      <div className="terminal-header">
        <div className="terminal-lead">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={dept.portraitUrl}
            alt={dept.leadName}
            className="terminal-portrait"
          />
          <div>
            <span className="pixel-label">SARVAM DUBBING · CONTENT STUDIO</span>
            <h3 className="panel-title">{dept.title}</h3>
            <span className="meta-sub">
              {dept.leadName} · {dept.leadRole}
            </span>
          </div>
        </div>
        <button type="button" className="btn-secondary" onClick={onClose}>
          Close (Esc)
        </button>
      </div>

      <p className="result-message" style={{ marginTop: "0.4rem" }}>
        {dept.purpose}
      </p>

      {errorMsg && (
        <div className="status-banner status-failed" style={{ marginTop: "0.5rem" }}>
          {errorMsg}
        </div>
      )}

      <div style={{ display: "grid", gap: "0.65rem", marginTop: "0.75rem" }}>
        <label className="field-group">
          <span className="pixel-label">1. Select Bureau Audio Evidence</span>
          <select
            className="field-input"
            value={selectedInspectionId}
            onChange={(e) => setSelectedInspectionId(e.target.value)}
          >
            {sources.map((s) => (
              <option key={s.inspection_id} value={s.inspection_id}>
                {s.source_language_code} · {s.duration_seconds ?? "?"}s ·{" "}
                {s.text_preview || s.filename}
              </option>
            ))}
          </select>
        </label>

        <div className="field-group">
          <span className="pixel-label">
            2. Target Languages (max 3 selected: {targetLangs.join(", ")})
          </span>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginTop: "0.25rem" }}>
            {(config?.supported_target_languages ?? ["hi-IN", "ta-IN", "te-IN", "bn-IN", "mr-IN"]).map(
              (code) => {
                const active = targetLangs.includes(code);
                return (
                  <button
                    key={code}
                    type="button"
                    onClick={() => toggleTargetLang(code)}
                    className={active ? "btn-primary" : "btn-secondary"}
                    style={{ padding: "0.2rem 0.5rem", fontSize: "0.72rem" }}
                  >
                    {code}
                  </button>
                );
              }
            )}
          </div>
        </div>

        <label style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontSize: "0.8rem" }}>
          <input
            type="checkbox"
            checked={voiceCloning}
            onChange={(e) => setVoiceCloning(e.target.checked)}
          />
          Preserve speaker voice identity (voice_cloning) · automated export (editor_flow=false)
        </label>

        <div className="status-banner" style={{ fontSize: "0.76rem" }}>
          <strong>Cost Notice:</strong>{" "}
          {estimatedCost
            ? `Estimated ~₹${estimatedCost} for ${selectedSource?.duration_seconds}s × ${targetLangs.length} target language(s). `
            : ""}
          {config?.pricing_note ??
            "Starter PAYG rate starts at ₹40/min per target language (billed per whole second)."}
        </div>

        <button
          type="button"
          className="btn-primary"
          disabled={submitting || !selectedInspectionId}
          onClick={handleStartDubbing}
        >
          {submitting ? "Creating, Uploading & Starting…" : "Start Real Dubbing Job"}
        </button>
      </div>

      <div style={{ marginTop: "0.9rem" }}>
        <span className="pixel-label">Dubbing Jobs & Exports ({jobs.length})</span>
        <div style={{ display: "grid", gap: "0.5rem", marginTop: "0.35rem", maxHeight: "220px", overflowY: "auto" }}>
          {jobs.length === 0 && (
            <span className="meta-sub">No dubbing jobs recorded yet.</span>
          )}
          {jobs.map((job) => {
            const isDone = TERMINAL_STATES.has(job.status);
            return (
              <div
                key={job.id}
                style={{
                  border: "1px solid rgba(180,150,100,0.35)",
                  padding: "0.5rem",
                  borderRadius: "4px",
                  background: "rgba(30,22,16,0.55)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
                  <div>
                    <strong style={{ fontSize: "0.78rem" }}>
                      {job.source_language_code} → {job.target_language_codes.join(", ")}
                    </strong>{" "}
                    <span className="meta-sub">
                      [{job.status.toUpperCase()} · {job.progress}%]
                    </span>
                  </div>
                  <button
                    type="button"
                    className="btn-secondary"
                    style={{ padding: "0.18rem 0.45rem", fontSize: "0.7rem" }}
                    disabled={refreshingId === job.id}
                    onClick={() => handleRefresh(job.id)}
                  >
                    {refreshingId === job.id ? "Polling…" : isDone ? "Check Exports" : "Refresh Status"}
                  </button>
                </div>
                <div className="meta-sub" style={{ marginTop: "0.2rem" }}>
                  Job ID: {job.job_id ?? "none"} · {job.current_step_label ?? job.current_step ?? "—"}
                </div>
                {job.error_message && (
                  <div className="meta-sub" style={{ color: "#f87171", marginTop: "0.2rem" }}>
                    {job.error_message}
                  </div>
                )}
                {job.downloaded_exports.length > 0 && (
                  <div style={{ display: "grid", gap: "0.3rem", marginTop: "0.35rem" }}>
                    {job.downloaded_exports.map((exp) => (
                      <div key={exp.id}>
                        <span className="meta-sub">
                          {exp.target_language} ({exp.export_type} · {exp.file_size_bytes} bytes)
                        </span>
                        <audio
                          controls
                          preload="none"
                          src={getDubbingExportAudioUrl(job.id, exp.id)}
                          style={{ width: "100%", height: "30px", marginTop: "0.15rem" }}
                        />
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
