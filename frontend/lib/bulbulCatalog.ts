export interface LanguageOption {
  code: string;
  label: string;
}

export interface SpeakerOption {
  id: string;
  label: string;
  languageCodes: string[];
  style: string;
}

export const BULBUL_MAX_TEXT_LENGTH = 500;

export const DEFAULT_BASELINE_TEXT =
  "Welcome to the Sarvam AI Inspection Bureau. Every model deserves a careful inspection.";

export const SUPPORTED_LANGUAGES: LanguageOption[] = [
  { code: "en-IN", label: "English (India)" },
  { code: "hi-IN", label: "Hindi" },
  { code: "bn-IN", label: "Bengali" },
  { code: "gu-IN", label: "Gujarati" },
  { code: "kn-IN", label: "Kannada" },
  { code: "mr-IN", label: "Marathi" },
  { code: "pa-IN", label: "Punjabi" },
  { code: "ta-IN", label: "Tamil" },
  { code: "te-IN", label: "Telugu" },
];

export const SUPPORTED_SPEAKERS: SpeakerOption[] = [
  {
    id: "simran_en_customer",
    label: "Simran (English · Customer)",
    languageCodes: ["en-IN", "hi-IN"],
    style: "customer",
  },
  {
    id: "shubh_enhi_ads",
    label: "Shubh (English/Hindi · Ads)",
    languageCodes: ["en-IN", "hi-IN"],
    style: "ads",
  },
  {
    id: "ishita_hi_devotional",
    label: "Ishita (Hindi · Devotional)",
    languageCodes: ["hi-IN"],
    style: "devotional",
  },
  {
    id: "arnab_bn_conversation",
    label: "Arnab (Bengali · Conversation)",
    languageCodes: ["bn-IN"],
    style: "conversation",
  },
  {
    id: "pooja_gu_customer",
    label: "Pooja (Gujarati · Customer)",
    languageCodes: ["gu-IN"],
    style: "customer",
  },
  {
    id: "chaitra_kn_conversation",
    label: "Chaitra (Kannada · Conversation)",
    languageCodes: ["kn-IN"],
    style: "conversation",
  },
  {
    id: "ishita_mr_conversational",
    label: "Ishita (Marathi · Conversational)",
    languageCodes: ["mr-IN"],
    style: "conversational",
  },
  {
    id: "anand_pa_customer",
    label: "Anand (Punjabi · Customer)",
    languageCodes: ["pa-IN"],
    style: "customer",
  },
  {
    id: "gokul_ta_narration",
    label: "Gokul (Tamil · Narration)",
    languageCodes: ["ta-IN"],
    style: "narration",
  },
  {
    id: "kavitha_te_conversation",
    label: "Kavitha (Telugu · Conversation)",
    languageCodes: ["te-IN"],
    style: "conversation",
  },
];

export function getCompatibleSpeakers(languageCode: string): SpeakerOption[] {
  return SUPPORTED_SPEAKERS.filter((s) => s.languageCodes.includes(languageCode));
}
