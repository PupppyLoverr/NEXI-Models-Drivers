"""Generate brief -> design-spec teacher traces with Inkling (distillation).

Juice never writes code: it outputs a design direction spec. The spec schema
is the contract a coding model executes against.
"""
import json, sys, time
from pathlib import Path

SPEC_SCHEMA = """{
 "concept": "one-sentence creative direction",
 "mood": ["3-5 mood words"],
 "palette": {"primary": "#hex", "secondary": "#hex", "accent": "#hex", "surface": "#hex", "text": "#hex", "text_on_dark": "#hex"},
 "type": {"display_font": "name", "body_font": "name", "scale_ratio": 1.25, "display_weight": 700},
 "spacing": {"base_px": 8, "section_padding_px": 96},
 "layout": [{"section": "hero", "structure": "description", "copy_hook": "exact headline copy"}, ...],
 "radius_px": 8,
 "anti_slop": ["specific things to avoid for THIS brief"],
 "distinctive_moves": ["1-2 memorable design decisions that make it not-generic"]
}"""

BRIEFS = [
    "A landing page for a specialty coffee subscription service targeting remote workers who care about origin stories.",
    "A portfolio site for a motion designer who works with music artists — dark, kinetic, confident.",
    "A homepage for a family-owned Italian restaurant in Melbourne that's been open since 1974.",
    "A SaaS landing page for a privacy-first analytics tool for indie hackers.",
    "A product page for a handmade ceramic studio selling small-batch vases.",
    "A landing page for a fintech app that helps freelancers manage irregular income.",
    "A conference website for a small independent type-design conference in Berlin.",
    "A homepage for a regional botanical garden with seasonal highlights.",
    "A landing page for a minimalist note-taking app — the anti-notion.",
    "A site for a vintage synthesizer repair shop run by one obsessive technician.",
    "A nonprofit page for an ocean cleanup charity focused on transparency of impact.",
    "A landing page for a premium mechanical keyboard group-buy community.",
    "A booking page for a one-cabin wilderness retreat in Tasmania.",
    "A homepage for a bold streetwear label dropping limited runs.",
    "A site for a pediatric dental practice that wants to feel friendly not clinical.",
    "A landing page for an open-source database project seeking contributors.",
    "A personal site for a research scientist studying bioluminescence.",
    "A storefront page for a small-batch hot sauce brand with a playful attitude.",
    "A landing page for a meditation app designed for skeptics and engineers.",
    "A homepage for an architecture studio doing radical adaptive reuse.",
]

PROMPT = """You are a world-class design director. Do not deliberate or explain — output the JSON object immediately. Given this client brief, produce a design direction spec as JSON.

BRIEF: {brief}

Rules:
- The spec must be opinionated and specific, not generic. Pick a REAL creative direction.
- Copy in copy_hook must be real, written-for-this-client copy. No placeholders.
- Palette must be harmonious and appropriate to the client, not default purple/blue tech gradient.
- anti_slop must name the generic AI-design moves this brief makes tempting and must avoid.
- distinctive_moves is the soul: what makes a designer remember this page.
Output ONLY the JSON object matching this schema:
{schema}"""

def main():
    out_path = Path("nexi-juice/teacher_specs.jsonl")
    done = set()
    if out_path.exists():
        for l in open(out_path):
            done.add(json.loads(l)["brief"])
    from llama_cpp import Llama
    llm = Llama(model_path=sys.argv[1] if len(sys.argv) > 1 else "/home/ubuntu/models/Inkling-2-Mini-UD-Q3_K_XL.gguf",
                n_ctx=4096, n_threads=7, verbose=False)
    import re as _re
    coffee_spec = {
        "concept": "The Quiet Desk — a warm, editorial page that treats the coffee as a small ritual, not a commodity.",
        "palette": ["#1A1410", "#E8DCC8", "#C97B4A", "#3D2E22"],
        "typography": "Display: Fraunces (serif, characterful). Body: Inter.",
        "layout_archetype": "Editorial long-scroll with a large hero, asymmetric feature grid, and a single CTA band",
        "motion": "Subtle fade-up on scroll; a slow-rotating origin-map motif in the hero",
        "signature_element": "A hand-drawn-feel origin map with the coffee's route traced in a warm orange line",
        "anti_patterns": ["stock coffee photos", "gradient blobs", "generic SaaS hero"],
    }
    coffee_brief = BRIEFS[0]

    def valid_content(s):
        if not isinstance(s, dict):
            return False
        c = str(s.get("concept", ""))
        if len(c) < 40 or "one-line" in c.lower() or "one-sentence" in c.lower() or "one sentence" in c.lower() or "<" in c:
            return False
        pal = s.get("palette")
        cols = pal if isinstance(pal, list) else list(pal.values()) if isinstance(pal, dict) else []
        hexes = [x for x in cols if isinstance(x, str) and _re.match(r"^#[0-9a-fA-F]{6}", x)]
        if len(hexes) < 3:
            return False
        ty = json.dumps(s.get("typography", ""))
        if '"font"' in ty:
            return False
        lay = json.dumps(s).lower()
        if "one-sentence" in lay or "anti-pattern" in lay or "one signature" in lay:
            return False
        # few-shot copy check: reject verbatim reuse of example-specific elements
        if "coffee" not in brief.lower():
            for copied in ("origin map", "origin-map", "quiet desk", "coffee"):
                if copied in lay:
                    return False
        return True

    def extract_balanced(txt):
        depth = 0
        try:
            start = txt.index("{")
        except ValueError:
            return None
        for i in range(start, len(txt)):
            if txt[i] == "{":
                depth += 1
            elif txt[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(txt[start:i+1])
                    except Exception:
                        return None
        return None

    for brief in BRIEFS:
        if brief in done:
            continue
        t0 = time.time()
        # few-shot document completion: a real example spec anchors the pattern,
        # then the model continues with REAL content instead of schema-echo.
        spec, txt, attempts = None, "", 0
        for temp in (0.5, 0.7, 0.9):
            attempts += 1
            prompt = ("Design direction specs written by a world-class design director. "
                      "Each spec is opinionated and specific, with real hex palettes, real font names, "
                      "and copy written for the actual client.\n\n"
                      "BRIEF: " + coffee_brief + "\n\nSPEC:\n" + json.dumps(coffee_spec, indent=2) +
                      "\n\nBRIEF: " + brief + "\n\nSPEC:\n{\n  \"concept\": \"")
            r = llm.create_completion(prompt, temperature=temp, max_tokens=600)
            raw = r["choices"][0]["text"]
            txt = '{"concept": "' + raw
            spec = extract_balanced(txt)
            if spec and valid_content(spec):
                break
            spec = None
        rec = {"brief": brief, "spec_raw": txt, "spec": spec, "valid_json": spec is not None,
               "attempts": attempts, "gen_s": round(time.time()-t0, 1)}
        with open(out_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"done: {brief[:50]} valid={spec is not None} {rec['gen_s']}s", flush=True)

if __name__ == "__main__":
    main()
