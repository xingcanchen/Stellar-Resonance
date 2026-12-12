"""Decode all delivered frames, audit audio, timestamps and cut points."""
import sys,subprocess,json
sys.path.insert(0,'.')
import numpy as np
import soundfile as sf
from scipy.signal import correlate
from PIL import Image
from pathlib import Path
from audio_engine import analyze
d=analyze('music/demo.wav')
ref,sr=sf.read(d['pcm'])
records=[]
for src in Path('output').glob('*.mp4'):
    main=src.stem=='Stellar_Resonance'
    duration=80 if main else 10
    start=0 if main else 35
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',src]))['streams']
    v,a=streams
    assert v['codec_name']=='h264' and v['width']==1920 and v['height']==1080 and v['avg_frame_rate']=='60/1'
    assert int(v['nb_frames'])==60*duration and a['channels']==2
    assert all(abs(float(s['start_time']))<1/60 and abs(float(s['duration'])-duration)<1/60 for s in streams)
    cmd=['ffmpeg','-xerror','-loglevel','error','-i',src]
    audio=np.frombuffer(subprocess.check_output(cmd+['-vn','-ac','1','-f','f32le','-']),np.float32)
    offsets=[]
    for t in range(1,duration,4):
        n=t*sr
        c=correlate(audio[n:n+sr],ref[n+sr*start:n+sr*(start+1)].mean(1))
        offsets.append(int(c.argmax()-sr+1))
    assert max(map(abs,offsets))<800
    frames=np.frombuffer(subprocess.check_output(cmd+['-an','-vf','scale=160:90','-pix_fmt','gray','-f','rawvideo','-']),np.uint8).reshape(-1,90,160)
    assert len(frames)==duration*60
    delta=np.abs(np.diff(frames.astype(np.int16),axis=0)).mean((1,2))
    cuts=(np.where(delta>18)[0]+1)/60
    row=dict(name=src.name,decoded=len(frames),offset_samples=offsets,cuts=cuts.round(3).tolist(),frozen=int((delta<.002).sum()))
    if main:
        rgb=np.frombuffer(subprocess.check_output(cmd+['-an','-vf','select=eq(mod(n\\,120)\\,60),scale=336:188','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']),np.uint8)
        Image.fromarray(rgb.reshape(10,4,188,336,3).transpose(0,2,1,3,4).reshape(1880,1344,3)).save('previews/story.jpg',quality=94)
        for idx in (600,1500,2100,3300,4200):
            print(idx,d['features'][idx,[0,8,12,13]],delta[idx-1],flush=True)
    print(row,flush=True)
    records.append(row)
Path('docs/validation.json').write_text(json.dumps(records,indent=1))
