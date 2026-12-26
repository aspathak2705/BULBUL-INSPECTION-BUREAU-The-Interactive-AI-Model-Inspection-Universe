"use client";

import { useEffect, useMemo, useState } from "react";
import { CentralAuthorityPanel } from "@/components/inspection/CentralAuthorityPanel";
import { ContentStudioPanel } from "@/components/inspection/ContentStudioPanel";
import { DictateDivisionPanel } from "@/components/inspection/DictateDivisionPanel";
import { DocumentIntelligencePanel } from "@/components/inspection/DocumentIntelligencePanel";
import { TokenFactoryLabPanel } from "@/components/inspection/TokenFactoryLabPanel";
import {
  DEPARTMENT_IDS,
  DEPARTMENTS,
  RECEPTION_INFO,
  type DepartmentId,
} from "@/game/world/departments";
import type { InteractablePoint } from "@/game/world/bureauLayout";
import {
  createCase,
  fetchCases,
  getAudioFullUrl,
  runDepartmentInspection,
} from "@/lib/api";
import {
  BULBUL_MAX_TEXT_LENGTH,
  SUPPORTED_LANGUAGES,
  getCompatibleSpeakers,
} from "@/lib/bulbulCatalog";
import type { CaseRecord, InspectionRecordResponse } from "@/types/inspection";

const ACTIVE_CASE_STORAGE_KEY = "sarvam_bureau_active_case_id";

type TerminalUiState = "idle" | "loading" | "succeeded" | "blocked" | "failed";

interface DepartmentTerminalProps {
  point: InteractablePoint;
  onClose: () => void;
}

export function DepartmentTerminal({ point, onClose }: DepartmentTerminalProps) {
  if (point.kind === "reception" || !point.departmentId) {
    return (
      <div
        className="terminal-card"
        role="dialog"
        aria-modal="false"
        aria-label={RECEPTION_INFO.title}
      >
        <div className="terminal-header">
          <div className="terminal-lead">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={RECEPTION_INFO.portraitUrl}
              alt={RECEPTION_INFO.staffName}
              className="terminal-portrait"
            />
            <div>
              <span className="pixel-label">{RECEPTION_INFO.roomLabel}</span>
              <h3 className="panel-title">{RECEPTION_INFO.title}</h3>
              <span className="meta-sub">
                {RECEPTION_INFO.staffName} · {RECEPTION_INFO.staffRole}
              </span>
            </div>
          </div>
          <button type="button" className="btn-secondary" onClick={onClose}>
            Close (Esc)
          </button>
        </div>

        <p className="result-message" style={{ marginTop: "0.5rem" }}>
          {RECEPTION_INFO.greeting}
        </p>

        <div className="dept-directory">
          {Object.values(DEPARTMENTS).map((dept) => (
            <div key={dept.id} className="dept-dir-item">
              <span className="pixel-label">{dept.title}</span>
              <span className="meta-sub">{dept.locationHint}</span>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (point.departmentId === DEPARTMENT_IDS.DOCUMENT_INTELLIGENCE) {
    return <DocumentIntelligencePanel onClose={onClose} />;
  }

  if (point.departmentId === DEPARTMENT_IDS.DICTATE_DIVISION) {
    return <DictateDivisionPanel onClose={onClose} />;
  }

  if (point.departmentId === DEPARTMENT_IDS.TOKEN_FACTORY_LAB) {
    return <TokenFactoryLabPanel onClose={onClose} />;
  }

  if (point.departmentId === DEPARTMENT_IDS.CONTENT_STUDIO) {
    return <ContentStudioPanel onClose={onClose} />;
  }

  if (point.departmentId === DEPARTMENT_IDS.CENTRAL_AUTHORITY) {
    return <CentralAuthorityPanel onClose={onClose} />;
  }

  return (
    <DepartmentPanel
      key={point.departmentId}
      departmentId={point.departmentId}
      onClose={onClose}
    />
  );
}

function DepartmentPanel({
  departmentId,
  onClose,
}: {
  departmentId: Exclude<
    DepartmentId,
    | "document_intelligence"
    | "dictate_division"
    | "token_factory_lab"
    | "content_studio"
    | "central_authority"
  >;
  onClose: () => void;
}) {
  const dept = DEPARTMENTS[departmentId];

  // Cases state
  const [cases, setCases] = useState<CaseRecord[]>([]);
  const [activeCaseId, setActiveCaseId] = useState<string>("");
  const [showCaseForm, setShowCaseForm] = useState(false);
  const [caseTitle, setCaseTitle] = useState("Bulbul V4 Pro Inspection Case");
  const [caseDesc, setCaseDesc] = useState("");
  const [caseModel, setCaseModel] = useState("bulbul:v4-pro");
  const [caseError, setCaseError] = useState<string | null>(null);
  const [creatingCase, setCreatingCase] = useState(false);

  // Inspection input state
  const [selectedPreset, setSelectedPreset] = useState(dept.presets[0].id);
  const [draftText, setDraftText] = useState(dept.presets[0].sample);
  const [languageCode, setLanguageCode] = useState("en-IN");
  const compatibleSpeakers = useMemo(
    () => getCompatibleSpeakers(languageCode),
    [languageCode]
  );
  const [speaker, setSpeaker] = useState("simran_en_customer");
  const [emotionIntent, setEmotionIntent] = useState("calm");
  const [pace, setPace] = useState(1.0);
  const [pitch, setPitch] = useState(0.0);
  const [loudness, setLoudness] = useState(1.0);

  // Execution state
  const [terminalState, setTerminalState] = useState<TerminalUiState>("idle");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<InspectionRecordResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const list = await fetchCases(30);
        if (cancelled) return;
        setCases(list);
        const saved =
          typeof window !== "undefined"
            ? window.localStorage.getItem(ACTIVE_CASE_STORAGE_KEY)
            : null;
        if (saved && list.some((c) => c.id === saved)) {
          setActiveCaseId(saved);
        } else if (list.length > 0) {
          setActiveCaseId(list[0].id);
        } else {
          setShowCaseForm(true);
        }
      } catch (err) {
        if (!cancelled) {
          setCaseError(
            err instanceof Error
              ? err.message
              : "Could not load cases from backend."
          );
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (
      compatibleSpeakers.length > 0 &&
      !compatibleSpeakers.some((s) => s.id === speaker)
    ) {
      setSpeaker(compatibleSpeakers[0].id);
    }
  }, [compatibleSpeakers, speaker]);

  function selectCase(id: string) {
    setActiveCaseId(id);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(ACTIVE_CASE_STORAGE_KEY, id);
    }
  }

  function handleSelectPreset(presetId: string) {
    setSelectedPreset(presetId);
    const match = dept.presets.find((p) => p.id === presetId);
    if (match) setDraftText(match.sample);
  }

  async function handleCreateCase(e: React.FormEvent) {
    e.preventDefault();
    setCaseError(null);
    setCreatingCase(true);
    try {
      const created = await createCase({
        title: caseTitle,
        description: caseDesc || undefined,
        model: caseModel,
      });
      setCases((prev) => [created, ...prev]);
      selectCase(created.id);
      setShowCaseForm(false);
      setCaseDesc("");
    } catch (err) {
      setCaseError(
        err instanceof Error ? err.message : "Failed to register case."
      );
    } finally {
      setCreatingCase(false);
    }
  }

  async function handleRunInspection() {
    if (!activeCaseId) {
      setErrorMsg("Register or select a case before running an inspection.");
      setTerminalState("failed");
      return;
    }
    setErrorMsg(null);
    setTerminalState("loading");
    setResult(null);

    try {
      const record = await runDepartmentInspection(departmentId, {
        case_id: activeCaseId,
        text: draftText,
        target_language_code: languageCode,
        speaker,
        speech_sample_rate: 22050,
        output_audio_codec: "wav",
        scenario_id:
          departmentId === DEPARTMENT_IDS.BULBUL_BREAKER
            ? selectedPreset
            : undefined,
        intended_emotion:
          departmentId === DEPARTMENT_IDS.EMOTION_OS
            ? emotionIntent
            : undefined,
        pace: departmentId === DEPARTMENT_IDS.PROSODY_STUDIO ? pace : undefined,
        pitch:
          departmentId === DEPARTMENT_IDS.PROSODY_STUDIO ? pitch : undefined,
        loudness:
          departmentId === DEPARTMENT_IDS.PROSODY_STUDIO ? loudness : undefined,
      });
      setResult(record);
      setTerminalState(record.status);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Inspection request failed."
      );
      setTerminalState("failed");
    }
  }

  const activeCase = cases.find((c) => c.id === activeCaseId) || null;
  const measuredAudio = (result?.evaluation?.measured_audio || null) as Record<
    string,
    unknown
  > | null;

  return (
    <div
      className={`terminal-card terminal-${departmentId}`}
      role="dialog"
      aria-modal="false"
      aria-label={`${dept.title} Terminal`}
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
            <h3 className="panel-title">{dept.title} Terminal</h3>
            <span className="meta-sub">
              {dept.leadName} · {dept.leadRole}
            </span>
          </div>
        </div>
        <div className="terminal-header-actions">
          <span
            className={`status-pill status-${
              terminalState === "succeeded" || terminalState === "idle"
                ? "ready"
                : terminalState === "loading"
                  ? "loading"
                  : "error"
            }`}
          >
            {terminalState.toUpperCase()}
          </span>
          <button type="button" className="btn-secondary" onClick={onClose}>
            Close (Esc)
          </button>
        </div>
      </div>

      {/* Case Selection / Registration Bar */}
      <div className="case-bar">
        <div className="field-row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
          <span className="meta-label">
            Active Case:{" "}
            {activeCase ? (
              <code>
                {activeCase.title} ({activeCase.model}) · {activeCase.id.slice(0, 8)}
              </code>
            ) : (
              "None selected"
            )}
          </span>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setShowCaseForm((v) => !v)}
          >
            {showCaseForm ? "Cancel" : "+ New Case"}
          </button>
        </div>
        {cases.length > 0 && !showCaseForm && (
          <select
            aria-label="Select active case"
            value={activeCaseId}
            onChange={(e) => selectCase(e.target.value)}
            style={{ marginTop: "0.35rem", width: "100%", background: "var(--ink-bg)", color: "var(--parchment)", border: "1px solid var(--shoji-border)", padding: "0.35rem" }}
          >
            {cases.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title} · {c.model} · {c.status} ({c.inspection_count} runs)
              </option>
            ))}
          </select>
        )}
        {showCaseForm && (
          <form onSubmit={handleCreateCase} className="case-form">
            <div className="field-grid">
              <input
                type="text"
                placeholder="Case title"
                value={caseTitle}
                onChange={(e) => setCaseTitle(e.target.value)}
                required
                minLength={2}
                maxLength={120}
              />
              <select
                aria-label="Case model"
                value={caseModel}
                onChange={(e) => setCaseModel(e.target.value)}
              >
                <option value="bulbul:v4-pro">bulbul:v4-pro</option>
              </select>
            </div>
            <div className="field-row" style={{ marginTop: "0.4rem", gap: "0.5rem" }}>
              <input
                type="text"
                placeholder="Optional case description"
                value={caseDesc}
                onChange={(e) => setCaseDesc(e.target.value)}
                maxLength={500}
                style={{ flex: 1 }}
              />
              <button type="submit" className="btn-secondary" disabled={creatingCase}>
                {creatingCase ? "Saving…" : "Register Case"}
              </button>
            </div>
          </form>
        )}
        {caseError && <p className="inline-error">{caseError}</p>}
      </div>

      <div className="preset-row" style={{ margin: "0.5rem 0" }}>
        {dept.presets.map((preset) => (
          <button
            key={preset.id}
            type="button"
            className={`tab-btn ${selectedPreset === preset.id ? "tab-active" : ""}`}
            onClick={() => handleSelectPreset(preset.id)}
          >
            {preset.label}
          </button>
        ))}
      </div>

      <div className="field">
        <label htmlFor={`term-text-${dept.id}`}>
          Inspection Text ({draftText.length}/{BULBUL_MAX_TEXT_LENGTH})
        </label>
        <textarea
          id={`term-text-${dept.id}`}
          rows={2}
          maxLength={BULBUL_MAX_TEXT_LENGTH}
          value={draftText}
          onChange={(e) => setDraftText(e.target.value)}
          disabled={terminalState === "loading"}
        />
      </div>

      <div className="field-grid" style={{ marginTop: "0.45rem" }}>
        <div className="field">
          <label htmlFor={`term-lang-${dept.id}`}>Language</label>
          <select
            id={`term-lang-${dept.id}`}
            value={languageCode}
            onChange={(e) => setLanguageCode(e.target.value)}
          >
            {SUPPORTED_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label} ({l.code})
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor={`term-spk-${dept.id}`}>Speaker</label>
          <select
            id={`term-spk-${dept.id}`}
            value={speaker}
            onChange={(e) => setSpeaker(e.target.value)}
          >
            {compatibleSpeakers.map((s) => (
              <option key={s.id} value={s.id}>
                {s.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {departmentId === DEPARTMENT_IDS.EMOTION_OS && (
        <div className="field" style={{ marginTop: "0.45rem" }}>
          <label htmlFor="emotion-intent">Intended Emotion (stored separately from validation)</label>
          <select
            id="emotion-intent"
            value={emotionIntent}
            onChange={(e) => setEmotionIntent(e.target.value)}
          >
            <option value="calm">Calm / Reassuring</option>
            <option value="cheerful">Cheerful / Warm</option>
            <option value="urgent">Urgent / Alert</option>
            <option value="empathetic">Empathetic</option>
            <option value="neutral">Neutral Baseline</option>
          </select>
        </div>
      )}

      {departmentId === DEPARTMENT_IDS.PROSODY_STUDIO && (
        <div className="field-grid" style={{ marginTop: "0.45rem" }}>
          <div className="field">
            <label htmlFor="prosody-pace">
              Requested Pace: <code>{pace.toFixed(2)}x</code>
            </label>
            <input
              id="prosody-pace"
              type="range"
              min={0.5}
              max={2.0}
              step={0.05}
              value={pace}
              onChange={(e) => setPace(Number(e.target.value))}
            />
          </div>
          <div className="field">
            <label htmlFor="prosody-pitch">
              Requested Pitch: <code>{pitch.toFixed(2)}</code>
            </label>
            <input
              id="prosody-pitch"
              type="range"
              min={-0.75}
              max={0.75}
              step={0.05}
              value={pitch}
              onChange={(e) => setPitch(Number(e.target.value))}
            />
          </div>
          <div className="field">
            <label htmlFor="prosody-loudness">
              Requested Loudness: <code>{loudness.toFixed(2)}</code>
            </label>
            <input
              id="prosody-loudness"
              type="range"
              min={0.3}
              max={3.0}
              step={0.1}
              value={loudness}
              onChange={(e) => setLoudness(Number(e.target.value))}
            />
          </div>
        </div>
      )}

      <div className="terminal-footer">
        <button
          type="button"
          className="btn-primary"
          onClick={handleRunInspection}
          disabled={
            terminalState === "loading" ||
            !activeCaseId ||
            !draftText.trim() ||
            compatibleSpeakers.length === 0
          }
        >
          {terminalState === "loading"
            ? "Generating via Bulbul V4 Pro…"
            : "Run Real Inspection"}
        </button>
        <span className="meta-sub">
          Model: <code>{activeCase?.model || "bulbul:v4-pro"}</code> · Real FastAPI + SQLite evidence
        </span>
      </div>

      {errorMsg && (
        <div className="callout callout-failed" role="alert">
          {errorMsg}
        </div>
      )}

      {result && (
        <div className={`callout callout-${result.status}`} style={{ marginTop: "0.75rem" }}>
          <div className="result-header">
            <span className="pixel-label">
              {result.status.toUpperCase()} · {result.model}
            </span>
            <span className="meta-sub">
              {result.api_metadata?.duration_ms ?? 0} ms · Req{" "}
              <code>{result.api_request_id || "—"}</code>
            </span>
          </div>
          {result.error_message && (
            <p className="result-message">{result.error_message}</p>
          )}
          {measuredAudio && (
            <p className="meta-sub" style={{ marginTop: "0.35rem" }}>
              Measured WAV:{" "}
              <code>
                {String(measuredAudio.duration_seconds ?? "—")}s ·{" "}
                {String(measuredAudio.sample_rate_hz ?? "—")} Hz ·{" "}
                {String(measuredAudio.file_size_bytes ?? "—")} bytes
              </code>
            </p>
          )}
          {typeof result.evaluation?.validation_note === "string" && (
            <p className="meta-sub" style={{ marginTop: "0.25rem" }}>
              {result.evaluation.validation_note}
            </p>
          )}
          {result.status === "succeeded" && result.audio_artifact && (
            <audio
              controls
              preload="metadata"
              src={getAudioFullUrl(result.audio_artifact.audio_url)}
              style={{ width: "100%", marginTop: "0.5rem" }}
            />
          )}
        </div>
      )}
    </div>
  );
}
