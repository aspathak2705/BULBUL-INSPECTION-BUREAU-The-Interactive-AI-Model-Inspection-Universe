import * as Phaser from "phaser";

/**
 * Registers Chief AI Inspector directional idle and walk animations.
 * Each sheet holds 4 crisp horizontal frames (48x56 px each).
 */
export function registerInspectorAnimations(scene: Phaser.Scene): void {
  const anims = scene.anims;

  const ensure = (
    key: string,
    textureKey: string,
    frameRate: number,
    frames: number[] = [0, 1, 2, 3]
  ) => {
    if (anims.exists(key)) return;
    anims.create({
      key,
      frames: anims.generateFrameNumbers(textureKey, { frames }),
      frameRate,
      repeat: -1,
    });
  };

  ensure("inspector-idle", "inspector_idle", 4, [0, 1, 2, 3]);
  ensure("inspector-walk-down", "inspector_walk_down", 8, [0, 1, 2, 3]);
  ensure("inspector-walk-left", "inspector_walk_left", 8, [0, 1, 2, 3]);
  ensure("inspector-walk-right", "inspector_walk_right", 8, [0, 1, 2, 3]);
  ensure("inspector-walk-up", "inspector_walk_up", 8, [0, 1, 2, 3]);
}
