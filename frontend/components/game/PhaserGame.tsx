"use client";

import { useEffect, useRef, useState } from "react";
import { CoordinatorDialogue } from "@/components/game/CoordinatorDialogue";
import { DepartmentTerminal } from "@/components/inspection/DepartmentTerminal";
import { BureauEventBridge } from "@/game/events/bureauBridge";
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

  function handleCloseTerminal() {
    setActivePoint(null);
    bridgeRef.current?.emit("interaction:close", undefined);
    containerRef.current?.focus();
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
