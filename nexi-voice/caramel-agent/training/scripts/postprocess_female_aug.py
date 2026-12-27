import json,os,re,shutil,subprocess,sys
from pathlib import Path

root=Path('/home/ubuntu/caramel_train_female_aug')
pf=root/'piper-finetune'
out=root/'sweep'
out.mkdir(exist_ok=True)
py=root/'piper-venv/bin/python'
# Candidate checkpoints: best, last, and captured epoch milestones.
candidates=[]
for p in sorted((pf/'checkpoints').glob('best-*.ckpt')):
    m=re.search(r'best-(\d+)-',p.name)
    if m:candidates.append(('best'+m.group(1),p))
best_epochs={int(re.search(r'best-(\d+)-',p.name).group(1)) for p in sorted((pf/'checkpoints').glob('best-*.ckpt')) if re.search(r'best-(\d+)-',p.name)}
for p in sorted((pf/'checkpoints').glob('epoch-*.ckpt')):
    ep=int(p.stem.split('-')[1])
    if ep not in best_epochs and ep in (3,4,5,6,8,10,12,15,18,20,22,26,30,35,40,50):candidates.append((f'ep{ep}',p))
if (pf/'checkpoints/last.ckpt').exists():candidates.append(('last',pf/'checkpoints/last.ckpt'))
seen=set();unique=[]
for label,p in candidates:
    if str(p) not in seen:seen.add(str(p));unique.append((label,p))
exports=[]
for label,ckpt in unique:
    onnx=out/f'female-{label}.onnx'
    if not onnx.exists():
        cmd=[str(py),'-m','piper_tts.train.export_onnx','--checkpoint',str(ckpt),'--output-file',str(onnx)]
        print('EXPORT',label,flush=True)
        subprocess.run(cmd,cwd=root,check=True,stdout=(root/'logs/export.log').open('a'),stderr=subprocess.STDOUT)
    cfg=json.loads((pf/'voice.json').read_text())
    cfg['inference']={'noise_scale':0.0,'noise_w':0.1,'length_scale':1.2}
    onnx.with_suffix('.onnx.json').write_text(json.dumps(cfg))
    exports.append((label,onnx))
if not exports:raise SystemExit('no checkpoints found')
evalout=Path('/home/ubuntu/conversation_eval_female_aug')
shutil.rmtree(evalout,ignore_errors=True);evalout.mkdir(parents=True)
voiceargs=[]
for label,onnx in exports:voiceargs += [f'{label}={onnx}']
cmd=[str(Path('/home/ubuntu/caramel_distill/piper-venv/bin/python')),'-u','evaluate_voice_final.py',
     '--out',str(evalout),'--teacher','female=/home/ubuntu/caramel_distill','--voice',*voiceargs]
print('EVALUATE',len(exports),flush=True)
with open('/home/ubuntu/conversation_eval_female_aug.log','w') as f:
    subprocess.run(cmd,cwd='/home/ubuntu/caramel_distill',check=True,stdout=f,stderr=subprocess.STDOUT)
print((evalout/'summary.json').read_text(),flush=True)

# Select with a small independent generalization set as well as the fixed
# conversational set. This avoids choosing a checkpoint that only handles the
# narrow agent-style phrases well.
fixed=json.loads((evalout/'summary.json').read_text())['voices']
ranked=sorted(fixed,key=lambda row:(row['wer'],-row.get('female_cosine',0)))[:3]
genout=Path('/home/ubuntu/general_eval_female_aug')
shutil.rmtree(genout,ignore_errors=True);genout.mkdir(parents=True)
genargs=[]
for row in ranked:
    label=row['voice']
    onnx=dict(exports)[label]
    genargs += [f'{label}={onnx}']
cmd=[str(Path('/home/ubuntu/caramel_distill/piper-venv/bin/python')),'-u','evaluate_generalization.py',
     '--out',str(genout),'--teacher','female=/home/ubuntu/caramel_distill','--voice',*genargs]
print('GENERALIZATION',len(ranked),flush=True)
with open('/home/ubuntu/general_eval_female_aug.log','w') as f:
    subprocess.run(cmd,cwd='/home/ubuntu/caramel_distill',check=True,stdout=f,stderr=subprocess.STDOUT)
genrows={row['voice']:row for row in json.loads((genout/'summary.json').read_text())['voices']}
selection=[]
for row in ranked:
    gen=genrows[row['voice']]
    combined=(row['wer']*20+gen['wer']*15)/35
    selection.append(dict(voice=row['voice'],fixed_wer=row['wer'],generalization_wer=gen['wer'],
                          combined_wer=combined,female_cosine=row.get('female_cosine'),
                          fixed_rtf=row['rtf'],generalization_rtf=gen['rtf']))
eligible=[row for row in selection if (row['female_cosine'] or 0) >= 0.95] or selection
selected=min(eligible,key=lambda row:(row['combined_wer'],-(row['female_cosine'] or 0)))
result={'selected':selected,'candidates':selection}
(evalout/'selection.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
