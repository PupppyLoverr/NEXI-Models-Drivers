import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

DIV = Path('/home/ubuntu/caramel_div_male')
AUG = Path('/home/ubuntu/caramel_train_male_aug')
LIMITED = Path('/home/ubuntu/caramel_train_male')
PIPER_PY = Path('/home/ubuntu/caramel_distill_strict/piper-venv/bin/python')
GEN_PIDS = [64261, 64262]
LIMITED_TRAIN_PID = 59744


def log(message):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), message, flush=True)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def run(cmd, cwd, logfile, env=None):
    with open(logfile, 'a') as fh:
        return subprocess.Popen(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT, env=env)


def main():
    log('waiting for diverse generation')
    while any(alive(pid) for pid in GEN_PIDS):
        time.sleep(30)
    log('generation finished; auditing')
    env = os.environ.copy()
    env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    processes = [run([str(PIPER_PY), '-u', 'audit_parallel.py', str(i), '4'], DIV,
                     DIV / f'logs/audit-run-{i}.log', env) for i in range(4)]
    codes = [p.wait() for p in processes]
    if any(codes):
        raise SystemExit(f'audit failed: {codes}')
    log('audit complete; building augmented workspace')
    subprocess.run([str(PIPER_PY), '/home/ubuntu/build_augmented_male_workspace.py'], check=True)

    if alive(LIMITED_TRAIN_PID):
        log('stopping limited-corpus training after warmstart snapshot')
        os.kill(LIMITED_TRAIN_PID, signal.SIGTERM)
        for _ in range(30):
            if not alive(LIMITED_TRAIN_PID):
                break
            time.sleep(1)

    capture_src = LIMITED / 'capture_epochs.sh'
    capture_dst = AUG / 'capture_epochs.sh'
    text = capture_src.read_text().replace('/home/ubuntu/caramel_train_male', str(AUG))
    capture_dst.write_text(text)
    capture_dst.chmod(0o755)

    log('starting augmented training')
    (AUG / 'logs').mkdir(exist_ok=True)
    train_env = os.environ.copy()
    train_env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2', MKL_NUM_THREADS='2')
    with open(AUG / 'logs/train.log', 'w') as fh:
        train = subprocess.Popen([str(AUG / 'piper-venv/bin/python'), '-u', 'train_distilled.py', 'fit',
                                  '--config', 'piper-finetune.yaml'], cwd=AUG,
                                 stdout=fh, stderr=subprocess.STDOUT, env=train_env)
    capture = subprocess.Popen([str(capture_dst)], stdout=open(AUG / 'logs/capture.log', 'w'),
                               stderr=subprocess.STDOUT)
    code = train.wait()
    log(f'augmented training exited {code}; postprocessing')
    if code:
        raise SystemExit(f'training failed: {code}')

    source = Path('/home/ubuntu/postprocess_male.py').read_text()
    source = source.replace("root=Path('/home/ubuntu/caramel_train_male')",
                            "root=Path('/home/ubuntu/caramel_train_male_aug')")
    post = Path('/home/ubuntu/postprocess_male_aug.py')
    post.write_text(source)
    with open('/home/ubuntu/postprocess-male.log', 'w') as fh:
        subprocess.run([str(PIPER_PY), '-u', str(post)], stdout=fh, stderr=subprocess.STDOUT, check=True)
    log('pipeline complete')


if __name__ == '__main__':
    main()
