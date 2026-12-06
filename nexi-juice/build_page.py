"""Build an HTML page from a design spec using a coding model (or render spec-guided prompt).
Usage: build_page.py <spec.json|plain> <brief> <coding_gguf> <out.html>
Modes: 'spec' = with design spec, 'nospec' = bare brief (baseline).
"""
import sys, json, re

def gen_html(brief, spec, gguf, max_tokens=4096):
    from llama_cpp import Llama
    llm = Llama(model_path=gguf, n_ctx=8192, n_threads=7, verbose=False)
    if spec:
        p = f"""Build a complete single-file HTML page for this brief, following the design spec exactly.

BRIEF: {brief}

DESIGN SPEC (follow exactly — palette, fonts, spacing, copy hooks):
{json.dumps(spec, indent=1)}

Rules: one HTML file, ALL styling in one embedded <style> block in <head> — absolutely NO external assets, NO <link> tags, NO google fonts or any CDN (use system font stacks like Georgia/Helvetica/monospace with fallbacks), real copy throughout, semantic tags, reasonable length (finish the page within budget — prefer complete-and-focused over long-and-truncated). Output ONLY the html, starting with <html>."""
    else:
        p = f"""Build a complete single-file HTML page for this brief.

BRIEF: {brief}

Rules: one HTML file, ALL styling in one embedded <style> block in <head> — absolutely NO external assets, NO <link> tags, NO google fonts or any CDN (use system font stacks like Georgia/Helvetica/monospace with fallbacks), real copy throughout, semantic tags, reasonable length (finish the page within budget — prefer complete-and-focused over long-and-truncated). Output ONLY the html, starting with <html>."""
    r = llm.create_chat_completion([{"role": "user", "content": p}], temperature=0.3, max_tokens=max_tokens)
    txt = r["choices"][0]["message"]["content"]
    txt = re.sub(r'^\s*```(?:html)?\s*', '', txt)
    txt = re.sub(r'```\s*$', '', txt)
    m = re.search(r'<html.*</html>', txt, re.S | re.I)
    if m: return m.group(0)
    m = re.search(r'(<html.*)', txt, re.S | re.I)
    if m: return m.group(1) + "\n</body></html>"
    return txt

if __name__ == "__main__":
    mode, brief, gguf, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    spec = json.load(open(sys.argv[5])) if mode == "spec" and len(sys.argv) > 5 else None
    html = gen_html(brief, spec, gguf)
    open(out, "w").write(html)
    print(f"wrote {out} ({len(html)} chars)")
