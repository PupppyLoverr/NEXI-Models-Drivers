"""Build v4-round4 training mix: teacher_pairs_v3 (39) + teacher_pairs_v4 (new expansion).
Usage: build_mix_v4r4.py -> writes mix_v4r4/mix.jsonl + token stats
"""
import json, random
from pathlib import Path
base = Path(__file__).parent

def load_pairs(path):
    rows = []
    for line in open(path):
        r = json.loads(line)
        if not r.get("page") or not r.get("spec"):
            continue
        spec_txt = json.dumps(r["spec"], indent=1)
        assistant = f"SPEC:\n{spec_txt}\n\nPAGE:\n{r['page']}"
        rows.append({"messages": [
            {"role": "user", "content": f"Produce a design direction spec as JSON, then build the complete page implementing it.\n\nBRIEF: {r['brief']}"},
            {"role": "assistant", "content": assistant}]})
    return rows

v3 = load_pairs(base.parent / "v3" / "teacher_pairs_v3.jsonl")
v4 = load_pairs(base / "teacher_pairs_v4.jsonl")
v4r3 = load_pairs(base / "teacher_pairs_v4r3.jsonl")
v4r4 = load_pairs(base / "teacher_pairs_v4r4_raft.jsonl")
rows = v3 + v4 + v4r3 + v4r4
print(f"v3 pairs: {len(v3)}, v4 pairs: {len(v4)}, v4r3 pairs: {len(v4r3)}, v4r4-raft pairs: {len(v4r4)}, total unique: {len(rows)}")

# oversample x3 (matches round-2 proven recipe)
random.seed(42)
mixed = rows * 3
random.shuffle(mixed)
out = base / "mix_v4r4"
out.mkdir(exist_ok=True)
with open(out / "mix.jsonl", "w") as f:
    for r in mixed:
        f.write(json.dumps(r) + "\n")
print(f"mix rows written: {len(mixed)}")

from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("/home/ubuntu/base_qwen3-4bi")
lens = []
for line in open(out / "mix.jsonl"):
    d = json.loads(line)
    text = tok.apply_chat_template(d["messages"], tokenize=False, add_generation_prompt=False)
    lens.append(len(tok(text).input_ids))
lens.sort()
print(f"tokens p50={lens[len(lens)//2]} max={lens[-1]} over2176={sum(1 for l in lens if l > 2176)}")
