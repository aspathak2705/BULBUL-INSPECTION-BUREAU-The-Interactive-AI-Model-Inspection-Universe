/**
 * Central RPG coordinator dialogue configuration.
 * All statements strictly describe implemented Bureau capabilities.
 */

export interface CoordinatorDialogueSpec {
  id: string;
  departmentLabel: string;
  coordinatorName: string;
  coordinatorRole: string;
  portraitUrl: string;
  firstVisitLines: string[];
  repeatVisitLine: string;
  ctaLabel: string;
}

export const COORDINATOR_DIALOGUES: Record<string, CoordinatorDialogueSpec> = {
  reception_desk: {
    id: "reception_desk",
    departmentLabel: "RECEPTION & ATRIUM",
    coordinatorName: "Hana Kobayashi",
    coordinatorRole: "Bureau Receptionist",
    portraitUrl: "/assets/portraits/receptionist.png",
    firstVisitLines: [
      "Welcome to the Sarvam AI Inspection Bureau, Chief Inspector.",
      "Every department runs real Sarvam models and records verifiable evidence linked to a case.",
      "Head north for Voice Divisions, east for Documents, Dictate, Token Lab & Dubbing, or south-east for Central Operations.",
    ],
    repeatVisitLine:
      "Welcome back, Chief Inspector. Check the Bureau directory whenever you need directions.",
    ctaLabel: "Open Directory",
  },
  bulbul_breaker_terminal: {
    id: "bulbul_breaker_terminal",
    departmentLabel: "FLAGSHIP DIVISION · BULBUL BREAKER",
    coordinatorName: "Dr. Mei Takahashi",
    coordinatorRole: "Adversarial Voice Testing Lead",
    portraitUrl: "/assets/portraits/bulbul_head.png",
    firstVisitLines: [
      "Welcome to the Flagship Division, Chief Inspector. We stress-test Bulbul V4 Pro here.",
      "Submit numbers, currency, acronyms, or code-mixed text. Every run saves real audio, latency, and request IDs.",
      "Open the console to register or select a case and run your first voice inspection.",
    ],
    repeatVisitLine:
      "Ready for another Bulbul V4 Pro edge-case run? Open the terminal when ready.",
    ctaLabel: "Open Bulbul Breaker",
  },
  emotion_os_terminal: {
    id: "emotion_os_terminal",
    departmentLabel: "FLAGSHIP DIVISION · EMOTIONOS",
    coordinatorName: "Aiko Watanabe",
    coordinatorRole: "Emotion Research Lead",
    portraitUrl: "/assets/portraits/analyst.png",
    firstVisitLines: [
      "Hello, Chief Inspector. EmotionOS inspects emotional delivery in Bulbul V4 Pro speech.",
      "We record requested settings separately from PCM audio metrics — never claiming automated emotion recognition.",
      "Open the console to test emotion-guided phrasing, or run Emotion Fade comparisons from Central Authority.",
    ],
    repeatVisitLine:
      "Want to inspect another emotional delivery sample? Console is ready.",
    ctaLabel: "Open EmotionOS",
  },
  prosody_studio_terminal: {
    id: "prosody_studio_terminal",
    departmentLabel: "FLAGSHIP DIVISION · PROSODY STUDIO",
    coordinatorName: "Kenji Sato",
    coordinatorRole: "Acoustic & Prosody Lead",
    portraitUrl: "/assets/portraits/engineer.png",
    firstVisitLines: [
      "Welcome to Prosody Studio. Here we inspect pace, pitch, and loudness controls on Bulbul V4 Pro.",
      "Requested synthesis parameters are stored distinctly from actual generated WAV artifacts.",
      "Step up to the console to generate and listen to controlled speaking styles.",
    ],
    repeatVisitLine:
      "Acoustic console standing by. Ready to test pace or cadence?",
    ctaLabel: "Open Prosody Studio",
  },
  document_intelligence_terminal: {
    id: "document_intelligence_terminal",
    departmentLabel: "MULTI-PRODUCT · DOCUMENT INTELLIGENCE",
    coordinatorName: "Renji Mori",
    coordinatorRole: "Document AI Specialist",
    portraitUrl: "/assets/portraits/researcher.png",
    firstVisitLines: [
      "Good day, Chief Inspector. This wing runs Sarvam Vision (sarvam-vision-v1) for document parsing.",
      "Upload PDF, PNG, or JPEG evaluation sheets to extract pages, blocks, and controlled test phrases.",
      "Open the scanner console to upload a file and persist extracted evidence to your case.",
    ],
    repeatVisitLine:
      "Scanner is warmed up. Ready to parse another evaluation sheet?",
    ctaLabel: "Open Document AI",
  },
  dictate_division_terminal: {
    id: "dictate_division_terminal",
    departmentLabel: "MULTI-PRODUCT · DICTATE DIVISION",
    coordinatorName: "Haruto Fujimoto",
    coordinatorRole: "Dictation & Transcript Analyst",
    portraitUrl: "/assets/portraits/dictate.png",
    firstVisitLines: [
      "Welcome to Dictate Division. We run Sarvam Dictate (/v2/dictate) for clean speech transcription.",
      "Reuse saved Bulbul audio or upload a clip, then compare Dictate output side-by-side against Saaras V4.",
      "Open the console to start a transcription inspection.",
    ],
    repeatVisitLine:
      "Dictate console ready. Choose a saved Bulbul WAV or upload a clip.",
    ctaLabel: "Open Dictate Console",
  },
  token_factory_lab_terminal: {
    id: "token_factory_lab_terminal",
    departmentLabel: "MULTI-PRODUCT · TOKEN FACTORY LAB",
    coordinatorName: "Dr. Akira Nakamura",
    coordinatorRole: "Principal Model Evaluation Scientist",
    portraitUrl: "/assets/portraits/lab_scientist.png",
    firstVisitLines: [
      "Welcome to the Token Factory Laboratory. We benchmark open-weight serverless models side-by-side against Sarvam 105B.",
      "Run structured extraction, evidence reasoning, or Indian-language tasks with identical prompts and transparent latencies.",
      "Open the lab terminal to select a verified model and benchmark.",
    ],
    repeatVisitLine:
      "Servers are online. Ready to run a Token Factory vs Sarvam 105B comparison?",
    ctaLabel: "Open Token Lab",
  },
  content_studio_terminal: {
    id: "content_studio_terminal",
    departmentLabel: "MULTI-PRODUCT · CONTENT STUDIO",
    coordinatorName: "Mayura Tanaka",
    coordinatorRole: "Multilingual Dubbing Director",
    portraitUrl: "/assets/portraits/dubbing.png",
    firstVisitLines: [
      "Welcome to Content Studio! We localize saved Bureau audio evidence using the official Sarvam Dubbing API.",
      "Pick an existing Bulbul WAV, select target Indian languages, track job status, and play exported audio inline.",
      "Open the console to inspect completed exports or start a new dubbing job.",
    ],
    repeatVisitLine:
      "Studio deck ready. Want to check existing dubbing exports or start a new job?",
    ctaLabel: "Open Content Studio",
  },
  central_authority_terminal: {
    id: "central_authority_terminal",
    departmentLabel: "CENTRAL INSPECTION AUTHORITY",
    coordinatorName: "Director Takeshi Ono",
    coordinatorRole: "Chief of Central Inspection Authority",
    portraitUrl: "/assets/portraits/director.png",
    firstVisitLines: [
      "Welcome to Central Operations, Chief Inspector. All department evidence converges here.",
      "We keep direct measurements, model assessments, human ratings, warnings, and missing evidence strictly separated.",
      "Open the authority desk to review verdicts, run Emotion Fade or cross-model chains, and export versioned PDF dossiers.",
    ],
    repeatVisitLine:
      "Ready to review case evidence or export an official PDF dossier?",
    ctaLabel: "Open Central Authority",
  },
};
