"use client";

import { useState } from "react";
import {
  DEPARTMENT_IDS,
  DEPARTMENTS,
  RECEPTION_INFO,
  type DepartmentId,
} from "@/game/world/departments";
import type { InteractablePoint } from "@/game/world/bureauLayout";

type TerminalUiState = "idle" | "loading" | "succeeded" | "failed";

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
  departmentId: DepartmentId;
  onClose: () => void;
}) {
  const dept = DEPARTMENTS[departmentId];
  const [selectedPreset, setSelectedPreset] = useState(dept.presets[0].id);
  const [draftText, setDraftText] = useState(dept.presets[0].sample);
  const [emotionIntent, setEmotionIntent] = useState("calm");
  const [pace, setPace] = useState(1.0);
  const [pitchNote, setPitchNote] = useState("neutral");
  const [terminalState] = useState<TerminalUiState>("idle");

  function handleSelectPreset(presetId: string) {
    setSelectedPreset(presetId);
    const match = dept.presets.find((p) => p.id === presetId);
    if (match) setDraftText(match.sample);
  }

  return (
    <div
      className={`terminal-card terminal-${departmentId}`}
      role="dialog"
      aria-modal="false"
      aria-label={`${dept.title} Terminal`}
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
          <span className={`status-pill status-${terminalState === "idle" ? "ready" : terminalState}`}>
            {terminalState === "idle" && "Stage 2 Ready"}
            {terminalState === "loading" && "Running…"}
            {terminalState === "succeeded" && "Succeeded"}
            {terminalState === "failed" && "Failed"}
          </span>
          <button type="button" className="btn-secondary" onClick={onClose}>
            Close (Esc)
          </button>
        </div>
      </div>

      <p className="meta-sub" style={{ margin: "0.45rem 0 0.75rem" }}>
        {dept.purpose}
      </p>

      <div className="preset-row" style={{ marginBottom: "0.6rem" }}>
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
        <label htmlFor={`term-text-${dept.id}`}>Test Input Draft</label>
        <textarea
          id={`term-text-${dept.id}`}
          rows={2}
          maxLength={500}
          value={draftText}
          onChange={(e) => setDraftText(e.target.value)}
        />
      </div>

      {departmentId === DEPARTMENT_IDS.EMOTION_OS && (
        <div className="field-grid" style={{ marginTop: "0.5rem" }}>
          <div className="field">
            <label htmlFor="emotion-intent">Intended Emotion Tag</label>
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
          <div className="status-card">
            <span className="meta-label">Evaluation Method</span>
            <span className="meta-sub">
              Requested tag stored separately from human listening review (no fake score).
            </span>
          </div>
        </div>
      )}

      {departmentId === DEPARTMENT_IDS.PROSODY_STUDIO && (
        <div className="field-grid" style={{ marginTop: "0.5rem" }}>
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
            <label htmlFor="prosody-pitch">Requested Cadence Note</label>
            <select
              id="prosody-pitch"
              value={pitchNote}
              onChange={(e) => setPitchNote(e.target.value)}
            >
              <option value="neutral">Neutral Baseline</option>
              <option value="measured">Measured / Slow</option>
              <option value="brisk">Brisk / Energetic</option>
              <option value="pauses">Clause Pauses</option>
            </select>
          </div>
        </div>
      )}

      <div className="terminal-footer">
        <button type="button" className="btn-primary" disabled>
          Live Execution Connected in Stage 3
        </button>
        <span className="meta-sub">
          Terminal UI ready · No fabricated results · Close returns you to the exact same position.
        </span>
      </div>
    </div>
  );
}
