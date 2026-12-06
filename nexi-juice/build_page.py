"""Build an HTML page from a design spec using a coding model (or render spec-guided prompt).
Usage: build_page.py <spec.json|plain> <brief> <coding_gguf> <out.html>
Modes: 'spec' = with design spec, 'nospec' = bare brief (baseline).
"""
import sys, json, re

def gen_html(brief, spec, gguf, max_tokens=2200):
    from llama_cpp import Llama
    llm = Llama(model_path=gguf, n_ctx=8192, n_threads=7, verbose=False)
    if spec:
        p = f"""Build a complete single-file HTML page for this brief, following the design spec exactly.

BRIEF: {brief}

DESIGN SPEC (follow exactly — palette, fonts, spacing, copy hooks):
{json.dumps(spec, indent=1)}

Rules: one HTML file, embedded <style>, no external assets, real copy throughout, semantic tags. Output ONLY the html."""
    else:
        p = f"""Build a complete single-file HTML page for this brief.

BRIEF: {brief}

Rules: one HTML file, embedded <style>, no external assets, real copy throughout, semantic tags. Output ONLY the html."""
    r = llm.create_chat_completion([{"role": "user", "content": p}], temperature=0.3, max_tokens=max_tokens)
    txt = r["choices"][0]["message"]["content"]
    m = re.search(r'<html.*</html>', txt, re.S | re.I)
    return m.group(0) if m else txt

if __name__ == "__main__":
    mode, brief, gguf, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    spec = json.load(open(sys.argv[5])) if mode == "spec" and len(sys.argv) > 5 else None
    html = gen_html(brief, spec, gguf)
    open(out, "w").write(html)
    print(f"wrote {out} ({len(html)} chars)")
