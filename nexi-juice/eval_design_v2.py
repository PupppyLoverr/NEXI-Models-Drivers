"""Juice v2 controlled eval: v2 generates spec+page end-to-end vs base v4 bare-brief.
Same 5 held-out briefs, same rubric, same screenshots — comparable to v1.2 baseline.
Usage: eval_design_v2.py <juice_v2_gguf> <base_gguf> <outdir>
"""
import sys, json, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "eval"))
from eval_design import EVAL_BRIEFS, shot
from rubric import score_page
from build_page import gen_html

V2_PROMPT = "Produce a design direction spec as JSON, then build the complete page implementing it.\n\nBRIEF: {brief}"

def gen_v2_page(brief, gguf, max_tokens=4096):
    from llama_cpp import Llama
    llm = Llama(model_path=gguf, n_ctx=8192, n_threads=7, verbose=False)
    r = llm.create_chat_completion([{"role": "user", "content": V2_PROMPT.format(brief=brief)}],
                                   temperature=0.3, max_tokens=max_tokens)
    txt = r["choices"][0]["message"]["content"]
    txt = re.sub(r"^\s*```(?:html)?\s*", "", txt)
    m = re.search(r"(<html.*</html>)", txt, re.S | re.I)
    if m: return m.group(1), txt
    m = re.search(r"(<html.*)", txt, re.S | re.I)
    if m: return m.group(1) + "\n</body></html>", txt
    return txt, txt

def main():
    juice_gguf, base_gguf, outdir = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    outdir.mkdir(parents=True, exist_ok=True)
    results = []
    for i, brief in enumerate(EVAL_BRIEFS):
        row = {"brief": brief}
        for mode in ("base", "juice"):
            try:
                if mode == "juice":
                    html, raw = gen_v2_page(brief, juice_gguf)
                    (outdir / f"raw_juice_{i}.txt").write_text(raw[:20000])
                else:
                    html = gen_html(brief, None, base_gguf)
            except Exception as e:
                row[mode] = {"error": str(e)[:200]}
                continue
            hp = outdir / f"page_{mode}_{i}.html"
            hp.write_text(html)
            scores = score_page(html)
            png = outdir / f"shot_{mode}_{i}.png"
            shot(str(hp), str(png))
            row[mode] = {"score": scores["total"], "checks": scores["checks"]}
        results.append(row)
        print(f"[{i+1}/{len(EVAL_BRIEFS)}] {brief[:40]}: base={row.get('base',{}).get('score')} juice={row.get('juice',{}).get('score')}", flush=True)
    json.dump(results, open(outdir / "eval_results.json", "w"), indent=1)
    b = [r["base"]["score"] for r in results if isinstance(r.get("base"), dict) and "score" in r["base"]]
    j = [r["juice"]["score"] for r in results if isinstance(r.get("juice"), dict) and "score" in r["juice"]]
    print(f"AVERAGES: base={sum(b)/len(b):.1f} juice={sum(j)/len(j):.1f} delta={sum(j)/len(j)-sum(b)/len(b):+.1f}", flush=True)

if __name__ == "__main__":
    main()
