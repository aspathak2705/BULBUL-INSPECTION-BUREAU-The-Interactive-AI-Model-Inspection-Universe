"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Lightweight real PCM waveform visualizer rendered from actual generated audio
 * via Web Audio API. Gracefully hides itself if CORS/decode fails (never fakes peaks).
 */
export function AudioWaveform({ src }: { src: string }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let audioCtx: AudioContext | null = null;
    setReady(false);

    async function drawWaveform() {
      try {
        const resp = await fetch(src);
        if (!resp.ok) return;
        const buf = await resp.arrayBuffer();
        const Ctor =
          window.AudioContext ||
          (window as unknown as { webkitAudioContext?: typeof AudioContext })
            .webkitAudioContext;
        if (!Ctor || cancelled) return;
        audioCtx = new Ctor();
        const decoded = await audioCtx.decodeAudioData(buf);
        if (cancelled) return;

        const canvas = canvasRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;

        const w = canvas.width;
        const h = canvas.height;
        const data = decoded.getChannelData(0);
        const step = Math.max(1, Math.floor(data.length / w));
        const mid = h / 2;

        ctx.clearRect(0, 0, w, h);
        ctx.fillStyle = "#16100b";
        ctx.fillRect(0, 0, w, h);

        // Center baseline
        ctx.fillStyle = "rgba(201,154,75,0.28)";
        ctx.fillRect(0, Math.floor(mid), w, 1);

        // Actual PCM peak bars
        ctx.fillStyle = "#c99a4b";
        for (let x = 0; x < w; x += 2) {
          let maxAbs = 0;
          const start = x * step;
          const end = Math.min(data.length, start + step * 2);
          for (let i = start; i < end; i++) {
            const v = Math.abs(data[i]);
            if (v > maxAbs) maxAbs = v;
          }
          const barH = Math.max(2, Math.round(maxAbs * (h - 6)));
          ctx.fillRect(x, Math.round(mid - barH / 2), 1, barH);
        }
        setReady(true);
      } catch {
        // Silent graceful fallback if audio cannot be decoded
      } finally {
        if (audioCtx && audioCtx.state !== "closed") {
          void audioCtx.close().catch(() => {});
        }
      }
    }

    if (src) void drawWaveform();
    return () => {
      cancelled = true;
      if (audioCtx && audioCtx.state !== "closed") {
        void audioCtx.close().catch(() => {});
      }
    };
  }, [src]);

  return (
    <canvas
      ref={canvasRef}
      width={300}
      height={42}
      aria-label="Audio waveform"
      style={{
        display: ready ? "block" : "none",
        width: "100%",
        height: "42px",
        border: "1px solid rgba(201,154,75,0.45)",
        marginBottom: "0.35rem",
        imageRendering: "pixelated",
      }}
    />
  );
}
