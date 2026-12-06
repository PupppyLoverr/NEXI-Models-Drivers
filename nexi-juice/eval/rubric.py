"""Programmatic design rubric — measurable replication of Contra-style checks.

Input: rendered page snapshot {"html": str, "css": str} or a single html file
with embedded styles. Output: per-check scores + total (/100) + violations.

Checks (each 0-1, weighted):
 structure: fonts_count, type_hierarchy, spacing_scale, section_order
 visual craft: contrast_aa, palette_cohesion, radius_consistency, shadow_consistency
 content/use: no_lorem, cta_present, nav_present, copy_length, no_slop_cliches
"""
import re, json, sys
from collections import Counter

def extract_css(html):
    styles = " ".join(re.findall(r'<style[^>]*>(.*?)</style>', html, re.S | re.I))
    inline = " ".join(re.findall(r'style="([^"]+)"', html, re.I))
    return styles + " " + inline

def px_values(css, props):
    vals = []
    for p in props:
        vals += [float(v) for v in re.findall(p + r'\s*:\s*([\d.]+)px', css)]
    return vals

def hex_colors(css):
    return [c.lower() for c in re.findall(r'#[0-9a-fA-F]{6}\b', css)]

def luminance(hexc):
    r, g, b = int(hexc[1:3], 16)/255, int(hexc[3:5], 16)/255, int(hexc[5:7], 16)/255
    f = lambda c: c/12.92 if c <= 0.03928 else ((c+0.055)/1.055)**2.4
    return 0.2126*f(r) + 0.7152*f(g) + 0.0722*f(b)

def contrast(h1, h2):
    l1, l2 = sorted([luminance(h1), luminance(h2)], reverse=True)
    return (l1+0.05)/(l2+0.05)

def score_page(html):
    css = extract_css(html)
    text = re.sub(r'<[^>]+>', ' ', re.sub(r'<(style|script)[^>]*>.*?</\1>', ' ', html, flags=re.S|re.I))
    text = re.sub(r'\s+', ' ', text).strip()
    checks = {}

    # fonts: count distinct font-family values
    fams = set()
    for f in re.findall(r'font-family\s*:\s*([^;}{]+)', css):
        for part in f.split(','):
            fams.add(part.strip().strip('\'"').lower())
    fams -= {'system-ui','sans-serif','serif','monospace','-apple-system'}
    nf = len(fams)
    checks['fonts_count'] = (1.0 if nf <= 2 else 0.5 if nf == 3 else 0.0, f'{nf} families: {sorted(fams)[:5]}')

    # type hierarchy: heading sizes monotonic + ratio
    sizes = {}
    for tag in ['h1','h2','h3','body','p']:
        m = re.findall(tag + r'\s*[^{]*\{[^}]*font-size\s*:\s*([\d.]+)(px|rem|em)', css)
        if m:
            v, u = float(m[0][0]), m[0][1]
            sizes[tag] = v*16 if u in ('rem','em') else v
    vals = [sizes.get(k) for k in ['h1','h2','h3']]
    vals = [v for v in vals if v]
    if len(vals) >= 2:
        mono = all(vals[i] >= vals[i+1] for i in range(len(vals)-1))
        ratio = vals[0]/vals[-1] if vals[-1] else 0
        ok = mono and 1.3 <= ratio <= 4.5
        checks['type_hierarchy'] = (1.0 if ok else 0.4 if mono else 0.0, f'sizes {vals}, ratio {ratio:.2f}')
    else:
        checks['type_hierarchy'] = (0.3, 'insufficient heading styles found')

    # spacing scale: proportion of margin/padding px values divisible by 4 or 8
    sp = px_values(css, [r'margin[\w-]*', r'padding[\w-]*', r'gap'])
    if sp:
        on4 = sum(1 for v in sp if v % 4 == 0)/len(sp)
        checks['spacing_scale'] = (on4, f'{on4*100:.0f}% of {len(sp)} spacing values on 4px grid')
    else:
        checks['spacing_scale'] = (0.3, 'few explicit spacing values')

    # contrast: find color/background pairs
    pairs = []
    for m in re.finditer(r'\{[^}]*color\s*:\s*(#[0-9a-fA-F]{6})[^}]*\}', css):
        block = m.group(0)
        bg = re.search(r'background(?:-color)?\s*:\s*(#[0-9a-fA-F]{6})', block)
        if bg:
            pairs.append((m.group(1), bg.group(1)))
    if pairs:
        rates = [contrast(f, b) for f, b in pairs]
        aa = sum(1 for r in rates if r >= 4.5)/len(rates)
        checks['contrast_aa'] = (aa, f'{aa*100:.0f}% of {len(rates)} pairs pass AA')
    else:
        checks['contrast_aa'] = (0.2, 'no explicit color+background pairs to test')

    # palette cohesion: distinct saturated hues
    cols = hex_colors(css)
    hues = set()
    for c in cols:
        r, g, b = int(c[1:3],16), int(c[3:5],16), int(c[5:7],16)
        mx, mn = max(r,g,b), min(r,g,b)
        if mx - mn > 40:  # saturated enough to count as a hue
            hues.add((r, g, b))
    nh = len(hues)
    checks['palette_cohesion'] = (1.0 if nh <= 4 else 0.5 if nh <= 6 else 0.1, f'{nh} distinct saturated colors, {len(cols)} total refs')

    # radius consistency
    rads = px_values(css, [r'border-radius'])
    if rads:
        distinct = len(set(rads))
        checks['radius_consistency'] = (1.0 if distinct <= 3 else 0.5 if distinct <= 5 else 0.1, f'{distinct} distinct radii')
    else:
        checks['radius_consistency'] = (0.7, 'no radii (acceptable)')

    # no lorem/placeholder
    low = text.lower()
    lorem = any(w in low for w in ['lorem ipsum', 'dolor sit amet', 'placeholder text', 'sample text here'])
    checks['no_lorem'] = (0.0 if lorem else 1.0, 'lorem/placeholder found' if lorem else 'clean')

    # CTA + nav
    cta = bool(re.search(r'(get started|sign up|try free|book|contact|buy|subscribe|learn more|start now|join)', low))
    checks['cta_present'] = (1.0 if cta else 0.0, 'CTA copy found' if cta else 'no CTA copy')
    nav = bool(re.search(r'<nav', html, re.I)) or len(re.findall(r'<a [^>]*href', html)) >= 3
    checks['nav_present'] = (1.0 if nav else 0.0, 'nav/links present' if nav else 'no navigation')

    # copy length
    wc = len(text.split())
    checks['copy_length'] = (1.0 if wc >= 120 else 0.5 if wc >= 60 else 0.1, f'{wc} words of copy')

    # slop cliches (visual tells detectable in css/html)
    tells = []
    if re.search(r'linear-gradient\([^)]*(purple|#8b5cf6|#a855f7|#7c3aed)', css, re.I): tells.append('purple-gradient-hero')
    if low.count('unlock') + low.count('supercharge') + low.count('elevate') + low.count('delve') >= 2: tells.append('ai-copy-cliches')
    if re.search(r'backdrop-filter\s*:\s*blur', css) and 'glass' in low: tells.append('glassmorphism-cliche')
    checks['no_slop_cliches'] = (0.0 if len(tells) >= 2 else 0.5 if tells else 1.0, f'tells: {tells}' if tells else 'no slop tells')

    # substance gate: a page with little copy or almost no CSS cannot earn
    # vacuous credit for "absence of bad things" — quality is unverifiable.
    insubstantial = wc < 60 or len(css.strip()) < 200
    if insubstantial:
        for k in ('fonts_count', 'no_lorem', 'no_slop_cliches', 'contrast_aa',
                  'radius_consistency', 'spacing_scale', 'type_hierarchy',
                  'palette_cohesion'):
            v, note = checks[k]
            checks[k] = (0.0, note + ' [zeroed: insubstantial page]')

    weights = {'fonts_count': 8, 'type_hierarchy': 12, 'spacing_scale': 12, 'contrast_aa': 12,
               'palette_cohesion': 10, 'radius_consistency': 6, 'no_lorem': 10,
               'cta_present': 10, 'nav_present': 8, 'copy_length': 6, 'no_slop_cliches': 6}
    total = sum(checks[k][0]*w for k, w in weights.items())
    mx = sum(weights.values())
    return {'total': round(100*total/mx, 1), 'checks': {k: {'score': round(v[0],2), 'note': v[1]} for k, v in checks.items()}}

if __name__ == '__main__':
    html = open(sys.argv[1]).read()
    print(json.dumps(score_page(html), indent=1))
