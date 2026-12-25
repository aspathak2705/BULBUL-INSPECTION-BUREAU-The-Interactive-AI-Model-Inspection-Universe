"""Pure text normalization and WER/CER calculation utilities.

Normalization strategy (documented for auditability):
1. Unicode NFC normalization (keeps Indic vowel signs/nukta canonical).
2. Case-fold / lowercase (for Latin scripts).
3. Strip punctuation and symbol characters (Unicode categories P* and S*),
   replacing them with spaces while keeping letters, combining marks (M*),
   and digits across all scripts.
4. Collapse repeated whitespace and trim.

Important: WER/CER measure surface text discrepancy between an original script
and an ASR transcript. They do NOT directly measure pronunciation quality,
accent naturalness, or semantic equivalence.
"""

import unicodedata
from typing import Any, Dict, List, Optional


def normalize_text(text: str) -> str:
    nfc = unicodedata.normalize("NFC", text or "").casefold()
    cleaned_chars: List[str] = []
    for ch in nfc:
        cat = unicodedata.category(ch)
        if cat.startswith(("P", "S")):
            cleaned_chars.append(" ")
        else:
            cleaned_chars.append(ch)
    return " ".join("".join(cleaned_chars).split())


def _levenshtein_counts(ref: List[str], hyp: List[str]) -> Dict[str, int]:
    """Compute edit distance along with substitutions, deletions, and insertions."""
    n = len(ref)
    m = len(hyp)
    # dp[i][j] = (distance, substitutions, deletions, insertions)
    dp = [[(0, 0, 0, 0)] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = (i, 0, i, 0)
    for j in range(1, m + 1):
        dp[0][j] = (j, 0, 0, j)

    for i in range(1, n + 1):
        r_tok = ref[i - 1]
        for j in range(1, m + 1):
            h_tok = hyp[j - 1]
            if r_tok == h_tok:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                sub = dp[i - 1][j - 1]
                dele = dp[i - 1][j]
                ins = dp[i][j - 1]
                best = min(
                    (sub[0] + 1, sub[1] + 1, sub[2], sub[3]),
                    (dele[0] + 1, dele[1], dele[2] + 1, dele[3]),
                    (ins[0] + 1, ins[1], ins[2], ins[3] + 1),
                    key=lambda item: item[0],
                )
                dp[i][j] = best

    dist, subs, dels, ins = dp[n][m]
    return {
        "distance": dist,
        "substitutions": subs,
        "deletions": dels,
        "insertions": ins,
    }


def compute_text_discrepancy(reference: str, hypothesis: str) -> Dict[str, Any]:
    norm_ref = normalize_text(reference)
    norm_hyp = normalize_text(hypothesis)

    ref_words = norm_ref.split()
    hyp_words = norm_hyp.split()

    wer: Optional[float] = None
    word_counts: Dict[str, int] = {
        "distance": 0,
        "substitutions": 0,
        "deletions": 0,
        "insertions": 0,
    }
    if ref_words:
        word_counts = _levenshtein_counts(ref_words, hyp_words)
        wer = round(word_counts["distance"] / len(ref_words), 4)

    ref_chars = list(norm_ref.replace(" ", ""))
    hyp_chars = list(norm_hyp.replace(" ", ""))
    cer: Optional[float] = None
    char_counts: Dict[str, int] = {
        "distance": 0,
        "substitutions": 0,
        "deletions": 0,
        "insertions": 0,
    }
    if ref_chars:
        char_counts = _levenshtein_counts(ref_chars, hyp_chars)
        cer = round(char_counts["distance"] / len(ref_chars), 4)

    return {
        "normalization": "NFC + casefold + strip Unicode punctuation/symbols + collapse whitespace",
        "normalized_reference": norm_ref,
        "normalized_hypothesis": norm_hyp,
        "reference_word_count": len(ref_words),
        "hypothesis_word_count": len(hyp_words),
        "wer": wer,
        "word_edits": word_counts,
        "reference_char_count": len(ref_chars),
        "hypothesis_char_count": len(hyp_chars),
        "cer": cer,
        "char_edits": char_counts,
        "exact_match_normalized": norm_ref == norm_hyp,
        "interpretation_note": (
            "WER and CER measure text discrepancy between original input and ASR transcript. "
            "They do not directly measure pronunciation quality or naturalness."
        ),
    }
