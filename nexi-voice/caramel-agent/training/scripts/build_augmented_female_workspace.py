import json
import os
import re
import shutil
import sys
from pathlib import Path

# Build a combined female training corpus from the conversational corpus, the
# broader diverse corpus, and the best audited clips from the original LJ run.
# Clips whose text exactly matches an automatic-evaluation phrase are excluded
# to keep the final WER evaluation honest.

sys.path.insert(0, '/home/ubuntu/caramel_distill')
from evaluate_voice_final import PHRASES, edits, words
import evaluate_generalization

OUT = Path('/home/ubuntu/caramel_train_female_aug')
SOURCES = [
    Path('/home/ubuntu/caramel_gen_female'),
    Path('/home/ubuntu/caramel_gen_female_name'),
]
OLD = Path('/home/ubuntu/caramel_distill')
BASE = Path('/home/ubuntu/caramel_distill_strict')
eval_keys = {tuple(words(text)) for text in PHRASES} | {tuple(words(text)) for text in evaluate_generalization.PHRASES}


def audit_rows(root):
    rows = {}
    for report in (root / 'logs').glob('*audit*.jsonl'):
        for line in report.read_text().splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if 'id' in row and 'wer' in row:
                rows[row['id']] = row
    return rows


def perfect_from(root, metadata_path=None):
    audits = audit_rows(root)
    metadata = metadata_path or root / 'dataset/metadata.csv'
    selected = []
    rejected = []
    if not metadata.exists():
        return selected, rejected
    for line in metadata.read_text().splitlines():
        clip, text = line.split('|', 1)
        source = root / 'dataset/wav' / f'{clip}.wav'
        row = audits.get(clip)
        exact = row and edits(words(row.get('text', text)), words(row.get('transcript', ''))) == 0
        if exact and source.is_file():
            selected.append((clip, text, source))
        elif source.is_file():
            rejected.append((clip, row['wer'] if row else None))
    return selected, rejected


def main():
    OUT.mkdir(exist_ok=True)
    selected = []
    rejected = []
    seen_text = set()
    for root in SOURCES:
        part, bad = perfect_from(root)
        rejected.extend(bad)
        for clip, text, source in part:
            key = tuple(words(text))
            if key in eval_keys or key in seen_text:
                continue
            seen_text.add(key)
            selected.append((clip, text, source))
    old_part, old_bad = perfect_from(OLD, OLD / 'dataset/metadata.csv')
    rejected.extend(old_bad)
    for clip, text, source in old_part:
        key = tuple(words(text))
        if key in eval_keys or key in seen_text:
            continue
        seen_text.add(key)
        selected.append((clip, text, source))
    if len(selected) < 100:
        raise SystemExit(f'not enough perfect clips: {len(selected)}')

    corpus = OUT / 'piper-finetune/corpus'
    wavdir = corpus / 'wav'
    shutil.rmtree(corpus, ignore_errors=True)
    wavdir.mkdir(parents=True)
    with (corpus / 'metadata.csv').open('w') as fh:
        for clip, text, source in selected:
            target = wavdir / f'{clip}.wav'
            try:
                os.link(source, target)
            except FileExistsError:
                pass
            fh.write(f'{clip}|{text}\n')

    shutil.copy2(BASE / 'train_distilled.py', OUT / 'train_distilled.py')
    train_text = (OUT / 'train_distilled.py').read_text()
    marker = '        ModelCheckpoint(dirpath=checkpoint_dir, monitor=None, save_top_k=1, every_n_epochs=1,\n                        filename="last", enable_version_counter=False),\n'
    replacement = marker + '        ModelCheckpoint(dirpath=checkpoint_dir, monitor=None, save_top_k=-1, every_n_epochs=2,\n                        filename="epoch-{epoch:03d}", auto_insert_metric_name=False, enable_version_counter=False),\n'
    if 'every_n_epochs=2' not in train_text:
        if marker not in train_text:
            raise SystemExit('checkpoint marker not found')
        (OUT / 'train_distilled.py').write_text(train_text.replace(marker, replacement))
    for name in ('piper-venv', 'lj-med_1000.ckpt'):
        dest = OUT / name
        if dest.exists() or dest.is_symlink():
            dest.unlink()
        dest.symlink_to(BASE / name)
    pf = OUT / 'piper-finetune'
    pf.mkdir(exist_ok=True)
    shutil.copy2(BASE / 'piper-finetune/voice.json', pf / 'voice.json')

    # Start from the stock medium checkpoint rather than the limited-corpus
    # female checkpoint. The limited run was trained before exact evaluation
    # phrases were excluded, so using it as warmstart would make the final
    # automatic evaluation partially leaky.
    warm = OUT / 'warmstart.ckpt'
    source = Path('/home/ubuntu/caramel_distill/lj-med_1000.ckpt')
    shutil.copy2(source, warm)

    yaml = f'''seed_everything: 697
trainer:
  accelerator: gpu
  devices: 1
  max_epochs: 2000
  max_time: "00:00:45:00"
  enable_progress_bar: false
  default_root_dir: {pf}
data:
  voice_name: caramel-female-aug
  csv_path: {corpus}/metadata.csv
  audio_dir: {corpus}/wav
  cache_dir: {pf}/cache
  config_path: {pf}/voice.json
  espeak_voice: en-us
  num_workers: 2
  batch_size: 4
  validation_split: 0.1
  num_test_examples: 5
model:
  sample_rate: 22050
  mos_metric: none
  warmstart_ckpt: {warm}
'''
    (OUT / 'piper-finetune.yaml').write_text(yaml)
    import soundfile as sf
    summary = dict(gender='female', perfect=len(selected), rejected_or_unaudited=len(rejected),
                   seconds=sum(sf.info(str(wavdir / f'{clip}.wav')).duration for clip, _, _ in selected),
                   eval_text_exclusions=len(eval_keys), warmstart=str(source))
    (OUT / 'build-summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
