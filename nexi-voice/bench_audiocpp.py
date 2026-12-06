"""Measured bench for the audio.cpp voice stack (Ming3 TTS + Moonshine STT).
For each config: wall time, RTF, and peak RSS of the audiocpp child process
(read from /proc while running). Honest CPU-only numbers, no publisher claims.
Usage: bench_audiocpp.py <audiocpp_cli_path> <out.json>
"""
import json, subprocess, sys, time, os, threading
from pathlib import Path

def peak_rss_watcher(pid, acc):
    peak = 0
    while acc["run"]:
        try:
            with open(f"/proc/{pid}/status") as f:
                for line in f:
                    if line.startswith("VmRSS"):
                        kb = int(line.split()[1])
                        peak = max(peak, kb)
        except Exception:
            break
        time.sleep(0.05)
    acc["peak_kb"] = peak

def measure(cmd, timeout=1800):
    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    acc = {"run": True, "peak_kb": 0}
    th = threading.Thread(target=peak_rss_watcher, args=(proc.pid, acc))
    th.start()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    acc["run"] = False
    th.join()
    dt = time.perf_counter() - t0
    return dt, acc["peak_kb"] / 1e6, proc.returncode  # gb

def wav_seconds(path):
    import wave
    try:
        with wave.open(path) as w:
            return w.getnframes() / w.getframerate()
    except Exception:
        return None

def main():
    cli, outj = sys.argv[1], sys.argv[2]
    results = {}
    tmp = Path("/tmp/acpp_bench"); tmp.mkdir(exist_ok=True)

    ming = os.environ.get("MING3_GGUF")
    if ming and os.path.exists(ming):
        for name, extra in [
            ("plain", []),
            ("emotion_happy", ["--request-option", "template_name=emotion",
                               "--request-option", "emotion=happy"]),
            ("emotion_sad", ["--request-option", "template_name=emotion",
                             "--request-option", "emotion=sad"]),
            ("voice_design", ["--task", "vdes", "--request-option",
                              "instruct=A warm excited young woman, fast paced, energetic"]),
        ]:
            wav = str(tmp / f"ming_{name}.wav")
            cmd = [cli, "--family", "ming3_tts", "--backend", "cpu",
                   "--model", ming, "--text",
                   "Good evening. The harbor is quiet tonight, and the last ferry has already left.",
                   "--out", wav, "--request-option", "language=en"] + extra
            dt, rss, rc = measure(cmd)
            secs = wav_seconds(wav)
            results[f"ming3_tts_{name}"] = {
                "wall_s": round(dt, 2), "peak_rss_gb": round(rss, 2),
                "audio_s": secs, "rtf": round(dt / secs, 2) if secs else None,
                "rc": rc, "wav": wav}
            print(f"ming3 {name}: {dt:.1f}s rss={rss:.2f}GB rtf={results[f'ming3_tts_{name}']['rtf']}", flush=True)

    moon = os.environ.get("MOONSHINE_GGUF")
    test_wav = os.environ.get("STT_TEST_WAV")
    if moon and os.path.exists(moon) and test_wav and os.path.exists(test_wav):
        txt_out = str(tmp / "stt.txt")
        cmd = [cli, "--task", "asr", "--family", "moonshine_asr", "--model", moon,
               "--backend", "cpu", "--audio", test_wav, "--text-out", txt_out]
        dt, rss, rc = measure(cmd)
        transcript = open(txt_out).read().strip() if os.path.exists(txt_out) else ""
        results["moonshine_cpp_stt"] = {"wall_s": round(dt, 2), "peak_rss_gb": round(rss, 2),
                                        "transcript": transcript, "rc": rc}
        print(f"moonshine cpp: {dt:.1f}s rss={rss:.2f}GB transcript={transcript[:60]!r}", flush=True)

    json.dump(results, open(outj, "w"), indent=1)
    print(f"wrote {outj}")

if __name__ == "__main__":
    main()
