"""Round-4 RAFT sampler: the ck300 student generates dark-theme pages, the
rendered-contrast probe keeps only verified-passing ones. Self-improvement loop:
training signal comes from the model's own best outputs, filtered by measurement.

Validation per sample:
  - WCAG contrast >= 90% text pass (rendered, real browser)
  - zero large empty visual boxes
  - word count >= 120
  - media query present
  - copy circularity: 4-gram max < 3, 8-gram max < 2 (round-3 standard)
  - structural minimums inherited from round-3 validation
  - spec JSON valid

Usage: python gen_raft_v4r5.py <ck300_gguf>  -> writes teacher_pairs_v4r5_raft.jsonl
"""
import sys, json, re, os, asyncio
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from briefs_raft_v4r5 import BRIEFS_RAFT_V5 as BRIEFS_RAFT
from gen_teacher_v4r3 import extract_json, valid_spec
from contrast_probe import JS as CONTRAST_JS
from pathlib import Path

V2_PROMPT = "Produce a design direction spec as JSON, then build the complete page implementing it.\n\nBRIEF: {brief}"

STRUCT_JS = """
() => {
  const bad = [];
  for (const el of document.querySelectorAll('div,section,article,aside')) {
    const r = el.getBoundingClientRect();
    if (r.width < 100 || r.height < 40) continue;
    const cs = getComputedStyle(el);
    const hasVisual = cs.backgroundColor !== 'rgba(0, 0, 0, 0)' || cs.borderWidth !== '0px';
    const empty = !el.innerText.trim() && !el.querySelector('img,svg,video,canvas,input');
    if (hasVisual && empty) bad.push(1);
  }
  return {empty_boxes: bad.length, word_count: document.body.innerText.split(/\\s+/).length,
          has_media_query: Array.from(document.styleSheets).some(ss => { try { return Array.from(ss.cssRules).some(r => r.type === 4); } catch(e) { return false; } })};
}
"""

def copy_clean(html):
    text = re.sub(r"<style>.*?</style>", "", html, flags=re.S)
    text = re.sub(r"<[^>]+>|\s+", " ", text)
    words = text.lower().split()
    from collections import Counter
    g4 = Counter(' '.join(words[i:i+4]) for i in range(len(words)-4))
    if g4 and g4.most_common(1)[0][1] >= 3: return False
    g8 = Counter(' '.join(words[i:i+8]) for i in range(len(words)-8))
    if g8 and g8.most_common(1)[0][1] >= 2: return False
    return True

def extract_html(txt):
    txt = re.sub(r"```(?:html)?", "", txt)
    m = re.search(r"(<html.*</html>)", txt, re.S | re.I)
    if m: return m.group(1)
    m = re.search(r"(<html.*)", txt, re.S | re.I)
    if m: return m.group(1) + "\n</body></html>"
    return None

async def render_check(pg, html_path):
    await pg.goto(f"file://{html_path}")
    await pg.wait_for_timeout(450)
    contrast = await pg.evaluate(CONTRAST_JS)
    struct = await pg.evaluate(STRUCT_JS)
    if not contrast: return None
    fails = [r for r in contrast if not r["pass"]]
    return {"pct_pass": round(100*(len(contrast)-len(fails))/len(contrast), 1), **struct}

async def main():
    gguf = sys.argv[1]
    out_path = __file__.rsplit("/", 1)[0] + "/teacher_pairs_v4r5_raft.jsonl"
    from llama_cpp import Llama
    llm = Llama(model_path=gguf, n_ctx=8192, n_threads=int(os.environ.get("RAFT_THREADS", "7")), verbose=False, seed=-1)
    rows = []
    done = set()
    if os.path.exists(out_path):
        for line in open(out_path):
            r = json.loads(line)
            rows.append(r)
            if r.get("page"): done.add(r["brief"])
        print(f"resuming: {len(done)} valid pairs done", flush=True)
    tmpdir = Path("/tmp/raft_check"); tmpdir.mkdir(exist_ok=True)
    async with __import__('playwright.async_api', fromlist=['async_playwright']).async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 1600})
        for brief in BRIEFS_RAFT:
            if brief in done: continue
            got = None
            for attempt in range(3):
                r = llm.create_chat_completion(
                    [{"role": "user", "content": V2_PROMPT.format(brief=brief)}],
                    temperature=0.7, max_tokens=4096, seed=4000 + attempt*991 + len(rows)*7)
                txt = r["choices"][0]["message"]["content"]
                spec, _end = extract_json(txt)
                html = extract_html(txt)
                if not valid_spec(spec) or not html:
                    print(f"  {brief[:40]} try{attempt}: spec/html extract fail", flush=True)
                    continue
                if not copy_clean(html):
                    print(f"  {brief[:40]} try{attempt}: copy circularity fail", flush=True)
                    continue
                hp = tmpdir / "check.html"
                hp.write_text(html)
                m = await render_check(pg, str(hp))
                if not m:
                    print(f"  {brief[:40]} try{attempt}: render fail", flush=True)
                    continue
                ok = (m["pct_pass"] >= 90 and m["empty_boxes"] == 0
                      and m["word_count"] >= 120 and m["has_media_query"])
                print(f"  {brief[:40]} try{attempt}: contrast={m['pct_pass']}% words={m['word_count']} boxes={m['empty_boxes']} -> {'ACCEPT' if ok else 'reject'}", flush=True)
                if ok:
                    got = {"brief": brief, "spec": spec, "page": html, "temp": 0.7,
                           "raft_contrast": m["pct_pass"]}
                    break
            rows.append(got or {"brief": brief, "spec": None, "page": None})
            # incremental write for crash-safety
            with open(out_path, "w") as f:
                for row in rows:
                    f.write(json.dumps(row) + "\n")
            print(f"=== {len([r for r in rows if r.get('page')])} valid so far ===", flush=True)
        await b.close()
    print("RAFT-GEN-DONE", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
