import * as Phaser from "phaser";

/**
 * Day 1 Boot Verification Scene.
 * Confirms Phaser 3 mounts with crisp nearest-neighbor pixel rendering,
 * Japanese-inspired warm timber / shoji palette, and reduced-motion respect.
 * Full Bureau map, player, and NPCs are Day 2+ work.
 */
export class BootVerifyScene extends Phaser.Scene {
  private lanternGlow?: Phaser.GameObjects.Rectangle;
  private pulseTime = 0;
  private reducedMotion = false;

  constructor() {
    super({ key: "BootVerifyScene" });
  }

  create(): void {
    const width = this.scale.width;
    const height = this.scale.height;

    this.reducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    // Warm dark timber background
    this.add.rectangle(0, 0, width, height, 0x261c15).setOrigin(0, 0);

    // Subtle 32x32 logical floor tile grid (honey wood / tatami muted lines)
    const grid = this.add.graphics();
    grid.lineStyle(1, 0x3b2c21, 0.9);
    for (let x = 0; x <= width; x += 32) {
      grid.lineBetween(x, 0, x, height);
    }
    for (let y = 0; y <= height; y += 32) {
      grid.lineBetween(0, y, width, y);
    }

    // Shoji window band across top wall
    const wallHeight = 64;
    this.add.rectangle(0, 0, width, wallHeight, 0x3a2a1f).setOrigin(0, 0);
    for (let wx = 48; wx < width - 48; wx += 96) {
      // Rice-paper daylight pane
      this.add.rectangle(wx, 12, 64, 40, 0xe8d9b8).setOrigin(0, 0);
      // Shoji timber mullion grid
      const shoji = this.add.graphics();
      shoji.lineStyle(2, 0x4a3525, 1);
      shoji.strokeRect(wx, 12, 64, 40);
      shoji.lineBetween(wx + 32, 12, wx + 32, 52);
      shoji.lineBetween(wx, 32, wx + 64, 32);

      // Soft warm daylight floor patch
      this.add.rectangle(wx + 4, wallHeight, 56, 48, 0xc99a4b, 0.12).setOrigin(0, 0);
    }

    // Wooden floorboard border beam
    this.add.rectangle(0, wallHeight, width, 4, 0x6b462b).setOrigin(0, 0);

    // Minimal moss bonsai planter on bottom-left corner (geometric pixel blocks)
    this.add.rectangle(24, height - 48, 40, 24, 0x4d3626).setOrigin(0, 0);
    this.add.rectangle(30, height - 64, 28, 18, 0x5f7453).setOrigin(0, 0);
    this.add.rectangle(36, height - 72, 16, 10, 0x779166).setOrigin(0, 0);

    // Restrained lantern glow dot on right wall
    this.add.rectangle(width - 56, 20, 14, 18, 0xc99a4b).setOrigin(0, 0);
    this.lanternGlow = this.add
      .rectangle(width - 49, 29, 36, 36, 0xf2c97d, 0.16)
      .setOrigin(0.5, 0.5);

    // Central verification plaque
    const cx = Math.floor(width / 2);
    const cy = Math.floor(height / 2) + 20;
    const plaque = this.add.graphics();
    plaque.fillStyle(0x1f1611, 0.92);
    plaque.fillRect(cx - 190, cy - 44, 380, 88);
    plaque.lineStyle(2, 0xc99a4b, 1);
    plaque.strokeRect(cx - 190, cy - 44, 380, 88);

    this.add
      .text(cx, cy - 16, "PHASER 3 ENGINE ACTIVE", {
        fontFamily: "monospace",
        fontSize: "16px",
        color: "#f3ead8",
        fontStyle: "bold",
      })
      .setOrigin(0.5, 0.5);

    this.add
      .text(cx, cy + 10, "32x32 Grid · Nearest-Neighbor Pixel Scaling", {
        fontFamily: "monospace",
        fontSize: "11px",
        color: "#d8ccb4",
      })
      .setOrigin(0.5, 0.5);

    this.add
      .text(cx, cy + 28, "DAY 1 BOOT VERIFICATION SCENE", {
        fontFamily: "monospace",
        fontSize: "10px",
        color: "#c99a4b",
      })
      .setOrigin(0.5, 0.5);
  }

  update(_time: number, delta: number): void {
    if (this.reducedMotion || !this.lanternGlow) {
      return;
    }
    this.pulseTime += delta * 0.0022;
    this.lanternGlow.alpha = 0.13 + Math.sin(this.pulseTime) * 0.05;
  }
}
