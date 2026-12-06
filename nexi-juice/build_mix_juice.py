"""juice mix v1: brief -> spec chat rows from teacher traces + design-principle QA."""
import json, random
from pathlib import Path

PRINCIPLE_QA = [
    ("What makes a typographic hierarchy feel intentional?",
     "A consistent modular scale — pick a ratio (1.25 major third to 1.5 perfect fifth are safe), derive every size from it, and never invent one-off sizes. Display weights for headings, regular for body, and never more than two typefaces."),
    ("How many fonts should a page use?",
     "At most two families — one display, one body — often one family with multiple weights is stronger. More fonts is the loudest amateur signal there is."),
    ("How should spacing be systematized?",
     "Choose a base unit (8px is standard) and make every margin, padding and gap a multiple of it. Sections get large consistent rhythm (8-12x base), components smaller (2-4x). Random one-off spacing is what makes pages feel sloppy."),
    ("What makes a color palette cohesive?",
     "One primary, at most one accent, then neutrals. Saturation discipline: saturated colors for actions and key elements only. Check every text/background pair for WCAG AA contrast (4.5:1). Purple-blue tech gradients are the most generic AI tell."),
    ("What are the biggest AI-design slop tells?",
     "Purple gradient heroes, glassmorphism without purpose, generic copy like 'Unlock your potential' or 'Elevate your workflow', identical rounded cards in a 3-col grid with emoji icons, lorem-ish filler, and layouts with no opinion. The cure is a real creative direction chosen before any code."),
    ("What is the role of a design director before coding a page?",
     "Decide the creative concept, mood, palette roles, type scale, spacing system, section structure and exact copy hooks FIRST — then code is just execution. Pages built without direction default to generic."),
    ("How do you make a page memorable rather than correct?",
     "One or two distinctive moves: an unexpected type treatment, a structural asymmetry, a signature color used with confidence, copy with a real voice. Correctness is the floor; a point of view is the ceiling."),
]

def main():
    rows = []
    n_spec = 0
    for l in open("nexi-juice/teacher_specs.jsonl"):
        rec = json.loads(l)
        if not rec.get("valid_json"):
            continue
        spec_txt = json.dumps(rec["spec"], indent=1)
        rows.append({"messages": [
            {"role": "user", "content": f"Produce a design direction spec as JSON for this brief.\n\nBRIEF: {rec['brief']}"},
            {"role": "assistant", "content": spec_txt},
        ], "source": "teacher_spec"})
        n_spec += 1
    for q, a in PRINCIPLE_QA:
        rows.append({"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}],
                     "source": "principle_qa"})
    # oversample principles x8 — they're few but foundational
    rows += [r for r in rows if r["source"] == "principle_qa"] * 8
    random.Random(7).shuffle(rows)
    out = Path("nexi-juice/mix_juice_v1"); out.mkdir(parents=True, exist_ok=True)
    with open(out / "mix.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"messages": r["messages"]}) + "\n")
    print(f"rows {len(rows)}, spec rows {n_spec}")

if __name__ == "__main__":
    main()
