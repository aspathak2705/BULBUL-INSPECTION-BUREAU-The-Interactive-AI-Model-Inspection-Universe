"use client";

import { useEffect, useState } from "react";
import { DEPARTMENT_IDS, DEPARTMENTS } from "@/game/world/departments";
import {
  compareTokenFactoryWith105b,
  fetchCases,
  fetchExecutions,
  fetchTokenFactoryBenchmarks,
  fetchTokenFactoryModels,
  runTokenFactoryBenchmark,
  type TokenFactoryBenchmark,
  type TokenFactoryCompareResponse,
  type TokenFactoryModelOption,
} from "@/lib/api";
import type { CaseRecord, ProductExecution } from "@/types/inspection";

const ACTIVE_CASE_STORAGE_KEY = "sarvam_bureau_active_case_id";

type UiState = "idle" | "loading" | "succeeded" | "blocked" | "failed";

export function TokenFactoryLabPanel({ onClose }: { onClose: () => void }) {
  const dept = DEPARTMENTS[DEPARTMENT_IDS.TOKEN_FACTORY_LAB];

  const [cases, setCases] = useState<CaseRecord[]>([]);
  const [activeCaseId, setActiveCaseId] = useState("");
  const [models, setModels] = useState<TokenFactoryModelOption[]>([]);
  const [selectedModel, setSelectedModel] = useState("qwen38-27b");
  const [benchmarks, setBenchmarks] = useState<TokenFactoryBenchmark[]>([]);
  const [selectedBenchmark, setSelectedBenchmark] = useState("structured_extraction");
  const [prompt, setPrompt] = useState("");
  const [history, setHistory] = useState<ProductExecution[]>([]);

  const [uiState, setUiState] = useState<UiState>("idle");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [singleResult, setSingleResult] = useState<ProductExecution | null>(null);
  const [compareResult, setCompareResult] =
    useState<TokenFactoryCompareResponse | null>(null);
  const [suiteResults, setSuiteResults] = useState<
    Array<{
      benchmarkId: string;
      title: string;
      winner: "tf" | "105b" | "draw" | "inconclusive";
      reason: string;
    }>
  >([]);

  function scoreHeadToHead(
    a: ProductExecution,
    b: ProductExecution
  ): { winner: "tf" | "105b" | "draw" | "inconclusive"; label: string; reason: string } {
    if (a.status !== "succeeded" || b.status !== "succeeded") {
      return {
        winner: "inconclusive",
        label: "INCONCLUSIVE",
        reason:
          "One or both models did not succeed; operational failures never count as capability losses.",
      };
    }
    const validA = a.metrics?.json_valid ? 1 : 0;
    const validB = b.metrics?.json_valid ? 1 : 0;
    const compA = Number(a.metrics?.field_completeness ?? 0);
    const compB = Number(b.metrics?.field_completeness ?? 0);
    if (validA !== validB) {
      return validA > validB
        ? { winner: "tf", label: `WIN: ${a.model_id}`, reason: "Strict JSON schema validity." }
        : { winner: "105b", label: `WIN: ${b.model_id}`, reason: "Strict JSON schema validity." };
    }
    if (compA !== compB) {
      return compA > compB
        ? {
            winner: "tf",
            label: `WIN: ${a.model_id}`,
            reason: `Field completeness (${Math.round(compA * 100)}% vs ${Math.round(compB * 100)}%).`,
          }
        : {
            winner: "105b",
            label: `WIN: ${b.model_id}`,
            reason: `Field completeness (${Math.round(compB * 100)}% vs ${Math.round(compA * 100)}%).`,
          };
    }
    if (a.duration_ms !== b.duration_ms) {
      return a.duration_ms < b.duration_ms
        ? {
            winner: "tf",
            label: `WIN: ${a.model_id}`,
            reason: `Tie-break latency (${a.duration_ms} ms vs ${b.duration_ms} ms).`,
          }
        : {
            winner: "105b",
            label: `WIN: ${b.model_id}`,
            reason: `Tie-break latency (${b.duration_ms} ms vs ${a.duration_ms} ms).`,
          };
    }
    return {
      winner: "draw",
      label: "DRAW",
      reason: "Identical validity, completeness, and latency.",
    };
  }

  async function handleRunSuite() {
    if (benchmarks.length === 0) return;
    setErrorMsg(null);
    setUiState("loading");
    setSingleResult(null);
    setCompareResult(null);
    setSuiteResults([]);
    const collected: Array<{
      benchmarkId: string;
      title: string;
      winner: "tf" | "105b" | "draw" | "inconclusive";
      reason: string;
    }> = [];
    try {
      for (const b of benchmarks) {
        const res = await compareTokenFactoryWith105b({
          model_id: selectedModel,
          benchmark_id: b.id,
          prompt: b.default_prompt,
          case_id: activeCaseId || undefined,
        });
        const scored = scoreHeadToHead(res.token_factory_model, res.sarvam_105b);
        collected.push({
          benchmarkId: b.id,
          title: b.title,
          winner: scored.winner,
          reason: scored.reason,
        });
        setSuiteResults([...collected]);
      }
      setUiState("succeeded");
      await refresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Suite run failed.");
      setUiState("failed");
    }
  }

  async function refresh() {
    try {
      const [caseList, modList, benchList, execList] = await Promise.all([
        fetchCases(30),
        fetchTokenFactoryModels(),
        fetchTokenFactoryBenchmarks(),
        fetchExecutions("token_factory"),
      ]);
      setCases(caseList);
      setModels(modList);
      setBenchmarks(benchList);
      setHistory(execList);

      if (benchList.length > 0 && !prompt) {
        setPrompt(benchList[0].default_prompt);
      }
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
      setErrorMsg(err instanceof Error ? err.message : "Failed to load Token Factory Lab.");
    }
  }

  useEffect(() => {
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleSelectBenchmark(id: string) {
    setSelectedBenchmark(id);
    const match = benchmarks.find((b) => b.id === id);
    if (match) setPrompt(match.default_prompt);
  }

  async function handleRunSingle() {
    setErrorMsg(null);
    setUiState("loading");
    setCompareResult(null);
    setSingleResult(null);
    try {
      const rec = await runTokenFactoryBenchmark({
        model_id: selectedModel,
        benchmark_id: selectedBenchmark,
        prompt,
        case_id: activeCaseId || undefined,
      });
      setSingleResult(rec);
      setUiState(rec.status === "succeeded" ? "succeeded" : rec.status === "blocked" ? "blocked" : "failed");
      await refresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Benchmark run failed.");
      setUiState("failed");
    }
  }

  async function handleCompare() {
    setErrorMsg(null);
    setUiState("loading");
    setSingleResult(null);
    setCompareResult(null);
    try {
      const res = await compareTokenFactoryWith105b({
        model_id: selectedModel,
        benchmark_id: selectedBenchmark,
        prompt,
        case_id: activeCaseId || undefined,
      });
      setCompareResult(res);
      setUiState("succeeded");
      await refresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Comparison failed.");
      setUiState("failed");
    }
  }

  const activeCase = cases.find((c) => c.id === activeCaseId) || null;
  const currentModelMeta = models.find((m) => m.id === selectedModel) || null;

  const renderResultCard = (rec: ProductExecution, title: string) => {
    const usage = (rec.output_payload?.usage || null) as Record<string, unknown> | null;
    return (
      <div key={rec.id} className={`callout callout-${rec.status}`} style={{ marginTop: 0 }}>
        <div className="result-header">
          <span className="pixel-label">
            {title} · {rec.status.toUpperCase()}
          </span>
          <span className="meta-sub">
            {rec.duration_ms} ms
          </span>
        </div>
        <p className="meta-sub">
          Model: <code>{rec.model_id}</code> · Req: <code>{rec.api_request_id || "—"}</code>
          {usage && usage.total_tokens != null ? (
            <> · Tokens: <code>{String(usage.total_tokens)}</code></>
          ) : null}
        </p>
        {rec.error_message && <p className="result-message">{rec.error_message}</p>}
        {rec.metrics && (
          <p className="meta-sub" style={{ marginTop: "0.25rem" }}>
            JSON Valid: <code>{rec.metrics.json_valid ? "YES" : "NO"}</code> · Keys:{" "}
            <code>{Math.round(Number(rec.metrics.field_completeness || 0) * 100)}%</code>
          </p>
        )}
        {rec.status === "succeeded" && (
          <pre
            style={{
              marginTop: "0.35rem",
              padding: "0.45rem",
              background: "var(--ink-bg)",
              border: "1px solid var(--shoji-border)",
              whiteSpace: "pre-wrap",
              fontSize: "0.78rem",
              maxHeight: "120px",
              overflowY: "auto",
            }}
          >
            {String(rec.output_payload?.content || "")}
          </pre>
        )}
      </div>
    );
  };

  return (
    <div
      className="terminal-card terminal-token_factory_lab"
      role="dialog"
      aria-modal="false"
      aria-label="Token Factory Laboratory Terminal"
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

      <div className="field-grid" style={{ marginTop: "0.55rem" }}>
        <div className="field">
          <label htmlFor="tf-model">Serverless Open-Weight Model</label>
          <select
            id="tf-model"
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            disabled={uiState === "loading"}
          >
            {models.map((m) => (
              <option key={m.id} value={m.id}>
                {m.display_name} ({m.id})
              </option>
            ))}
          </select>
          {currentModelMeta && (
            <span className="meta-sub">
              {currentModelMeta.capabilities} · ctx {currentModelMeta.context_length.toLocaleString()}
            </span>
          )}
        </div>
        <div className="field">
          <label htmlFor="tf-bench">Benchmark Scenario</label>
          <select
            id="tf-bench"
            value={selectedBenchmark}
            onChange={(e) => handleSelectBenchmark(e.target.value)}
            disabled={uiState === "loading"}
          >
            {benchmarks.map((b) => (
              <option key={b.id} value={b.id}>
                {b.title}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="field" style={{ marginTop: "0.45rem" }}>
        <label htmlFor="tf-prompt">Benchmark Prompt</label>
        <textarea
          id="tf-prompt"
          rows={3}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          disabled={uiState === "loading"}
        />
      </div>

      <div className="terminal-footer">
        <button
          type="button"
          className="btn-primary"
          onClick={handleRunSingle}
          disabled={uiState === "loading" || !prompt.trim()}
        >
          {uiState === "loading" ? "Running…" : "Run Token Factory Model"}
        </button>
        <button
          type="button"
          className="btn-secondary"
          onClick={handleCompare}
          disabled={uiState === "loading" || !prompt.trim()}
        >
          Compare vs Sarvam 105B
        </button>
        <button
          type="button"
          className="btn-secondary"
          onClick={handleRunSuite}
          disabled={uiState === "loading" || benchmarks.length === 0}
        >
          Run {benchmarks.length}-Prompt Suite
        </button>
      </div>

      {errorMsg && (
        <div className="callout callout-failed" role="alert">
          {errorMsg}
        </div>
      )}

      {singleResult && (
        <div style={{ marginTop: "0.7rem" }}>
          {renderResultCard(singleResult, "TOKEN FACTORY")}
        </div>
      )}

      {compareResult && (() => {
        const a = compareResult.token_factory_model;
        const b = compareResult.sarvam_105b;
        const scored = scoreHeadToHead(a, b);
        const outcome = scored.label;
        const reason = scored.reason;
        return (
          <div style={{ marginTop: "0.7rem" }}>
            <div
              className="status-card"
              style={{
                marginBottom: "0.55rem",
                borderColor: outcome === "INCONCLUSIVE" ? "var(--brass)" : "var(--moss)",
              }}
            >
              <span className="pixel-label">HEAD-TO-HEAD RESULT · {outcome}</span>
              <span className="meta-sub">
                {reason} <em>(n=1 sample — indicative, not statistically conclusive)</em>
              </span>
            </div>
            <div className="compare-grid">
              {renderResultCard(a, "TOKEN FACTORY")}
              {renderResultCard(b, "SARVAM 105B")}
            </div>
            <p className="meta-sub" style={{ marginTop: "0.35rem" }}>
              {compareResult.comparison_note}
            </p>
          </div>
        );
      })()}

      {suiteResults.length > 0 && (() => {
        const tfWins = suiteResults.filter((r) => r.winner === "tf").length;
        const s105Wins = suiteResults.filter((r) => r.winner === "105b").length;
        const draws = suiteResults.filter((r) => r.winner === "draw").length;
        const inconc = suiteResults.filter((r) => r.winner === "inconclusive").length;
        return (
          <div className="status-card" style={{ marginTop: "0.7rem", borderColor: "var(--brass)" }}>
            <span className="pixel-label">
              SUITE SCOREBOARD (n={suiteResults.length}) · {selectedModel}: {tfWins} · sarvam-105b: {s105Wins} · Draw: {draws} · Inconclusive: {inconc}
            </span>
            <ul className="history-list" style={{ marginTop: "0.4rem" }}>
              {suiteResults.map((r) => (
                <li key={r.benchmarkId} className="history-item">
                  <strong>{r.title}</strong>
                  <code>{r.winner.toUpperCase()}</code>
                  <span className="meta-sub">{r.reason}</span>
                </li>
              ))}
            </ul>
          </div>
        );
      })()}

      {history.length > 0 && (
        <div className="history-section" style={{ marginTop: "0.75rem" }}>
          <h4 className="meta-label">Saved Token Factory Runs ({history.length})</h4>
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
