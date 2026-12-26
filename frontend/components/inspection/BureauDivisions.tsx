"use client";

import { useEffect, useState } from "react";
import {
  fetchDocuments,
  fetchProductCatalog,
  fetchRecentInspections,
  fetchTranslationTestCases,
  formatApiError,
  runEvidenceAnalysis,
  runPrismClassify,
  runSaarasTranscribe,
  runTranslationCompare,
  uploadAndInspectDocument,
} from "@/lib/api";
import type {
  CatalogProduct,
  DocumentArtifact,
  DocumentInspectResponse,
  InspectionRecordResponse,
  ProductExecution,
  TranslationCompareResponse,
  TranslationTestCase,
} from "@/types/inspection";

type DivisionTab =
  | "registry"
  | "saaras"
  | "translations"
  | "authority"
  | "library";

interface BureauDivisionsProps {
  onSendToBulbul: (text: string, languageCode?: string) => void;
}

type DiffToken = { word: string; kind: "match" | "del" | "ins" };

function computeWordDiff(reference: string, hypothesis: string): DiffToken[] {
  const norm = (s: string) =>
    s
      .normalize("NFC")
      .toLowerCase()
      .replace(/[^\p{L}\p{M}\p{N}\s]+/gu, " ")
      .trim()
      .split(/\s+/)
      .filter(Boolean);
  const a = norm(reference);
  const b = norm(hypothesis);
  const n = a.length;
  const m = b.length;
  const dp: number[][] = Array.from({ length: n + 1 }, () => Array(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      dp[i][j] = a[i] === b[j] ? 1 + dp[i + 1][j + 1] : Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }
  const out: DiffToken[] = [];
  let i = 0;
  let j = 0;
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      out.push({ word: a[i], kind: "match" });
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      out.push({ word: a[i], kind: "del" });
      i++;
    } else {
      out.push({ word: b[j], kind: "ins" });
      j++;
    }
  }
  while (i < n) out.push({ word: a[i++], kind: "del" });
  while (j < m) out.push({ word: b[j++], kind: "ins" });
  return out;
}

export function BureauDivisions({ onSendToBulbul }: BureauDivisionsProps) {
  const [tab, setTab] = useState<DivisionTab>("registry");
  const [catalog, setCatalog] = useState<CatalogProduct[]>([]);
  const [inspections, setInspections] = useState<InspectionRecordResponse[]>([]);
  const [testCases, setTestCases] = useState<TranslationTestCase[]>([]);
  const [documents, setDocuments] = useState<DocumentArtifact[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);

  // Saaras state
  const [saarasInspectionId, setSaarasInspectionId] = useState("");
  const [saarasMode, setSaarasMode] = useState<
    "transcribe" | "verbatim" | "translate" | "translit" | "codemix"
  >("transcribe");
  const [saarasLoading, setSaarasLoading] = useState(false);
  const [saarasResult, setSaarasResult] = useState<ProductExecution | null>(null);
  const [saarasError, setSaarasError] = useState<string | null>(null);

  // Translation state
  const [transText, setTransText] = useState(
    "Hey, did the morning report finish? Let's grab chai after the review."
  );
  const [srcLang, setSrcLang] = useState("en-IN");
  const [tgtLang, setTgtLang] = useState("hi-IN");
  const [mayuraMode, setMayuraMode] = useState<
    "formal" | "modern-colloquial" | "classic-colloquial" | "code-mixed"
  >("modern-colloquial");
  const [transLoading, setTransLoading] = useState(false);
  const [transResult, setTransResult] =
    useState<TranslationCompareResponse | null>(null);
  const [transError, setTransError] = useState<string | null>(null);

  // Authority state (105B + Prism)
  const [authInspectionId, setAuthInspectionId] = useState("");
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<ProductExecution | null>(null);
  const [prismLoading, setPrismLoading] = useState(false);
  const [prismResult, setPrismResult] = useState<ProductExecution | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);

  // Research Library (Vision) state
  const [docFile, setDocFile] = useState<File | null>(null);
  const [docLang, setDocLang] = useState("en");
  const [docLoading, setDocLoading] = useState(false);
  const [docResult, setDocResult] = useState<DocumentInspectResponse | null>(null);
  const [docError, setDocError] = useState<string | null>(null);

  async function refreshData() {
    setLoadError(null);
    try {
      const [cat, ins, cases, docs] = await Promise.all([
        fetchProductCatalog(),
        fetchRecentInspections(20),
        fetchTranslationTestCases(),
        fetchDocuments(),
      ]);
      setCatalog(cat);
      setInspections(ins);
      setTestCases(cases);
      setDocuments(docs);

      const firstSucceeded = ins.find((i) => i.status === "succeeded");
      if (firstSucceeded && !saarasInspectionId) {
        setSaarasInspectionId(firstSucceeded.id);
      }
      if (ins.length > 0 && !authInspectionId) {
        setAuthInspectionId((firstSucceeded || ins[0]).id);
      }
    } catch (err) {
      setLoadError(formatApiError(err, "Failed to load Bureau division data."));
    }
  }

  useEffect(() => {
    refreshData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const succeededInspections = inspections.filter(
    (i) => i.status === "succeeded" && i.audio_artifact
  );

  async function handleRunSaaras() {
    if (!saarasInspectionId) return;
    setSaarasError(null);
    setSaarasLoading(true);
    try {
      const res = await runSaarasTranscribe(saarasInspectionId, saarasMode);
      setSaarasResult(res);
      await refreshData();
    } catch (err) {
      setSaarasError(err instanceof Error ? err.message : "Saaras call failed.");
    } finally {
      setSaarasLoading(false);
    }
  }

  async function handleRunCompare() {
    setTransError(null);
    setTransLoading(true);
    try {
      const res = await runTranslationCompare({
        text: transText,
        source_language_code: srcLang,
        target_language_code: tgtLang,
        mode: mayuraMode,
      });
      setTransResult(res);
      await refreshData();
    } catch (err) {
      setTransError(
        err instanceof Error ? err.message : "Translation comparison failed."
      );
    } finally {
      setTransLoading(false);
    }
  }

  async function handleRunAnalysis() {
    if (!authInspectionId) return;
    setAuthError(null);
    setAnalysisLoading(true);
    try {
      const res = await runEvidenceAnalysis(authInspectionId);
      setAnalysisResult(res);
      await refreshData();
    } catch (err) {
      setAuthError(
        err instanceof Error ? err.message : "Sarvam 105B analysis failed."
      );
    } finally {
      setAnalysisLoading(false);
    }
  }

  async function handleRunPrism() {
    if (!authInspectionId) return;
    setAuthError(null);
    setPrismLoading(true);
    try {
      const res = await runPrismClassify(authInspectionId);
      setPrismResult(res);
      await refreshData();
    } catch (err) {
      setAuthError(
        err instanceof Error ? err.message : "Sarvam Prism classification failed."
      );
    } finally {
      setPrismLoading(false);
    }
  }

  async function handleUploadDoc(e: React.FormEvent) {
    e.preventDefault();
    if (!docFile) return;
    setDocError(null);
    setDocLoading(true);
    try {
      const res = await uploadAndInspectDocument(
        docFile,
        docLang,
        authInspectionId || undefined
      );
      setDocResult(res);
      await refreshData();
    } catch (err) {
      setDocError(
        err instanceof Error ? err.message : "Document inspection failed."
      );
    } finally {
      setDocLoading(false);
    }
  }

  const analysisData = (analysisResult?.output_payload?.analysis || null) as {
    summary?: string;
    observed_findings?: string[];
    possible_explanations?: string[];
    supporting_evidence_ids?: string[];
    unverified_evidence_ids?: string[];
    limitations?: string[];
    recommended_follow_up_tests?: string[];
  } | null;

  const prismProbs = (prismResult?.output_payload?.probabilities || null) as Record<
    string,
    number
  > | null;

  return (
    <section className="panel" aria-labelledby="bureau-divisions-heading">
      <div className="panel-header">
        <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/assets/ui/icon_flask.png"
            alt=""
            className="pixel-art"
            style={{ width: 32, height: 32, objectFit: "contain" }}
          />
          <div>
            <p className="pixel-label">MULTI-PRODUCT INSPECTION ENGINE</p>
            <h2 id="bureau-divisions-heading" className="panel-title">
              Sarvam Bureau Divisions
            </h2>
          </div>
        </div>
        <button type="button" className="btn-secondary" onClick={refreshData}>
          Refresh Registry
        </button>
      </div>

      <div className="division-tabs" role="tablist" aria-label="Bureau divisions">
        {(
          [
            ["registry", "Product Registry"],
            ["saaras", "Saaras Division (STT)"],
            ["translations", "Mayura & Translate"],
            ["authority", "Central Authority (105B / Prism)"],
            ["library", "Research Library (Vision)"],
          ] as Array<[DivisionTab, string]>
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={tab === key}
            className={`tab-btn ${tab === key ? "tab-active" : ""}`}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {loadError && (
        <div className="callout callout-failed" role="alert">
          <strong>Division Load Error:</strong> {loadError}
        </div>
      )}

      {/* Registry Tab — compact cards so nothing clips inside the right rail */}
      {tab === "registry" && (
        <div>
          <div className="registry-cards">
            {catalog.map((p) => (
              <div key={p.product_key} className="registry-card">
                <div className="registry-card-top">
                  <strong>{p.name}</strong>
                  <span className={`badge badge-${p.status.toLowerCase()}`}>
                    {p.status}
                  </span>
                </div>
                <div className="registry-card-meta">
                  <span>
                    Model: <code>{p.model_id}</code>
                  </span>
                  <span>Division: {p.division}</span>
                  <span>
                    Latency:{" "}
                    {p.last_duration_ms != null ? `${p.last_duration_ms} ms` : "—"}
                  </span>
                  {p.last_request_id && (
                    <span className="registry-req">
                      Req: <code className="small-id">{p.last_request_id}</code>
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
          <p className="meta-sub" style={{ marginTop: "0.75rem" }}>
            Status is derived from persisted SQLite execution records. A product is marked{" "}
            <code>LIVE_VERIFIED</code> only after a real successful API response is stored.
          </p>
        </div>
      )}

      {/* Saaras Division */}
      {tab === "saaras" && (
        <div className="division-body">
          <p className="meta-sub">
            Independently transcribe a persisted Bulbul V4 Pro audio artifact using{" "}
            <code>saaras:v4</code> and inspect text discrepancy (WER/CER).
          </p>
          {succeededInspections.length === 0 && (
            <div className="callout callout-blocked">
              <strong>No Bulbul audio yet.</strong> Generate one sample in{" "}
              <button
                type="button"
                className="btn-secondary"
                style={{ padding: "0.15rem 0.45rem", fontSize: "0.75rem", marginLeft: "0.25rem" }}
                onClick={() =>
                  document
                    .getElementById("bulbul-inspector-heading")
                    ?.scrollIntoView({ behavior: "smooth" })
                }
              >
                Flagship Division
              </button>{" "}
              first, then return here to transcribe and calculate WER/CER.
            </div>
          )}
          <div className="field-grid">
            <div className="field">
              <label htmlFor="saaras-inspection">Bulbul Audio Artifact</label>
              <select
                id="saaras-inspection"
                value={saarasInspectionId}
                onChange={(e) => setSaarasInspectionId(e.target.value)}
                disabled={saarasLoading}
              >
                {succeededInspections.length === 0 ? (
                  <option value="">No succeeded Bulbul audio yet</option>
                ) : (
                  succeededInspections.map((ins) => (
                    <option key={ins.id} value={ins.id}>
                      {ins.id.slice(0, 8)} · {ins.target_language_code} ·{" "}
                      {ins.text.slice(0, 40)}
                    </option>
                  ))
                )}
              </select>
            </div>
            <div className="field">
              <label htmlFor="saaras-mode">Transcription Mode</label>
              <select
                id="saaras-mode"
                value={saarasMode}
                onChange={(e) =>
                  setSaarasMode(e.target.value as typeof saarasMode)
                }
                disabled={saarasLoading}
              >
                <option value="transcribe">transcribe (default)</option>
                <option value="verbatim">verbatim</option>
                <option value="codemix">codemix</option>
                <option value="translit">translit</option>
                <option value="translate">translate (to English)</option>
              </select>
            </div>
          </div>
          <div className="actions-row">
            <button
              type="button"
              className="btn-primary"
              onClick={handleRunSaaras}
              disabled={saarasLoading || !saarasInspectionId}
            >
              {saarasLoading ? "Transcribing via Saaras V4…" : "Run Saaras V4 Inspection"}
            </button>
          </div>
          {saarasError && (
            <div className="callout callout-failed" role="alert">{saarasError}</div>
          )}
          {saarasResult && (
            <div className={`callout callout-${saarasResult.status}`}>
              <div className="result-header">
                <span className="pixel-label">
                  SAARAS V4 · {saarasResult.status.toUpperCase()}
                </span>
                <span className="meta-sub">
                  {saarasResult.duration_ms} ms · Req{" "}
                  <code>{saarasResult.api_request_id || "—"}</code>
                </span>
              </div>
              {saarasResult.error_message && (
                <p className="result-message">{saarasResult.error_message}</p>
              )}
              {saarasResult.status === "succeeded" && (
                <>
                  <div className="compare-grid">
                    <div className="status-card">
                      <span className="meta-label">Original Bulbul Text</span>
                      <p>{String(saarasResult.output_payload?.original_text || "")}</p>
                    </div>
                    <div className="status-card">
                      <span className="meta-label">Saaras V4 Transcript</span>
                      <p>{String(saarasResult.output_payload?.transcript || "")}</p>
                    </div>
                  </div>
                  <div className="status-card" style={{ marginTop: "0.6rem" }}>
                    <span className="meta-label">
                      Word-Level Diff (Green Match · Amber Missing · Red Extra/Sub)
                    </span>
                    <div
                      style={{
                        display: "flex",
                        flexWrap: "wrap",
                        gap: "0.3rem",
                        marginTop: "0.35rem",
                      }}
                    >
                      {computeWordDiff(
                        String(saarasResult.output_payload?.original_text || ""),
                        String(saarasResult.output_payload?.transcript || "")
                      ).map((tok, idx) => (
                        <span
                          key={`${tok.word}-${idx}`}
                          style={{
                            fontSize: "0.78rem",
                            padding: "0.1rem 0.4rem",
                            borderRadius: "3px",
                            fontFamily: "var(--font-mono), monospace",
                            background:
                              tok.kind === "match"
                                ? "rgba(109,140,93,0.2)"
                                : tok.kind === "del"
                                  ? "rgba(201,154,75,0.2)"
                                  : "rgba(196,84,63,0.24)",
                            border: `1px solid ${
                              tok.kind === "match"
                                ? "var(--moss)"
                                : tok.kind === "del"
                                  ? "var(--brass)"
                                  : "var(--vermilion)"
                            }`,
                            textDecoration:
                              tok.kind === "del" ? "line-through" : "none",
                          }}
                        >
                          {tok.word}
                        </span>
                      ))}
                    </div>
                  </div>
                  {saarasResult.metrics && (
                    <dl className="evidence-grid" style={{ marginTop: "0.75rem" }}>
                      <div>
                        <dt>WER (Text Discrepancy)</dt>
                        <dd><code>{String(saarasResult.metrics.wer ?? "—")}</code></dd>
                      </div>
                      <div>
                        <dt>CER (Char Discrepancy)</dt>
                        <dd><code>{String(saarasResult.metrics.cer ?? "—")}</code></dd>
                      </div>
                      <div>
                        <dt>Exact Match (Normalized)</dt>
                        <dd>
                          <code>
                            {saarasResult.metrics.exact_match_normalized ? "YES" : "NO"}
                          </code>
                        </dd>
                      </div>
                    </dl>
                  )}
                  <p className="meta-sub" style={{ marginTop: "0.5rem" }}>
                    WER/CER measure text discrepancy only — not direct pronunciation quality.
                  </p>
                </>
              )}
            </div>
          )}
        </div>
      )}

      {/* Translation Divisions */}
      {tab === "translations" && (
        <div className="division-body">
          <p className="meta-sub">
            Compare <code>mayura:v1</code> (conversational/code-mixed) against{" "}
            <code>sarvam-translate:v1</code> (formal) on the exact same controlled source text.
          </p>
          <div className="preset-row">
            {testCases.map((tc) => (
              <button
                key={tc.id}
                type="button"
                className="btn-secondary"
                onClick={() => {
                  setTransText(tc.text);
                  setSrcLang(tc.source_language_code);
                  setTgtLang(tc.target_language_code);
                }}
              >
                {tc.category}
              </button>
            ))}
          </div>
          <div className="field">
            <label htmlFor="trans-text">Controlled Source Text</label>
            <textarea
              id="trans-text"
              rows={3}
              maxLength={1000}
              value={transText}
              onChange={(e) => setTransText(e.target.value)}
              disabled={transLoading}
            />
          </div>
          <div className="field-grid">
            <div className="field">
              <label htmlFor="trans-src">Source Language</label>
              <select
                id="trans-src"
                value={srcLang}
                onChange={(e) => setSrcLang(e.target.value)}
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
              </select>
            </div>
            <div className="field">
              <label htmlFor="trans-tgt">Target Language</label>
              <select
                id="trans-tgt"
                value={tgtLang}
                onChange={(e) => setTgtLang(e.target.value)}
              >
                <option value="hi-IN">Hindi (hi-IN)</option>
                <option value="en-IN">English (en-IN)</option>
                <option value="bn-IN">Bengali (bn-IN)</option>
                <option value="gu-IN">Gujarati (gu-IN)</option>
                <option value="kn-IN">Kannada (kn-IN)</option>
                <option value="ml-IN">Malayalam (ml-IN)</option>
                <option value="mr-IN">Marathi (mr-IN)</option>
                <option value="od-IN">Odia (od-IN)</option>
                <option value="pa-IN">Punjabi (pa-IN)</option>
                <option value="ta-IN">Tamil (ta-IN)</option>
                <option value="te-IN">Telugu (te-IN)</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="mayura-mode">Mayura Mode</label>
              <select
                id="mayura-mode"
                value={mayuraMode}
                onChange={(e) =>
                  setMayuraMode(e.target.value as typeof mayuraMode)
                }
              >
                <option value="modern-colloquial">modern-colloquial</option>
                <option value="classic-colloquial">classic-colloquial</option>
                <option value="code-mixed">code-mixed</option>
                <option value="formal">formal</option>
              </select>
            </div>
          </div>
          <div className="actions-row">
            <button
              type="button"
              className="btn-primary"
              onClick={handleRunCompare}
              disabled={transLoading || !transText.trim()}
            >
              {transLoading ? "Comparing Products…" : "Compare Mayura vs Sarvam-Translate"}
            </button>
          </div>
          {transError && (
            <div className="callout callout-failed" role="alert">{transError}</div>
          )}
          {transResult && (
            <div className="compare-grid" style={{ marginTop: "1rem" }}>
              {[transResult.mayura, transResult.sarvam_translate].map((rec) => (
                <div key={rec.id} className={`callout callout-${rec.status}`} style={{ marginTop: 0 }}>
                  <div className="result-header">
                    <span className="pixel-label">
                      {rec.model_id} · {rec.status.toUpperCase()}
                    </span>
                    <span className="meta-sub">{rec.duration_ms} ms</span>
                  </div>
                  <p className="meta-sub">
                    Req: <code>{rec.api_request_id || "—"}</code> · {rec.operation}
                  </p>
                  {rec.error_message && (
                    <p className="result-message">{rec.error_message}</p>
                  )}
                  {rec.status === "succeeded" && (
                    <>
                      <p className="result-message">
                        {String(rec.output_payload?.translated_text || "")}
                      </p>
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ marginTop: "0.75rem" }}
                        onClick={() =>
                          onSendToBulbul(
                            String(rec.output_payload?.translated_text || ""),
                            tgtLang
                          )
                        }
                      >
                        Send to Bulbul Division
                      </button>
                    </>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Central Inspection Authority */}
      {tab === "authority" && (
        <div className="division-body">
          <p className="meta-sub">
            Run bounded evidence analysis with <code>sarvam-105b</code> and structured
            classification with <code>sarvam-prism</code> using real persisted records.
          </p>
          <div className="field">
            <label htmlFor="auth-inspection">Inspection Case</label>
            <select
              id="auth-inspection"
              value={authInspectionId}
              onChange={(e) => setAuthInspectionId(e.target.value)}
            >
              {inspections.length === 0 ? (
                <option value="">No inspection records yet</option>
              ) : (
                inspections.map((ins) => (
                  <option key={ins.id} value={ins.id}>
                    {ins.id.slice(0, 8)} · {ins.status.toUpperCase()} ·{" "}
                    {ins.text.slice(0, 48)}
                  </option>
                ))
              )}
            </select>
          </div>
          <div className="actions-row">
            <button
              type="button"
              className="btn-primary"
              onClick={handleRunAnalysis}
              disabled={analysisLoading || !authInspectionId}
            >
              {analysisLoading ? "Analyzing (105B)…" : "Run Sarvam 105B Analysis"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={handleRunPrism}
              disabled={prismLoading || !authInspectionId}
            >
              {prismLoading ? "Classifying (Prism)…" : "Run Sarvam Prism Verdict"}
            </button>
          </div>
          {authError && (
            <div className="callout callout-failed" role="alert">{authError}</div>
          )}

          {analysisResult && (
            <div className={`callout callout-${analysisResult.status}`}>
              <div className="result-header">
                <span className="pixel-label">
                  SARVAM 105B · {analysisResult.status.toUpperCase()}
                </span>
                <span className="meta-sub">
                  {analysisResult.duration_ms} ms · Req{" "}
                  <code>{analysisResult.api_request_id || "—"}</code>
                </span>
              </div>
              {analysisResult.error_message && (
                <p className="result-message">{analysisResult.error_message}</p>
              )}
              {analysisData && (
                <div className="analysis-body">
                  <p><strong>Summary:</strong> {analysisData.summary}</p>
                  {analysisData.observed_findings && analysisData.observed_findings.length > 0 && (
                    <div>
                      <span className="meta-label">Observed Findings</span>
                      <ul>
                        {analysisData.observed_findings.map((f, i) => (
                          <li key={i}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {analysisData.possible_explanations && analysisData.possible_explanations.length > 0 && (
                    <div>
                      <span className="meta-label">Possible Explanations</span>
                      <ul>
                        {analysisData.possible_explanations.map((f, i) => (
                          <li key={i}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {analysisData.limitations && analysisData.limitations.length > 0 && (
                    <div>
                      <span className="meta-label">Limitations</span>
                      <ul>
                        {analysisData.limitations.map((f, i) => (
                          <li key={i}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  <p className="meta-sub">
                    Supporting IDs:{" "}
                    {(analysisData.supporting_evidence_ids || []).map((id) => (
                      <code key={id} style={{ marginRight: "0.35rem" }}>{id}</code>
                    ))}
                  </p>
                </div>
              )}
            </div>
          )}

          {prismResult && (
            <div className={`callout callout-${prismResult.status}`}>
              <div className="result-header">
                <span className="pixel-label">
                  SARVAM PRISM · {prismResult.status.toUpperCase()}
                </span>
                <span className="meta-sub">{prismResult.duration_ms} ms</span>
              </div>
              {prismResult.error_message && (
                <p className="result-message">{prismResult.error_message}</p>
              )}
              {prismResult.status === "succeeded" && (
                <>
                  <p className="result-message">
                    Classification:{" "}
                    <strong>
                      {String(prismResult.output_payload?.classification || "—")}
                    </strong>
                  </p>
                  {prismProbs && (
                    <div className="prob-list">
                      {Object.entries(prismProbs).map(([label, val]) => (
                        <div key={label} className="prob-row">
                          <code>{label}</code>
                          <div className="prob-track">
                            <div
                              className="prob-fill"
                              style={{ width: `${Math.round(Number(val) * 100)}%` }}
                            />
                          </div>
                          <span>{(Number(val) * 100).toFixed(1)}%</span>
                        </div>
                      ))}
                    </div>
                  )}
                  <p className="meta-sub" style={{ marginTop: "0.5rem" }}>
                    {String(prismResult.output_payload?.disclaimer || "")}
                  </p>
                </>
              )}
            </div>
          )}
        </div>
      )}

      {/* Research Library (Sarvam Vision) */}
      {tab === "library" && (
        <div className="division-body">
          <p className="meta-sub">
            Upload a supported PDF, PNG, or JPEG (max 10 MB) to parse with{" "}
            <code>sarvam-vision-v1</code> and extract test phrases for Bulbul.
          </p>
          <form onSubmit={handleUploadDoc} className="inspector-form">
            <div className="field-grid">
              <div className="field">
                <label htmlFor="vision-file">Evaluation Document (PDF/PNG/JPEG)</label>
                <input
                  id="vision-file"
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                  onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                  disabled={docLoading}
                />
              </div>
              <div className="field">
                <label htmlFor="vision-lang">Document Language</label>
                <select
                  id="vision-lang"
                  value={docLang}
                  onChange={(e) => setDocLang(e.target.value)}
                  disabled={docLoading}
                >
                  <option value="en">English (en)</option>
                  <option value="hi">Hindi (hi)</option>
                  <option value="ta">Tamil (ta)</option>
                  <option value="bn">Bengali (bn)</option>
                  <option value="mr">Marathi (mr)</option>
                </select>
              </div>
            </div>
            <div className="actions-row">
              <button
                type="submit"
                className="btn-primary"
                disabled={docLoading || !docFile}
              >
                {docLoading ? "Parsing via Sarvam Vision…" : "Parse Document"}
              </button>
            </div>
          </form>
          {docError && (
            <div className="callout callout-failed" role="alert">{docError}</div>
          )}
          {docResult && (
            <div className={`callout callout-${docResult.execution.status}`}>
              <div className="result-header">
                <span className="pixel-label">
                  SARVAM VISION · {docResult.execution.status.toUpperCase()}
                </span>
                <span className="meta-sub">
                  {docResult.execution.duration_ms} ms · Job{" "}
                  <code>{docResult.document.job_id || "—"}</code>
                </span>
              </div>
              {docResult.execution.error_message && (
                <p className="result-message">{docResult.execution.error_message}</p>
              )}
              {docResult.document.extracted_phrases.length > 0 && (
                <div>
                  <span className="meta-label">Extracted Test Phrases</span>
                  <ul className="phrase-list">
                    {docResult.document.extracted_phrases.slice(0, 12).map((phrase, i) => (
                      <li key={i} className="phrase-item">
                        <span>{phrase}</span>
                        <button
                          type="button"
                          className="btn-secondary"
                          onClick={() => onSendToBulbul(phrase)}
                        >
                          Use in Bulbul
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
          {documents.length > 0 && (
            <div className="history-section">
              <h3 className="meta-label">Persisted Document Artifacts</h3>
              <ul className="history-list">
                {documents.map((d) => (
                  <li key={d.id} className="history-item">
                    <code>{d.mime_type}</code>
                    <span>{d.original_filename}</span>
                    <span className="meta-sub">
                      {d.extracted_text && d.extracted_text.trim().length > 0
                        ? `${d.extracted_phrases.length} phrases`
                        : "no text extracted"}
                    </span>
                    <code className="history-id">{d.id.slice(0, 8)}</code>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
