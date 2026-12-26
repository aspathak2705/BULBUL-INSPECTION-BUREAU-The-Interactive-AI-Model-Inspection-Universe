/**
 * Stable Bureau department identifiers and metadata.
 * Single source of truth shared between Phaser interactables and React UI.
 */

export const DEPARTMENT_IDS = {
  BULBUL_BREAKER: "bulbul_breaker",
  EMOTION_OS: "emotionos",
  PROSODY_STUDIO: "prosody_studio",
  DOCUMENT_INTELLIGENCE: "document_intelligence",
  DICTATE_DIVISION: "dictate_division",
  TOKEN_FACTORY_LAB: "token_factory_lab",
  CONTENT_STUDIO: "content_studio",
  CENTRAL_AUTHORITY: "central_authority",
} as const;

export type DepartmentId = (typeof DEPARTMENT_IDS)[keyof typeof DEPARTMENT_IDS];

export type InteractionKind = "reception" | "department";

export interface DepartmentSpec {
  id: DepartmentId;
  title: string;
  shortLabel: string;
  leadName: string;
  leadRole: string;
  portraitUrl: string;
  beaconColor: number;
  purpose: string;
  locationHint: string;
  presets: Array<{ id: string; label: string; sample: string }>;
}

export const DEPARTMENTS: Record<DepartmentId, DepartmentSpec> = {
  [DEPARTMENT_IDS.BULBUL_BREAKER]: {
    id: DEPARTMENT_IDS.BULBUL_BREAKER,
    title: "Bulbul Breaker",
    shortLabel: "BREAKER",
    leadName: "Dr. Mei Takahashi",
    leadRole: "Adversarial Voice Testing Lead",
    portraitUrl: "/assets/portraits/bulbul_head.png",
    beaconColor: 0xc4543f, // restrained vermilion
    purpose:
      "Inspect Bulbul V4 Pro using difficult inputs, numbers, abbreviations, tongue-twisters, and code-mixed edge cases.",
    locationHint: "North-West Wing · Light Wood Floor",
    presets: [
      {
        id: "nums-currency",
        label: "Numbers & Currency",
        sample: "Order #48291 totals ₹14,750.50 due on 26/12/2026 at 09:45 IST.",
      },
      {
        id: "acronyms-tech",
        label: "Acronyms & Technical Terms",
        sample: "HTTP/2 TLS handshake timed out on gRPC endpoint api.sarvam.ai/v2.",
      },
      {
        id: "code-mixed",
        label: "Code-Mixed Stress",
        sample: "Aaj ka Bulbul V4 Pro benchmark check complete hua — please WAV artifact review karo.",
      },
    ],
  },
  [DEPARTMENT_IDS.EMOTION_OS]: {
    id: DEPARTMENT_IDS.EMOTION_OS,
    title: "EmotionOS",
    shortLabel: "EMOTION",
    leadName: "Aiko Watanabe",
    leadRole: "Emotion Research Lead",
    portraitUrl: "/assets/portraits/analyst.png",
    beaconColor: 0xd67c9c, // sakura rose
    purpose:
      "Inspect how intended emotional expression is conveyed in generated speech. Separates requested tags from human listening review.",
    locationHint: "North-Center Wing · Tatami Floor",
    presets: [
      {
        id: "calm-reassure",
        label: "Calm & Reassuring",
        sample: "Take your time. Everything in your inspection dossier is safely saved.",
      },
      {
        id: "urgent-alert",
        label: "Urgent Notice",
        sample: "Attention! API latency just crossed 2,000 milliseconds on the live route.",
      },
      {
        id: "warm-welcome",
        label: "Warm Welcome",
        sample: "Good morning, Chief Inspector! It is wonderful to see you at the Bureau today.",
      },
    ],
  },
  [DEPARTMENT_IDS.PROSODY_STUDIO]: {
    id: DEPARTMENT_IDS.PROSODY_STUDIO,
    title: "Prosody Studio",
    shortLabel: "PROSODY",
    leadName: "Kenji Sato",
    leadRole: "Acoustic & Prosody Lead",
    portraitUrl: "/assets/portraits/engineer.png",
    beaconColor: 0x5ca4a9, // calm teal
    purpose:
      "Inspect speaking pace, rhythm, pauses, and acoustic characteristics. Clearly separates requested parameters from measured output.",
    locationHint: "North-East Wing · Dark Walnut Floor",
    presets: [
      {
        id: "slow-clear",
        label: "Slow & Measured",
        sample: "First, verify the request ID. Next, play back the stored waveform carefully.",
      },
      {
        id: "fast-briefing",
        label: "Brisk Briefing",
        sample: "Seven products verified, zero key leaks, SQLite integrity OK, ready for review.",
      },
      {
        id: "pause-cadence",
        label: "Pause Cadence",
        sample: "Observe closely... pause after each clause... then record what the evidence shows.",
      },
    ],
  },
  [DEPARTMENT_IDS.DOCUMENT_INTELLIGENCE]: {
    id: DEPARTMENT_IDS.DOCUMENT_INTELLIGENCE,
    title: "Document Intelligence",
    shortLabel: "DOC AI",
    leadName: "Renji Mori",
    leadRole: "Document AI Specialist",
    portraitUrl: "/assets/portraits/researcher.png",
    beaconColor: 0xb8860b, // antique brass
    purpose:
      "Parse PDF, PNG, and JPEG evaluation documents using Sarvam Vision (sarvam-vision-v1), inspect page/block counts, and persist extracted phrases.",
    locationHint: "East Wing · Off Main Corridor · Cream Tile Floor",
    presets: [],
  },
  [DEPARTMENT_IDS.DICTATE_DIVISION]: {
    id: DEPARTMENT_IDS.DICTATE_DIVISION,
    title: "Dictate Division",
    shortLabel: "DICTATE",
    leadName: "Haruto Fujimoto",
    leadRole: "Dictation & Transcript Analyst",
    portraitUrl: "/assets/portraits/dictate.png",
    beaconColor: 0x3b8ea5, // crisp audio cyan
    purpose:
      "Transcribe Bulbul audio artifacts or uploaded clips via Sarvam Dictate (/v2/dictate) and compare clean dictation output against Saaras V4.",
    locationHint: "South-East Wing · Off Reception · Light Wood Floor",
    presets: [],
  },
  [DEPARTMENT_IDS.TOKEN_FACTORY_LAB]: {
    id: DEPARTMENT_IDS.TOKEN_FACTORY_LAB,
    title: "Token Factory Laboratory",
    shortLabel: "TOKEN LAB",
    leadName: "Dr. Akira Nakamura",
    leadRole: "Principal Model Evaluation Scientist",
    portraitUrl: "/assets/portraits/lab_scientist.png",
    beaconColor: 0x8b7ae0, // calm lab violet
    purpose:
      "Benchmark serverless open-weight Token Factory models (Qwen, Gemma, GLM, DeepSeek) and compare outputs side-by-side against Sarvam 105B.",
    locationHint: "Far-East Wing · Beyond Document Intelligence · Walnut Floor",
    presets: [],
  },
  [DEPARTMENT_IDS.CONTENT_STUDIO]: {
    id: DEPARTMENT_IDS.CONTENT_STUDIO,
    title: "Content Studio",
    shortLabel: "DUBBING",
    leadName: "Mayura Tanaka",
    leadRole: "Multilingual Dubbing Director",
    portraitUrl: "/assets/portraits/dubbing.png",
    beaconColor: 0xd97706, // warm amber studio lamp
    purpose:
      "Dub saved Bureau audio evidence into multiple Indian languages using the official Sarvam Content Studio / Dubbing API.",
    locationHint: "Far South-East Wing · East of Dictate Division · Tatami Floor",
    presets: [],
  },
  [DEPARTMENT_IDS.CENTRAL_AUTHORITY]: {
    id: DEPARTMENT_IDS.CENTRAL_AUTHORITY,
    title: "Central Operations",
    shortLabel: "AUTHORITY",
    leadName: "Director Takeshi Ono",
    leadRole: "Chief of Central Inspection Authority",
    portraitUrl: "/assets/portraits/director.png",
    beaconColor: 0xe6b85c, // antique gold seal
    purpose:
      "Consolidate departmental evidence into a deterministic verdict, review Emotion Fade & multi-model chains, and export versioned PDF dossiers.",
    locationHint: "South-East Operations Wing · East of Sakura Courtyard · Dark Walnut Floor",
    presets: [],
  },
};

export const RECEPTION_INFO = {
  title: "Reception Desk",
  roomLabel: "Reception & Atrium",
  staffName: "Hana Kobayashi",
  staffRole: "Bureau Receptionist",
  portraitUrl: "/assets/portraits/receptionist.png",
  greeting:
    "Welcome to the Sarvam AI Inspection Bureau, Chief Inspector. Walk north through the Main Corridor to visit all three voice inspection departments.",
};

export interface NpcPlacement {
  id: string;
  textureKey: string;
  animKey: string;
  name: string;
  x: number;
  y: number;
}

/**
 * Lightweight, non-blocking idle NPC placements positioned behind/beside desks
 * so player paths, doorways, and terminal prompts remain completely unobstructed.
 */
export const NPC_PLACEMENTS: NpcPlacement[] = [
  {
    id: "npc_receptionist",
    textureKey: "npc_receptionist_idle",
    animKey: "npc-receptionist-idle",
    name: "Hana Kobayashi",
    x: 21.9 * 32,
    y: 18.5 * 32,
  },
  {
    id: "npc_bulbul_head",
    textureKey: "npc_bulbul_head_idle",
    animKey: "npc-bulbul-head-idle",
    name: "Dr. Mei Takahashi",
    x: 8.6 * 32,
    y: 4.9 * 32,
  },
  {
    id: "npc_analyst",
    textureKey: "npc_analyst_idle",
    animKey: "npc-analyst-idle",
    name: "Aiko Watanabe",
    x: 22.0 * 32,
    y: 4.9 * 32,
  },
  {
    id: "npc_engineer",
    textureKey: "npc_engineer_idle",
    animKey: "npc-engineer-idle",
    name: "Kenji Sato",
    x: 35.1 * 32,
    y: 4.9 * 32,
  },
  {
    id: "npc_researcher",
    textureKey: "npc_researcher_idle",
    animKey: "npc-researcher-idle",
    name: "Renji Mori",
    x: 48.8 * 32,
    y: 5.5 * 32,
  },
  {
    id: "npc_dictate",
    textureKey: "npc_dictate_idle",
    animKey: "npc-dictate-idle",
    name: "Haruto Fujimoto",
    x: 48.5 * 32,
    y: 20.7 * 32,
  },
  {
    id: "npc_lab_scientist",
    textureKey: "npc_lab_scientist_idle",
    animKey: "npc-lab-scientist-idle",
    name: "Dr. Akira Nakamura",
    x: 61.5 * 32,
    y: 5.7 * 32,
  },
  {
    id: "npc_dubbing",
    textureKey: "npc_dubbing_idle",
    animKey: "npc-dubbing-idle",
    name: "Mayura Tanaka",
    x: 61.2 * 32,
    y: 20.7 * 32,
  },
  {
    id: "npc_director",
    textureKey: "npc_director_idle",
    animKey: "npc-director-idle",
    name: "Director Takeshi Ono",
    x: 52.0 * 32,
    y: 28.9 * 32,
  },
];
