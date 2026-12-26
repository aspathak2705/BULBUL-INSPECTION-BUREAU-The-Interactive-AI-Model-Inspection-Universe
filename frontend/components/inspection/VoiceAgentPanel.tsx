"use client";

import { useEffect, useRef, useState } from "react";
import {
  fetchVoiceAgentStatus,
  formatApiError,
  getApiBaseUrl,
  type VoiceAgentStatusResponse,
} from "@/lib/api";

const WIDGET_CONTAINER_ID = "sarvam-bureau-voice-widget";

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

  // Official @sarvam/voice-agents-embed session state (memory-only, never stored)
  const [sessionKey, setSessionKey] = useState("");
  const [widgetState, setWidgetState] = useState<
    "idle" | "mounted" | "connected" | "error"
  >("idle");
  const [widgetMessage, setWidgetMessage] = useState<string | null>(null);
  const widgetContainerRef = useRef<HTMLDivElement | null>(null);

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
    const containerEl = widgetContainerRef.current;
    return () => {
      if (containerEl) {
        containerEl.innerHTML = "";
      }
    };
  }, []);

  async function handleMountWidget(e: React.FormEvent) {
    e.preventDefault();
    const ids = status?.dashboard_ids;
    const trimmedKey = sessionKey.trim();
    if (!ids?.org_id || !ids?.workspace_id || !ids?.app_id) {
      setWidgetState("error");
      setWidgetMessage(
        "Backend dashboard IDs are not available yet. Redeploy backend after setting Voice Agent IDs."
      );
      return;
    }
    if (!trimmedKey) {
      setWidgetState("error");
      setWidgetMessage(
        "Enter a temporary browser session API key to launch the Samvaad voice widget (kept in memory only)."
      );
      return;
    }

    setWidgetMessage(null);
    try {
      const mod = await import("@sarvam/voice-agents-embed");
      const container = widgetContainerRef.current;
      if (!container) return;
      container.innerHTML = "";
      mod.initSarvamWidget(WIDGET_CONTAINER_ID, {
        apiKey: trimmedKey,
        orgId: ids.org_id,
        workspaceId: ids.workspace_id,
        appId: ids.app_id,
        userId: `inspector_${Date.now()}`,
        buttonText: "Talk to Bureau Agent",
        title: "Sarvam Bureau Voice Inspector",
        buttonColor: "#c99a4b",
        textColor: "#1e1610",
        position: "bottom-right",
        onConnect: () => {
          setWidgetState("connected");
          setWidgetMessage("Live Samvaad voice session connected.");
        },
        onDisconnect: () => {
          setWidgetState("mounted");
          setWidgetMessage("Voice session ended.");
        },
        onError: (err) => {
          setWidgetState("error");
          setWidgetMessage(err || "Samvaad widget connection error.");
        },
      });
      setSessionKey("");
      setWidgetState("mounted");
      setWidgetMessage(
        "Official @sarvam/voice-agents-embed widget initialized (bottom-right launcher)."
      );
    } catch (err) {
      setWidgetState("error");
      setWidgetMessage(
        err instanceof Error
          ? err.message
          : "Failed to load @sarvam/voice-agents-embed."
      );
    }
  }

  function handleUnmountWidget() {
    if (widgetContainerRef.current) {
      widgetContainerRef.current.innerHTML = "";
    }
    setWidgetState("idle");
    setWidgetMessage("Voice widget closed.");
  }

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
              Voice Agent (SDK + Tools)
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
                  {widgetState === "connected" ? "LIVE_CONNECTED" : status.status}
                </strong>
              </div>
              <span className="meta-sub">
                {isReady
                  ? "Official @sarvam/voice-agents-embed integrated"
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

          {/* Memory-only launcher for official @sarvam/voice-agents-embed */}
          <form onSubmit={handleMountWidget} className="status-card" style={{ gap: "0.45rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/ui/mascot_cat.png"
                alt=""
                className="pixel-art"
                style={{ width: 24, height: 24, objectFit: "contain" }}
              />
              <span className="meta-label" style={{ margin: 0 }}>
                Launch Samvaad Voice Session (No Secrets Stored)
              </span>
            </div>
            <input
              type="password"
              className="field-input"
              autoComplete="off"
              placeholder="Optional: temporary key for live mic chat…"
              value={sessionKey}
              onChange={(e) => setSessionKey(e.target.value)}
              aria-label="Temporary Samvaad session key"
            />
            <span className="meta-sub" style={{ margin: 0 }}>
              Key is kept in memory only for live browser mic sessions. The 8 backend
              tool endpoints below can be inspected without a key.
            </span>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
              <button type="submit" className="btn-primary" disabled={!isReady}>
                {widgetState === "mounted" || widgetState === "connected"
                  ? "Restart Widget"
                  : "Launch Voice Widget"}
              </button>
              {(widgetState === "mounted" || widgetState === "connected") && (
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={handleUnmountWidget}
                >
                  Close Widget
                </button>
              )}
            </div>
            {widgetMessage && (
              <p
                className="meta-sub"
                style={{
                  margin: 0,
                  color: widgetState === "error" ? "var(--vermilion)" : "var(--moss)",
                }}
              >
                {widgetMessage}
              </p>
            )}
          </form>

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

      {/* Mount point for official @sarvam/voice-agents-embed */}
      <div id={WIDGET_CONTAINER_ID} ref={widgetContainerRef} />
    </section>
  );
}
