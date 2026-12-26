"use client";

import { useEffect, useState } from "react";

const MUTE_KEY = "sarvam_bureau_audio_muted";

export function TitleSettingsButton() {
  const [open, setOpen] = useState(false);
  const [muted, setMuted] = useState(false);

  useEffect(() => {
    if (typeof window !== "undefined") {
      setMuted(window.localStorage.getItem(MUTE_KEY) === "1");
    }
  }, []);

  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  function toggleMute() {
    const next = !muted;
    setMuted(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(MUTE_KEY, next ? "1" : "0");
    }
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="rpg-img-btn"
        style={{ background: "none", border: "none", cursor: "pointer", padding: 0 }}
        aria-label="Open Settings"
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/assets/ui/menu_indicator.png" alt="" className="rpg-menu-pointer pixel-art" />
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/assets/ui/button_settings.png"
          alt=""
          className="rpg-img-btn-art pixel-art"
        />
        <span className="rpg-img-btn-label">SETTINGS</span>
      </button>

      {open && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Bureau Settings"
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 50,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            background: "rgba(10, 6, 4, 0.72)",
            padding: "1rem",
          }}
        >
          <div className="terminal-card" style={{ maxWidth: 420, width: "100%" }}>
            <div className="terminal-header">
              <div>
                <span className="pixel-label">BUREAU PREFERENCES</span>
                <h3 className="panel-title">Settings & Controls</h3>
              </div>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setOpen(false)}
              >
                Close (Esc)
              </button>
            </div>

            <div style={{ display: "grid", gap: "0.75rem", marginTop: "0.75rem" }}>
              <label
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  fontSize: "0.85rem",
                  cursor: "pointer",
                }}
              >
                <span>Mute generated audio playback</span>
                <input type="checkbox" checked={muted} onChange={toggleMute} />
              </label>

              <div
                style={{
                  borderTop: "1px solid rgba(180,150,100,0.3)",
                  paddingTop: "0.6rem",
                  fontSize: "0.8rem",
                  display: "grid",
                  gap: "0.25rem",
                }}
              >
                <span className="pixel-label">CONTROLS</span>
                <span><strong>WASD / Arrow Keys</strong> — Walk (hold <strong>Shift</strong> to run)</span>
                <span><strong>E / Enter</strong> — Interact with terminals & NPCs</span>
                <span><strong>Esc</strong> — Close active panel</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
