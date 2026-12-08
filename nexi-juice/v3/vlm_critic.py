"""Independent VLM critic — moondream2 (small enough for CPU) judges rendered
screenshots against the brief. Independent of the generator: separate model,
visual input not text. Cost ~2-3min/image on CPU — used on a subset.
Usage: vlm_critic.py <screenshot> <brief>
"""
import sys, json

PROMPT = """You are an expert design critic evaluating a webpage screenshot against this brief:
"{brief}"

Rate 1-10 on each: (a) visual hierarchy and typography quality, (b) color/palette appropriateness for THIS brief, (c) layout composition and spacing, (d) originality (not generic template), (e) brief adherence. Then one sentence of overall judgment.
Format exactly: hierarchy: N, palette: N, composition: N, originality: N, adherence: N, judgment: <sentence>"""

def critique(png_path, brief):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from PIL import Image
    model_id = "vikhyatk/moondream2"
    model = AutoModelForCausalLM.from_pretrained(model_id, trust_remote_code=True,
                                                 torch_dtype=torch.float32)
    tok = AutoTokenizer.from_pretrained(model_id)
    img = Image.open(png_path)
    enc = model.encode_image(img)
    answer = model.answer_question(enc, PROMPT.format(brief=brief), tok)
    return answer

if __name__ == "__main__":
    print(critique(sys.argv[1], sys.argv[2]))
