"""Run from the project venv. Verify packed audio by extracting it in a clean Blender process."""
import os, subprocess, tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import correlate
root=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    out=Path(td)/'mix.wav'
    expr=f"import bpy; bpy.ops.sound.mixdown(filepath={str(out)!r},container='WAV',codec='PCM',format='S16')"
    subprocess.run([os.environ.get('STELLAR_BLENDER','D:/blender/blender.exe'),'-b','--factory-startup',str(root/'Azure_Genesis.blend'),'--python-exit-code','1','--python-expr',expr],check=True,env=dict(os.environ,BLENDER_USER_RESOURCES=td))
    x,sr=sf.read(out)
    y,sr2=sf.read(root.parent/'music/demo.wav')
    assert sr==sr2==48000
    print('extra tail samples',len(x)-len(y))
    for sec in [5,35,75]:
        a=x[sec*sr:(sec+1)*sr,0]
        z=y[sec*sr:(sec+1)*sr,0]
        cc=correlate(a,z)
        delay=np.argmax(cc)-len(z)+1
        similarity=np.max(cc)/np.linalg.norm(a)/np.linalg.norm(z)
        print(sec,delay,similarity)
        assert abs(delay)<sr/60 and similarity>.99
