"""Verified Bulbul V4 language and starter persona speaker catalog.

Note: Bulbul V4 uses persona IDs in `<name>_<lang_tag>_<style>` format.
We keep this Day 1 catalog small and explicit, listing only documented
languages and starter persona voices. Always verify live account entitlement
via an actual API generation call.
"""

from typing import Dict, List, TypedDict


class LanguageOption(TypedDict):
    code: str
    label: str


class SpeakerOption(TypedDict):
    id: str
    label: str
    language_codes: List[str]
    style: str


MAX_TEXT_LENGTH = 500

SUPPORTED_LANGUAGES: List[LanguageOption] = [
    {"code": "en-IN", "label": "English (India)"},
    {"code": "hi-IN", "label": "Hindi"},
    {"code": "bn-IN", "label": "Bengali"},
    {"code": "gu-IN", "label": "Gujarati"},
    {"code": "kn-IN", "label": "Kannada"},
    {"code": "mr-IN", "label": "Marathi"},
    {"code": "pa-IN", "label": "Punjabi"},
    {"code": "ta-IN", "label": "Tamil"},
    {"code": "te-IN", "label": "Telugu"},
]

SUPPORTED_SPEAKERS: List[SpeakerOption] = [
    {
        "id": "simran_en_customer",
        "label": "Simran (English · Customer)",
        "language_codes": ["en-IN", "hi-IN"],
        "style": "customer",
    },
    {
        "id": "shubh_enhi_ads",
        "label": "Shubh (English/Hindi · Ads)",
        "language_codes": ["en-IN", "hi-IN"],
        "style": "ads",
    },
    {
        "id": "ishita_hi_devotional",
        "label": "Ishita (Hindi · Devotional)",
        "language_codes": ["hi-IN"],
        "style": "devotional",
    },
    {
        "id": "arnab_bn_conversation",
        "label": "Arnab (Bengali · Conversation)",
        "language_codes": ["bn-IN"],
        "style": "conversation",
    },
    {
        "id": "pooja_gu_customer",
        "label": "Pooja (Gujarati · Customer)",
        "language_codes": ["gu-IN"],
        "style": "customer",
    },
    {
        "id": "chaitra_kn_conversation",
        "label": "Chaitra (Kannada · Conversation)",
        "language_codes": ["kn-IN"],
        "style": "conversation",
    },
    {
        "id": "ishita_mr_conversational",
        "label": "Ishita (Marathi · Conversational)",
        "language_codes": ["mr-IN"],
        "style": "conversational",
    },
    {
        "id": "anand_pa_customer",
        "label": "Anand (Punjabi · Customer)",
        "language_codes": ["pa-IN"],
        "style": "customer",
    },
    {
        "id": "gokul_ta_narration",
        "label": "Gokul (Tamil · Narration)",
        "language_codes": ["ta-IN"],
        "style": "narration",
    },
    {
        "id": "kavitha_te_conversation",
        "label": "Kavitha (Telugu · Conversation)",
        "language_codes": ["te-IN"],
        "style": "conversation",
    },
]

SUPPORTED_LANGUAGE_CODES = {item["code"] for item in SUPPORTED_LANGUAGES}
SPEAKERS_BY_ID: Dict[str, SpeakerOption] = {item["id"]: item for item in SUPPORTED_SPEAKERS}

SUPPORTED_AUDIO_CODECS = {"wav", "mp3"}
SUPPORTED_SAMPLE_RATES = {8000, 16000, 22050, 24000}

CODEC_MIME_TYPES: Dict[str, str] = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
}


def is_speaker_compatible(speaker_id: str, language_code: str) -> bool:
    speaker = SPEAKERS_BY_ID.get(speaker_id)
    if not speaker:
        return False
    return language_code in speaker["language_codes"]
