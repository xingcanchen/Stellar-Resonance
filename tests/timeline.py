"""Create an auditable score/visual trace from the encoded frames themselves."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,subprocess
sys.path.insert(0,'.')
import numpy as np
from audio_engine import analyze
d=analyze('music/demo.wav')
f=d['features']
frames=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i','output/Stellar_Resonance.mp4','-an','-vf','scale=144:80','-pix_fmt','gray','-f','rawvideo','-']),np.uint8).reshape(-1,80,144)
diff=np.r_[0,np.abs(np.diff(frames.astype(np.int16),axis=0)).mean((1,2))]
print('nearly static frame indices',np.where(diff<.002)[0])
print('events at drop',np.where(f[2100:2340,12]==0)[0]+2100)
im=Image.new('RGB',(1480,720),'#0a101d')
g=ImageDraw.Draw(im)
def label(x,y,s,size=19,color='#dae6ff'):
    g.text((x,y),s,font=ImageFont.truetype('msyh.ttc',size),fill=color)
label(38,21,'星海共鸣    /    潮汐来信     •     音乐与成片对照',28)
for x,name in d['sections']:
    label(150+x*16,88,name,17,'#8fe5ff')
    g.line((150+x*16,115,150+x*16,640),'#314263')
for t in range(0,81,5):
    label(146+t*16,655,f'{t}s',15)
for i,(name,v,col) in enumerate([('低频',f[:,:2].mean(1),'#59aefb'),('中频',f[:,3],'#5cdbce'),('高频',f[:,5],'#bd91ff'),('强事件',(f[:,12]==0)*f[:,13],'#ffb464'),('画面亮度',frames.mean((1,2))/130,'#f2e6a8'),('帧间差异',diff/22,'#f2999d')]):
    y=198+i*87
    label(38,y-48,name,18)
    for x,n in enumerate(v.reshape(1600,3).max(1)):
        g.line((150+x*.8,y,150+x*.8,y-min(73,n*73)),col)
im.save('previews/sync.png')
