"""Build juice v3 training mix from teacher_pairs_v3.jsonl.
Usage: build_mix_v3.py -> writes mix_v3/mix.jsonl + prints token length stats
"""
import json, random
from pathlib import Path
base = Path(__file__).parent
rows = []
skipped = 0
for line in open(base / "teacher_pairs_v3.jsonl"):
    r = json.loads(line)
    if not r.get("page") or not r.get("spec"):
        skipped += 1
        continue
    spec_txt = json.dumps(r["spec"], indent=1)
    assistant = f"SPEC:\n{spec_txt}\n\nPAGE:\n{r['page']}"
    rows.append({"messages": [
        {"role": "user", "content": f"Produce a design direction spec as JSON, then build the complete page implementing it.\n\nBRIEF: {r['brief']}"},
        {"role": "assistant", "content": assistant}]})
print(f"valid rows: {len(rows)}, skipped: {skipped}")

# token stats with the training tokenizer
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-2B")
lens = []
for row in rows:
    txt = tok.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=False)
    lens.append(len(tok.encode(txt)))
lens.sort()
print("token lens:", lens)
print(f"min={lens[0]} p50={lens[len(lens)//2]} p90={lens[int(len(lens)*0.9)]} max={lens[-1]}")
print("over 2048:", sum(1 for l in lens if l > 2048), "over 3072:", sum(1 for l in lens if l > 3072))

random.seed(7); random.shuffle(rows)
outdir = base / "mix_v3"; outdir.mkdir(exist_ok=True)
ov = outdir / "mix.jsonl"
with open(ov, "w") as f:
    for row in rows * 6:
        f.write(json.dumps(row) + "\n")
print(f"wrote {ov}: {len(rows)} unique x6 = {len(rows)*6}")
