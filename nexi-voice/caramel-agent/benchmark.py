import argparse
import json
from pathlib import Path
import subprocess
import sys
from statistics import median
from threading import Event, Thread

import psutil


def windows_memory(process):
    working_set = pagefile = 0
    for member in [process, *process.children(recursive=True)]:
        try:
            info = member.memory_info()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        working_set = max(working_set, info.peak_wset)
        pagefile = max(pagefile, info.peak_pagefile)
    return working_set, pagefile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--voice", type=Path)
    parser.add_argument("--stt", choices=("tiny.en", "base.en"), default="tiny.en")
    parser.add_argument("--threads", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("wav", nargs="+")
    args = parser.parse_args()
    command = [sys.executable, str(Path(__file__).with_name("agent.py")),
               "--llm", str(args.llm), "--out", str(args.out), "--stt", args.stt,
               "--threads", str(args.threads)]
    if args.voice is not None:
        command.extend(("--voice", str(args.voice)))
    child = subprocess.Popen([*command, "--wav", *args.wav], stdout=subprocess.PIPE, text=True)
    process = psutil.Process(child.pid)
    windows = sys.platform == "win32"
    peak = peak_pagefile = 0
    stop = Event()

    def sample():
        nonlocal peak, peak_pagefile
        while not stop.wait(0.005):
            try:
                if windows:
                    working_set, pagefile = windows_memory(process)
                    peak = max(peak, working_set)
                    peak_pagefile = max(peak_pagefile, pagefile)
                else:
                    peak = max(peak, process.memory_info().rss)
            except psutil.NoSuchProcess:
                return

    monitor = Thread(target=sample)
    monitor.start()
    try:
        turns = []
        for line in child.stdout:
            print(line.rstrip(), flush=True)
            turns.append(json.loads(line))
        if child.wait() or not turns or any("error" in row for row in turns):
            raise SystemExit("Benchmark did not produce audio for each detected turn")
    finally:
        stop.set()
        monitor.join()
    keys = ("endpoint_s", "stt_s", "llm_s", "tts_s", "first_audio_s")
    result = {f"median_{key}": round(median(row[key] for row in turns), 3) for key in keys}
    memory = (dict(peak_wset_mib=round(peak / 2**20, 1),
                   peak_pagefile_mib=round(peak_pagefile / 2**20, 1))
              if windows else dict(peak_mib=round(peak / 2**20, 1)))
    print(json.dumps(dict(turns=len(turns), **memory, **result)))


if __name__ == "__main__":
    main()
