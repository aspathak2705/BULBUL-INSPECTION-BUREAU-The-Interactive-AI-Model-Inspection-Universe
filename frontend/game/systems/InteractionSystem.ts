import * as Phaser from "phaser";
import type { InteractablePoint } from "@/game/world/bureauLayout";

export interface InteractionEvent {
  point: InteractablePoint;
}

/**
 * Proximity-based interactable detector with floating pixel-art prompt.
 * Emits debounced E/Enter events for Reception Desk and department terminals.
 */
export class InteractionSystem {
  private readonly points: InteractablePoint[];
  private readonly promptContainer: Phaser.GameObjects.Container;
  private readonly promptText: Phaser.GameObjects.Text;
  private readonly promptBg: Phaser.GameObjects.Rectangle;
  private readonly onInteract: (event: InteractionEvent) => void;
  private readonly keyE: Phaser.Input.Keyboard.Key | null;
  private readonly keyEnter: Phaser.Input.Keyboard.Key | null;
  private readonly onWindowKeyDown: (ev: KeyboardEvent) => void;
  private isLocked = false;
  private activePoint: InteractablePoint | null = null;
  private lastTriggerAt = 0;

  constructor(
    scene: Phaser.Scene,
    points: InteractablePoint[],
    onInteract: (event: InteractionEvent) => void
  ) {
    this.points = points;
    this.onInteract = onInteract;

    this.promptBg = scene.add
      .rectangle(0, 0, 140, 22, 0x1e1610, 0.94)
      .setStrokeStyle(1, 0xc99a4b, 1);
    this.promptText = scene.add
      .text(0, 0, "[E] Interact", {
        fontFamily: "monospace",
        fontSize: "10px",
        color: "#f3ead8",
      })
      .setOrigin(0.5, 0.5);

    this.promptContainer = scene.add
      .container(0, 0, [this.promptBg, this.promptText])
      .setDepth(10000)
      .setVisible(false);

    if (scene.input.keyboard) {
      this.keyE = scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.E);
      this.keyEnter = scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.ENTER);
    } else {
      this.keyE = null;
      this.keyEnter = null;
    }

    this.onWindowKeyDown = (ev: KeyboardEvent) => {
      if (ev.repeat || this.isLocked || !this.activePoint) return;
      const tag = typeof document !== "undefined" ? document.activeElement?.tagName : "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (ev.key === "e" || ev.key === "E" || ev.key === "Enter") {
        this.triggerActive();
      }
    };
    if (typeof window !== "undefined") {
      window.addEventListener("keydown", this.onWindowKeyDown);
    }
  }

  private triggerActive(): void {
    if (!this.activePoint) return;
    const now = performance.now();
    if (now - this.lastTriggerAt > 280) {
      this.lastTriggerAt = now;
      this.onInteract({ point: this.activePoint });
    }
  }

  get currentTarget(): InteractablePoint | null {
    return this.activePoint;
  }

  update(playerX: number, playerY: number, locked = false): void {
    this.isLocked = locked;
    const activeTag =
      typeof document !== "undefined" ? document.activeElement?.tagName : "";
    if (
      locked ||
      activeTag === "INPUT" ||
      activeTag === "TEXTAREA" ||
      activeTag === "SELECT"
    ) {
      this.activePoint = null;
      this.promptContainer.setVisible(false);
      return;
    }

    let nearest: InteractablePoint | null = null;
    let bestDist = Infinity;

    for (const pt of this.points) {
      const dist = Phaser.Math.Distance.Between(playerX, playerY, pt.x, pt.y);
      if (dist <= pt.radius && dist < bestDist) {
        bestDist = dist;
        nearest = pt;
      }
    }

    this.activePoint = nearest;
    if (!nearest) {
      this.promptContainer.setVisible(false);
      return;
    }

    this.promptText.setText(`[E] ${nearest.label}`);
    this.promptBg.setSize(Math.max(120, this.promptText.width + 24), 22);
    this.promptContainer.setPosition(
      Math.round(nearest.x),
      Math.round(nearest.y - 54)
    );
    this.promptContainer.setVisible(true);

    const pressed =
      (this.keyE && Phaser.Input.Keyboard.JustDown(this.keyE)) ||
      (this.keyEnter && Phaser.Input.Keyboard.JustDown(this.keyEnter));

    if (pressed) {
      this.triggerActive();
    }
  }

  destroy(): void {
    if (typeof window !== "undefined") {
      window.removeEventListener("keydown", this.onWindowKeyDown);
    }
    this.promptContainer.destroy(true);
  }
}
