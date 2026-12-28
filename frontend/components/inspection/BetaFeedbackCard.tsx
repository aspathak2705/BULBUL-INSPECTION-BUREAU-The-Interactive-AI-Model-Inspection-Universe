"use client";

import { useState } from "react";
import {
  compareTokenFactoryWith105b,
  formatApiError,
  generateBulbulInspection,
  runTranslationCompare,
} from "@/lib/api";
import type { ExecutionStatus } from "@/types/inspection";

interface LiveProbeRow {
  product: string;
  status: ExecutionStatus;
  durationMs: number;
  requestId: string;
  summary: string;
}

const FINDINGS = [
  {
    area: "Bulbul V4 Pro (TTS)",
    tag: "LANGUAGE LIMIT",
    detail:
      "as-IN, ml-IN, and od-IN return HTTP 400 (invalid_parameters) on bulbul:v4-pro; Bureau explicitly disables unsupported pairs.",
  },
  {
    area: "Sarvam Dictate",
    tag: "VERSION DRIFT",
    detail:
      "Live /v2/dictate returned model id 'dictate-v1-2026-11-11' while older docs/fallbacks list 'dictate-v2'.",
  },
  {
    area: "Voice Agents (Samvaad)",
    tag: "SECURITY FEEDBACK",
    detail:
      "sarvamai==0.1.54a1 excludes Voice Agents; @sarvam/voice-agents-embed@1.0.0 expects a browser apiKey instead of a short-lived signed session token.",
  },
  {
    area: "Sarvam Vision (Doc AI)",
    tag: "EDGE CASE",
    detail:
      "Empty extraction payloads can return HTTP 200; Bureau marks them 'failed (empty_extraction)' rather than false success.",
  },
  {
    area: "Measured Latencies (Real)",
    tag: "BENCHMARK",
    detail:
      "saaras:v4 ~210 ms · sarvam-105b ~235 ms · sarvam-translate ~567 ms · mayura:v1 ~642 ms · dictate ~1.26 s · vision ~2.57 s · qwen38-27b ~3.11 s.",
  },
  {
    area: "10 Indic Languages",
    tag: "VERIFIED",
    detail:
      "Translation verified live across bn-IN, gu-IN, hi-IN, kn-IN, ml-IN, mr-IN, od-IN, pa-IN, ta-IN, and te-IN.",
  },
];

export function BetaFeedbackCard() {
  const [copied, setCopied] = useState(false);
  const [probing, setProbing] = useState(false);
  const [probeError, setProbeError] = useState<string | null>(null);
  const [probeRows, setProbeRows] = useState<LiveProbeRow[]>([]);
  const [probedAt, setProbedAt] = useState<string | null>(null);

  async function handleRunLiveProbe() {
    setProbing(true);
    setProbeError(null);
    setProbeRows([]);
    const rows: LiveProbeRow[] = [];

    try {
      // 1. Bulbul V4 Pro edge-case probe (currency + acronym + date)
      const bulbul = await generateBulbulInspection({
        text: "Case #2026: INR 14,750.50 due via TLS API on 29 Dec 2026.",
        target_language_code: "en-IN",
        speaker: "simran_en_customer",
        speech_sample_rate: 22050,
        output_audio_codec: "wav",
      });
      rows.push({
        product: "bulbul:v4-pro (edge case)",
        status: bulbul.status,
        durationMs: bulbul.api_metadata?.duration_ms ?? 0,
        requestId: bulbul.api_request_id || "—",
        summary:
          bulbul.status === "succeeded"
            ? `WAV ${bulbul.audio_artifact?.file_size_bytes ?? 0} B`
            : bulbul.error_message || "Failed",
      });
      setProbeRows([...rows]);

      // 2. Mayura vs Sarvam-Translate live code-mixed comparison
      const tr = await runTranslationCompare({
        text: "Aaj inspection report ready hai, please review kar lena.",
        source_language_code: "hi-IN",
        target_language_code: "en-IN",
        mode: "code-mixed",
      });
      for (const item of [tr.mayura, tr.sarvam_translate]) {
        rows.push({
          product: item.model_id,
          status: item.status,
          durationMs: item.duration_ms ?? 0,
          requestId: item.api_request_id || "—",
          summary:
            item.status === "succeeded"
              ? String(item.output_payload?.translated_text || "").slice(0, 72)
              : item.error_message || "Failed",
        });
      }
      setProbeRows([...rows]);

      // 3. Token Factory (qwen38-27b) vs Sarvam 105B deterministic JSON duel
      const duel = await compareTokenFactoryWith105b({
        model_id: "qwen38-27b",
        benchmark_id: "structured_extraction",
      });
      for (const item of [duel.token_factory_model, duel.sarvam_105b]) {
        rows.push({
          product: item.model_id,
          status: item.status,
          durationMs: item.duration_ms ?? 0,
          requestId: item.api_request_id || "—",
          summary:
            item.status === "succeeded"
              ? `JSON ${item.metrics?.json_valid ? "valid" : "invalid"} · ${Math.round(Number(item.metrics?.field_completeness ?? 0) * 100)}% keys`
              : item.error_message || "Failed",
        });
      }
      setProbeRows([...rows]);
      setProbedAt(new Date().toISOString());
    } catch (err) {
      setProbeError(formatApiError(err, "Live stress probe failed."));
    } finally {
      setProbing(false);
    }
  }

  async function handleCopyMarkdown() {
    const lines = [
      "# Sarvam AI Inspection Bureau — Beta Testers Feedback",
      "",
      "## Verified Observations",
      ...FINDINGS.map((f) => `- **${f.area}** [${f.tag}]: ${f.detail}`),
    ];
    if (probeRows.length > 0) {
      lines.push(
        "",
        `## Live Multi-Product Stress Probe (${probedAt ?? "recent"})`,
        "| Product | Status | Latency | Request ID | Summary |",
        "| :--- | :---: | :---: | :--- | :--- |",
        ...probeRows.map(
          (r) =>
            `| \`${r.product}\` | ${r.status.toUpperCase()} | ${r.durationMs} ms | \`${r.requestId}\` | ${r.summary} |`
        )
      );
    }
    try {
      await navigator.clipboard.writeText(lines.join("\n"));
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }

  return (
    <section
      className="panel"
      style={{ marginTop: "0.75rem" }}
      aria-labelledby="beta-feedback-heading"
    >
      <div className="panel-header">
        <div>
          <span className="pixel-label">BETA TESTERS TRACK · HANDS-ON FINDINGS</span>
          <h2 id="beta-feedback-heading" className="panel-title">
            Sarvam Product Feedback
          </h2>
        </div>
        <button
          type="button"
          className="btn-secondary"
          onClick={handleCopyMarkdown}
          style={{ fontSize: "0.74rem", padding: "0.25rem 0.55rem" }}
        >
          {copied ? "Copied MD" : "Copy Report"}
        </button>
      </div>

      {/* 1-Click Live Multi-Product Stress Probe */}
      <div className="status-card" style={{ marginBottom: "0.65rem", gap: "0.4rem" }}>
        <span className="meta-label">Live Multi-Product Stress Probe</span>
        <p className="meta-sub" style={{ margin: 0 }}>
          Runs real calls across <strong>Bulbul V4 Pro</strong>,{" "}
          <strong>Mayura</strong>, <strong>Sarvam-Translate</strong>,{" "}
          <strong>Qwen 3.8 27B</strong>, and <strong>Sarvam 105B</strong> — outputs
          a request-ID-backed report ready to copy for the Sarvam team.
        </p>
        <button
          type="button"
          className="btn-primary"
          disabled={probing}
          onClick={handleRunLiveProbe}
          style={{ justifySelf: "start", fontSize: "0.78rem", padding: "0.35rem 0.7rem" }}
        >
          {probing ? "Probing 5 Live Models…" : "Run Live Beta Stress Probe"}
        </button>
      </div>

      {probeError && (
        <div className="callout callout-failed" role="alert" style={{ marginBottom: "0.6rem" }}>
          {probeError}
        </div>
      )}

      {probeRows.length > 0 && (
        <div className="registry-cards" style={{ marginBottom: "0.75rem" }}>
          {probeRows.map((r, idx) => (
            <div key={`${r.product}-${idx}`} className="registry-card">
              <div className="registry-card-top">
                <code>{r.product}</code>
                <span className={`badge badge-${r.status === "succeeded" ? "live_verified" : r.status}`}>
                  {r.status.toUpperCase()} · {r.durationMs} ms
                </span>
              </div>
              <div className="registry-card-meta">
                <span>{r.summary}</span>
                <span className="registry-req">
                  Req: <code className="small-id">{r.requestId}</code>
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="registry-cards">
        {FINDINGS.map((f) => (
          <div key={f.area} className="registry-card">
            <div className="registry-card-top">
              <strong>{f.area}</strong>
              <span className="badge badge-implemented">{f.tag}</span>
            </div>
            <p className="meta-sub" style={{ margin: 0 }}>
              {f.detail}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
