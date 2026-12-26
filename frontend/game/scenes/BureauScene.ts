import * as Phaser from "phaser";
import type { BureauEventBridge } from "@/game/events/bureauBridge";
import { registerInspectorAnimations } from "@/game/player/animationRegistry";
import { PlayerController } from "@/game/player/PlayerController";
import {
  InteractionSystem,
  type InteractionEvent,
} from "@/game/systems/InteractionSystem";
import {
  CHARACTER_SHEETS,
  PROP_IMAGES,
  TILE_IMAGES,
} from "@/game/world/assetManifest";
import { NPC_PLACEMENTS } from "@/game/world/departments";
import {
  getRoomAtWorldPos,
  getWallTileKey,
  INTERACTABLE_POINTS,
  isWallTile,
  MAP_COLS,
  MAP_ROWS,
  PLAYER_SPAWN,
  PROP_PLACEMENTS,
  ROOM_ZONES,
  TILE_SIZE,
  WORLD_HEIGHT,
  WORLD_WIDTH,
} from "@/game/world/bureauLayout";

export interface BureauHudSnapshot {
  roomLabel: string;
  roomSubtitle: string;
  playerX: number;
  playerY: number;
  nearbyLabel: string | null;
}

export interface BureauSceneInitData {
  bridge?: BureauEventBridge;
  isLocked?: () => boolean;
}

/**
 * Playable Japanese-inspired top-down pixel-art Bureau world.
 * Connects Reception, Main Corridor, Bulbul Breaker, EmotionOS, and Prosody Studio.
 */
export class BureauScene extends Phaser.Scene {
  private player?: PlayerController;
  private interactions?: InteractionSystem;
  private walls?: Phaser.Physics.Arcade.StaticGroup;
  private propColliders?: Phaser.Physics.Arcade.StaticGroup;
  private lanternGlows: Phaser.GameObjects.Rectangle[] = [];
  private terminalBeacons: Phaser.GameObjects.Arc[] = [];
  private beaconByDept: Map<string, Phaser.GameObjects.Arc> = new Map();
  private unsubDeptStatus?: () => void;
  private reducedMotion = false;
  private pulseTime = 0;
  private lastHudEmit = 0;
  private initData: BureauSceneInitData = {};

  constructor() {
    super({ key: "BureauScene" });
  }

  init(data?: BureauSceneInitData): void {
    this.initData = data || {};
  }

  preload(): void {
    for (const sheet of CHARACTER_SHEETS) {
      if (!this.textures.exists(sheet.key)) {
        this.load.spritesheet(sheet.key, sheet.url, {
          frameWidth: sheet.frameWidth,
          frameHeight: sheet.frameHeight,
        });
      }
    }
    for (const img of TILE_IMAGES) {
      if (!this.textures.exists(img.key)) {
        this.load.image(img.key, img.url);
      }
    }
    for (const prop of PROP_IMAGES) {
      if (!this.textures.exists(prop.key)) {
        this.load.image(prop.key, prop.url);
      }
    }
  }

  create(): void {
    this.reducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    this.physics.world.setBounds(0, 0, WORLD_WIDTH, WORLD_HEIGHT);

    this.buildFloors();
    this.buildWalls();
    this.buildRoomLabelsAndLighting();
    this.buildProps();
    this.buildNpcsAndBeacons();

    registerInspectorAnimations(this);
    this.player = new PlayerController(this, PLAYER_SPAWN.x, PLAYER_SPAWN.y);

    if (this.walls) {
      this.physics.add.collider(this.player.sprite, this.walls);
    }
    if (this.propColliders) {
      this.physics.add.collider(this.player.sprite, this.propColliders);
    }

    this.interactions = new InteractionSystem(
      this,
      INTERACTABLE_POINTS,
      (ev: InteractionEvent) => {
        this.initData.bridge?.emit("interaction:open", { point: ev.point });
      }
    );

    // Stable rounded camera follow within world bounds
    const cam = this.cameras.main;
    cam.setBounds(0, 0, WORLD_WIDTH, WORLD_HEIGHT);
    cam.setZoom(1.8);
    cam.startFollow(this.player.sprite, true, 0.14, 0.14);
    cam.roundPixels = true;

    this.unsubDeptStatus = this.initData.bridge?.on("dept:status", (statuses) => {
      for (const [deptId, st] of Object.entries(statuses)) {
        const ring = this.beaconByDept.get(deptId);
        if (!ring) continue;
        const color =
          st === "completed"
            ? 0x6d8c5d // moss green
            : st === "failed"
              ? 0xc4543f // vermilion red
              : st === "blocked"
                ? 0xc99a4b // antique brass
                : st === "in_progress"
                  ? 0x5ca4a9 // calm teal
                  : null;
        if (color !== null) {
          ring.setFillStyle(color, 0.28);
          ring.setStrokeStyle(2, color, 0.92);
        }
      }
    });

    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      this.unsubDeptStatus?.();
      this.unsubDeptStatus = undefined;
      this.interactions?.destroy();
      this.player?.destroy();
      this.lanternGlows = [];
      this.terminalBeacons = [];
      this.beaconByDept.clear();
    });

    this.emitHud(true);
  }

  update(_time: number, delta: number): void {
    const locked = this.initData.isLocked?.() ?? false;
    this.player?.update(locked);
    if (this.player) {
      this.interactions?.update(this.player.sprite.x, this.player.sprite.y, locked);
    }

    if (!this.reducedMotion && (this.lanternGlows.length > 0 || this.terminalBeacons.length > 0)) {
      this.pulseTime += delta * 0.0022;
      for (let i = 0; i < this.lanternGlows.length; i++) {
        this.lanternGlows[i].alpha =
          0.11 + Math.sin(this.pulseTime + i * 1.1) * 0.035;
      }
      for (let i = 0; i < this.terminalBeacons.length; i++) {
        this.terminalBeacons[i].alpha =
          0.35 + Math.sin(this.pulseTime * 1.6 + i) * 0.18;
      }
    }

    this.emitHud(false);
  }

  private buildFloors(): void {
    // Base warm wooden floor fill
    for (let ty = 0; ty < MAP_ROWS; ty++) {
      for (let tx = 0; tx < MAP_COLS; tx++) {
        this.add
          .image(tx * TILE_SIZE, ty * TILE_SIZE, "floor_wood_warm")
          .setOrigin(0, 0)
          .setDepth(-100);
      }
    }

    // Room-specific floor finishes
    for (const room of ROOM_ZONES) {
      for (let ty = room.ty; ty < room.ty + room.th; ty++) {
        for (let tx = room.tx; tx < room.tx + room.tw; tx++) {
          this.add
            .image(tx * TILE_SIZE, ty * TILE_SIZE, room.floorKey)
            .setOrigin(0, 0)
            .setDepth(-90);
        }
      }
    }

    // Main entrance stone vestibule mat (tx: 17..22, ty: 21..24)
    for (let ty = 21; ty <= 24; ty++) {
      for (let tx = 17; tx <= 22; tx++) {
        this.add
          .image(tx * TILE_SIZE, ty * TILE_SIZE, "floor_stone")
          .setOrigin(0, 0)
          .setDepth(-85);
      }
    }

    // Outdoor Sakura Courtyard stone walkway (tx: 18..21, ty: 25..34)
    for (let ty = 25; ty <= 34; ty++) {
      for (let tx = 18; tx <= 21; tx++) {
        this.add
          .image(tx * TILE_SIZE, ty * TILE_SIZE, "courtyard_stone")
          .setOrigin(0, 0)
          .setDepth(-84);
      }
    }

    // Tranquil twin koi ponds in the Sakura Courtyard
    for (let ty = 28; ty <= 31; ty++) {
      for (let tx = 2; tx <= 4; tx++) {
        this.add.image(tx * TILE_SIZE, ty * TILE_SIZE, "courtyard_pond").setOrigin(0, 0).setDepth(-84);
      }
      for (let tx = 35; tx <= 37; tx++) {
        this.add.image(tx * TILE_SIZE, ty * TILE_SIZE, "courtyard_pond").setOrigin(0, 0).setDepth(-84);
      }
    }

    // Framed tatami accent rug in front of Reception Desk
    for (let tx = 18; tx <= 21; tx++) {
      this.add
        .image(tx * TILE_SIZE, 19 * TILE_SIZE, "floor_tatami_framed")
        .setOrigin(0, 0)
        .setDepth(-82);
    }

    // Subtle cream tiles under central archway to guide navigation northward
    for (let ty = 11; ty <= 16; ty++) {
      for (let tx = 19; tx <= 20; tx++) {
        this.add
          .image(tx * TILE_SIZE, ty * TILE_SIZE, "floor_cream_tile")
          .setOrigin(0, 0)
          .setDepth(-84);
      }
    }

    // Sakura petal floor accents in EmotionOS
    this.add
      .image(15 * TILE_SIZE, 4 * TILE_SIZE, "floor_sakura_wood")
      .setOrigin(0, 0)
      .setDepth(-83);
    this.add
      .image(23 * TILE_SIZE, 6 * TILE_SIZE, "floor_sakura_wood")
      .setOrigin(0, 0)
      .setDepth(-83);

    // Warm daylight window patches along north rooms
    for (const wx of [6.5, 19.5, 32.5]) {
      this.add
        .rectangle(wx * TILE_SIZE, 2.75 * TILE_SIZE, 68, 52, 0xf2c97d, 0.1)
        .setDepth(-70);
    }
  }

  private buildWalls(): void {
    this.walls = this.physics.add.staticGroup();

    for (let ty = 0; ty < MAP_ROWS; ty++) {
      for (let tx = 0; tx < MAP_COLS; tx++) {
        if (!isWallTile(tx, ty)) continue;

        const key = getWallTileKey(tx, ty);
        const wallImg = this.walls.create(
          tx * TILE_SIZE + TILE_SIZE / 2,
          ty * TILE_SIZE + TILE_SIZE / 2,
          key
        ) as Phaser.Physics.Arcade.Image;
        wallImg.setDepth(ty * TILE_SIZE + 8);
        wallImg.refreshBody();
      }
    }
  }

  private buildRoomLabelsAndLighting(): void {
    // Wooden room plaques above doorways — always render above wall & prop layers
    for (const room of ROOM_ZONES) {
      if (room.signX === undefined || room.signY === undefined) continue;
      const plaqueWidth = Math.max(122, room.label.length * 7 + 20);
      const plaque = this.add
        .rectangle(room.signX, room.signY - 12, plaqueWidth, 18, 0x1a120d, 0.94)
        .setStrokeStyle(1, 0xc99a4b, 1)
        .setDepth(1500);
      void plaque;
      this.add
        .text(room.signX, room.signY - 12, room.label.toUpperCase(), {
          fontFamily: "monospace",
          fontSize: "9px",
          color: "#f9e6b3",
        })
        .setOrigin(0.5, 0.5)
        .setDepth(1501);
    }

    // Soft warm lantern glows near key doorways
    const lanternCoords = [
      [5.0, 9.2],
      [18.0, 9.2],
      [31.0, 9.2],
      [13.5, 11.6],
      [26.5, 11.6],
      [16.4, 23.4],
      [22.6, 23.4],
    ];
    for (const [lx, ly] of lanternCoords) {
      const glow = this.add
        .rectangle(lx * TILE_SIZE, ly * TILE_SIZE, 54, 54, 0xf2c97d, 0.12)
        .setDepth(-60);
      this.lanternGlows.push(glow);
    }
  }

  private buildProps(): void {
    this.propColliders = this.physics.add.staticGroup();

    for (const prop of PROP_PLACEMENTS) {
      const img = this.add.image(prop.x, prop.y, prop.key).setOrigin(0.5, 1.0);
      if (prop.scale) {
        img.setScale(prop.scale);
      }

      if (prop.isWallDecor) {
        img.setDepth(Math.max(10, prop.y - 2));
      } else {
        img.setDepth(prop.y);
      }

      if (prop.collider) {
        const offsetY = prop.collider.offsetY ?? 0;
        const zone = this.add.rectangle(
          prop.x,
          prop.y - prop.collider.height / 2 + offsetY,
          prop.collider.width,
          prop.collider.height
        );
        zone.setVisible(false);
        this.physics.add.existing(zone, true);
        this.propColliders.add(zone);
      }
    }
  }

  private buildNpcsAndBeacons(): void {
    // Non-blocking lightweight idle staff NPCs
    for (const npc of NPC_PLACEMENTS) {
      if (!this.anims.exists(npc.animKey)) {
        this.anims.create({
          key: npc.animKey,
          frames: this.anims.generateFrameNumbers(npc.textureKey, {
            frames: [0, 1, 2, 3],
          }),
          frameRate: 3,
          repeat: -1,
        });
      }
      const sprite = this.add
        .sprite(npc.x, npc.y, npc.textureKey, 0)
        .setOrigin(0.5, 1.0);
      sprite.setDepth(npc.y - 4);
      sprite.play(npc.animKey);
    }

    // Subtle colored terminal interaction markers on floor in front of terminals
    for (const pt of INTERACTABLE_POINTS) {
      const color = pt.beaconColor ?? 0xc99a4b;
      const ring = this.add
        .circle(pt.x, pt.y + 8, 12, color, 0.16)
        .setStrokeStyle(2, color, 0.65)
        .setDepth(-40);
      this.terminalBeacons.push(ring);
      if (pt.departmentId) {
        this.beaconByDept.set(pt.departmentId, ring);
      }
    }
  }

  private emitHud(force: boolean): void {
    if (!this.player || !this.initData.bridge) return;
    const now = performance.now();
    if (!force && now - this.lastHudEmit < 120) return;
    this.lastHudEmit = now;

    const room = getRoomAtWorldPos(this.player.sprite.x, this.player.sprite.y);
    this.initData.bridge.emit("hud:update", {
      roomLabel: room ? room.label : "Bureau",
      roomSubtitle: room ? room.subtitle : "Sarvam AI Inspection Bureau",
      playerX: Math.round(this.player.sprite.x),
      playerY: Math.round(this.player.sprite.y),
      nearbyLabel: this.interactions?.currentTarget?.label ?? null,
    });
  }
}
