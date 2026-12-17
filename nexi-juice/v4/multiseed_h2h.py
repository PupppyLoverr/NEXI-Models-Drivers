"""Multi-seed head-to-head: two models, N seeds x 10 briefs each.
Settles what single-draw evals can't (noise floor +-7-8pts single-draw).
Usage: python multiseed_h2h.py <name1>=<gguf1> <name2>=<gguf2> <outdir> [seeds...]
Writes <outdir>/results.jsonl incrementally + prints means. Resumable."""
import sys, json, re
sys.path.insert(0, '/home/ubuntu/repos/NEXI-Models-Drivers/nexi-juice/v3')
sys.path.insert(0, '/home/ubuntu/repos/NEXI-Models-Drivers/nexi-juice/eval')
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'v3'))
sys.path.insert(0, os.path.join(HERE, '..', 'eval'))
from rubric import score_page
from briefs_eval import EVAL_BRIEFS_V3
from llama_cpp import Llama
from pathlib import Path

V2_PROMPT = "Produce a design direction spec as JSON, then build the complete page implementing it.\n\nBRIEF: {brief}"

def extract_html(txt):
    txt = re.sub(r"```(?:html)?", "", txt)
    m = re.search(r"(<html.*</html>)", txt, re.S | re.I)
    if m: return m.group(1)
    m = re.search(r"(<html.*)", txt, re.S | re.I)
    return m.group(1) + "\n</body></html>" if m else txt

def main():
    models = {}
    for a in sys.argv[1:]:
        if "=" in a:
            n, p = a.split("=", 1)
            models[n] = p
    outdir = [a for a in sys.argv[1:] if "=" not in a][0]
    seeds = [int(a) for a in [a for a in sys.argv[1:] if "=" not in a][1:]] or [11001, 22002]
    OUT = Path(outdir); OUT.mkdir(exist_ok=True)
    done_file = OUT / "results.jsonl"
    done = set()
    if done_file.exists():
        for line in open(done_file):
            r = json.loads(line)
            done.add((r["model"], r["brief_idx"], r["seed"]))
    for mname, gguf in models.items():
        print(f"loading {mname}", flush=True)
        llm = Llama(model_path=gguf, n_ctx=8192, n_threads=int(os.environ.get("MS_THREADS", "7")), verbose=False, seed=-1)
        for bi, row in enumerate(EVAL_BRIEFS_V3):
            brief = row["brief"] if isinstance(row, dict) else row
            for seed in seeds:
                if (mname, bi, seed) in done: continue
                r = llm.create_chat_completion([{"role": "user", "content": V2_PROMPT.format(brief=brief)}],
                                               temperature=0.7, max_tokens=4096, seed=seed)
                html = extract_html(r["choices"][0]["message"]["content"])
                (OUT / f"{mname}_b{bi}_s{seed}.html").write_text(html)
                sc = score_page(html)["total"]
                with open(done_file, "a") as f:
                    f.write(json.dumps({"model": mname, "brief_idx": bi, "seed": seed, "score": sc}) + "\n")
                print(f"{mname} b{bi} s{seed}: {sc}", flush=True)
        del llm
    # means
    import statistics
    rows = [json.loads(l) for l in open(done_file)]
    for mname in models:
        sc = [r["score"] for r in rows if r["model"] == mname]
        print(f"MEAN {mname}: {sum(sc)/len(sc):.1f} (n={len(sc)}, sd={statistics.stdev(sc):.1f}, min={min(sc)})", flush=True)
    print("MS-DONE", flush=True)

if __name__ == "__main__":
    main()
