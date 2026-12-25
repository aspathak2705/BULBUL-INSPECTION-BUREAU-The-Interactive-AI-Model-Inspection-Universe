"use client";

import { useEffect, useState } from "react";
import { DEPARTMENTS, DEPARTMENT_IDS } from "@/game/world/departments";
import {
  createCase,
  fetchCases,
  fetchDocuments,
  getDocumentDownloadUrl,
  uploadAndInspectDocument,
} from "@/lib/api";
import type {
  CaseRecord,
  DocumentArtifact,
  DocumentInspectResponse,
} from "@/types/inspection";

const ACTIVE_CASE_STORAGE_KEY = "sarvam_bureau_active_case_id";

type UiState = "idle" | "loading" | "succeeded" | "blocked" | "failed";

export function DocumentIntelligencePanel({ onClose }: { onClose: () => void }) {
  const dept = DEPARTMENTS[DEPARTMENT_IDS.DOCUMENT_INTELLIGENCE];

  const [cases, setCases] = useState<CaseRecord[]>([]);
  const [activeCaseId, setActiveCaseId] = useState("");
  const [showCaseForm, setShowCaseForm] = useState(false);
  const [caseTitle, setCaseTitle] = useState("Document AI Case");
  const [caseError, setCaseError] = useState<string | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [language, setLanguage] = useState("en");
  const [uiState, setUiState] = useState<UiState>("idle");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<DocumentInspectResponse | null>(null);
  const [history, setHistory] = useState<DocumentArtifact[]>([]);

  async function refreshHistory(caseId?: string) {
    try {
      const docs = await fetchDocuments(caseId || undefined);
      setHistory(docs);
    } catch {
      // non-fatal for initial render
    }
  }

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
        const chosen =
          saved && list.some((c) => c.id === saved)
            ? saved
            : list.length > 0
              ? list[0].id
              : "";
        setActiveCaseId(chosen);
        await refreshHistory(chosen || undefined);
      } catch (err) {
        if (!cancelled) {
          setCaseError(
            err instanceof Error ? err.message : "Could not load cases."
          );
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  function selectCase(id: string) {
    setActiveCaseId(id);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(ACTIVE_CASE_STORAGE_KEY, id);
    }
    refreshHistory(id || undefined);
  }

  async function handleCreateCase(e: React.FormEvent) {
    e.preventDefault();
    setCaseError(null);
    try {
      const created = await createCase({
        title: caseTitle,
        model: "bulbul:v4-pro",
      });
      setCases((prev) => [created, ...prev]);
      selectCase(created.id);
      setShowCaseForm(false);
    } catch (err) {
      setCaseError(err instanceof Error ? err.message : "Case creation failed.");
    }
  }

  async function handleRun(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedFile) return;
    setErrorMsg(null);
    setUiState("loading");
    setResult(null);
    try {
      const res = await uploadAndInspectDocument(
        selectedFile,
        language,
        undefined,
        activeCaseId || undefined
      );
      setResult(res);
      setUiState(res.execution.status === "succeeded" ? "succeeded" : res.execution.status === "blocked" ? "blocked" : "failed");
      await refreshHistory(activeCaseId || undefined);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Document AI call failed.");
      setUiState("failed");
    }
  }

  const activeCase = cases.find((c) => c.id === activeCaseId) || null;

  return (
    <div
      className="terminal-card terminal-document_intelligence"
      role="dialog"
      aria-modal="false"
      aria-label="Document Intelligence Terminal"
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
            <h3 className="panel-title">{dept.title} Division</h3>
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
        <div className="field-row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
          <span className="meta-label">
            Active Case:{" "}
            {activeCase ? (
              <code>
                {activeCase.title} · {activeCase.id.slice(0, 8)}
              </code>
            ) : (
              "Optional / None selected"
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
            aria-label="Select case for Document AI"
            value={activeCaseId}
            onChange={(e) => selectCase(e.target.value)}
            style={{
              marginTop: "0.35rem",
              width: "100%",
              background: "var(--ink-bg)",
              color: "var(--parchment)",
              border: "1px solid var(--shoji-border)",
              padding: "0.35rem",
            }}
          >
            {cases.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title} · {c.model} ({c.id.slice(0, 8)})
              </option>
            ))}
          </select>
        )}
        {showCaseForm && (
          <form onSubmit={handleCreateCase} className="case-form" style={{ marginTop: "0.4rem" }}>
            <div className="field-row" style={{ gap: "0.5rem" }}>
              <input
                type="text"
                value={caseTitle}
                onChange={(e) => setCaseTitle(e.target.value)}
                required
                minLength={2}
                maxLength={120}
                style={{ flex: 1 }}
              />
              <button type="submit" className="btn-secondary">
                Register Case
              </button>
            </div>
          </form>
        )}
        {caseError && <p className="inline-error">{caseError}</p>}
      </div>

      <form onSubmit={handleRun} className="inspector-form" style={{ marginTop: "0.6rem" }}>
        <div className="field-grid">
          <div className="field">
            <label htmlFor="doc-intel-file">PDF / PNG / JPEG (max 10 MB)</label>
            <input
              id="doc-intel-file"
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              disabled={uiState === "loading"}
            />
          </div>
          <div className="field">
            <label htmlFor="doc-intel-lang">Document Language</label>
            <select
              id="doc-intel-lang"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              disabled={uiState === "loading"}
            >
              <option value="en">English (en)</option>
              <option value="hi">Hindi (hi)</option>
              <option value="bn">Bengali (bn)</option>
              <option value="gu">Gujarati (gu)</option>
              <option value="kn">Kannada (kn)</option>
              <option value="ml">Malayalam (ml)</option>
              <option value="mr">Marathi (mr)</option>
              <option value="or">Odia (or)</option>
              <option value="pa">Punjabi (pa)</option>
              <option value="ta">Tamil (ta)</option>
              <option value="te">Telugu (te)</option>
            </select>
          </div>
        </div>

        {selectedFile && (
          <p className="meta-sub">
            Selected: <code>{selectedFile.name}</code> ({selectedFile.type || "unknown"},{" "}
            {selectedFile.size} bytes)
          </p>
        )}

        <div className="terminal-footer">
          <button
            type="submit"
            className="btn-primary"
            disabled={uiState === "loading" || !selectedFile}
          >
            {uiState === "loading"
              ? "Parsing via Sarvam Vision…"
              : "Run Real Document AI Inspection"}
          </button>
          <span className="meta-sub">
            Model: <code>sarvam-vision-v1</code> · Real Doc AI parse + SQLite evidence
          </span>
        </div>
      </form>

      {errorMsg && (
        <div className="callout callout-failed" role="alert">
          {errorMsg}
        </div>
      )}

      {result && (
        <div className={`callout callout-${result.execution.status}`} style={{ marginTop: "0.75rem" }}>
          <div className="result-header">
            <span className="pixel-label">
              {result.execution.status.toUpperCase()} · {result.execution.model_id}
            </span>
            <span className="meta-sub">
              {result.execution.duration_ms} ms · Job{" "}
              <code>{result.document.job_id || "—"}</code>
            </span>
          </div>
          {result.execution.error_message && (
            <p className="result-message">{result.execution.error_message}</p>
          )}
          <p className="meta-sub">
            Pages: <code>{result.document.page_count ?? "—"}</code> · Blocks:{" "}
            <code>{result.document.block_count ?? "—"}</code> · Phrases:{" "}
            <code>{result.document.extracted_phrases.length}</code>{" "}
            ·{" "}
            <a
              href={getDocumentDownloadUrl(result.document.id)}
              target="_blank"
              rel="noreferrer"
              style={{ color: "var(--brass)" }}
            >
              Open Original Document
            </a>
          </p>
          {result.document.extracted_text ? (
            <pre
              style={{
                marginTop: "0.45rem",
                padding: "0.55rem",
                background: "var(--ink-bg)",
                border: "1px solid var(--shoji-border)",
                whiteSpace: "pre-wrap",
                fontSize: "0.82rem",
                maxHeight: "140px",
                overflowY: "auto",
              }}
            >
              {result.document.extracted_text}
            </pre>
          ) : (
            <p className="inline-warn">No extractable text was parsed from this document.</p>
          )}
        </div>
      )}

      {history.length > 0 && (
        <div className="history-section" style={{ marginTop: "0.75rem" }}>
          <h4 className="meta-label">Saved Document Evidence ({history.length})</h4>
          <ul className="history-list">
            {history.slice(0, 6).map((d) => (
              <li key={d.id} className="history-item">
                <code>{d.mime_type}</code>
                <span>{d.original_filename}</span>
                <span className="meta-sub">
                  {d.extracted_text && d.extracted_text.trim().length > 0
                    ? `${d.page_count ?? "?"}p · ${d.block_count ?? "?"}b · ${d.extracted_phrases.length} phrases`
                    : "no text extracted"}
                </span>
                <a
                  href={getDocumentDownloadUrl(d.id)}
                  target="_blank"
                  rel="noreferrer"
                  style={{ color: "var(--brass)", fontSize: "0.78rem" }}
                >
                  Open
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
