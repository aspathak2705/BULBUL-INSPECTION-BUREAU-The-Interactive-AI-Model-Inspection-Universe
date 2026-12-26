/**
 * Typed event bridge between Phaser (world/interactions) and React (terminal UI).
 * Avoids global untyped window events, circular imports, and API calls inside Phaser.
 */

import type { BureauHudSnapshot } from "@/game/scenes/BureauScene";
import type { InteractablePoint } from "@/game/world/bureauLayout";

export type DepartmentLiveStatus =
  | "completed"
  | "failed"
  | "blocked"
  | "in_progress"
  | "not_started";

export type BureauEventMap = {
  "hud:update": BureauHudSnapshot;
  "interaction:open": { point: InteractablePoint };
  "interaction:close": void;
  "dept:status": Record<string, DepartmentLiveStatus>;
};

type Listener<T> = (payload: T) => void;

export class BureauEventBridge {
  private listeners: Map<keyof BureauEventMap, Set<Listener<unknown>>> = new Map();

  on<K extends keyof BureauEventMap>(
    event: K,
    listener: Listener<BureauEventMap[K]>
  ): () => void {
    let bucket = this.listeners.get(event);
    if (!bucket) {
      bucket = new Set();
      this.listeners.set(event, bucket);
    }
    const wrapped = listener as Listener<unknown>;
    bucket.add(wrapped);

    return () => {
      bucket?.delete(wrapped);
    };
  }

  emit<K extends keyof BureauEventMap>(
    event: K,
    payload: BureauEventMap[K]
  ): void {
    const bucket = this.listeners.get(event);
    if (!bucket) return;
    for (const listener of bucket) {
      listener(payload);
    }
  }

  clear(): void {
    this.listeners.clear();
  }
}
