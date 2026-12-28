"use client";

import { useEffect, useRef, useState } from "react";
import { CoordinatorDialogue } from "@/components/game/CoordinatorDialogue";
import { DepartmentTerminal } from "@/components/inspection/DepartmentTerminal";
import {
  BureauEventBridge,
  type DepartmentLiveStatus,
} from "@/game/events/bureauBridge";
import { fetchCaseDossier, fetchCases } from "@/lib/api";
import type { BureauHudSnapshot } from "@/game/scenes/BureauScene";
import type { InteractablePoint } from "@/game/world/bureauLayout";
import { COORDINATOR_DIALOGUES } from "@/game/world/coordinatorDialogues";

export function PhaserGame() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const dialogOpenRef = useRef(false);
  const bridgeRef = useRef<BureauEventBridge | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [hud, setHud] = useState<BureauHudSnapshot>({
    roomLabel: "Reception & Atrium",
    roomSubtitle: "Chief AI Inspector Arrival Hall",
    playerX: 624,
    playerY: 704,
    nearbyLabel: null,
  });
  const [activePoint, setActivePoint] = useState<InteractablePoint | null>(null);
  const [modalMode, setModalMode] = useState<"dialogue" | "terminal">("dialogue");

  useEffect(() => {
    dialogOpenRef.current = activePoint !== null;
  }, [activePoint]);

  useEffect(() => {
    if (!activePoint) return;
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") {
        setActivePoint(null);
        bridgeRef.current?.emit("interaction:close", undefined);
        containerRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activePoint]);

  useEffect(() => {
    let cancelled = false;
    let gameInstance: import("phaser").Game | null = null;
    const bridge = new BureauEventBridge();
    bridgeRef.current = bridge;

    const unsubHud = bridge.on("hud:update", (snapshot) => {
      if (!cancelled) setHud(snapshot);
    });
    const unsubOpen = bridge.on("interaction:open", ({ point }) => {
      if (!cancelled) {
        setActivePoint(point);
        setModalMode(COORDINATOR_DIALOGUES[point.id] ? "dialogue" : "terminal");
      }
    });

    async function mountGame() {
      const container = containerRef.current;
      if (!container) return;

      container.innerHTML = "";

      try {
        const Phaser = await import("phaser");
        const { createBureauGameConfig } = await import(
          "@/game/config/gameConfig"
        );
        const { BureauScene } = await import("@/game/scenes/BureauScene");

        if (cancelled || !containerRef.current) return;

        const config = createBureauGameConfig(containerRef.current);
        config.scene = [];
        gameInstance = new Phaser.Game(config);
        gameInstance.scene.add("BureauScene", BureauScene, true, {
          bridge,
          isLocked: () => dialogOpenRef.current,
        });
        setStatus("ready");
        void syncBeaconStatuses(bridge);
      } catch (err) {
        if (!cancelled) {
          setStatus("error");
          setErrorMessage(
            err instanceof Error ? err.message : "Failed to initialize Phaser."
          );
        }
      }
    }

    const onBeaconsRefresh = () => {
      void syncBeaconStatuses(bridgeRef.current);
    };
    window.addEventListener("bureau:beacons-refresh", onBeaconsRefresh);

    mountGame();

    return () => {
      cancelled = true;
      window.removeEventListener("bureau:beacons-refresh", onBeaconsRefresh);
      unsubHud();
      unsubOpen();
      bridge.clear();
      bridgeRef.current = null;
      if (gameInstance) {
        gameInstance.destroy(true);
        gameInstance = null;
      }
      if (containerRef.current) {
        containerRef.current.innerHTML = "";
      }
    };
  }, []);

  async function syncBeaconStatuses(bridge: BureauEventBridge | null) {
    if (!bridge) return;
    try {
      const cases = await fetchCases(1);
      if (cases.length === 0) return;
      const dossier = await fetchCaseDossier(cases[0].id);
      const map: Record<string, DepartmentLiveStatus> = {};
      for (const d of dossier.department_tracker) {
        if (
          d.status === "completed" ||
          d.status === "failed" ||
          d.status === "blocked" ||
          d.status === "in_progress" ||
          d.status === "not_started"
        ) {
          map[d.department_id] = d.status;
        }
      }
      bridge.emit("dept:status", map);
    } catch {
      // Non-fatal: keep default beacon colors if backend unreachable
    }
  }

  function handleCloseTerminal() {
    setActivePoint(null);
    bridgeRef.current?.emit("interaction:close", undefined);
    void syncBeaconStatuses(bridgeRef.current);
    containerRef.current?.focus();
  }

  function dispatchKey(type: "keydown" | "keyup", key: string, code: string) {
    if (typeof window === "undefined") return;
    window.dispatchEvent(new KeyboardEvent(type, { key, code, bubbles: true }));
  }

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

        {activePoint && (
          <div className="dialog-overlay">
            {modalMode === "dialogue" && COORDINATOR_DIALOGUES[activePoint.id] ? (
              <CoordinatorDialogue
                spec={COORDINATOR_DIALOGUES[activePoint.id]}
                onProceedToTerminal={() => setModalMode("terminal")}
                onClose={handleCloseTerminal}
              />
            ) : (
              <DepartmentTerminal
                point={activePoint}
                onClose={handleCloseTerminal}
              />
            )}
          </div>
        )}
      </div>

      <div className="hud-strip">
        <span className="meta-sub">
          Move: <code>WASD</code> / <code>Arrows</code> · Run: <code>Shift</code> · Interact:{" "}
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

      {/* Touch D-Pad + Interact (shown on mobile/narrow viewports via CSS) */}
      <div className="touch-controls" aria-label="Touch game controls">
        <div className="touch-dpad">
          <div />
          <button
            type="button"
            className="touch-btn"
            aria-label="Move Up"
            onPointerDown={() => dispatchKey("keydown", "w", "KeyW")}
            onPointerUp={() => dispatchKey("keyup", "w", "KeyW")}
            onPointerLeave={() => dispatchKey("keyup", "w", "KeyW")}
            onPointerCancel={() => dispatchKey("keyup", "w", "KeyW")}
          >
            ▲
          </button>
          <div />
          <button
            type="button"
            className="touch-btn"
            aria-label="Move Left"
            onPointerDown={() => dispatchKey("keydown", "a", "KeyA")}
            onPointerUp={() => dispatchKey("keyup", "a", "KeyA")}
            onPointerLeave={() => dispatchKey("keyup", "a", "KeyA")}
            onPointerCancel={() => dispatchKey("keyup", "a", "KeyA")}
          >
            ◀
          </button>
          <button
            type="button"
            className="touch-btn"
            aria-label="Move Down"
            onPointerDown={() => dispatchKey("keydown", "s", "KeyS")}
            onPointerUp={() => dispatchKey("keyup", "s", "KeyS")}
            onPointerLeave={() => dispatchKey("keyup", "s", "KeyS")}
            onPointerCancel={() => dispatchKey("keyup", "s", "KeyS")}
          >
            ▼
          </button>
          <button
            type="button"
            className="touch-btn"
            aria-label="Move Right"
            onPointerDown={() => dispatchKey("keydown", "d", "KeyD")}
            onPointerUp={() => dispatchKey("keyup", "d", "KeyD")}
            onPointerLeave={() => dispatchKey("keyup", "d", "KeyD")}
            onPointerCancel={() => dispatchKey("keyup", "d", "KeyD")}
          >
            ▶
          </button>
        </div>
        <button
          type="button"
          className="touch-btn touch-action-btn"
          aria-label="Interact"
          onClick={() => {
            dispatchKey("keydown", "e", "KeyE");
            window.setTimeout(() => dispatchKey("keyup", "e", "KeyE"), 80);
          }}
        >
          E · Interact
        </button>
      </div>

      {status === "error" && errorMessage && (
        <p className="inline-error" role="alert">
          {errorMessage}
        </p>
      )}
    </div>
  );
}
