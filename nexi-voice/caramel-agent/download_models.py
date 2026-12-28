import argparse
from pathlib import Path
from urllib.request import urlretrieve

from huggingface_hub import hf_hub_download, snapshot_download


ROOT = Path(__file__).resolve().parent / "models"
LLMS = {
    "0.5": ("bartowski/Qwen2.5-0.5B-Instruct-GGUF", "Qwen2.5-0.5B-Instruct-Q4_K_M.gguf",
            "41ba88dbac95fed2528c92514c131d73eb5a174b"),
    "1.5": ("bartowski/Qwen2.5-1.5B-Instruct-GGUF", "Qwen2.5-1.5B-Instruct-Q4_K_M.gguf",
            "9eadc66189c7641e1ddd226b8267a9119b2ce2d4"),
    "1.7": ("unsloth/Qwen3-1.7B-GGUF", "Qwen3-1.7B-Q4_K_M.gguf",
            "d7f544eead698dbd1f15126ef60b45a1e1933222"),
}
VOICE = "en_US-ljspeech-medium"
STT = {
    "tiny.en": "0d3d19a32d3338f10357c0889762bd8d64bbdeba",
    "base.en": "3d3d5dee26484f91867d81cb899cfcf72b96be6c",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", choices=LLMS, default="1.7")
    parser.add_argument("--stt", choices=STT, default="tiny.en")
    parser.add_argument("--stock-piper", action="store_true",
                        help="also download the stock LJ Speech comparison voice")
    args = parser.parse_args()
    ROOT.mkdir(exist_ok=True)
    repo, filename, revision = LLMS[args.llm]
    if not (ROOT / filename).exists():
        hf_hub_download(repo, filename, revision=revision, local_dir=ROOT)
    stt_dir = ROOT / args.stt
    if not (stt_dir / "model.bin").exists():
        snapshot_download(f"Systran/faster-whisper-{args.stt}",
                          revision=STT[args.stt], local_dir=stt_dir,
                          allow_patterns=["*.json", "model.bin", "vocabulary.txt"])
    if args.stock_piper:
        for suffix in (".onnx", ".onnx.json"):
            hf_hub_download("rhasspy/piper-voices", f"en/en_US/ljspeech/medium/{VOICE}{suffix}",
                            revision="97f2183611472245675bc257b5849a85ad0e853e", local_dir=ROOT)
    vad = ROOT / "silero_vad.onnx"
    if not vad.exists():
        part = vad.with_suffix(".part")
        urlretrieve("https://raw.githubusercontent.com/snakers4/silero-vad/"
                    "446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/"
                    "src/silero_vad/data/silero_vad.onnx", part)
        part.replace(vad)


if __name__ == "__main__":
    main()
