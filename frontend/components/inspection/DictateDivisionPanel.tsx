"use client";

import { useEffect, useState } from "react";
import { DEPARTMENT_IDS, DEPARTMENTS } from "@/game/world/departments";
import {
  fetchCases,
  fetchExecutions,
  fetchRecentInspections,
  runDictateOnInspection,
  uploadAndDictateAudio,
} from "@/lib/api";
import type {
  CaseRecord,
  InspectionRecordResponse,
  ProductExecution,
} from "@/types/inspection";

const ACTIVE_CASE_STORAGE_KEY = "sarvam_bureau_active_case_id";

type UiState = "idle" | "loading" | "succeeded" | "blocked" | "failed";

export function DictateDivisionPanel({ onClose }: { onClose: () => void }) {
  const dept = DEPARTMENTS[DEPARTMENT_IDS.DICTATE_DIVISION];

  const [cases, setCases] = useState<CaseRecord[]>([]);
  const [activeCaseId, setActiveCaseId] = useState("");
  const [inspections, setInspections] = useState<InspectionRecordResponse[]>([]);
  const [selectedInspectionId, setSelectedInspectionId] = useState("");
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [languageCode, setLanguageCode] = useState("en-IN");
  const [sourceMode, setSourceMode] = useState<"bulbul" | "upload">("bulbul");

  const [uiState, setUiState] = useState<UiState>("idle");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<ProductExecution | null>(null);
  const [history, setHistory] = useState<ProductExecution[]>([]);

  async function refresh() {
    try {
      const [caseList, inspList, execList] = await Promise.all([
        fetchCases(30),
        fetchRecentInspections(30),
        fetchExecutions("dictate"),
      ]);
      setCases(caseList);
      const valid = inspList.filter((i) => i.status === "succeeded" && i.audio_artifact);
      setInspections(valid);
      if (valid.length > 0 && !selectedInspectionId) {
        setSelectedInspectionId(valid[0].id);
      }
      setHistory(execList);

      const saved =
        typeof window !== "undefined"
          ? window.localStorage.getItem(ACTIVE_CASE_STORAGE_KEY)
          : null;
      if (saved && caseList.some((c) => c.id === saved)) {
        setActiveCaseId(saved);
      } else if (caseList.length > 0) {
        setActiveCaseId(caseList[0].id);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load Dictate data.");
    }
  }

  useEffect(() => {
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleRun() {
    setErrorMsg(null);
    setUiState("loading");
    setResult(null);
    try {
      const rec =
        sourceMode === "bulbul"
          ? await runDictateOnInspection(selectedInspectionId, {
              language_code: languageCode || undefined,
              case_id: activeCaseId || undefined,
            })
          : await uploadAndDictateAudio(
              audioFile!,
              languageCode || undefined,
              activeCaseId || undefined
            );
      setResult(rec);
      setUiState(
        rec.status === "succeeded"
          ? "succeeded"
          : rec.status === "blocked"
            ? "blocked"
            : "failed"
      );
      await refresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Dictate request failed.");
      setUiState("failed");
    }
  }

  const activeCase = cases.find((c) => c.id === activeCaseId) || null;
  const comparison = (result?.output_payload?.saaras_comparison || null) as {
    saaras_transcript?: string;
    saaras_wer?: number;
    saaras_cer?: number;
    saaras_duration_ms?: number;
    dictate_text?: string;
    dictate_wer?: number;
    dictate_cer?: number;
    dictate_duration_ms?: number;
    exact_agreement_normalized?: boolean;
    comparison_note?: string;
  } | null;

  return (
    <div
      className="terminal-card terminal-dictate_division"
      role="dialog"
      aria-modal="false"
      aria-label="Dictate Division Terminal"
      style={{ maxHeight: "82vh", overflowY: "auto" }}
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
            <span className="pixel-label">
              DEPARTMENT · <code>{dept.id}</code>
            </span>
            <h3 className="panel-title">{dept.title}</h3>
            <span className="meta-sub">
              {dept.leadName} · {dept.leadRole}
            </span>
          </div>
        </div>
        <div className="terminal-header-actions">
          <span
            className={`status-pill status-${
              uiState === "succeeded" || uiState === "idle"
                ? "ready"
                : uiState === "loading"
                  ? "loading"
                  : "error"
            }`}
          >
            {uiState.toUpperCase()}
          </span>
          <button type="button" className="btn-secondary" onClick={onClose}>
            Close (Esc)
          </button>
        </div>
      </div>

      <div className="case-bar">
        <span className="meta-label">
          Active Case:{" "}
          {activeCase ? (
            <code>
              {activeCase.title} · {activeCase.id.slice(0, 8)}
            </code>
          ) : (
            "None selected"
          )}
        </span>
      </div>

      <div className="preset-row" style={{ margin: "0.55rem 0" }}>
        <button
          type="button"
          className={`tab-btn ${sourceMode === "bulbul" ? "tab-active" : ""}`}
          onClick={() => setSourceMode("bulbul")}
        >
          Reuse Bulbul Audio
        </button>
        <button
          type="button"
          className={`tab-btn ${sourceMode === "upload" ? "tab-active" : ""}`}
          onClick={() => setSourceMode("upload")}
        >
          Upload Audio Clip
        </button>
      </div>

      <div className="field-grid">
        {sourceMode === "bulbul" ? (
          <div className="field">
            <label htmlFor="dictate-inspection">Bulbul Audio Artifact</label>
            <select
              id="dictate-inspection"
              value={selectedInspectionId}
              onChange={(e) => setSelectedInspectionId(e.target.value)}
            >
              {inspections.length === 0 ? (
                <option value="">No succeeded Bulbul audio yet</option>
              ) : (
                inspections.map((ins) => (
                  <option key={ins.id} value={ins.id}>
                    {ins.id.slice(0, 8)} · {ins.target_language_code} ·{" "}
                    {ins.text.slice(0, 42)}
                  </option>
                ))
              )}
            </select>
          </div>
        ) : (
          <div className="field">
            <label htmlFor="dictate-upload">Audio File (WAV/MP3/M4A/OGG/FLAC/WebM)</label>
            <input
              id="dictate-upload"
              type="file"
              accept=".wav,.mp3,.m4a,.ogg,.flac,.webm"
              onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
            />
          </div>
        )}
        <div className="field">
          <label htmlFor="dictate-lang">Language</label>
          <select
            id="dictate-lang"
            value={languageCode}
            onChange={(e) => setLanguageCode(e.target.value)}
          >
            <option value="en-IN">English (en-IN)</option>
            <option value="hi-IN">Hindi (hi-IN)</option>
            <option value="bn-IN">Bengali (bn-IN)</option>
            <option value="gu-IN">Gujarati (gu-IN)</option>
            <option value="kn-IN">Kannada (kn-IN)</option>
            <option value="ml-IN">Malayalam (ml-IN)</option>
            <option value="mr-IN">Marathi (mr-IN)</option>
            <option value="od-IN">Odia (od-IN)</option>
            <option value="pa-IN">Punjabi (pa-IN)</option>
            <option value="ta-IN">Tamil (ta-IN)</option>
            <option value="te-IN">Telugu (te-IN)</option>
            <option value="auto">Auto-detect</option>
          </select>
        </div>
      </div>

      <div className="terminal-footer">
        <button
          type="button"
          className="btn-primary"
          onClick={handleRun}
          disabled={
            uiState === "loading" ||
            (sourceMode === "bulbul" ? !selectedInspectionId : !audioFile)
          }
        >
          {uiState === "loading"
            ? "Transcribing via Dictate…"
            : "Run Real Dictate Inspection"}
        </button>
        <span className="meta-sub">
          Endpoint: <code>POST /v2/dictate</code> · Real SQLite evidence
        </span>
      </div>

      {errorMsg && (
        <div className="callout callout-failed" role="alert">
          {errorMsg}
        </div>
      )}

      {result && (
        <div className={`callout callout-${result.status}`} style={{ marginTop: "0.7rem" }}>
          <div className="result-header">
            <span className="pixel-label">
              DICTATE · {result.status.toUpperCase()} ({result.model_id})
            </span>
            <span className="meta-sub">
              {result.duration_ms} ms · Req{" "}
              <code>{result.api_request_id || "—"}</code>
            </span>
          </div>
          {result.error_message && (
            <p className="result-message">{result.error_message}</p>
          )}
          {result.status === "succeeded" && (
            <>
              <div className="compare-grid">
                <div className="status-card">
                  <span className="meta-label">Cleaned Dictate Text</span>
                  <p>{String(result.output_payload?.text || "")}</p>
                </div>
                <div className="status-card">
                  <span className="meta-label">Raw Transcript</span>
                  <p>{String(result.output_payload?.transcript || "")}</p>
                </div>
              </div>
              {result.metrics && (
                <p className="meta-sub" style={{ marginTop: "0.4rem" }}>
                  Dictate vs Reference: WER <code>{String(result.metrics.wer ?? "—")}</code>{" "}
                  · CER <code>{String(result.metrics.cer ?? "—")}</code>
                </p>
              )}
              {comparison && (
                <div className="status-card" style={{ marginTop: "0.5rem" }}>
                  <span className="meta-label">Side-by-Side: Dictate vs Saaras V4</span>
                  <p className="meta-sub">
                    <strong>Saaras V4</strong> ({comparison.saaras_duration_ms} ms, WER{" "}
                    <code>{String(comparison.saaras_wer ?? "—")}</code>):{" "}
                    {comparison.saaras_transcript}
                  </p>
                  <p className="meta-sub">
                    <strong>Dictate</strong> ({comparison.dictate_duration_ms} ms, WER{" "}
                    <code>{String(comparison.dictate_wer ?? "—")}</code>):{" "}
                    {comparison.dictate_text}
                  </p>
                  <p className="meta-sub">{comparison.comparison_note}</p>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {history.length > 0 && (
        <div className="history-section" style={{ marginTop: "0.75rem" }}>
          <h4 className="meta-label">Saved Dictate Executions ({history.length})</h4>
          <ul className="history-list">
            {history.slice(0, 5).map((h) => (
              <li key={h.id} className="history-item">
                <code>{h.status.toUpperCase()}</code>
                <code>{h.model_id}</code>
                <span>{h.duration_ms} ms</span>
                <code className="history-id">{h.api_request_id || h.id.slice(0, 8)}</code>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
