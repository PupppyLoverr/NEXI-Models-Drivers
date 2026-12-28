import json, os
from pathlib import Path
out=Path('/home/ubuntu/inference-sweep');out.mkdir(exist_ok=True)
sources={
 'female':Path('/home/ubuntu/caramel_train_female_aug/sweep/female-best015.onnx'),
 'male':Path('/home/ubuntu/repos/NEXI-Caramel-Agent/voices/caramel-male.onnx'),
}
for gender,src in sources.items():
 base=json.loads(src.with_suffix('.onnx.json').read_text())
 for length in (1.0,1.1,1.2):
  for nw in (0.0,0.1):
   label=f'{gender}-l{str(length).replace(".","")}-w{str(nw).replace(".","")}'
   dst=out/f'{label}.onnx'
   if dst.exists():dst.unlink()
   os.link(src,dst)
   cfg=dict(base)
   cfg['inference']={'noise_scale':0.0,'noise_w':nw,'length_scale':length}
   dst.with_suffix('.onnx.json').write_text(json.dumps(cfg))
   print(label,dst)
