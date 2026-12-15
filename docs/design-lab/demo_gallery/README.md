# NEXI Juice v4 — demo gallery

Champion: round-4 checkpoint-300 (RAFT contrast-hardened, multi-seed mean rubric 89.1, worst-page WCAG contrast 78.4%). Every page generated end-to-end from a plain-language brief at temp 0.7 on CPU — spec + complete HTML/CSS + real copy in one pass, no templates, no human editing.

## Showcase

| page | brief essence | what to notice |
|---|---|---|
| `showcase_roastery.html` / png | single-origin coffee roastery, parchment/espresso/burnt-orange | new palette family executed perfectly, editorial serif display, clean copy |
| `showcase_architect.html` / png | minimalist architecture studio, Swiss discipline | quality-gated wrapper retry (72% rejected -> 90.6% accepted) |
| `plantwatch_forest.png` | plant-care app | forest-green palette — unprompted diversity post-round-4 |
| `viniculture_dark_editorial.png` | urban viniculture editorial | the exact brief round-3 rendered half-unreadable; now fully coherent |
| `demo_r3_ck300_studio100.png` | hand-thrown dinnerware studio | perfect-100 scoring page (rubric), black/amber/cream identity |

## Honest limitation on display

Deep-dark explicit briefs (e.g. "deep space navy background") can still produce dark-on-dark section headings — best-of-3 retry hit only 40% contrast on the hardest case. Documented in V4_REPORT.md; not hidden. The quality-gated wrapper (`nexi-juice/v4/juice_generate.py`) catches these at generation time and retries/rejects.
