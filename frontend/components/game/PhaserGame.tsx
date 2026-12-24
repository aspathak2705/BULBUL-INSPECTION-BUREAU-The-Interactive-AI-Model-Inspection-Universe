"use client";

import { useEffect, useRef, useState } from "react";

export function PhaserGame() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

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

        if (cancelled || !containerRef.current) return;

        gameInstance = new Phaser.Game(
          createBureauGameConfig(containerRef.current)
        );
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
        <span className="pixel-label">ENGINE MOUNT · PHASER 3</span>
        <span className={`status-pill status-${status}`}>
          {status === "loading" && "Initializing…"}
          {status === "ready" && "Canvas Active"}
          {status === "error" && "Mount Failed"}
        </span>
      </div>

      <div
        ref={containerRef}
        className="phaser-container"
        role="img"
        aria-label="Day 1 pixel-art boot verification scene inside Phaser 3"
      />

      {status === "error" && errorMessage && (
        <p className="inline-error" role="alert">
          {errorMessage}
        </p>
      )}
    </div>
  );
}
