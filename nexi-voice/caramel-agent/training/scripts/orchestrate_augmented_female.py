import os
import subprocess
import sys
import time
from pathlib import Path

GEN = Path('/home/ubuntu/caramel_gen_female')
AUG = Path('/home/ubuntu/caramel_train_female_aug')
PIPER_PY = Path('/home/ubuntu/caramel_distill_strict/piper-venv/bin/python')
WORKERS = 5
GEN_PIDS = [88124, 88125, 88126, 88127, 88128, 92620, 93946, 94033]


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def log(message):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), message, flush=True)


def run(cmd, cwd, logfile, env=None):
    with open(logfile, 'a') as fh:
        return subprocess.Popen(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT, env=env)


def worker_done(index):
    path = GEN / 'logs' / f'worker-{index}.log'
    logs = [path, path.with_name(f'worker-{index}-restart.log')]
    return any(p.exists() and f'DONE worker {index}/{WORKERS}' in p.read_text(errors='ignore') for p in logs)


def main():
    log('waiting for female generation workers')
    while not all(worker_done(i) for i in range(WORKERS)) or any(alive(pid) for pid in GEN_PIDS):
        if not any(alive(pid) for pid in GEN_PIDS):
            missing = [i for i in range(WORKERS) if not worker_done(i)]
            if missing:
                raise SystemExit(f'generation workers exited incomplete: {missing}')
        time.sleep(30)

    log('main generation finished; generating Caramel-name supplement')
    supplement = Path('/home/ubuntu/caramel_gen_female_name')
    gen_env = os.environ.copy()
    gen_env.update(PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True', CARAMEL_DEVICE='cuda',
                   ALLOW_T4_EXACT='1', CARAMEL_FP16='1', CARAMEL_CUDA_GRAPHS='1',
                   CARAMEL_STEPS='10', CARAMEL_BEST_OF='4')
    with open(supplement / 'logs/worker-0.log', 'w') as fh:
        code = subprocess.run(['/home/ubuntu/rtvenv/bin/python', '-u', 'generate.py', 'worker', '0', '1'],
                              cwd=supplement, stdout=fh, stderr=subprocess.STDOUT, env=gen_env).returncode
    if code or 'DONE worker 0/1' not in (supplement / 'logs/worker-0.log').read_text(errors='ignore'):
        raise SystemExit('Caramel-name supplement generation failed')

    log('generation finished; auditing')
    env = os.environ.copy()
    env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    processes = [run([str(PIPER_PY), '-u', 'audit_parallel.py', str(i), '4'], GEN,
                     GEN / f'logs/audit-run-{i}.log', env) for i in range(4)]
    processes.append(run([str(PIPER_PY), '-u', 'audit_parallel.py', '0', '1'], supplement,
                         supplement / 'logs/audit-run-0.log', env))
    codes = [p.wait() for p in processes]
    if any(codes):
        raise SystemExit(f'audit failed: {codes}')

    log('audit complete; building augmented female workspace')
    subprocess.run([str(PIPER_PY), '/home/ubuntu/build_augmented_female_workspace.py'], check=True)

    log('starting augmented female training')
    (AUG / 'logs').mkdir(exist_ok=True)
    train_env = os.environ.copy()
    train_env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2', MKL_NUM_THREADS='2')
    with open(AUG / 'logs/train.log', 'w') as fh:
        code = subprocess.run([str(AUG / 'piper-venv/bin/python'), '-u', 'train_distilled.py', 'fit',
                               '--config', 'piper-finetune.yaml'], cwd=AUG,
                              stdout=fh, stderr=subprocess.STDOUT, env=train_env).returncode
    log(f'augmented female training exited {code}; postprocessing')
    if code:
        raise SystemExit(f'training failed: {code}')

    with open('/home/ubuntu/postprocess-female.log', 'w') as fh:
        subprocess.run([str(PIPER_PY), '-u', '/home/ubuntu/postprocess_female_aug.py'],
                       stdout=fh, stderr=subprocess.STDOUT, check=True)
    log('female pipeline complete')


if __name__ == '__main__':
    main()
