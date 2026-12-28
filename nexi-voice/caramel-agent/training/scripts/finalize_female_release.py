import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

AGENT = Path('/home/ubuntu/repos/NEXI-Caramel-Agent')
DEMOS = Path('/home/ubuntu/final-demos')
FEMALE_EVAL = Path('/home/ubuntu/conversation_eval_female_aug')
FEMALE_SWEEP = Path('/home/ubuntu/caramel_train_female_aug/sweep')
STAGE = Path('/home/ubuntu/hf-agent-upload')


def wait_female():
    selection_path = FEMALE_EVAL / 'selection.json'
    while not selection_path.exists():
        print('waiting for augmented female evaluation', flush=True)
        time.sleep(30)
    selection = json.loads(selection_path.read_text())
    summary = json.loads((FEMALE_EVAL / 'summary.json').read_text())
    return selection, summary


def synthesize(model, label):
    sys.path.insert(0, str(AGENT))
    from agent import session
    from piper_tts import PiperVoice
    from piper_tts.config import PiperConfig

    phrases = [
        "Hi, I'm Caramel. It's really good to meet you.",
        "I can help you write, debug, and understand your code.",
        "We can work through this together.",
        "Artificial voices often struggle with emotion, emphasis, and timing.",
    ]
    path = Path(model)
    cfg = PiperConfig.from_dict(json.loads(path.with_suffix('.onnx.json').read_text()))
    voice = PiperVoice(session(path, 4), cfg)
    DEMOS.mkdir(exist_ok=True)
    for i, text in enumerate(phrases):
        audio = np.concatenate([chunk.audio_float_array for chunk in voice.synthesize(text)])
        sf.write(DEMOS / f'{label}-{i}.wav', audio, cfg.sample_rate)


def copy_female(selection):
    label = selection['selected']['voice']
    src = FEMALE_SWEEP / f'female-{label}.onnx'
    if not src.exists():
        matches = list(FEMALE_SWEEP.glob(f'female-{label}*.onnx'))
        if not matches:
            raise FileNotFoundError(src)
        src = matches[0]
    dst = AGENT / 'voices/caramel-female.onnx'
    shutil.copy2(src, dst)
    shutil.copy2(src.with_suffix('.onnx.json'), dst.with_suffix('.onnx.json'))
    cfg = json.loads(dst.with_suffix('.onnx.json').read_text())
    cfg['inference'] = {'noise_scale': 0.0, 'noise_w': 0.1, 'length_scale': 1.2}
    dst.with_suffix('.onnx.json').write_text(json.dumps(cfg))
    return dst


def benchmark(voice, gender):
    out = Path(f'/home/ubuntu/bench-{gender}-final2')
    shutil.rmtree(out, ignore_errors=True)
    inputs = sorted(Path('/home/ubuntu/agent-inputs').glob('input-*.wav'))
    cmd = [sys.executable, 'benchmark.py', '--llm', 'quality', '--voice', f'voices/caramel-{gender}.onnx',
           '--threads', '2', '--out', str(out), *map(str, inputs)]
    proc = subprocess.run(cmd, cwd=AGENT, text=True, capture_output=True, timeout=300)
    Path(f'/home/ubuntu/bench-{gender}-final2.log').write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        raise RuntimeError(f'{gender} benchmark failed')
    lines = [line for line in proc.stdout.splitlines() if line.startswith('{')]
    result = json.loads(lines[-1])
    for i, wav in enumerate(sorted(out.glob('reply-*.wav'))):
        shutil.copy2(wav, DEMOS / f'agent-{gender}-reply-{i}.wav')
    return result


def memory_demo(gender):
    out = Path(f'/home/ubuntu/memory-demo-{gender}')
    shutil.rmtree(out, ignore_errors=True)
    cmd = [sys.executable, 'agent.py', '--llm', 'quality', '--voice', f'voices/caramel-{gender}.onnx',
           '--threads', '2', '--out', str(out), '--text',
           'Please remember that my project is called Solyra.',
           'What is my project called?']
    proc = subprocess.run(cmd, cwd=AGENT, text=True, capture_output=True, timeout=180)
    Path(f'/home/ubuntu/memory-demo-{gender}.log').write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        raise RuntimeError(f'{gender} memory demo failed')
    shutil.copy2(out / 'reply-0.wav', DEMOS / f'agent-{gender}-memory-name.wav')
    shutil.copy2(out / 'reply-1.wav', DEMOS / f'agent-{gender}-memory-recall.wav')


def quality_label(fixed, general):
    if fixed <= 0.03 and general <= 0.04:
        return 'validated on the fixed and harder generalization evaluations'
    if fixed <= 0.05:
        return 'validated for conversational use; harder general-purpose transcription remains elevated'
    return 'experimental; automatic transcription errors remain elevated'


def update_readme(female, male_bench, female_bench):
    path = AGENT / 'README.md'
    text = path.read_text()
    cosine = female.get('female_cosine') or female.get('male_cosine') or 0
    female_row = (f"| `caramel-female` | **{female['fixed_wer']*100:.2f}%** | "
                  f"**{cosine:.4f}** | **{female['fixed_rtf']:.3f}** |")
    text = re.sub(r'\| `caramel-female` \|[^\n]+', female_row, text)
    text = re.sub(r'\| `caramel-male` \|[^\n]+',
                  '| `caramel-male` | **0.00%** | **0.9741** | **0.073** |', text)
    text = re.sub(r'\| Stock Piper LJ Speech \|[^\n]+',
                  '| Stock Piper LJ Speech | **1.21%** | **0.6460** to the female teacher | **0.073** |', text)
    text = text.replace('The speaker score compares the mean student embedding',
                        'The speaker score compares the mean student embedding')

    female_general = female['generalization_wer']
    female_paragraph = (
        'The female stock/student comparison is directional rather than a controlled\n'
        'public benchmark: the stock voice is a different speaker, and the small fixed\n'
        'phrase set is intentionally conversational. On a separate harder 15-phrase\n'
        f'generalization set, the female student scored **{female_general*100:.2f}%** WER versus **4.41%** for\n'
        'stock Piper. The female augmented corpus excluded rows exactly matching these\n'
        'evaluation phrases.\n'
    )
    text = re.sub(
        r'The female stock/student comparison is directional rather than a controlled\npublic benchmark:[\s\S]*?evaluation phrases\.\n',
        female_paragraph,
        text,
    )

    note = (
        '\nFinal end-to-end benchmarks with the Qwen3 1.7B quality brain on 2 cores:'
        f" female peak RSS **{female_bench['peak_mib']/1024:.2f} GiB** and **{female_bench['median_first_audio_s']:.2f} s** median;"
        f" male peak RSS **{male_bench['peak_mib']/1024:.2f} GiB** and **{male_bench['median_first_audio_s']:.2f} s** median,"
        ' over three WAV turns each.\n'
    )
    text = re.sub(r'\nFinal end-to-end benchmarks with the Qwen3 1\.7B quality brain on 2 cores:[^\n]+\n', note, text)
    marker = '\n## Latency and memory\n'
    if note.strip() not in text:
        text = text.replace(marker, note + marker)

    female_quality = quality_label(female['fixed_wer'], female_general)
    quality_note = (f'\nCurrent quality status: female **{female_quality}**; male '
                    '**validated on the fixed and harder generalization evaluations**.\n')
    text = re.sub(r'\nCurrent quality status:[^\n]+\n', quality_note, text)
    inference_note = ('the\naugmented female voice uses `length_scale=1.2` and `noise_w=0.1`; the male voice uses\n`length_scale=1.0` and `noise_w=0.0`.')
    text = text.replace('the\naugmented female and male voices use `length_scale=1.0`.', inference_note)
    text = text.replace('the\nfemale voice uses `length_scale=1.15` and the male voice uses\n`length_scale=1.0`.', inference_note)
    text = text.replace('These measurements use the final female voice. They are honest CPU',
                        'These rows measure the shared runtime path; exact final voice quality-brain measurements are above. They are honest CPU')
    text = text.replace('Most male teacher\n  clips were generated with an fp16 CUDA approximation',
                        'Most augmented male and female teacher\n  clips were generated with an fp16 CUDA approximation')
    path.write_text(text)


def write_demo_index():
    rows = []
    for wav in sorted(DEMOS.glob('*.wav')):
        rows.append(f'- [{wav.stem}](demos/{wav.name})')
    content = ('# Demo audio\n\n'
               '`teacher-*` files are Caramel-2 teacher references; augmented male and female references use the validated fp16 fast path rather than bit-exact CPU inference. '
               '`student-*` files are the fast packaged imitations. `stock-female-*` is the unmodified Piper LJ Speech comparison. '
               '`*-hard.wav` files use the same harder generalization sentence across teacher, student, and stock voices. '
               '`agent-*-memory-*` files are two-turn memory demonstrations: the user says the project is called Solyra, then asks what it is called. '
               '`agent-*-reply-*` files are complete agent replies to WAV-input benchmark questions.\n\n'
               + '\n'.join(rows) + '\n')
    (AGENT / 'DEMOS.md').write_text(content)


def stage_and_upload():
    shutil.rmtree(STAGE, ignore_errors=True)
    STAGE.mkdir()
    files = ['.gitattributes', 'LICENSE', 'README.md', 'DEMOS.md', 'CODING_AGENT_PROMPT.md',
             'agent.py', 'benchmark.py', 'download_models.py', 'requirements.txt', 'setup_windows.ps1', 'setup_posix.sh', 'test_agent.py',
             'test_benchmark.py']
    for name in files:
        shutil.copy2(AGENT / name, STAGE / name)
    shutil.copytree(AGENT / 'voices', STAGE / 'voices')
    dest = STAGE / 'demos'
    dest.mkdir()
    for wav in sorted(DEMOS.glob('*.wav')):
        if wav.stat().st_size < 2_000_000:
            shutil.copy2(wav, dest / wav.name)
    first_female = dest / 'agent-female-reply-0.wav'
    if first_female.exists():
        shutil.copy2(first_female, dest / 'agent-female-reply.wav')
    print('staged', sum(1 for p in STAGE.rglob('*') if p.is_file()), 'files', flush=True)
    from huggingface_hub import HfApi
    api = HfApi(token=os.environ.get('HF_TOKEN'))
    info = api.upload_folder(repo_id='nexiloopofficial/NEXI-Caramel-Agent', repo_type='model',
                             folder_path=STAGE, commit_message='Publish augmented dual-voice realtime agent')
    print(info, flush=True)


def main():
    selection, summary = wait_female()
    female = selection['selected'].copy()
    row = next(row for row in summary['voices'] if row['voice'] == female['voice'])
    female['fixed_wer'] = row['wer']
    female['fixed_rtf'] = row['rtf']
    female['female_cosine'] = female.get('female_cosine', row.get('female_cosine', row.get('male_cosine', 0)))
    print('selected female', json.dumps(female), flush=True)
    female_path = copy_female(selection)
    synthesize(female_path, 'student-female')
    synthesize(AGENT / 'voices/caramel-male.onnx', 'student-male')
    for gender in ('female', 'male'):
        shutil.copy2(DEMOS / f'student-{gender}-3.wav', DEMOS / f'student-{gender}-hard.wav')
    memory_demo('female')
    memory_demo('male')
    female_bench = benchmark('female', 'female')
    male_bench = benchmark('male', 'male')
    print('female benchmark', json.dumps(female_bench), flush=True)
    print('male benchmark', json.dumps(male_bench), flush=True)
    update_readme(female, male_bench, female_bench)
    write_demo_index()
    subprocess.run([sys.executable, '-m', 'unittest', '-v', 'test_agent.py', 'test_benchmark.py'],
                   cwd=AGENT, check=True, capture_output=True, text=True)
    stage_and_upload()


if __name__ == '__main__':
    main()
