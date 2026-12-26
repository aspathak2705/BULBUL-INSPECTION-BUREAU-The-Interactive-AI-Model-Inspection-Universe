import * as Phaser from "phaser";
import { WORLD_HEIGHT, WORLD_WIDTH } from "@/game/world/bureauLayout";

export type FacingDirection = "down" | "left" | "right" | "up";

const WALK_SPEED = 148; // logical px / sec (delta-time via Arcade Physics velocity)
const RUN_SPEED = 215; // Shift sprint speed

/**
 * Owns the Chief AI Inspector sprite, foot-only Arcade Physics collider,
 * normalized 4-dir + diagonal movement, directional animations, and depth sorting.
 */
export class PlayerController {
  readonly sprite: Phaser.Physics.Arcade.Sprite;
  private readonly cursors: Phaser.Types.Input.Keyboard.CursorKeys | null;
  private readonly wasd: {
    w: Phaser.Input.Keyboard.Key;
    a: Phaser.Input.Keyboard.Key;
    s: Phaser.Input.Keyboard.Key;
    d: Phaser.Input.Keyboard.Key;
    shift: Phaser.Input.Keyboard.Key;
  } | null;
  private facing: FacingDirection = "up";

  constructor(scene: Phaser.Scene, x: number, y: number) {
    this.sprite = scene.physics.add.sprite(x, y, "inspector_idle", 0);
    // Bottom-center foot anchor for accurate top-down depth sorting
    this.sprite.setOrigin(0.5, 1.0);
    this.sprite.setCollideWorldBounds(true);

    // Compact foot-only collision box so head/hair naturally overlaps furniture tops
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;
    body.setSize(20, 14);
    body.setOffset(14, 41);

    if (scene.input.keyboard) {
      this.cursors = scene.input.keyboard.createCursorKeys();
      this.wasd = {
        w: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W),
        a: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A),
        s: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S),
        d: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D),
        shift: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SHIFT),
      };
      // Prevent page scroll when arrow keys are pressed inside focused canvas
      scene.input.keyboard.addCapture([
        Phaser.Input.Keyboard.KeyCodes.UP,
        Phaser.Input.Keyboard.KeyCodes.DOWN,
        Phaser.Input.Keyboard.KeyCodes.LEFT,
        Phaser.Input.Keyboard.KeyCodes.RIGHT,
      ]);
    } else {
      this.cursors = null;
      this.wasd = null;
    }

    this.sprite.play("inspector-idle");
    this.sprite.setDepth(this.sprite.y);
  }

  get direction(): FacingDirection {
    return this.facing;
  }

  update(locked = false): void {
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;

    // Ignore movement input while an interaction modal is open or text input focused
    const activeTag =
      typeof document !== "undefined" ? document.activeElement?.tagName : "";
    const typingInForm =
      activeTag === "INPUT" || activeTag === "TEXTAREA" || activeTag === "SELECT";

    if (locked || typingInForm) {
      body.setVelocity(0, 0);
      this.playIdle();
      this.sprite.setDepth(this.sprite.y);
      return;
    }

    let vx = 0;
    let vy = 0;
    if (this.cursors?.left.isDown || this.wasd?.a.isDown) vx -= 1;
    if (this.cursors?.right.isDown || this.wasd?.d.isDown) vx += 1;
    if (this.cursors?.up.isDown || this.wasd?.w.isDown) vy -= 1;
    if (this.cursors?.down.isDown || this.wasd?.s.isDown) vy += 1;

    if (vx !== 0 && vy !== 0) {
      // Normalize diagonal vector so diagonal movement has no speed advantage
      const inv = 1 / Math.SQRT2;
      vx *= inv;
      vy *= inv;
    }

    const speed = this.wasd?.shift.isDown || this.cursors?.shift?.isDown ? RUN_SPEED : WALK_SPEED;
    body.setVelocity(vx * speed, vy * speed);

    if (vx === 0 && vy === 0) {
      this.playIdle();
    } else {
      if (Math.abs(vx) > Math.abs(vy)) {
        this.facing = vx < 0 ? "left" : "right";
      } else {
        this.facing = vy < 0 ? "up" : "down";
      }
      const walkKey = `inspector-walk-${this.facing}`;
      if (this.sprite.anims.currentAnim?.key !== walkKey) {
        this.sprite.play(walkKey, true);
      }
    }

    // Clamp visually inside world safety bounds
    this.sprite.x = Phaser.Math.Clamp(this.sprite.x, 24, WORLD_WIDTH - 24);
    this.sprite.y = Phaser.Math.Clamp(this.sprite.y, 64, WORLD_HEIGHT - 16);
    this.sprite.setDepth(this.sprite.y);
  }

  private playIdle(): void {
    if (this.sprite.anims.currentAnim?.key !== "inspector-idle") {
      this.sprite.play("inspector-idle", true);
    }
  }

  destroy(): void {
    this.sprite.destroy();
  }
}
