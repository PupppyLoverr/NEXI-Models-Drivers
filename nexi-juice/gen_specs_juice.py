"""Generate design specs with the TRAINED juice model (not the teacher).
Usage: gen_specs_juice.py <juice_gguf> <outdir>  -> writes <outdir>/juice_specs.json
"""
import sys, json, re
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from eval_design import EVAL_BRIEFS

PROMPT = "Produce a design direction spec as JSON for this brief.\n\nBRIEF: {brief}"

def extract_json(txt):
    for m in re.finditer(r"\{", txt):
        depth = 0
        for i in range(m.start(), len(txt)):
            if txt[i] == "{": depth += 1
            elif txt[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(txt[m.start():i+1])
                    except Exception:
                        break
    return None

def main():
    gguf, outdir = sys.argv[1], sys.argv[2]
    from llama_cpp import Llama
    llm = Llama(model_path=gguf, n_ctx=2048, n_threads=7, verbose=False)
    specs = []
    for brief in EVAL_BRIEFS:
        spec, txt, tries = None, "", 0
        for temp in (0.5, 0.7, 0.9, 0.4):
            tries += 1
            r = llm.create_chat_completion([{"role": "user", "content": PROMPT.format(brief=brief)}],
                                           temperature=temp, max_tokens=900)
            txt = r["choices"][0]["message"]["content"]
            cand = extract_json(txt)
            if cand and isinstance(cand, dict) and len(cand) >= 3 and cand.get("palette") and cand.get("concept"):
                spec = cand
                break
        specs.append({"brief": brief, "spec": spec, "raw": txt, "valid_json": spec is not None, "attempts": tries})
        print(f"spec {len(specs)}/{len(EVAL_BRIEFS)} valid={spec is not None} tries={tries}", flush=True)
    json.dump(specs, open(f"{outdir}/juice_specs.json", "w"), indent=1)
    print(f"wrote {outdir}/juice_specs.json")

if __name__ == "__main__":
    main()
