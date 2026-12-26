"use client";

import { useEffect, useState } from "react";
import type { CoordinatorDialogueSpec } from "@/game/world/coordinatorDialogues";

const SEEN_STORAGE_KEY = "sarvam_bureau_seen_intros_v1";

function loadSeenSet(): Set<string> {
  if (typeof window === "undefined") return new Set();
  try {
    const raw = window.localStorage.getItem(SEEN_STORAGE_KEY);
    if (!raw) return new Set();
    const arr = JSON.parse(raw);
    return Array.isArray(arr) ? new Set(arr.filter((x) => typeof x === "string")) : new Set();
  } catch {
    return new Set();
  }
}

function markSeen(id: string): void {
  if (typeof window === "undefined") return;
  try {
    const set = loadSeenSet();
    set.add(id);
    window.localStorage.setItem(SEEN_STORAGE_KEY, JSON.stringify(Array.from(set)));
  } catch {
    // ignore storage errors
  }
}

interface CoordinatorDialogueProps {
  spec: CoordinatorDialogueSpec;
  onProceedToTerminal: () => void;
  onClose: () => void;
}

export function CoordinatorDialogue({
  spec,
  onProceedToTerminal,
  onClose,
}: CoordinatorDialogueProps) {
  const [isRepeat, setIsRepeat] = useState(false);
  const [replayingFull, setReplayingFull] = useState(false);
  const [lineIndex, setLineIndex] = useState(0);
  const [revealedChars, setRevealedChars] = useState(0);

  useEffect(() => {
    const seen = loadSeenSet().has(spec.id);
    setIsRepeat(seen);
    setReplayingFull(false);
    setLineIndex(0);
    setRevealedChars(0);
  }, [spec.id]);

  const activeLines = isRepeat && !replayingFull ? [spec.repeatVisitLine] : spec.firstVisitLines;
  const fullText = activeLines[Math.min(lineIndex, activeLines.length - 1)] ?? "";
  const isTyping = revealedChars < fullText.length;
  const isLastLine = lineIndex >= activeLines.length - 1;

  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) {
      setRevealedChars(fullText.length);
      return;
    }
    setRevealedChars(0);
    let idx = 0;
    const timer = window.setInterval(() => {
      idx += 2;
      if (idx >= fullText.length) {
        setRevealedChars(fullText.length);
        window.clearInterval(timer);
      } else {
        setRevealedChars(idx);
      }
    }, 18);
    return () => window.clearInterval(timer);
  }, [fullText]);

  function handleAdvance() {
    if (isTyping) {
      setRevealedChars(fullText.length);
      return;
    }
    if (!isLastLine) {
      setLineIndex((n) => n + 1);
      return;
    }
    markSeen(spec.id);
    onProceedToTerminal();
  }

  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "e" || ev.key === "E" || ev.key === "Enter") {
        ev.preventDefault();
        ev.stopPropagation();
        handleAdvance();
      } else if (ev.key === "Escape") {
        ev.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isTyping, isLastLine, fullText.length, spec.id]);

  return (
    <div className="rpg-dialogue-card" role="dialog" aria-label={spec.coordinatorName}>
      <div className="rpg-dialogue-portrait-col">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={spec.portraitUrl}
          alt={spec.coordinatorName}
          className="rpg-dialogue-portrait pixel-art"
        />
        <span className="rpg-dialogue-role">{spec.coordinatorRole}</span>
      </div>

      <div className="rpg-dialogue-body">
        <div className="rpg-dialogue-header">
          <div>
            <span className="pixel-label">{spec.departmentLabel}</span>
            <h3 className="rpg-dialogue-speaker">{spec.coordinatorName}</h3>
          </div>
          {activeLines.length > 1 && (
            <span className="meta-sub">
              {lineIndex + 1} / {activeLines.length}
            </span>
          )}
        </div>

        <p className="rpg-dialogue-text">
          {fullText.slice(0, revealedChars)}
          {!isTyping && <span className="rpg-dialogue-caret">▼</span>}
        </p>

        <div className="rpg-dialogue-footer">
          <div className="meta-sub">
            <code>E / Enter</code> — {isTyping ? "Skip" : isLastLine ? spec.ctaLabel : "Continue"} ·{" "}
            <code>Esc</code> — Close
          </div>
          <div style={{ display: "flex", gap: "0.4rem", alignItems: "center" }}>
            {isRepeat && !replayingFull && (
              <button
                type="button"
                className="btn-secondary"
                style={{ fontSize: "0.7rem", padding: "0.22rem 0.5rem" }}
                onClick={() => {
                  setReplayingFull(true);
                  setLineIndex(0);
                }}
              >
                Full Intro
              </button>
            )}
            <button
              type="button"
              className="btn-primary"
              style={{ fontSize: "0.74rem", padding: "0.25rem 0.65rem" }}
              onClick={handleAdvance}
            >
              {isTyping ? "Skip" : isLastLine ? spec.ctaLabel : "Next"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              style={{ fontSize: "0.72rem", padding: "0.22rem 0.5rem" }}
              onClick={onClose}
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
