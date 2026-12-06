"""Image engines. CPU-first honest tiering.

bk-sdm:  BK-SDM-small fp32 baseline (0.76B UNet) — tiny but weak quality,
         15-step floor (documented in BENCHMARKS.md).
sd-turbo: stabilityai/sd-turbo — adversarially distilled SD2.1, REAL 1-4 step
         generation at 512px. On CPU one UNet pass dominates cost, so 1-step
         turbo ≈ 15x less compute than the bk-sdm baseline for a much larger,
         much better image. This is the quality+speed upgrade tier.
"""
from __future__ import annotations

import torch


class BkSdmEngine:
    name = "bk-sdm-small"
    MODEL_ID = "nota-ai/bk-sdm-small"

    def __init__(self, model_id: str | None = None):
        from diffusers import (StableDiffusionImg2ImgPipeline,
                               StableDiffusionPipeline)
        self._p = StableDiffusionPipeline.from_pretrained(
            model_id or self.MODEL_ID, torch_dtype=torch.float32,
            safety_checker=None, requires_safety_checker=False)
        self._p.set_progress_bar_config(disable=True)
        self._i2i = StableDiffusionImg2ImgPipeline(**self._p.components)
        self._i2i.set_progress_bar_config(disable=True)

    def generate(self, prompt: str, steps: int = 15, size: int = 256,
                 seed: int = 7):
        g = torch.Generator("cpu").manual_seed(seed)
        return self._p(prompt, num_inference_steps=steps, height=size,
                       width=size, generator=g).images[0]

    def edit(self, image, prompt: str, steps: int = 15,
             strength: float = 0.6, seed: int = 7):
        g = torch.Generator("cpu").manual_seed(seed)
        return self._i2i(prompt, image=image, strength=strength,
                         num_inference_steps=steps, generator=g).images[0]


class SdTurboEngine:
    """stabilityai/sd-turbo — distilled, guidance-free, 1-4 steps at 512px.
    NOTE: turbo models must run with guidance_scale=0.0 and few steps;
    more steps or guidance actively hurts output."""
    name = "sd-turbo"
    MODEL_ID = "stabilityai/sd-turbo"

    def __init__(self, model_id: str | None = None):
        from diffusers import (AutoPipelineForImage2Image,
                               AutoPipelineForText2Image)
        self._p = AutoPipelineForText2Image.from_pretrained(
            model_id or self.MODEL_ID, torch_dtype=torch.float32,
            variant="fp32", safety_checker=None,
            requires_safety_checker=False)
        self._p.set_progress_bar_config(disable=True)
        self._i2i = AutoPipelineForImage2Image(**self._p.components)
        self._i2i.set_progress_bar_config(disable=True)

    def generate(self, prompt: str, steps: int = 1, size: int = 512,
                 seed: int = 7):
        g = torch.Generator("cpu").manual_seed(seed)
        return self._p(prompt, num_inference_steps=steps, height=size,
                       width=size, guidance_scale=0.0,
                       generator=g).images[0]

    def edit(self, image, prompt: str, steps: int = 2,
             strength: float = 0.5, seed: int = 7):
        g = torch.Generator("cpu").manual_seed(seed)
        return self._i2i(prompt, image=image, strength=strength,
                         num_inference_steps=steps, guidance_scale=0.0,
                         generator=g).images[0]


ENGINES = {"bk-sdm": BkSdmEngine, "sd-turbo": SdTurboEngine}


def load_engine(name: str = "bk-sdm"):
    return ENGINES[name]()
