"use client";

import { useEffect, useRef, useState } from "react";
import type { BureauHudSnapshot } from "@/game/scenes/BureauScene";
import type { InteractablePoint } from "@/game/world/bureauLayout";

export function PhaserGame() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const dialogOpenRef = useRef(false);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [hud, setHud] = useState<BureauHudSnapshot>({
    roomLabel: "Reception & Atrium",
    roomSubtitle: "Chief AI Inspector Arrival Hall",
    playerX: 624,
    playerY: 704,
    nearbyLabel: null,
  });
  const [activeDialog, setActiveDialog] = useState<InteractablePoint | null>(null);

  useEffect(() => {
    dialogOpenRef.current = activeDialog !== null;
  }, [activeDialog]);

  useEffect(() => {
    if (!activeDialog) return;
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        setActiveDialog(null);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activeDialog]);

  useEffect(() => {
    let cancelled = false;
    let gameInstance: import("phaser").Game | null = null;

    async function mountGame() {
      const container = containerRef.current;
      if (!container) return;

      // Prevent duplicate canvases during React StrictMode remounts
      container.innerHTML = "";

      try {
        const Phaser = await import("phaser");
        const { createBureauGameConfig } = await import(
          "@/game/config/gameConfig"
        );
        const { BureauScene } = await import("@/game/scenes/BureauScene");

        if (cancelled || !containerRef.current) return;

        const config = createBureauGameConfig(containerRef.current);
        // Disable auto-start on default scene list so we pass callbacks cleanly
        config.scene = [];
        gameInstance = new Phaser.Game(config);
        gameInstance.scene.add("BureauScene", BureauScene, true, {
          onHudUpdate: (snapshot: BureauHudSnapshot) => {
            if (!cancelled) setHud(snapshot);
          },
          onInteract: (point: InteractablePoint) => {
            if (!cancelled) setActiveDialog(point);
          },
          isLocked: () => dialogOpenRef.current,
        });
        setStatus("ready");
      } catch (err) {
        if (!cancelled) {
          setStatus("error");
          setErrorMessage(
            err instanceof Error ? err.message : "Failed to initialize Phaser."
          );
        }
      }
    }

    mountGame();

    return () => {
      cancelled = true;
      if (gameInstance) {
        gameInstance.destroy(true);
        gameInstance = null;
      }
      if (containerRef.current) {
        containerRef.current.innerHTML = "";
      }
    };
  }, []);

  return (
    <div className="game-frame" aria-label="Phaser 3 Bureau viewport">
      <div className="game-frame-header">
        <div>
          <span className="pixel-label">
            BUREAU WORLD · {hud.roomLabel.toUpperCase()}
          </span>
          <span className="meta-sub" style={{ marginLeft: "0.75rem" }}>
            {hud.roomSubtitle}
          </span>
        </div>
        <span className={`status-pill status-${status}`}>
          {status === "loading" && "Loading Assets…"}
          {status === "ready" && "Playable · WASD / Arrows"}
          {status === "error" && "Mount Failed"}
        </span>
      </div>

      <div className="game-stage-wrap">
        <div
          ref={containerRef}
          className="phaser-container"
          role="application"
          aria-label="Playable Sarvam AI Inspection Bureau top-down pixel-art world"
          tabIndex={0}
          onClick={() => containerRef.current?.focus()}
        />

        {activeDialog && (
          <div
            className="dialog-overlay"
            role="dialog"
            aria-modal="false"
            aria-label={activeDialog.label}
          >
            <div className="dialog-card">
              <div className="result-header">
                <span className="pixel-label">{activeDialog.roomLabel}</span>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setActiveDialog(null)}
                >
                  Close (Esc)
                </button>
              </div>
              <h3 className="panel-title" style={{ marginBottom: "0.35rem" }}>
                {activeDialog.label}
              </h3>
              <p className="result-message" style={{ marginTop: 0 }}>
                {activeDialog.description}
              </p>
            </div>
          </div>
        )}
      </div>

      <div className="hud-strip">
        <span className="meta-sub">
          Move: <code>WASD</code> / <code>Arrow Keys</code> · Interact:{" "}
          <code>E</code> / <code>Enter</code> · Close: <code>Esc</code>
        </span>
        <span className="meta-sub">
          Pos: <code>{hud.playerX}, {hud.playerY}</code>
          {hud.nearbyLabel ? (
            <>
              {" "}
              · Nearby: <code>{hud.nearbyLabel}</code>
            </>
          ) : null}
        </span>
      </div>

      {status === "error" && errorMessage && (
        <p className="inline-error" role="alert">
          {errorMessage}
        </p>
      )}
    </div>
  );
}
