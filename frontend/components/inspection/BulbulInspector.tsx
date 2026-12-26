"use client";

import { useEffect, useMemo, useState } from "react";
import { AudioWaveform } from "@/components/inspection/AudioWaveform";
import {
  fetchBackendHealth,
  fetchBulbulStatus,
  fetchRecentInspections,
  formatApiError,
  generateBulbulInspection,
  getAudioFullUrl,
} from "@/lib/api";
import {
  BULBUL_MAX_TEXT_LENGTH,
  DEFAULT_BASELINE_TEXT,
  SUPPORTED_LANGUAGES,
  getCompatibleSpeakers,
} from "@/lib/bulbulCatalog";
import type {
  HealthResponse,
  InspectionRecordResponse,
  IntegrationStatusResponse,
} from "@/types/inspection";

function formatStatusLabel(status: IntegrationStatusResponse["status"]): string {
  switch (status) {
    case "credentials_missing":
      return "Credentials Missing";
    case "configured_unverified":
      return "Configured · Unverified";
    case "verified":
      return "Verified (Pro Active)";
    case "access_restricted":
      return "Access Restricted";
    case "unavailable":
      return "Unavailable";
  }
}

export interface BulbulInspectorProps {
  prefill?: { text: string; languageCode?: string; nonce: number } | null;
}

export function BulbulInspector({ prefill }: BulbulInspectorProps) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [integration, setIntegration] =
    useState<IntegrationStatusResponse | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);

  const [text, setText] = useState(DEFAULT_BASELINE_TEXT);
  const [languageCode, setLanguageCode] = useState("en-IN");
  const compatibleSpeakers = useMemo(
    () => getCompatibleSpeakers(languageCode),
    [languageCode]
  );
  const [speaker, setSpeaker] = useState("simran_en_customer");

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [latestRecord, setLatestRecord] =
    useState<InspectionRecordResponse | null>(null);
  const [history, setHistory] = useState<InspectionRecordResponse[]>([]);
  const [wakingBackend, setWakingBackend] = useState(false);
  const [audioMuted, setAudioMuted] = useState(false);

  useEffect(() => {
    if (typeof window !== "undefined") {
      setAudioMuted(window.localStorage.getItem("sarvam_bureau_audio_muted") === "1");
    }
  }, []);

  async function refreshStatusAndHistory(retryCount = 0) {
    setStatusError(null);
    try {
      const [h, s, recent] = await Promise.all([
        fetchBackendHealth(),
        fetchBulbulStatus(),
        fetchRecentInspections(5),
      ]);
      setWakingBackend(false);
      setHealth(h);
      setIntegration(s);
      setHistory(recent);
    } catch (err) {
      if (retryCount < 1) {
        setWakingBackend(true);
        window.setTimeout(() => {
          void refreshStatusAndHistory(retryCount + 1);
        }, 4000);
        return;
      }
      setWakingBackend(false);
      setStatusError(formatApiError(err, "Cannot reach Bureau backend."));
    }
  }

  useEffect(() => {
    refreshStatusAndHistory();
  }, []);

  useEffect(() => {
    if (!prefill) return;
    setText(prefill.text.slice(0, BULBUL_MAX_TEXT_LENGTH));
    if (
      prefill.languageCode &&
      SUPPORTED_LANGUAGES.some((l) => l.code === prefill.languageCode)
    ) {
      setLanguageCode(prefill.languageCode);
    }
  }, [prefill]);

  useEffect(() => {
    if (
      compatibleSpeakers.length > 0 &&
      !compatibleSpeakers.some((s) => s.id === speaker)
    ) {
      setSpeaker(compatibleSpeakers[0].id);
    }
  }, [compatibleSpeakers, speaker]);

  const noCompatibleSpeaker = compatibleSpeakers.length === 0;
  const remainingChars = BULBUL_MAX_TEXT_LENGTH - text.length;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitError(null);
    setSubmitting(true);

    try {
      const record = await generateBulbulInspection({
        text,
        target_language_code: languageCode,
        speaker,
        speech_sample_rate: 22050,
        output_audio_codec: "wav",
      });
      setLatestRecord(record);
      await refreshStatusAndHistory();
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : "Generation request failed."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="bulbul-inspector-heading">
      <div className="panel-header">
        <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/ui/icon_mic.png"
            alt=""
            className="pixel-art"
            style={{ width: 34, height: 34, objectFit: "contain" }}
          />
          <div>
            <p className="pixel-label">FLAGSHIP DIVISION · BULBUL V4 PRO</p>
            <h2 id="bulbul-inspector-heading" className="panel-title">
              Bulbul V4 Pro Inspection Terminal
            </h2>
          </div>
        </div>
        <button
          type="button"
          className="btn-secondary"
          onClick={() => refreshStatusAndHistory(0)}
          disabled={submitting}
        >
          Refresh Status
        </button>
      </div>

      {/* Backend + Integration status bar */}
      <div className="status-grid" role="status" aria-live="polite">
        <div className="status-card">
          <span className="meta-label">Backend Health</span>
          <strong className={health ? "tone-ok" : "tone-err"}>
            {health ? `OK · DB ${health.database_ready ? "Ready" : "Missing"}` : "Unreachable"}
          </strong>
        </div>

        <div className="status-card">
          <span className="meta-label">Sarvam Bulbul V4 Pro</span>
          <strong
            className={
              integration?.status === "verified"
                ? "tone-ok"
                : integration?.status === "configured_unverified"
                  ? "tone-warn"
                  : "tone-err"
            }
          >
            {integration ? formatStatusLabel(integration.status) : "Unknown"}
          </strong>
          {integration && (
            <span className="meta-sub">{integration.message}</span>
          )}
        </div>
      </div>

      {wakingBackend && (
        <div className="callout callout-blocked" role="status">
          <strong>Waking up Bureau backend…</strong> Free-tier server is cold-starting; retrying automatically.
        </div>
      )}

      {statusError && (
        <div className="callout callout-failed" role="alert">
          <strong>Backend Connection Error:</strong> {statusError}
        </div>
      )}

      {/* Inspection Form */}
      <form onSubmit={handleSubmit} className="inspector-form">
        <div className="field">
          <div className="field-row">
            <label htmlFor="bulbul-text">Inspection Text</label>
            <span className={remainingChars < 0 ? "tone-err" : "meta-sub"}>
              {text.length} / {BULBUL_MAX_TEXT_LENGTH} chars
            </span>
          </div>
          <textarea
            id="bulbul-text"
            rows={4}
            maxLength={BULBUL_MAX_TEXT_LENGTH}
            value={text}
            onChange={(e) => setText(e.target.value)}
            required
            disabled={submitting}
          />
        </div>

        <div className="field-grid">
          <div className="field">
            <label htmlFor="bulbul-language">Target Language</label>
            <select
              id="bulbul-language"
              value={languageCode}
              onChange={(e) => setLanguageCode(e.target.value)}
              disabled={submitting}
            >
              {SUPPORTED_LANGUAGES.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.label} ({lang.code})
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor="bulbul-speaker">Verified Compatible Speaker</label>
            <select
              id="bulbul-speaker"
              value={speaker}
              onChange={(e) => setSpeaker(e.target.value)}
              disabled={submitting || noCompatibleSpeaker}
            >
              {noCompatibleSpeaker ? (
                <option value="">No compatible speaker for {languageCode}</option>
              ) : (
                compatibleSpeakers.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label} — {s.id}
                  </option>
                ))
              )}
            </select>
          </div>
        </div>

        {noCompatibleSpeaker && (
          <p className="inline-warn">
            No starter persona speaker is verified for <code>{languageCode}</code> in
            this voice catalog. Choose <code>en-IN</code> or <code>hi-IN</code>, or add
            verified speakers from the official Bulbul V4 catalog.
          </p>
        )}

        <div className="actions-row">
          <button
            type="submit"
            className="btn-primary"
            disabled={
              submitting ||
              noCompatibleSpeaker ||
              !text.trim() ||
              remainingChars < 0
            }
          >
            {submitting ? "Generating via FastAPI…" : "Generate Real Audio"}
          </button>
          <span className="meta-sub">
            Model: <code>bulbul:v4-pro</code> · Calls FastAPI only (key stays server-side)
          </span>
        </div>
      </form>

      {submitError && (
        <div className="callout callout-failed" role="alert">
          <strong>Request Failed:</strong> {submitError}
        </div>
      )}

      {/* Latest inspection result */}
      {latestRecord && (
        <div
          className={`callout callout-${latestRecord.status}`}
          role="region"
          aria-label="Latest inspection result"
        >
          <div className="result-header">
            <span className="pixel-label">
              RESULT · {latestRecord.status.toUpperCase()}
            </span>
            <span className="meta-sub">
              HTTP {latestRecord.api_metadata?.http_status ?? "—"} ·{" "}
              {latestRecord.api_metadata?.duration_ms ?? 0} ms
            </span>
          </div>

          <dl className="evidence-grid">
            <div>
              <dt>Inspection ID</dt>
              <dd><code>{latestRecord.id}</code></dd>
            </div>
            <div>
              <dt>API Request ID</dt>
              <dd><code>{latestRecord.api_request_id || "none returned"}</code></dd>
            </div>
            <div>
              <dt>Model / Language / Speaker</dt>
              <dd>
                <code>{latestRecord.model}</code> ·{" "}
                <code>{latestRecord.target_language_code}</code> ·{" "}
                <code>{latestRecord.speaker}</code>
              </dd>
            </div>
            {latestRecord.error_code && (
              <div>
                <dt>Error Code</dt>
                <dd><code>{latestRecord.error_code}</code></dd>
              </div>
            )}
          </dl>

          {latestRecord.error_message && (
            <p className="result-message">{latestRecord.error_message}</p>
          )}

          {latestRecord.api_metadata &&
            latestRecord.api_metadata.warnings.length > 0 && (
              <div className="warnings-box">
                <strong>Warnings:</strong>
                <ul>
                  {latestRecord.api_metadata.warnings.map((w, i) => (
                    <li key={i}>{typeof w === "string" ? w : JSON.stringify(w)}</li>
                  ))}
                </ul>
              </div>
            )}

          {latestRecord.status === "succeeded" && latestRecord.audio_artifact && (
            <div className="audio-player-box">
              <p className="meta-label">
                Saved Audio Artifact ({latestRecord.audio_artifact.file_size_bytes} bytes ·{" "}
                {latestRecord.audio_artifact.mime_type})
              </p>
              <AudioWaveform
                src={getAudioFullUrl(latestRecord.audio_artifact.audio_url)}
              />
              <audio
                controls
                muted={audioMuted}
                preload="metadata"
                src={getAudioFullUrl(latestRecord.audio_artifact.audio_url)}
              >
                Your browser does not support audio playback.
              </audio>
            </div>
          )}
        </div>
      )}

      {/* Recent persisted records */}
      {history.length > 0 && (
        <div className="history-section">
          <h3 className="meta-label">Recent Persisted Inspections (SQLite)</h3>
          <ul className="history-list">
            {history.map((rec) => (
              <li key={rec.id} className="history-item">
                <span className={`status-dot dot-${rec.status}`} aria-hidden="true" />
                <code>{rec.status.toUpperCase()}</code>
                <span>{rec.target_language_code}</span>
                <code>{rec.speaker}</code>
                <code className="history-id">{rec.id.slice(0, 8)}</code>
                {rec.error_code && <span className="meta-sub">{rec.error_code}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
