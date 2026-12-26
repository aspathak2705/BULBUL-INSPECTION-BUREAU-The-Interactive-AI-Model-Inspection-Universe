/**
 * Connected top-down Bureau floorplan on a 32x32 logical placement grid.
 * World size: 40 x 26 tiles (1280 x 832 px).
 *
 * Layout:
 *   North wing (y=2..9):  Bulbul Breaker | EmotionOS | Prosody Studio
 *   Divider wall (y=10):  Wide 2-tile doorways into each room
 *   Main corridor (y=11..13): Connects all three rooms & Reception atrium
 *   Atrium arch wall (y=14): Wide 6-tile central archway to Reception
 *   South wing (y=15..24): Grand Reception, Waiting Lounge, Records Desk, Entrance
 */

export const TILE_SIZE = 32;
export const MAP_COLS = 66;
export const MAP_ROWS = 36;
export const WORLD_WIDTH = MAP_COLS * TILE_SIZE;
export const WORLD_HEIGHT = MAP_ROWS * TILE_SIZE;

export const PLAYER_SPAWN = {
  x: 19.5 * TILE_SIZE,
  y: 22.0 * TILE_SIZE,
};

export interface RoomZone {
  id: string;
  label: string;
  subtitle: string;
  tx: number;
  ty: number;
  tw: number;
  th: number;
  floorKey: string;
  signX?: number;
  signY?: number;
}

export interface PropPlacement {
  key: string;
  /** World pixel X (horizontal center) */
  x: number;
  /** World pixel Y (bottom anchor for depth sorting) */
  y: number;
  /** If true, placed flat behind player (e.g., wall decor) */
  isWallDecor?: boolean;
  /** Optional collision footprint relative to bottom-center anchor */
  collider?: {
    width: number;
    height: number;
    offsetY?: number;
  };
  /** Optional soft scale (keep near 1.0 to preserve crisp pixels) */
  scale?: number;
}

import {
  DEPARTMENT_IDS,
  type DepartmentId,
  type InteractionKind,
} from "@/game/world/departments";

export interface InteractablePoint {
  id: string;
  kind: InteractionKind;
  departmentId?: DepartmentId;
  label: string;
  roomLabel: string;
  description: string;
  x: number;
  y: number;
  radius: number;
  beaconColor?: number;
}

export const ROOM_ZONES: RoomZone[] = [
  {
    id: "bulbul_breaker",
    label: "Bulbul Breaker",
    subtitle: "Adversarial Edge-Case Voice Testing",
    tx: 1,
    ty: 2,
    tw: 12,
    th: 8,
    floorKey: "floor_wood_light",
    signX: 7 * TILE_SIZE,
    signY: 10.5 * TILE_SIZE,
  },
  {
    id: "emotion_os",
    label: "EmotionOS",
    subtitle: "Emotional Expression Inspection",
    tx: 14,
    ty: 2,
    tw: 12,
    th: 8,
    floorKey: "floor_tatami",
    signX: 20 * TILE_SIZE,
    signY: 10.5 * TILE_SIZE,
  },
  {
    id: "prosody_studio",
    label: "Prosody Studio",
    subtitle: "Pace, Rhythm & Acoustic Inspection",
    tx: 27,
    ty: 2,
    tw: 12,
    th: 8,
    floorKey: "floor_wood_dark",
    signX: 33 * TILE_SIZE,
    signY: 10.5 * TILE_SIZE,
  },
  {
    id: "corridor",
    label: "Main Corridor",
    subtitle: "Connects Reception to Inspection Rooms",
    tx: 1,
    ty: 11,
    tw: 38,
    th: 3,
    floorKey: "floor_wood_warm",
  },
  {
    id: "reception",
    label: "Reception & Atrium",
    subtitle: "Chief AI Inspector Arrival Hall",
    tx: 1,
    ty: 15,
    tw: 38,
    th: 10,
    floorKey: "floor_wood_warm",
  },
  {
    id: "document_intelligence",
    label: "Document Intelligence",
    subtitle: "Sarvam Vision · Document AI Archive & Intake",
    tx: 40,
    ty: 2,
    tw: 13,
    th: 15,
    floorKey: "floor_cream_tile",
    signX: 46.5 * TILE_SIZE,
    signY: 10.5 * TILE_SIZE,
  },
  {
    id: "dictate_division",
    label: "Dictate Division",
    subtitle: "Sarvam Dictate · Clean Transcription & Comparison",
    tx: 40,
    ty: 18,
    tw: 13,
    th: 7,
    floorKey: "floor_wood_light",
    signX: 46.5 * TILE_SIZE,
    signY: 18.6 * TILE_SIZE,
  },
  {
    id: "token_factory_lab",
    label: "Token Factory Lab",
    subtitle: "Open-Weight Models vs Sarvam 105B Benchmarks",
    tx: 54,
    ty: 2,
    tw: 11,
    th: 15,
    floorKey: "floor_wood_dark",
    signX: 59.5 * TILE_SIZE,
    signY: 10.5 * TILE_SIZE,
  },
  {
    id: "content_studio",
    label: "Content Studio",
    subtitle: "Sarvam Dubbing · Multilingual Evidence Dubbing",
    tx: 54,
    ty: 18,
    tw: 11,
    th: 7,
    floorKey: "floor_tatami_framed",
    signX: 59.5 * TILE_SIZE,
    signY: 18.6 * TILE_SIZE,
  },
  {
    id: "sakura_courtyard",
    label: "Sakura Courtyard",
    subtitle: "Outer Shrine Garden & Grand Entrance",
    tx: 1,
    ty: 26,
    tw: 38,
    th: 9,
    floorKey: "courtyard_grass",
    signX: 19.5 * TILE_SIZE,
    signY: 26.8 * TILE_SIZE,
  },
  {
    id: "central_authority",
    label: "Central Operations",
    subtitle: "Central Inspection Authority · Dossiers & Verdicts",
    tx: 40,
    ty: 26,
    tw: 25,
    th: 9,
    floorKey: "floor_wood_dark",
    signX: 52.0 * TILE_SIZE,
    signY: 26.8 * TILE_SIZE,
  },
];

/** Check whether tile (tx, ty) is a solid wall tile. */
export function isWallTile(tx: number, ty: number): boolean {
  // Outer perimeter
  if (tx === 0 || tx === MAP_COLS - 1 || ty === 0 || ty === 1 || ty === MAP_ROWS - 1) {
    return true;
  }

  // East wing separator wall at tx=39 (keeps original x:0..38 footprint intact)
  if (tx === 39) {
    const inEastCorridorDoor = ty >= 11 && ty <= 13;
    const inDictateDoor = ty >= 19 && ty <= 21;
    return !(inEastCorridorDoor || inDictateDoor);
  }

  // Separator wall at tx=53 between Document Intelligence/Token Factory Lab
  // and Dictate Division/Content Studio
  if (tx === 53) {
    const inLabDoor = ty >= 11 && ty <= 13;
    const inDubbingDoor = ty >= 19 && ty <= 21;
    return !(inLabDoor || inDubbingDoor);
  }

  // Solid divider south of Document Intelligence & Token Factory Lab
  if (tx >= 40 && ty === 17) {
    return true;
  }

  // Southern boundary between Reception (ty=24) and Sakura Courtyard (ty=26..34)
  // Open 4-tile grand entrance doorway at tx=18..21
  if (ty === 25) {
    if (tx >= 18 && tx <= 21) return false;
    return true;
  }

  // Separator wall at tx=39 between Sakura Courtyard and Central Operations
  // Open 3-tile doorway at ty=29..31
  if (tx === 39 && ty >= 26) {
    const inAuthorityDoor = ty >= 29 && ty <= 31;
    return !inAuthorityDoor;
  }

  // Interior vertical dividers between the 3 north inspection rooms
  if ((tx === 13 || tx === 26) && ty >= 2 && ty <= 10) {
    return true;
  }

  // North room south divider wall (y = 10) with 2-tile wide doorways (original wing only)
  if (ty === 10 && tx < 39) {
    const inBreakerDoor = tx === 6 || tx === 7;
    const inEmotionDoor = tx === 19 || tx === 20;
    const inProsodyDoor = tx === 32 || tx === 33;
    return !(inBreakerDoor || inEmotionDoor || inProsodyDoor);
  }

  // Corridor -> Reception grand archway wall (y = 14) with 6-tile central opening (original wing only)
  if (ty === 14 && tx < 39) {
    const inMainArch = tx >= 17 && tx <= 22;
    const inWestPassage = tx === 6 || tx === 7;
    const inEastPassage = tx === 32 || tx === 33;
    return !(inMainArch || inWestPassage || inEastPassage);
  }

  return false;
}

/** Pick appropriate wall texture for visual variation along walls. */
export function getWallTileKey(tx: number, ty: number): string {
  if (ty === 0) return "wall_wood_top";
  if (ty === 1) {
    if (tx === 6 || tx === 7 || tx === 19 || tx === 20 || tx === 32 || tx === 33) {
      return "wall_shoji_window";
    }
    if (tx === 13 || tx === 26 || tx === 1 || tx === 38) {
      return "wall_lantern_pillar";
    }
    return "wall_plaster";
  }
  if (ty === 10 || ty === 14) {
    if (tx === 13 || tx === 26) return "wall_lantern_pillar";
    return "wall_wood_panel";
  }
  if (ty === 25 && tx < 39) return "courtyard_roof_trim";
  if (ty === MAP_ROWS - 1) return "wall_stone_base";
  return "wall_dark_panel";
}

export const PROP_PLACEMENTS: PropPlacement[] = [
  // ---- NORTH OUTER WALL DECOR (flat background layer) ----
  { key: "win_shoji_wide", x: 6.5 * 32, y: 60, isWallDecor: true },
  { key: "win_shoji_wide", x: 19.5 * 32, y: 60, isWallDecor: true },
  { key: "win_shoji_wide", x: 32.5 * 32, y: 60, isWallDecor: true },
  { key: "sconce_lantern", x: 2.5 * 32, y: 56, isWallDecor: true },
  { key: "sconce_lantern", x: 11.5 * 32, y: 56, isWallDecor: true },
  { key: "sconce_lantern", x: 15.5 * 32, y: 56, isWallDecor: true },
  { key: "sconce_lantern", x: 24.5 * 32, y: 56, isWallDecor: true },
  { key: "sconce_lantern", x: 28.5 * 32, y: 56, isWallDecor: true },
  { key: "sconce_lantern", x: 37.5 * 32, y: 56, isWallDecor: true },

  // ---- BULBUL BREAKER ROOM (x: 1..12, y: 2..9) ----
  { key: "whiteboard", x: 3.5 * 32, y: 62, isWallDecor: true },
  { key: "clock_wall", x: 10.2 * 32, y: 54, isWallDecor: true },
  {
    key: "desk_triple_breaker",
    x: 6.5 * 32,
    y: 5.0 * 32,
    collider: { width: 78, height: 24, offsetY: -6 },
  },
  {
    key: "server_tower",
    x: 2.4 * 32,
    y: 4.0 * 32,
    collider: { width: 28, height: 20, offsetY: -4 },
  },
  {
    key: "server_tower",
    x: 3.6 * 32,
    y: 4.0 * 32,
    collider: { width: 28, height: 20, offsetY: -4 },
  },
  {
    key: "filing_dark",
    x: 11.4 * 32,
    y: 4.2 * 32,
    collider: { width: 30, height: 20, offsetY: -4 },
  },
  {
    key: "desk_dual",
    x: 3.2 * 32,
    y: 8.2 * 32,
    collider: { width: 68, height: 22, offsetY: -6 },
  },
  {
    key: "plant_bamboo",
    x: 11.5 * 32,
    y: 8.8 * 32,
    collider: { width: 22, height: 14, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 5.0 * 32,
    y: 9.4 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },

  // ---- EMOTION OS ROOM (x: 14..25, y: 2..9) ----
  { key: "scroll_sakura", x: 16.5 * 32, y: 60, isWallDecor: true },
  { key: "bureau_crest", x: 23.0 * 32, y: 54, isWallDecor: true },
  {
    key: "desk_emotion",
    x: 20.0 * 32,
    y: 5.1 * 32,
    collider: { width: 76, height: 24, offsetY: -6 },
  },
  {
    key: "headphones",
    x: 20.0 * 32,
    y: 4.2 * 32,
  },
  {
    key: "sofa_pink",
    x: 16.5 * 32,
    y: 7.7 * 32,
    collider: { width: 56, height: 20, offsetY: -6 },
  },
  {
    key: "coffee_table",
    x: 16.5 * 32,
    y: 8.8 * 32,
    collider: { width: 38, height: 14, offsetY: -4 },
  },
  {
    key: "plant_bonsai",
    x: 24.4 * 32,
    y: 4.5 * 32,
    collider: { width: 28, height: 14, offsetY: -4 },
  },
  {
    key: "plant_sakura_pot",
    x: 24.2 * 32,
    y: 8.8 * 32,
    collider: { width: 24, height: 14, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 18.0 * 32,
    y: 9.4 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },

  // ---- PROSODY STUDIO ROOM (x: 27..38, y: 2..9) ----
  { key: "noticeboard", x: 29.8 * 32, y: 58, isWallDecor: true },
  { key: "whiteboard", x: 35.8 * 32, y: 62, isWallDecor: true },
  {
    key: "desk_prosody",
    x: 33.0 * 32,
    y: 5.0 * 32,
    collider: { width: 70, height: 24, offsetY: -6 },
  },
  {
    key: "microphone",
    x: 31.2 * 32,
    y: 4.8 * 32,
    collider: { width: 16, height: 12, offsetY: -3 },
  },
  {
    key: "speaker",
    x: 28.4 * 32,
    y: 4.3 * 32,
    collider: { width: 20, height: 14, offsetY: -4 },
  },
  {
    key: "speaker",
    x: 37.2 * 32,
    y: 4.3 * 32,
    collider: { width: 20, height: 14, offsetY: -4 },
  },
  {
    key: "bookshelf_tall",
    x: 28.8 * 32,
    y: 8.5 * 32,
    collider: { width: 42, height: 18, offsetY: -5 },
  },
  {
    key: "plant_monstera",
    x: 37.2 * 32,
    y: 8.8 * 32,
    collider: { width: 26, height: 14, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 31.0 * 32,
    y: 9.4 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },

  // ---- MAIN CORRIDOR DECOR (y: 11..13) ----
  { key: "noticeboard", x: 10.2 * 32, y: 10.9 * 32, isWallDecor: true },
  { key: "scroll_sakura", x: 23.8 * 32, y: 11.0 * 32, isWallDecor: true },
  { key: "bureau_crest", x: 29.0 * 32, y: 10.8 * 32, isWallDecor: true },
  {
    key: "plant_pothos",
    x: 2.0 * 32,
    y: 12.2 * 32,
    collider: { width: 22, height: 12, offsetY: -4 },
  },
  {
    key: "plant_pothos",
    x: 37.8 * 32,
    y: 12.2 * 32,
    collider: { width: 22, height: 12, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 13.5 * 32,
    y: 11.8 * 32,
    collider: { width: 18, height: 10, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 26.5 * 32,
    y: 11.8 * 32,
    collider: { width: 18, height: 10, offsetY: -4 },
  },

  // ---- RECEPTION & ATRIUM (y: 15..24) ----
  // Central Reception Desk
  {
    key: "reception_desk",
    x: 19.8 * 32,
    y: 18.6 * 32,
    collider: { width: 96, height: 26, offsetY: -6 },
  },
  {
    key: "sakura_vase",
    x: 16.2 * 32,
    y: 17.8 * 32,
    collider: { width: 24, height: 14, offsetY: -4 },
  },
  {
    key: "sakura_vase",
    x: 23.4 * 32,
    y: 17.8 * 32,
    collider: { width: 24, height: 14, offsetY: -4 },
  },
  {
    key: "info_kiosk",
    x: 15.2 * 32,
    y: 22.4 * 32,
    collider: { width: 30, height: 16, offsetY: -4 },
  },
  {
    key: "umbrella_stand",
    x: 23.8 * 32,
    y: 23.0 * 32,
    collider: { width: 22, height: 12, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 16.4 * 32,
    y: 23.6 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 22.6 * 32,
    y: 23.6 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },

  // West Waiting Lounge
  {
    key: "sofa_brown",
    x: 6.2 * 32,
    y: 18.4 * 32,
    collider: { width: 70, height: 22, offsetY: -6 },
  },
  {
    key: "coffee_table",
    x: 6.2 * 32,
    y: 20.0 * 32,
    collider: { width: 38, height: 14, offsetY: -4 },
  },
  {
    key: "bench_wood",
    x: 6.2 * 32,
    y: 22.8 * 32,
    collider: { width: 58, height: 18, offsetY: -5 },
  },
  {
    key: "brochure_rack",
    x: 11.4 * 32,
    y: 17.6 * 32,
    collider: { width: 30, height: 16, offsetY: -4 },
  },
  {
    key: "plant_garden_tray",
    x: 2.8 * 32,
    y: 22.8 * 32,
    collider: { width: 42, height: 18, offsetY: -4 },
  },
  {
    key: "plant_bamboo",
    x: 2.2 * 32,
    y: 17.0 * 32,
    collider: { width: 22, height: 14, offsetY: -4 },
  },
  // Bureau cream cat mascot welcoming visitors beside Reception
  {
    key: "mascot_cat",
    x: 16.0 * 32,
    y: 19.6 * 32,
  },
  // Ambient non-blocking Bureau staff (populated wings)
  {
    key: "npc_security",
    x: 14.2 * 32,
    y: 23.2 * 32,
  },
  {
    key: "npc_librarian",
    x: 42.2 * 32,
    y: 8.6 * 32,
  },
  {
    key: "npc_it_staff",
    x: 56.2 * 32,
    y: 15.2 * 32,
  },
  {
    key: "npc_intern",
    x: 16.0 * 32,
    y: 8.8 * 32,
  },

  // East Records & Director Desk Corner
  {
    key: "desk_director",
    x: 32.8 * 32,
    y: 18.8 * 32,
    collider: { width: 84, height: 26, offsetY: -6 },
  },
  {
    key: "bookshelf_sakura",
    x: 28.4 * 32,
    y: 17.5 * 32,
    collider: { width: 42, height: 18, offsetY: -5 },
  },
  {
    key: "bookshelf_tall",
    x: 37.0 * 32,
    y: 17.5 * 32,
    collider: { width: 42, height: 18, offsetY: -5 },
  },
  {
    key: "cabinet_low",
    x: 32.8 * 32,
    y: 22.8 * 32,
    collider: { width: 48, height: 18, offsetY: -5 },
  },
  {
    key: "filing_dark",
    x: 28.0 * 32,
    y: 22.8 * 32,
    collider: { width: 28, height: 18, offsetY: -4 },
  },
  {
    key: "plant_monstera",
    x: 37.2 * 32,
    y: 23.0 * 32,
    collider: { width: 26, height: 14, offsetY: -4 },
  },

  // ---- DOCUMENT INTELLIGENCE DIVISION (tx: 40..52, ty: 2..17) ----
  { key: "win_shoji_wide", x: 46.5 * 32, y: 60, isWallDecor: true },
  { key: "sconce_lantern", x: 41.5 * 32, y: 56, isWallDecor: true },
  { key: "sconce_lantern", x: 51.5 * 32, y: 56, isWallDecor: true },
  { key: "scroll_sakura", x: 43.2 * 32, y: 60, isWallDecor: true },
  { key: "bureau_crest", x: 49.8 * 32, y: 54, isWallDecor: true },
  {
    key: "desk_director",
    x: 46.5 * 32,
    y: 6.0 * 32,
    collider: { width: 84, height: 26, offsetY: -6 },
  },
  {
    key: "bookshelf_tall",
    x: 42.0 * 32,
    y: 4.5 * 32,
    collider: { width: 42, height: 18, offsetY: -5 },
  },
  {
    key: "bookshelf_sakura",
    x: 51.0 * 32,
    y: 4.5 * 32,
    collider: { width: 42, height: 18, offsetY: -5 },
  },
  {
    key: "filing_dark",
    x: 42.0 * 32,
    y: 16.2 * 32,
    collider: { width: 28, height: 18, offsetY: -4 },
  },
  {
    key: "cabinet_low",
    x: 46.5 * 32,
    y: 16.2 * 32,
    collider: { width: 48, height: 18, offsetY: -5 },
  },
  {
    key: "plant_bonsai",
    x: 51.0 * 32,
    y: 16.2 * 32,
    collider: { width: 28, height: 14, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 41.2 * 32,
    y: 10.6 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 41.2 * 32,
    y: 14.0 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },

  // ---- DICTATE DIVISION (tx: 40..52, ty: 18..24) ----
  {
    key: "desk_prosody",
    x: 46.2 * 32,
    y: 21.0 * 32,
    collider: { width: 70, height: 24, offsetY: -6 },
  },
  {
    key: "microphone",
    x: 44.5 * 32,
    y: 20.8 * 32,
    collider: { width: 16, height: 12, offsetY: -3 },
  },
  {
    key: "speaker",
    x: 42.0 * 32,
    y: 23.4 * 32,
    collider: { width: 20, height: 14, offsetY: -4 },
  },
  {
    key: "headphones",
    x: 46.2 * 32,
    y: 20.1 * 32,
  },
  {
    key: "plant_bamboo",
    x: 51.4 * 32,
    y: 23.4 * 32,
    collider: { width: 22, height: 14, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 41.2 * 32,
    y: 19.0 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },

  // ---- TOKEN FACTORY LABORATORY (tx: 54..64, ty: 2..16) ----
  { key: "win_shoji_wide", x: 59.5 * 32, y: 60, isWallDecor: true },
  { key: "whiteboard", x: 56.2 * 32, y: 62, isWallDecor: true },
  { key: "clock_wall", x: 63.0 * 32, y: 54, isWallDecor: true },
  {
    key: "desk_triple_breaker",
    x: 59.2 * 32,
    y: 5.9 * 32,
    collider: { width: 78, height: 24, offsetY: -6 },
  },
  {
    key: "server_tower",
    x: 55.4 * 32,
    y: 4.5 * 32,
    collider: { width: 28, height: 20, offsetY: -4 },
  },
  {
    key: "server_tower",
    x: 56.5 * 32,
    y: 4.5 * 32,
    collider: { width: 28, height: 20, offsetY: -4 },
  },
  {
    key: "server_tower",
    x: 63.4 * 32,
    y: 4.5 * 32,
    collider: { width: 28, height: 20, offsetY: -4 },
  },
  {
    key: "desk_dual",
    x: 59.2 * 32,
    y: 15.6 * 32,
    collider: { width: 68, height: 22, offsetY: -6 },
  },
  {
    key: "plant_bamboo",
    x: 63.4 * 32,
    y: 15.6 * 32,
    collider: { width: 22, height: 14, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 55.2 * 32,
    y: 10.6 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 55.2 * 32,
    y: 14.0 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },

  // ---- CONTENT STUDIO / DUBBING (tx: 54..64, ty: 18..24) ----
  { key: "whiteboard", x: 56.5 * 32, y: 18 * 32 + 12, isWallDecor: true },
  {
    key: "desk_triple_breaker",
    x: 59.0 * 32,
    y: 21.0 * 32,
    collider: { width: 78, height: 24, offsetY: -6 },
  },
  {
    key: "server_tower",
    x: 63.4 * 32,
    y: 19.8 * 32,
    collider: { width: 28, height: 20, offsetY: -4 },
  },
  {
    key: "plant_bamboo",
    x: 63.4 * 32,
    y: 23.6 * 32,
    collider: { width: 22, height: 14, offsetY: -4 },
  },
  {
    key: "floor_lantern",
    x: 55.2 * 32,
    y: 23.2 * 32,
    collider: { width: 18, height: 12, offsetY: -4 },
  },

  // ---- SAKURA COURTYARD ENTRANCE (tx: 1..38, ty: 26..34) ----
  { key: "courtyard_sakura_tree", x: 13.5 * 32, y: 29.8 * 32, collider: { width: 32, height: 18, offsetY: -6 } },
  { key: "courtyard_sakura_tree", x: 25.5 * 32, y: 29.8 * 32, collider: { width: 32, height: 18, offsetY: -6 } },
  { key: "courtyard_sakura_tree", x: 5.5 * 32, y: 31.8 * 32, collider: { width: 32, height: 18, offsetY: -6 } },
  { key: "courtyard_sakura_tree", x: 33.5 * 32, y: 31.8 * 32, collider: { width: 32, height: 18, offsetY: -6 } },
  { key: "courtyard_bush", x: 15.6 * 32, y: 32.8 * 32, collider: { width: 28, height: 14, offsetY: -4 } },
  { key: "courtyard_bush", x: 23.4 * 32, y: 32.8 * 32, collider: { width: 28, height: 14, offsetY: -4 } },
  { key: "courtyard_bush", x: 10.5 * 32, y: 28.0 * 32, collider: { width: 28, height: 14, offsetY: -4 } },
  { key: "courtyard_bush", x: 28.5 * 32, y: 28.0 * 32, collider: { width: 28, height: 14, offsetY: -4 } },
  { key: "floor_lantern", x: 17.0 * 32, y: 27.6 * 32, collider: { width: 18, height: 12, offsetY: -4 } },
  { key: "floor_lantern", x: 22.0 * 32, y: 27.6 * 32, collider: { width: 18, height: 12, offsetY: -4 } },
  { key: "floor_lantern", x: 17.0 * 32, y: 31.8 * 32, collider: { width: 18, height: 12, offsetY: -4 } },
  { key: "floor_lantern", x: 22.0 * 32, y: 31.8 * 32, collider: { width: 18, height: 12, offsetY: -4 } },

  // ---- CENTRAL OPERATIONS / CENTRAL INSPECTION AUTHORITY (tx: 40..64, ty: 26..34) ----
  { key: "desk_director", x: 52.0 * 32, y: 29.8 * 32, collider: { width: 84, height: 26, offsetY: -6 } },
  { key: "desk_dual", x: 46.0 * 32, y: 31.8 * 32, collider: { width: 68, height: 22, offsetY: -6 } },
  { key: "desk_dual", x: 58.0 * 32, y: 31.8 * 32, collider: { width: 68, height: 22, offsetY: -6 } },
  { key: "filing_dark", x: 42.2 * 32, y: 28.0 * 32, collider: { width: 28, height: 18, offsetY: -4 } },
  { key: "filing_dark", x: 43.6 * 32, y: 28.0 * 32, collider: { width: 28, height: 18, offsetY: -4 } },
  { key: "bookshelf_tall", x: 60.8 * 32, y: 28.0 * 32, collider: { width: 42, height: 18, offsetY: -4 } },
  { key: "server_tower", x: 63.0 * 32, y: 28.0 * 32, collider: { width: 28, height: 20, offsetY: -4 } },
  { key: "plant_bamboo", x: 63.2 * 32, y: 33.4 * 32, collider: { width: 22, height: 14, offsetY: -4 } },
  { key: "floor_lantern", x: 41.2 * 32, y: 33.2 * 32, collider: { width: 18, height: 12, offsetY: -4 } },
  { key: "floor_lantern", x: 52.0 * 32, y: 33.4 * 32, collider: { width: 18, height: 12, offsetY: -4 } },
];

export const INTERACTABLE_POINTS: InteractablePoint[] = [
  {
    id: "reception_desk",
    kind: "reception",
    label: "Reception Desk",
    roomLabel: "Reception & Atrium",
    description:
      "Welcome, Chief AI Inspector. Proceed north through the corridor to inspect Bulbul Breaker, EmotionOS, and Prosody Studio.",
    x: 19.8 * 32,
    y: 18.9 * 32,
    radius: 72,
    beaconColor: 0xc99a4b,
  },
  {
    id: "bulbul_breaker_terminal",
    kind: "department",
    departmentId: DEPARTMENT_IDS.BULBUL_BREAKER,
    label: "Bulbul Breaker Terminal",
    roomLabel: "Bulbul Breaker",
    description:
      "Adversarial & edge-case voice testing station.",
    x: 6.5 * 32,
    y: 5.2 * 32,
    radius: 72,
    beaconColor: 0xc4543f,
  },
  {
    id: "emotion_os_terminal",
    kind: "department",
    departmentId: DEPARTMENT_IDS.EMOTION_OS,
    label: "EmotionOS Booth",
    roomLabel: "EmotionOS",
    description:
      "Emotional expression listening booth.",
    x: 20.0 * 32,
    y: 5.2 * 32,
    radius: 72,
    beaconColor: 0xd67c9c,
  },
  {
    id: "prosody_studio_terminal",
    kind: "department",
    departmentId: DEPARTMENT_IDS.PROSODY_STUDIO,
    label: "Prosody Studio Console",
    roomLabel: "Prosody Studio",
    description:
      "Pace, pitch, loudness, and pause inspection console.",
    x: 33.0 * 32,
    y: 5.2 * 32,
    radius: 72,
    beaconColor: 0x5ca4a9,
  },
  {
    id: "document_intelligence_terminal",
    kind: "department",
    departmentId: DEPARTMENT_IDS.DOCUMENT_INTELLIGENCE,
    label: "Document AI Scanner",
    roomLabel: "Document Intelligence",
    description:
      "Upload PDF, PNG, or JPEG documents for Sarvam Vision extraction.",
    x: 46.5 * 32,
    y: 6.2 * 32,
    radius: 76,
    beaconColor: 0xb8860b,
  },
  {
    id: "dictate_division_terminal",
    kind: "department",
    departmentId: DEPARTMENT_IDS.DICTATE_DIVISION,
    label: "Dictate Console",
    roomLabel: "Dictate Division",
    description:
      "Transcribe Bulbul audio or uploaded clips with Sarvam Dictate and compare with Saaras V4.",
    x: 46.2 * 32,
    y: 21.2 * 32,
    radius: 76,
    beaconColor: 0x3b8ea5,
  },
  {
    id: "token_factory_lab_terminal",
    kind: "department",
    departmentId: DEPARTMENT_IDS.TOKEN_FACTORY_LAB,
    label: "Token Factory Lab",
    roomLabel: "Token Factory Lab",
    description:
      "Benchmark serverless open-weight Token Factory models against Sarvam 105B.",
    x: 59.2 * 32,
    y: 6.2 * 32,
    radius: 78,
    beaconColor: 0x8b7ae0,
  },
  {
    id: "content_studio_terminal",
    kind: "department",
    departmentId: DEPARTMENT_IDS.CONTENT_STUDIO,
    label: "Dubbing Studio Console",
    roomLabel: "Content Studio",
    description:
      "Dub saved Bureau audio evidence into Indian languages with Sarvam Content Studio.",
    x: 59.0 * 32,
    y: 21.4 * 32,
    radius: 78,
    beaconColor: 0xd97706,
  },
  {
    id: "central_authority_terminal",
    kind: "department",
    departmentId: DEPARTMENT_IDS.CENTRAL_AUTHORITY,
    label: "Central Authority Desk",
    roomLabel: "Central Operations",
    description:
      "Consolidate case evidence, inspect deterministic verdicts, and export PDF dossiers.",
    x: 52.0 * 32,
    y: 30.2 * 32,
    radius: 86,
    beaconColor: 0xe6b85c,
  },
];

export function getRoomAtWorldPos(x: number, y: number): RoomZone | null {
  const tx = Math.floor(x / TILE_SIZE);
  const ty = Math.floor(y / TILE_SIZE);
  for (const room of ROOM_ZONES) {
    if (tx >= room.tx && tx < room.tx + room.tw && ty >= room.ty && ty < room.ty + room.th) {
      return room;
    }
  }
  return null;
}
