"""Bake a local track to an independent, self-contained .blend."""
import os, subprocess, sys, tempfile, json
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from audio_engine import analyze
song=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parent/'music/demo.wav'
out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else here/'Azure_Genesis.blend'
if out.exists(): raise FileExistsError(f"Choose an unused .blend filename: {out}")
if out.suffix.lower()!='.blend': raise ValueError('Destination must end in .blend')
out.parent.mkdir(exist_ok=True,parents=True)
data=analyze(song)
with tempfile.TemporaryDirectory() as td:
    cache=Path(td)/'score.npz'
    np.savez(cache,features=data['features'],music=data['pcm'],sections=json.dumps(data['sections']))
    env=dict(os.environ,BLENDER_USER_RESOURCES=td)
    subprocess.run([os.environ.get('STELLAR_BLENDER','D:/blender/blender.exe'),'-b','--factory-startup','--python-exit-code','1','-P',str(here/'azure.py'),'--',str(cache),str(out)],check=True,env=env)
