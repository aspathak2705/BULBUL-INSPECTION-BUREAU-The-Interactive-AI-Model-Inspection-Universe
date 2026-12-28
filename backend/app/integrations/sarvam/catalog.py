"""Official Sarvam product catalog and fixed classification taxonomy."""

from typing import Dict, List, TypedDict


class ProductSpec(TypedDict):
    product_key: str
    name: str
    model_id: str
    division: str
    endpoint: str
    sdk_method: str
    supported_languages: List[str]
    use_case: str
    default_status: str


SARVAM_PRODUCT_CATALOG: List[ProductSpec] = [
    {
        "product_key": "bulbul",
        "name": "Bulbul V4 Pro",
        "model_id": "bulbul:v4-pro",
        "division": "Bulbul Division",
        "endpoint": "POST /text-to-speech",
        "sdk_method": "client.text_to_speech.convert",
        "supported_languages": [
            "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "mr-IN", "pa-IN", "ta-IN", "te-IN"
        ],
        "use_case": "Generate inspectable speech artifacts from controlled test text.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "saaras",
        "name": "Saaras V4",
        "model_id": "saaras:v4",
        "division": "Saaras Division",
        "endpoint": "POST /speech-to-text",
        "sdk_method": "client.speech_to_text.transcribe",
        "supported_languages": [
            "unknown", "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN",
            "od-IN", "pa-IN", "ta-IN", "te-IN", "as-IN", "ur-IN", "ne-IN", "kok-IN",
            "ks-IN", "sd-IN", "sa-IN", "sat-IN", "mni-IN", "brx-IN", "mai-IN", "doi-IN"
        ],
        "use_case": "Independently transcribe Bulbul audio artifacts and compute WER/CER.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "mayura",
        "name": "Mayura",
        "model_id": "mayura:v1",
        "division": "Mayura Division",
        "endpoint": "POST /translate",
        "sdk_method": "client.text.translate",
        "supported_languages": [
            "auto", "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN",
            "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN"
        ],
        "use_case": "Conversational and code-mixed translation inspection before TTS.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "sarvam_translate",
        "name": "Sarvam-Translate",
        "model_id": "sarvam-translate:v1",
        "division": "Translation Division",
        "endpoint": "POST /translate",
        "sdk_method": "client.text.translate",
        "supported_languages": [
            "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "od-IN",
            "pa-IN", "ta-IN", "te-IN", "as-IN", "brx-IN", "doi-IN", "kok-IN", "ks-IN",
            "mai-IN", "mni-IN", "ne-IN", "sa-IN", "sat-IN", "sd-IN", "ur-IN"
        ],
        "use_case": "Formal translation baseline compared side-by-side against Mayura.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "sarvam_105b",
        "name": "Sarvam 105B",
        "model_id": "sarvam-105b",
        "division": "Central Inspection Authority",
        "endpoint": "POST /v2/chat/completions",
        "sdk_method": "client.chat.completions_v2",
        "supported_languages": ["en-IN", "hi-IN", "22 Indic languages"],
        "use_case": "Analyze persisted inspection evidence and summarize facts vs hypotheses.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "sarvam_prism",
        "name": "Sarvam Prism",
        "model_id": "sarvam-prism",
        "division": "Central Inspection Authority",
        "endpoint": "POST /v2/systemone",
        "sdk_method": "client.decisions.create",
        "supported_languages": ["en-IN", "multilingual"],
        "use_case": "Structured classification (PASS/WARNING/FAILURE/INCONCLUSIVE) over evidence.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "sarvam_vision",
        "name": "Sarvam Vision",
        "model_id": "sarvam-vision-v1",
        "division": "Document Intelligence",
        "endpoint": "POST /doc-ai/v1/job/parse",
        "sdk_method": "client.doc_ai.parse",
        "supported_languages": ["en-IN", "22 official Indian languages"],
        "use_case": "Parse PDF/PNG/JPEG evaluation sheets and extract controlled test phrases.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "dictate",
        "name": "Sarvam Dictate",
        "model_id": "dictate-v1-2026-11-11",
        "division": "Dictate Division",
        "endpoint": "POST /v2/dictate",
        "sdk_method": "client.dictate.transcribe",
        "supported_languages": [
            "auto", "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN",
            "od-IN", "pa-IN", "ta-IN", "te-IN"
        ],
        "use_case": "Clean dictation transcription compared side-by-side against Saaras V4 on shared Bulbul audio.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "token_factory",
        "name": "Token Factory",
        "model_id": "qwen38-27b / gemma4 / glm5.3-flash",
        "division": "Token Factory Lab",
        "endpoint": "POST /v2/chat/completions",
        "sdk_method": "client.chat.completions_v2",
        "supported_languages": ["en-IN", "hi-IN", "multilingual"],
        "use_case": "Run controlled open-weight model benchmarks and compare side-by-side against Sarvam 105B.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "content_studio",
        "name": "Content Studio (Dubbing)",
        "model_id": "dubbing-api",
        "division": "Multilingual Evidence Dubbing Studio",
        "endpoint": "POST /dubbing/jobs",
        "sdk_method": "client.dubbing.{create,upload,start,get_live_status,get_export_status}",
        "supported_languages": [
            "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN",
            "mr-IN", "or-IN", "pa-IN", "ta-IN", "te-IN", "as-IN"
        ],
        "use_case": "Dub saved Bureau audio evidence into multiple Indian languages via Sarvam Content Studio.",
        "default_status": "IMPLEMENTED",
    },
    {
        "product_key": "voice_agents",
        "name": "Voice Agents (Samvaad)",
        "model_id": "samvaad-voice-agent",
        "division": "Bureau Voice Inspector",
        "endpoint": "Web SDK / Signed WebSocket (Dashboard Agent)",
        "sdk_method": "@sarvam/voice-agents-embed (not in sarvamai==0.1.54a1)",
        "supported_languages": ["en-IN", "hi-IN", "Indic languages"],
        "use_case": "Read-only voice queries over Bureau cases, inspections, documents, and dubbing jobs.",
        "default_status": "BLOCKED",
    },
]

PRODUCT_SPECS_BY_KEY: Dict[str, ProductSpec] = {
    item["product_key"]: item for item in SARVAM_PRODUCT_CATALOG
}

PRISM_TAXONOMY: Dict[str, str] = {
    "PASS": (
        "All available live evidence succeeded with low discrepancy (e.g. WER <= 0.10) "
        "and no unresolved errors or blockers."
    ),
    "WARNING": (
        "Inspection produced usable outputs, but shows notable discrepancy, warnings, "
        "partial evidence, or elevated latency needing human review."
    ),
    "FAILURE": (
        "Inspection encountered hard execution failure, malformed output, or severe "
        "text discrepancy (e.g. WER > 0.35) indicating the output failed the test."
    ),
    "INCONCLUSIVE": (
        "Insufficient, blocked (credentials/entitlement), or conflicting evidence to "
        "reach a reliable PASS/WARNING/FAILURE determination."
    ),
}

CONTROLLED_TRANSLATION_TEST_CASES: List[Dict[str, str]] = [
    {
        "id": "conv-greeting",
        "category": "Everyday conversational",
        "source_language_code": "en-IN",
        "target_language_code": "hi-IN",
        "text": "Hey, did the morning report finish? Let's grab chai after the review.",
    },
    {
        "id": "code-mixed-office",
        "category": "Code-mixed",
        "source_language_code": "hi-IN",
        "target_language_code": "en-IN",
        "text": "Aaj meeting ka schedule update kar diya hai, please dashboard check kar lena.",
    },
    {
        "id": "proper-nouns",
        "category": "Names and proper nouns",
        "source_language_code": "en-IN",
        "target_language_code": "hi-IN",
        "text": "Inspector Aarav Mehta met Dr. Kavita Iyer at Bengaluru Central Station.",
    },
    {
        "id": "numbers-dates",
        "category": "Numbers and dates",
        "source_language_code": "en-IN",
        "target_language_code": "hi-IN",
        "text": "Case #2048 was filed on 15 August 2026 with a budget of ₹12,450.50.",
    },
    {
        "id": "technical-vocab",
        "category": "Technical vocabulary",
        "source_language_code": "en-IN",
        "target_language_code": "hi-IN",
        "text": "The API latency spiked to 840 milliseconds due to TLS handshake timeout.",
    },
]
