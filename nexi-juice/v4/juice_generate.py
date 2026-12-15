"""nexi-juice v4 quality-gated generation wrapper.

Generates a page from a brief, measures rendered quality (WCAG contrast,
structural sanity), retries with fresh seeds if quality gates fail, returns
the best attempt. Fixes the contrast tail-failure problem at inference time —
validated Dec 15: per-generation pass rates 84-100%, catastrophic pages are
rare tail events, so best-of-N with measurement reaches high reliability.

Usage:
    python juice_generate.py "brief text" out_page.html [--gguf PATH] [--tries 3]
"""
import sys, re, asyncio, argparse
from pathlib import Path

V2_PROMPT = "Produce a design direction spec as JSON, then build the complete page implementing it.\n\nBRIEF: {brief}"
DEFAULT_GGUF = "/home/ubuntu/models/juice_v4r4_ck300_q4km.gguf"

import sys as _sys
_sys.path.insert(0, str(Path(__file__).parent))
from contrast_probe import JS as MEASURE_JS

STRUCT_JS = """
() => {
  // detect large empty elements (boxes with border/background but no text content)
  const bad = [];
  for (const el of document.querySelectorAll('div,section,article,aside')) {
    const r = el.getBoundingClientRect();
    if (r.width < 100 || r.height < 40) continue;
    const cs = getComputedStyle(el);
    const hasVisual = cs.backgroundColor !== 'rgba(0, 0, 0, 0)' || cs.borderWidth !== '0px';
    const empty = !el.innerText.trim() && !el.querySelector('img,svg,video,canvas,input');
    if (hasVisual && empty) bad.push({w: Math.round(r.width), h: Math.round(r.height)});
  }
  return {empty_boxes: bad.length, word_count: document.body.innerText.split(/\\s+/).length,
          has_media_query: Array.from(document.styleSheets).some(ss => { try { return Array.from(ss.cssRules).some(r => r.type === 4); } catch(e) { return false; } })};
}
"""

async def measure_page(pg, html_path):
    await pg.goto(f"file://{html_path}")
    await pg.wait_for_timeout(500)
    contrast = await pg.evaluate(MEASURE_JS)
    struct = await pg.evaluate(STRUCT_JS)
    if not contrast:
        return {"pct_pass": 0, **struct}
    fails = [r for r in contrast if not r["pass"]]
    return {"pct_pass": round(100*(len(contrast)-len(fails))/len(contrast), 1),
            "worst_ratio": min(r["ratio"] for r in contrast), **struct}

def extract_html(txt):
    txt = re.sub(r"^\s*```(?:html)?\s*", "", txt)
    m = re.search(r"(<html.*</html>)", txt, re.S | re.I)
    if m: return m.group(1)
    m = re.search(r"(<html.*)", txt, re.S | re.I)
    if m: return m.group(1) + "\n</body></html>"
    return txt

async def generate_best(brief, gguf=DEFAULT_GGUF, tries=3, temp=0.7, verbose=True):
    from llama_cpp import Llama
    from playwright.async_api import async_playwright
    llm = Llama(model_path=gguf, n_ctx=8192, n_threads=7, verbose=False, seed=-1)
    attempts = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 1600})
        tmpdir = Path("/tmp/juice_gen"); tmpdir.mkdir(exist_ok=True)
        for t in range(tries):
            r = llm.create_chat_completion(
                [{"role": "user", "content": V2_PROMPT.format(brief=brief)}],
                temperature=temp, max_tokens=4096, seed=2000 + t*1337)
            html = extract_html(r["choices"][0]["message"]["content"])
            hp = tmpdir / f"try{t}.html"
            hp.write_text(html)
            m = await measure_page(pg, str(hp))
            score = m["pct_pass"] - m.get("empty_boxes", 0)*15
            if m.get("word_count", 0) < 100: score -= 20
            attempts.append({"html": html, "measure": m, "score": score, "try": t})
            if verbose:
                print(f"try{t}: contrast={m['pct_pass']}% empty_boxes={m.get('empty_boxes')} words={m.get('word_count')} -> score {score:.0f}")
            if m["pct_pass"] >= 90 and m.get("empty_boxes", 0) == 0 and m.get("word_count", 0) >= 100:
                break  # good enough, stop early
        await b.close()
    best = max(attempts, key=lambda a: a["score"])
    return best["html"], best["measure"], len(attempts)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("brief"); ap.add_argument("out")
    ap.add_argument("--gguf", default=DEFAULT_GGUF)
    ap.add_argument("--tries", type=int, default=3)
    a = ap.parse_args()
    html, measure, n = asyncio.run(generate_best(a.brief, a.gguf, a.tries))
    Path(a.out).write_text(html)
    print(f"wrote {a.out} after {n} attempt(s): {measure}")

if __name__ == "__main__":
    main()
