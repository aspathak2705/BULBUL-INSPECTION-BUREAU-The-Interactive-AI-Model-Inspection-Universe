"use client";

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
      "Live /v2/dictate returned model id 'dictate-v1-2026-11-11' while fallback catalog label displays 'dictate-v2'.",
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
      </div>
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
