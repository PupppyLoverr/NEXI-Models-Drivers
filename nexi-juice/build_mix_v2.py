"""Build juice v2 training mix: brief -> spec+page end-to-end examples.
Usage: build_mix_v2.py  -> writes nexi-juice/mix_juice_v2/mix.jsonl
"""
import json, random
from pathlib import Path
base = Path(__file__).parent
rows = []
for line in open(base / "teacher_pairs_v2.jsonl"):
    r = json.loads(line)
    if not r.get("page") or not r.get("spec"): continue
    spec_txt = json.dumps(r["spec"], indent=1)
    assistant = f"SPEC:\n{spec_txt}\n\nPAGE:\n{r['page']}"
    rows.append({"messages": [
        {"role": "user", "content": f"Produce a design direction spec as JSON, then build the complete page implementing it.\n\nBRIEF: {r['brief']}"},
        {"role": "assistant", "content": assistant}]})
random.seed(7); random.shuffle(rows)
outdir = base / "mix_juice_v2"; outdir.mkdir(exist_ok=True)
ov = outdir / "mix.jsonl"
with open(ov, "w") as f:
    for row in rows * 6:  # oversample small set
        f.write(json.dumps(row) + "\n")
print(f"wrote {ov}: {len(rows)} unique rows x6 = {len(rows)*6}")
