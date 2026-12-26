"use client";

import { useEffect, useState } from "react";
import {
  fetchVoiceAgentStatus,
  formatApiError,
  getApiBaseUrl,
  type VoiceAgentStatusResponse,
} from "@/lib/api";

const TOOL_DESCRIPTIONS: Record<string, string> = {
  list_cases: "List registered Bureau investigation cases.",
  get_case_details: "Fetch case metadata, counts, and linked inspections.",
  list_inspections: "List recent Bulbul inspection executions.",
  get_inspection_details: "Retrieve full record and metadata for one inspection.",
  compare_inspections: "Compare two saved inspections side-by-side.",
  get_document_evidence: "Read parsed Sarvam Vision document evidence (no path).",
  get_product_execution: "Retrieve execution record for any Sarvam product.",
  list_dubbing_jobs: "List Content Studio dubbing jobs and export counts.",
};

export function VoiceAgentPanel() {
  const [status, setStatus] = useState<VoiceAgentStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showTools, setShowTools] = useState(false);
  const [copiedTool, setCopiedTool] = useState<string | null>(null);

  async function loadStatus() {
    setLoading(true);
    setErrorMsg(null);
    try {
      const data = await fetchVoiceAgentStatus();
      setStatus(data);
    } catch (err) {
      setStatus(null);
      setErrorMsg(formatApiError(err, "Could not load Voice Agent status."));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadStatus();
  }, []);

  async function copyToolUrl(toolName: string) {
    const url = `${getApiBaseUrl()}/api/v1/voice-agent/tools/${toolName}`;
    try {
      await navigator.clipboard.writeText(url);
      setCopiedTool(toolName);
      window.setTimeout(() => {
        setCopiedTool((prev) => (prev === toolName ? null : prev));
      }, 1800);
    } catch {
      setCopiedTool(null);
    }
  }

  const isReady = status?.status === "READY_FOR_CONNECT";
  const tools = status?.read_only_tools ?? [];

  return (
    <section
      className="panel voice-agent-panel"
      style={{ marginTop: "1.25rem" }}
      aria-labelledby="voice-agent-heading"
    >
      <div className="panel-header">
        <div style={{ display: "flex", alignItems: "center", gap: "0.7rem" }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/ui/icon_mic.png"
            alt=""
            className="pixel-art"
            style={{ width: 32, height: 32, objectFit: "contain" }}
          />
          <div>
            <span className="pixel-label">BUREAU VOICE INSPECTOR · SAMVAAD</span>
            <h2 id="voice-agent-heading" className="panel-title">
              Voice Agent Readiness
            </h2>
          </div>
        </div>
        <button
          type="button"
          className="btn-secondary"
          onClick={loadStatus}
          disabled={loading}
        >
          {loading ? "Checking…" : "Refresh"}
        </button>
      </div>

      {errorMsg && (
        <div className="callout callout-failed" role="alert">
          <strong>Voice Agent Status Unavailable:</strong> {errorMsg}
        </div>
      )}

      {status && (
        <div style={{ display: "grid", gap: "0.7rem" }}>
          <div className="status-grid" style={{ marginBottom: 0 }}>
            <div className="status-card">
              <span className="meta-label">Backend Status</span>
              <div style={{ display: "flex", alignItems: "center", gap: "0.45rem" }}>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={isReady ? "/assets/ui/badge_info.png" : "/assets/ui/badge_fail.png"}
                  alt=""
                  className="pixel-art"
                  style={{ width: 20, height: 20, objectFit: "contain" }}
                />
                <strong style={{ color: isReady ? "var(--brass)" : "var(--vermilion)" }}>
                  {status.status}
                </strong>
              </div>
              <span className="meta-sub">
                {isReady
                  ? "Backend env configured · Bearer-auth active"
                  : status.blocker || "Dashboard IDs missing"}
              </span>
            </div>

            <div className="status-card">
              <span className="meta-label">Read-Only Tools</span>
              <strong>{tools.length} / 8 Registered</strong>
              <span className="meta-sub">
                GET-only SQLite queries · 401 on invalid token
              </span>
            </div>
          </div>

          {status.missing_env_vars.length > 0 && (
            <div className="callout callout-blocked">
              <span className="meta-label">Missing Environment Variables</span>
              <p className="meta-sub" style={{ marginTop: "0.25rem" }}>
                {status.missing_env_vars.map((name) => (
                  <code key={name} style={{ marginRight: "0.4rem" }}>
                    {name}
                  </code>
                ))}
              </p>
            </div>
          )}

          <div
            className="status-card"
            style={{
              display: "flex",
              flexDirection: "row",
              alignItems: "center",
              gap: "0.65rem",
            }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/assets/ui/mascot_cat.png"
              alt=""
              className="pixel-art"
              style={{ width: 32, height: 32, objectFit: "contain", flexShrink: 0 }}
            />
            <p className="meta-sub" style={{ margin: 0 }}>
              <strong>Honest Status:</strong> No live Samvaad browser audio session is
              simulated here. Connect the Samvaad dashboard agent to the HTTPS tool
              endpoints below using your server-side bearer token.
            </p>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => setShowTools((v) => !v)}
              aria-expanded={showTools}
            >
              {showTools ? "Hide Tool Endpoints" : `Inspect ${tools.length} Tool Endpoints`}
            </button>
          </div>

          {showTools && tools.length > 0 && (
            <div className="voice-tool-list">
              {tools.map((tool) => (
                <div key={tool} className="voice-tool-row">
                  <div style={{ minWidth: 0 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", flexWrap: "wrap" }}>
                      <code className="voice-tool-badge">GET</code>
                      <strong><code>{tool}</code></strong>
                    </div>
                    <p className="meta-sub" style={{ margin: "0.15rem 0 0" }}>
                      {TOOL_DESCRIPTIONS[tool] || "Read-only Bureau query tool."}
                    </p>
                  </div>
                  <button
                    type="button"
                    className="btn-secondary"
                    style={{ fontSize: "0.72rem", padding: "0.22rem 0.5rem", flexShrink: 0 }}
                    onClick={() => copyToolUrl(tool)}
                  >
                    {copiedTool === tool ? "Copied" : "Copy URL"}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
