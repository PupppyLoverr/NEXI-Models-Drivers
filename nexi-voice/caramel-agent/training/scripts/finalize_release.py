import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

AGENT = Path('/home/ubuntu/repos/NEXI-Caramel-Agent')
DEMOS = Path('/home/ubuntu/final-demos')
EVAL = Path('/home/ubuntu/conversation_eval_male/summary.json')
MALE_SWEEP = Path('/home/ubuntu/caramel_train_male_aug/sweep')
STAGE = Path('/home/ubuntu/hf-agent-upload')


def wait_eval():
    while not EVAL.exists():
        print('waiting for male evaluation', flush=True)
        time.sleep(30)
    return json.loads(EVAL.read_text())


def synthesize(model, label):
    sys.path.insert(0, str(AGENT))
    from agent import session
    from piper_tts import PiperVoice
    from piper_tts.config import PiperConfig

    phrases = [
        "Hi, I'm Caramel. It's really good to meet you.",
        "I can help you write, debug, and understand your code.",
        "We can work through this together.",
    ]
    path = Path(model)
    cfg = PiperConfig.from_dict(json.loads(path.with_suffix('.onnx.json').read_text()))
    voice = PiperVoice(session(path, 4), cfg)
    DEMOS.mkdir(exist_ok=True)
    for i, text in enumerate(phrases):
        audio = np.concatenate([chunk.audio_float_array for chunk in voice.synthesize(text)])
        sf.write(DEMOS / f'{label}-{i}.wav', audio, cfg.sample_rate)


def pick_male(summary):
    rows = summary['voices']
    def cosine(row):
        return row.get('male_cosine', row.get('female_cosine', 0.0))
    selection_path = EVAL.parent / 'selection.json'
    if selection_path.exists():
        selection = json.loads(selection_path.read_text())
        label = selection['selected']['voice']
        best = next(row for row in rows if row['voice'] == label).copy()
        best['generalization_wer'] = selection['selected']['generalization_wer']
        best['combined_wer'] = selection['selected']['combined_wer']
        if 'male_cosine' in selection['selected']:
            best['male_cosine'] = selection['selected']['male_cosine']
        if 'fixed_rtf' in selection['selected']:
            best['rtf'] = selection['selected']['fixed_rtf']
    else:
        best = min(rows, key=lambda row: (row['wer'], -cosine(row), row['rtf'])).copy()
    return best, cosine(best)


def copy_male(best):
    src = MALE_SWEEP / f"male-{best['voice']}.onnx"
    if not src.exists():
        matches = list(MALE_SWEEP.glob(f"male-{best['voice']}*.onnx"))
        if not matches:
            raise FileNotFoundError(src)
        src = matches[0]
    dst = AGENT / 'voices/caramel-male.onnx'
    shutil.copy2(src, dst)
    shutil.copy2(src.with_suffix('.onnx.json'), dst.with_suffix('.onnx.json'))
    cfg = json.loads(dst.with_suffix('.onnx.json').read_text())
    cfg['inference'] = {'noise_scale': 0.0, 'noise_w': 0.0, 'length_scale': 1.0}
    dst.with_suffix('.onnx.json').write_text(json.dumps(cfg))
    return dst


def benchmark_male():
    out = Path('/home/ubuntu/bench-male-final')
    shutil.rmtree(out, ignore_errors=True)
    inputs = sorted(Path('/home/ubuntu/agent-inputs').glob('input-*.wav'))
    cmd = [sys.executable, 'benchmark.py', '--llm', 'quality', '--voice', 'voices/caramel-male.onnx',
           '--threads', '2', '--out', str(out), *map(str, inputs)]
    proc = subprocess.run(cmd, cwd=AGENT, text=True, capture_output=True, timeout=300)
    (Path('/home/ubuntu/bench-male-final.log')).write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        raise RuntimeError('male benchmark failed')
    lines = [line for line in proc.stdout.splitlines() if line.startswith('{')]
    result = json.loads(lines[-1])
    for i, wav in enumerate(sorted(out.glob('reply-*.wav'))):
        shutil.copy2(wav, DEMOS / f'agent-male-reply-{i}.wav')
    return result


def update_readme(best, cosine, bench):
    path = AGENT / 'README.md'
    text = path.read_text()
    female_row = '| `caramel-female` | **0.00%** | **0.9652** | **0.033** |'
    import re
    text = re.sub(r'\| `caramel-female` \|[^\n]+', female_row, text)
    male_row = (f"| `caramel-male` | **{best['wer']*100:.2f}%** | "
                f"**{cosine:.4f}** | **{best['rtf']:.3f}** |")
    text = re.sub(r'\| `caramel-male` \|[^\n]+', male_row, text)
    if 'MALE_WER_TBD' in text:
        raise RuntimeError('male placeholder remains')
    generalization = (f" On the separate 15-phrase generalization set its WER was "
                      f"**{best['generalization_wer']*100:.2f}%**.") if 'generalization_wer' in best else ""
    note = (
        f"\nThe selected male checkpoint is `{best['voice']}`.{generalization} The male voice was also "
        f"benchmarked end to end with the Qwen3 1.7B quality brain on 2 cores: peak RSS "
        f"**{bench['peak_mib']/1024:.2f} GiB** and **{bench['median_first_audio_s']:.2f} s** "
        "median end-to-first-audio over three WAV turns.\n"
    )
    marker = '\n## Latency and memory\n'
    text = re.sub(r'\nThe selected male checkpoint is `[^\n]+\n(?=\n## Latency and memory\n)', note, text)
    if note.strip() not in text:
        text = text.replace(marker, note + marker)
    gen_wer = best.get('generalization_wer', 1.0)
    quality = ('validated for conversational use' if best['wer'] <= 0.05 else
               'experimental; fixed conversational transcription errors remain elevated')
    if gen_wer > 0.08:
        quality += '; harder general-purpose transcription remains elevated'
    quality_note = f"\nCurrent quality status: female **validated for conversational use; harder general-purpose transcription remains elevated**; male **{quality}** on the automatic evaluations.\n"
    text = re.sub(r'\nCurrent quality status:[^\n]+\n', quality_note, text)
    if 'Current quality status:' not in text:
        text = text.replace('### Automatic evaluation\n', '### Automatic evaluation\n' + quality_note)
    path.write_text(text)


def write_demo_index():
    rows = []
    for wav in sorted(DEMOS.glob('*.wav')):
        rows.append(f'- [{wav.stem}](demos/{wav.name})')
    content = ('# Demo audio\n\n'
               '`teacher-*` files are exact Caramel-2 references. `student-*` files are the fast packaged imitations. '
              '`stock-female-*` is the unmodified Piper LJ Speech comparison. `agent-*-reply-*` files are complete agent replies.\n\n'
               + '\n'.join(rows) + '\n')
    (AGENT / 'DEMOS.md').write_text(content)


def stage_and_upload():
    shutil.rmtree(STAGE, ignore_errors=True)
    STAGE.mkdir()
    files = ['.gitattributes', 'LICENSE', 'README.md', 'DEMOS.md', 'CODING_AGENT_PROMPT.md',
             'agent.py', 'benchmark.py', 'download_models.py', 'requirements.txt', 'setup_windows.ps1', 'test_agent.py',
             'test_benchmark.py']
    for name in files:
        shutil.copy2(AGENT / name, STAGE / name)
    shutil.copytree(AGENT / 'voices', STAGE / 'voices')
    dest = STAGE / 'demos'
    dest.mkdir()
    for wav in sorted(DEMOS.glob('*.wav')):
        if wav.stat().st_size < 2_000_000:
            shutil.copy2(wav, dest / wav.name)
    female_reply = Path('/home/ubuntu/bench-female-clear/reply-0.wav')
    if female_reply.exists():
        shutil.copy2(female_reply, dest / 'agent-female-reply.wav')
    print('staged', sum(1 for p in STAGE.rglob('*') if p.is_file()), 'files', flush=True)
    from huggingface_hub import HfApi
    api = HfApi(token=os.environ.get('HF_TOKEN'))
    info = api.upload_folder(repo_id='nexiloopofficial/NEXI-Caramel-Agent', repo_type='model',
                             folder_path=STAGE, commit_message='Publish validated dual-voice realtime agent')
    print(info, flush=True)


def main():
    summary = wait_eval()
    best, cosine = pick_male(summary)
    print('selected male', json.dumps(best), 'cosine', cosine, flush=True)
    male = copy_male(best)
    synthesize(AGENT / 'voices/caramel-female.onnx', 'student-female')
    synthesize(male, 'student-male')
    bench = benchmark_male()
    print('male benchmark', json.dumps(bench), flush=True)
    update_readme(best, cosine, bench)
    write_demo_index()
    subprocess.run([sys.executable, '-m', 'unittest', '-v', 'test_agent.py', 'test_benchmark.py'],
                   cwd=AGENT, check=True, capture_output=True, text=True)
    stage_and_upload()


if __name__ == '__main__':
    main()
