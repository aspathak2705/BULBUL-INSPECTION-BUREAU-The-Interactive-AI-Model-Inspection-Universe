/**
 * Single source of truth mapping staged pixel-art assets under /assets/
 * to Phaser asset keys. Original files remain untouched in repo-root assests/.
 */

export interface SpriteSheetAsset {
  key: string;
  url: string;
  frameWidth: number;
  frameHeight: number;
}

export interface ImageAsset {
  key: string;
  url: string;
}

export const INSPECTOR_FRAME_WIDTH = 48;
export const INSPECTOR_FRAME_HEIGHT = 56;

export const CHARACTER_SHEETS: SpriteSheetAsset[] = [
  {
    key: "inspector_idle",
    url: "/assets/characters/chief_inspector_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "inspector_walk_down",
    url: "/assets/characters/chief_inspector_walk_down.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "inspector_walk_left",
    url: "/assets/characters/chief_inspector_walk_left.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "inspector_walk_right",
    url: "/assets/characters/chief_inspector_walk_right.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "inspector_walk_up",
    url: "/assets/characters/chief_inspector_walk_up.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_receptionist_idle",
    url: "/assets/characters/npc_receptionist_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_bulbul_head_idle",
    url: "/assets/characters/npc_bulbul_head_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_analyst_idle",
    url: "/assets/characters/npc_analyst_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_engineer_idle",
    url: "/assets/characters/npc_engineer_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_researcher_idle",
    url: "/assets/characters/npc_researcher_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_dictate_idle",
    url: "/assets/characters/npc_dictate_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_lab_scientist_idle",
    url: "/assets/characters/npc_lab_scientist_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_dubbing_idle",
    url: "/assets/characters/npc_dubbing_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
  {
    key: "npc_director_idle",
    url: "/assets/characters/npc_director_idle.png",
    frameWidth: INSPECTOR_FRAME_WIDTH,
    frameHeight: INSPECTOR_FRAME_HEIGHT,
  },
];

export const TILE_IMAGES: ImageAsset[] = [
  { key: "floor_wood_warm", url: "/assets/tiles/floor_wood_warm.png" },
  { key: "floor_wood_dark", url: "/assets/tiles/floor_wood_dark.png" },
  { key: "floor_wood_light", url: "/assets/tiles/floor_wood_light.png" },
  { key: "floor_tatami", url: "/assets/tiles/floor_tatami.png" },
  { key: "floor_tatami_framed", url: "/assets/tiles/floor_tatami_framed.png" },
  { key: "floor_wood_sun", url: "/assets/tiles/floor_wood_sun.png" },
  { key: "floor_stone", url: "/assets/tiles/floor_stone.png" },
  { key: "floor_cream_tile", url: "/assets/tiles/floor_cream_tile.png" },
  { key: "floor_sakura_wood", url: "/assets/tiles/floor_sakura_wood.png" },
  { key: "wall_wood_top", url: "/assets/tiles/wall_wood_top.png" },
  { key: "wall_plaster", url: "/assets/tiles/wall_plaster.png" },
  { key: "wall_wood_panel", url: "/assets/tiles/wall_wood_panel.png" },
  { key: "wall_dark_panel", url: "/assets/tiles/wall_dark_panel.png" },
  { key: "wall_shoji_window", url: "/assets/tiles/wall_shoji_window.png" },
  { key: "wall_slat", url: "/assets/tiles/wall_slat.png" },
  { key: "wall_emblem", url: "/assets/tiles/wall_emblem.png" },
  { key: "wall_stone_base", url: "/assets/tiles/wall_stone_base.png" },
  { key: "wall_lantern_pillar", url: "/assets/tiles/wall_lantern_pillar.png" },
  { key: "courtyard_grass", url: "/assets/tiles/courtyard_grass.png" },
  { key: "courtyard_stone", url: "/assets/tiles/courtyard_stone.png" },
  { key: "courtyard_pond", url: "/assets/tiles/courtyard_pond.png" },
  { key: "courtyard_roof_trim", url: "/assets/tiles/courtyard_roof_trim.png" },
];

export const PROP_IMAGES: ImageAsset[] = [
  { key: "reception_desk", url: "/assets/props/reception_desk.png" },
  { key: "coffee_table", url: "/assets/props/coffee_table.png" },
  { key: "sakura_vase", url: "/assets/props/sakura_vase.png" },
  { key: "brochure_rack", url: "/assets/props/brochure_rack.png" },
  { key: "info_kiosk", url: "/assets/props/info_kiosk.png" },
  { key: "umbrella_stand", url: "/assets/props/umbrella_stand.png" },
  { key: "floor_lantern", url: "/assets/props/floor_lantern.png" },
  { key: "desk_director", url: "/assets/props/desk_director.png" },
  { key: "desk_single", url: "/assets/props/desk_single.png" },
  { key: "desk_dual", url: "/assets/props/desk_dual.png" },
  { key: "desk_laptop", url: "/assets/props/desk_laptop.png" },
  { key: "desk_emotion", url: "/assets/props/desk_emotion.png" },
  { key: "desk_prosody", url: "/assets/props/desk_prosody.png" },
  { key: "desk_triple_breaker", url: "/assets/props/desk_triple_breaker.png" },
  { key: "sofa_brown", url: "/assets/props/sofa_brown.png" },
  { key: "sofa_pink", url: "/assets/props/sofa_pink.png" },
  { key: "bench_wood", url: "/assets/props/bench_wood.png" },
  { key: "filing_dark", url: "/assets/props/filing_dark.png" },
  { key: "bookshelf_sakura", url: "/assets/props/bookshelf_sakura.png" },
  { key: "bookshelf_tall", url: "/assets/props/bookshelf_tall.png" },
  { key: "cabinet_low", url: "/assets/props/cabinet_low.png" },
  { key: "plant_pothos", url: "/assets/props/plant_pothos.png" },
  { key: "plant_monstera", url: "/assets/props/plant_monstera.png" },
  { key: "plant_bonsai", url: "/assets/props/plant_bonsai.png" },
  { key: "plant_sakura_pot", url: "/assets/props/plant_sakura_pot.png" },
  { key: "plant_bamboo", url: "/assets/props/plant_bamboo.png" },
  { key: "plant_garden_tray", url: "/assets/props/plant_garden_tray.png" },
  { key: "server_tower", url: "/assets/props/server_tower.png" },
  { key: "headphones", url: "/assets/props/headphones.png" },
  { key: "microphone", url: "/assets/props/microphone.png" },
  { key: "speaker", url: "/assets/props/speaker.png" },
  { key: "win_shoji_sakura", url: "/assets/props/win_shoji_sakura.png" },
  { key: "win_shoji_wide", url: "/assets/props/win_shoji_wide.png" },
  { key: "sconce_lantern", url: "/assets/props/sconce_lantern.png" },
  { key: "noticeboard", url: "/assets/props/noticeboard.png" },
  { key: "whiteboard", url: "/assets/props/whiteboard.png" },
  { key: "scroll_sakura", url: "/assets/props/scroll_sakura.png" },
  { key: "mascot_cat", url: "/assets/props/mascot_cat.png" },
  { key: "npc_security", url: "/assets/props/npc_security.png" },
  { key: "npc_librarian", url: "/assets/props/npc_librarian.png" },
  { key: "npc_it_staff", url: "/assets/props/npc_it_staff.png" },
  { key: "npc_intern", url: "/assets/props/npc_intern.png" },
  { key: "courtyard_bush", url: "/assets/props/courtyard_bush.png" },
  { key: "courtyard_sakura_tree", url: "/assets/props/courtyard_sakura_tree.png" },
  { key: "clock_wall", url: "/assets/props/clock_wall.png" },
  { key: "bureau_crest", url: "/assets/props/bureau_crest.png" },
];
