"""Tidal Letters — an original 48 bar score for Stellar Resonance."""
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve,sawtooth
from scipy.ndimage import maximum_filter1d
import soundfile as sf
from functools import lru_cache
R=48000
B=20000
rng=np.random.default_rng(804)
mix=np.zeros((80*R,2))
wet=mix.copy()
duck=np.ones(len(mix))

def filt(x,hz,mode='low'):
    return sosfilt(butter(2,hz,mode,fs=R,output='sos'),x,axis=0)

def add(pos,x,gain,pan=0,send=.18):
    i=round(pos*B)
    if i>=len(mix): return
    x=x[:len(mix)-i]
    if x.ndim==1: x=x[:,None]
    y=x*(gain*np.sqrt([1-pan,1+pan]))
    mix[i:i+len(x)]+=y
    wet[i:i+len(x)]+=y*send

def ts(d): return np.arange(round(d*B))/R
def sin(p): return np.sin(2*np.pi*p)
def ramp(x): return np.clip(x,0,1)
def hz(n): return 440*2**((n-69)/12)
@lru_cache(None)
def key(n):
    t=ts(7)
    f=hz(n)
    x=np.zeros_like(t)
    for k,a in enumerate([1,.46,.31,.11,.06,.04,.02,.015],1):
        p=f*k*(1+.00019*k*k)*t
        x+=a*(sin(p)+.4*sin(p*1.002)+.45*sin(p*.999))*np.exp(-t*(1+f/1000+k*.86))
    x+=.055*filt(rng.normal(size=len(t)),3200)*np.exp(-80*t)
    return x*ramp(t*400)*ramp((t[-1]-t)*6)
@lru_cache(None)
def pad(n):
    t=ts(7)
    p=hz(n)*t
    x=np.array([sum(sin(p*r+.11*sin(t*u)+s) for r,u,s in [(1,.56,0),(.997,.39,1),(1.002,.51,2),(2.001,.22,1),(3,.37,2)]) for p in [p,p*.999]]).T
    return x*(ramp(t*1.6)*ramp((t[-1]-t)*.95))[:,None]
@lru_cache(None)
def saw(n,length):
    t=ts(length)
    p=hz(n)*(t+.0016*(1-np.exp(-26*t))+.00011*sin(5.4*t))
    z=np.zeros((len(t),2))
    for j in range(10):
        q=p*(1+(j-4.5)*.0029)+rng.random()
        z[:,j%2]+=2*(q%1)-1
    return filt(z,5300)*ramp(t*65)[:,None]*ramp((t[-1]-t)*24)[:,None]
def lead(i,n,d,g):
    t=ts(d+.1)
    p=hz(n)*(t-.001*(1-np.exp(-65*t))+.00020*sin(t*5.4)*ramp(t*4))
    y=(sin(p+.12*sin(p))+.29*sin(2*p)+.24*sin(.996*p)+.13*sin(3.002*p))*ramp(t*90)*ramp((t[-1]-t)*16)
    add(i,y,g,0,.36)
    add(i,saw(n,d+.1),g*.27,0,.32)
    for k in [1,2,3]: add(i+k*.75,y,g*.23**(.75*k),(-1)**k*.66,.4)
def drums(i,kind,g):
    t=ts(1.6)
    noise=rng.normal(size=len(t))
    if kind=='k':
        x=np.tanh(1.8*sin(46*t+4.15*(1-np.exp(-43*t))+.38*(1-np.exp(-680*t))))*np.exp(-9*t)+noise*.28*np.exp(-340*t)
        j=round(i*B)
        duck[j:j+len(t)]=np.minimum(duck[j:j+len(t)],1-.83*g*np.exp(-12*t))
        add(i,x*ramp(t*1700),g,0,.015)
    elif kind=='s':
        x=sin(183*t+1.28*(1-np.exp(-93*t)))*np.exp(-19*t)
        x+=filt(noise,[900,11300],'band')*.77*(np.exp(-11*t)+.55*np.exp(-55*t)*(sin(t*76)))
        add(i,x*ramp(t*1400),g,0,.34)
        add(i+.025,filt(noise,2800,'high')*np.exp(-13*t),g*.28,.58,.26)
    else:
        x=filt(noise,8200,'high')*np.exp(-t*{'h':51,'o':13,'c':3.6}[kind])
        add(i,x*ramp(t*2500),g,rng.uniform(-.52,.52),.28)

# Dmaj9, Aadd9, Esus2, F#m9 and a C#m7 turnaround
voicings=[(26,[50,57,61,64,66]),(33,[52,57,61,64,71]),(28,[52,59,64,66,68]),(30,[54,57,61,64,68]),(25,[52,56,59,61,68])]
motif=[[(0,78,.68),(.75,76,.22),(1,73,1.36),(2.5,69,.48),(3,73,.85)],
       [(0,76,1.3),(1.5,73,.38),(2,71,.7),(2.75,69,1.1)],
       [(0,71,.7),(.75,73,.65),(1.5,76,.45),(2,80,1.32),(3.5,76,.4)],
       [(0,78,1.75),(2,73,.5),(2.75,76,.63),(3.5,73,.36)],
       [(0,80,.8),(1,83,.4),(1.5,80,.4),(2,76,.8),(3,73,.74)]]
for bar in range(48):
    b=bar*4
    c=([0,1,2,3,0,2][bar] if bar<6 else
       [0,1,2,3,0,1,2,4,3][bar-6] if bar<15 else
       [0,1,3,2,0,2][bar-15] if bar<21 else
       [0,1,2,3,0,1,2,4][(bar-21)%8] if bar<42 else [0,1,2,3,0,3][bar-42])
    root,ch=voicings[c]
    drop=21<=bar<42
    build=15<=bar<21
    for j,n in enumerate(ch):
        add(b+j*.044,key(n),.062 if not drop else .035,-.5+j*.22,.65)
        add(b,pad(n),.024 if not drop else .019,-.52+j*.24,.58)
    add(b,key(root+12),.12,-.16,.32)
    for start,n,d in motif[c]:
        if (bar in [5,14,20,41,46,47] and start>1): continue
        i=b+start
        if drop:
            if bar>=33 and (bar%4 in (1,2)): n+=12
            lead(i,n,d,.205 if bar>=33 else .179)
            if bar>=33: add(i,key(n-12),.092,-.4,.5)
        else:
            add(i,key(n),rng.uniform(.115,.17),.22,.68)
            add(i+.75,key(n),.032,-.65,.63)
    if 6<=bar<42:
        for j in range(8):
            if bar==20 and j>=6: break
            add(b+j*.5,key(ch[[0,2,3,4,1,2,4,3][j]]+12),.041 if j%2 else .023,.65*sin(j*.17),.62)
            drums(b+j*.5,'o' if j in (3,7) else 'h',(.13 if j%2 else .064)*rng.uniform(.7,1))
        if bar<20 or drop:
            for k in ([0,1.5,3.25] if drop and bar%2 else [0,1.75,3.5] if drop else [0,2.75] if not build else [0,1,2,3]):
                drums(b+k,'k',.97 if drop else .68)
            drums(b+2,'s',.76 if drop else .46)
            if bar%4==0: drums(b+3.75,'s',.26)
        if build:
            step=1 if bar<17 else .5 if bar<19 else .25 if bar==19 else .125
            for j in np.arange(0,3 if bar==20 else 4,step):
                drums(b+j,'s',(.16+.051*(bar-15))*(1 if j%1==0 else .61))
        if bar in [6,15,21,25,29,33,37,41]: drums(b,'c',.26)
        if drop:
            rhythm=[(0,1.35),(1.5,.41),(2.25,.6),(3, .93)] if bar%2 else [(0,.66),(.75,.61),(1.5,1.16),(3,.39),(3.5,.46)]
            if bar>=33: rhythm=[(0,1.4),(1.5,1.41),(3, .92)]
            for k,d in rhythm:
                for j,n in enumerate(ch+[ch[1]+12]):
                    add(b+k,saw(n,d),.067,-.37+.14*j,.19)
                t=ts(d)
                p=hz(root)*t
                x=np.tanh(2*sin(p*2+.27*sin(t*3.6))+.65*sin(p*3.01))
                add(b+k,x*ramp(t*45)*ramp((t[-1]-t)*33),.185,0,.06)
        t=ts(2.6 if bar==20 else 4)
        add(b,sin(hz(root)*t)*ramp(t*20)*ramp((t[-1]-t)*15),.51 if drop else .235,0,0)

for start,length,g in [(4,2,.08),(15,6,.24),(31,2,.15),(40,2,.12)]:
    t=ts(length*4)
    v=t/t[-1]
    x=filt(rng.normal(size=len(t)),3400,'high')*v**3
    add(start*4,x*ramp((t[-1]-t)*13),g,.19,.61)
    if start==15: add(start*4,sin(220*t+330*t*v)*v**3*ramp((t[-1]-t)*9),.091,-.18,.48)
# Diffuse true stereo tail and sidechain pump. Preserve percussion transients.
for channel in (0,1):
    t=ts(8)
    ir=filt(rng.normal(size=len(t)),[240,7100],'band')*np.exp(-t*2.1)*ramp(t*21)
    ir/=np.linalg.norm(ir)
    mix[:,channel]+=fftconvolve(wet[:,channel],ir)[:len(mix)]*.87
mix=filt(mix,26,'high')
# Restore kick against the compressed bed
mix*=np.sqrt(duck[:,None])
for j in np.flatnonzero(np.diff(duck)<-.45)+1:
    t=ts(.85)
    mix[j:j+len(t)]+=(.78*(1-duck[j])*np.tanh(1.8*sin(46*t+4.15*(1-np.exp(-43*t))+.38*(1-np.exp(-680*t))))*np.exp(-11*t)*ramp(t*1600))[:,None]
mix[-R*3:]*=np.linspace(1,0,3*R)[:,None]
mix*=np.interp(np.arange(len(mix))/R,[0,8,13,24,34,35,68,72,79],[.39,.41,.54,.56,.68,.68,.68,.44,.33])[:,None]
mix=np.tanh(mix*.91)
mix*=.96/np.maximum(1,maximum_filter1d(np.abs(mix).max(axis=1),2500))[:,None]
sf.write(Path(__file__).resolve().parents[1]/'music/demo.wav',mix,R,subtype='PCM_16')
print(np.round(10*np.log10((mix.reshape(16,-1)**2).mean(axis=1)),1))

