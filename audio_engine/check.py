"""Execute with python -m audio_engine.check in the project root."""
from . import analyze,ROOT,run
import numpy as np
import tempfile
from pathlib import Path
import soundfile as sf

def check():
    demo=ROOT/'music/demo.wav'
    with tempfile.TemporaryDirectory(dir=ROOT/'cache') as d:
        for suffix in ('mp3','wav','flac','m4a','aac','ogg'):
            p=Path(d)/('星 海.'+suffix)
            run('ffmpeg','-v','error','-ss','35','-t','10','-i',str(demo),'-ar','44100','-ac','1',str(p))
            a=analyze(p)
            print(suffix,a['sr'],a['channels'],a['duration'],a['bpm'],a['lufs'],a['elapsed'])
            assert a['sr']==44100 and a['channels']==1 and abs(a['duration']-10)<.1
            assert np.isfinite(a['features']).all() and a['features'].shape[1]==16
            assert np.array_equal(a['features'],analyze(p)['features'])
        for name,x in [('silence',np.zeros(48000)),('tiny',np.zeros(240)),('tone',.25*np.sin(np.arange(96000)*2*np.pi*440/48000)),('click',np.tile(np.r_[np.hanning(500),np.zeros(23500)],16))]:
            p=Path(d)/(name+'.wav')
            sf.write(p,x,48000)
            a=analyze(p)
            print(name,a['bpm'],a['lufs'],np.median(a['pitch']),a['beats'],a['features'][:,:12].max())
            assert np.isfinite(a['features']).all()
            if name=='tone': assert abs(np.median(a['pitch'])-440)<5
            if name=='click': assert abs(a['bpm']-120)<2
            if name in ('silence','tiny'): assert not a['features'][:,:12].any()
    a=analyze(demo)
    for start,end in zip([0,10,25,35,55,70],[10,25,35,55,70,80]):
        f=a['features'][60*start:60*end]
        print(start,end,np.round(f[:,:12].mean(0),2),sum(f[:,12]==0))
    assert a['features'][2100,12]==0

if __name__=='__main__':
    check()
