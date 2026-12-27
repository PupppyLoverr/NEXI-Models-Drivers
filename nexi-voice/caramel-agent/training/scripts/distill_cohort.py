import argparse
import json
import os
from pathlib import Path
import random
import signal
import time
import wave

from generate import DATA, MANIFEST, ROOT, atomic_text, complete, lock


CORPUS = ROOT / "piper-finetune/corpus"


def live_workers():
    for pid_file in (ROOT / "logs").glob("*.pid"):
        pid = int(pid_file.read_text())
        try:
            cmd = (Path("/proc") / str(pid) / "cmdline").read_bytes().split(b"\0")
        except FileNotFoundError:
            continue
        if cmd[2:4] == [os.fsencode(ROOT / "generate.py"), b"worker"]:
            yield pid


def accepted():
    rows = [line.split("|", 1) for line in (DATA / "metadata.csv").read_text().splitlines()]
    assert len(rows) == len({clip for clip, _ in rows})
    seconds = 0.0
    for clip, _ in rows:
        assert complete(clip) and not (DATA / "rejects" / f"{clip}.json").exists(), clip
        with wave.open(str(DATA / "wav" / f"{clip}.wav")) as handle:
            seconds += handle.getnframes() / handle.getframerate()
    return rows, seconds


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("status", "stop", "freeze"))
    args = parser.parse_args()
    with lock(ROOT / "launch.lock"), lock(DATA / "metadata.lock"):
        rows, seconds = accepted()
        workers = list(live_workers())
        print(f"STATUS clips={len(rows)} audio_s={seconds:.2f} "
              f"rejects={len(list((DATA / 'rejects').glob('*.json')))} workers={len(workers)}", flush=True)
        if args.action == "status":
            return
        manifest = json.loads(MANIFEST.read_text())
        exhausted = len(rows) + len(list((DATA / "rejects").glob("*.json"))) == len(manifest)
        if args.action == "stop":
            if seconds < 3600 and not exhausted:
                if workers:
                    raise SystemExit(3)
                raise RuntimeError("Teacher workers disappeared before reaching the corpus target")
            for pid in workers:
                os.kill(pid, signal.SIGTERM)
            deadline = time.monotonic() + 30
            while list(live_workers()):
                if time.monotonic() >= deadline:
                    raise RuntimeError("Teacher cohort did not exit")
                time.sleep(0.1)
            return
        if workers or len(rows) <= 30:
            raise RuntimeError("Refusing to freeze with active workers or too few clips")
        if seconds < 3600 and not exhausted:
            raise SystemExit(3)
        if CORPUS.exists():
            raise RuntimeError(f"Already frozen: {CORPUS}")
        staging = CORPUS.with_name("corpus.staging")
        (staging / "wav").mkdir(parents=True, exist_ok=False)
        held = {clip for clip, _ in random.Random(697).sample(rows, 30)}
        for subset, test in (("metadata.csv", False), ("test.csv", True)):
            atomic_text(staging / subset, "".join(f"{clip}|{text}\n" for clip, text in rows
                                                 if (clip in held) == test))
        for clip, _ in rows:
            if clip not in held:
                (staging / "wav" / f"{clip}.wav").hardlink_to(DATA / "wav" / f"{clip}.wav")
        staging.rename(CORPUS)
        print(f"FROZEN train={len(rows) - len(held)} held_out={len(held)} path={CORPUS}", flush=True)


if __name__ == "__main__":
    main()
