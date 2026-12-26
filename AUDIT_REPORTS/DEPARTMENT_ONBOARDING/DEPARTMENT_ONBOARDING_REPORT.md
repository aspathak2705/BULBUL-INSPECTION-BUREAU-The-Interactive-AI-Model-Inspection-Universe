# DEPARTMENT ONBOARDING & GUIDED NAVIGATION REPORT

**Date:** 2026-12-26  
**Scope:** Experience-only enhancement (zero backend/DB changes, zero new departments, `assests/` untouched).

## 1. Coordinator-to-Department Mapping
| Terminal ID | Department | Coordinator | Portrait |
|---|---|---|---|
| `reception_desk` | Reception & Atrium | Hana Kobayashi | `portraits/receptionist.png` |
| `bulbul_breaker_terminal` | Flagship Division · Bulbul Breaker | Dr. Mei Takahashi | `portraits/bulbul_head.png` |
| `emotion_os_terminal` | Flagship Division · EmotionOS | Aiko Watanabe | `portraits/analyst.png` |
| `prosody_studio_terminal` | Flagship Division · Prosody Studio | Kenji Sato | `portraits/engineer.png` |
| `document_intelligence_terminal` | Multi-Product · Document Intelligence | Renji Mori | `portraits/researcher.png` |
| `dictate_division_terminal` | Multi-Product · Dictate Division | Haruto Fujimoto | `portraits/dictate.png` |
| `token_factory_lab_terminal` | Multi-Product · Token Factory Lab | Dr. Akira Nakamura | `portraits/lab_scientist.png` |
| `content_studio_terminal` | Multi-Product · Content Studio | Mayura Tanaka | `portraits/dubbing.png` |
| `central_authority_terminal` | Central Inspection Authority | Director Takeshi Ono | `portraits/director.png` |

## 2. Files Added / Modified
- **Added:** `frontend/game/world/coordinatorDialogues.ts` (central dialogue config, grounded in implemented capabilities only).
- **Added:** `frontend/components/game/CoordinatorDialogue.tsx` (typewriter reveal honoring `prefers-reduced-motion`, `E`/`Enter` skip/advance/proceed, `Esc` close, `localStorage` first-visit vs repeat-visit persistence + `Full Intro` replay button).
- **Modified:** `frontend/components/game/PhaserGame.tsx` (reuses existing `BureauEventBridge` & `dialogOpenRef` movement lock; shows `CoordinatorDialogue` first, then transitions straight to `DepartmentTerminal`).
- **Modified:** `frontend/components/inspection/BureauWorkspace.tsx` (adds guided 3-division navigation strip with pixel icons, descriptions, active highlight, smooth scroll).
- **Modified:** `frontend/app/globals.css` (RPG dialogue card & sidebar nav styles).

## 3. Remaining Verification Note
- TypeScript check & Next.js production build verified cleanly (see chat output).
- Live browser screenshot capture of the dialogue box and sidebar nav was not executed in this turn.
