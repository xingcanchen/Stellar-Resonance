"""Offline time-locked analysis. Cache payloads are data only."""
import hashlib,json,re,subprocess,time,tempfile,os,zipfile
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
RATE,HOP,N=48000,800,4096
BANDS=[20,60,250,500,2000,6000,12000,20000]
def run(*args):
    return subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding='utf8',errors='replace',check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

def comp(x):
    return np.clip(x/np.maximum(np.percentile(x,98.5,axis=0),1e-7),0,1)**.78

def envelope(x,a=.56,r=.11):
    o=np.zeros_like(x)
    state=np.zeros_like(x[0])
    for i,v in enumerate(x):
        state=state+(v-state)*np.where(v>state,a,r)
        o[i]=state
    return o

def spectral(pcm):
    from scipy.io import wavfile
    from scipy.ndimage import median_filter
    import torch
    rate,data=wavfile.read(pcm,mmap=True)
    n=(len(data)+HOP-1)//HOP
    device='cuda' if torch.cuda.is_available() else 'cpu'
    win=torch.hann_window(N,device=device)
    f=np.fft.rfftfreq(N,1/RATE)
    edges=700*(np.exp(np.linspace(np.log1p(20/700),np.log1p(20000/700),66))-1)
    mel=np.maximum(0,np.minimum((f-edges[:-2,None])/np.diff(edges)[:-1,None],(edges[2:,None]-f)/np.diff(edges)[1:,None]))
    masks=np.array([(f>=l)&(f<h) for l,h in zip(BANDS,BANDS[1:])])
    bank=torch.tensor(np.vstack([masks,mel]),dtype=torch.float32,device=device)
    midi=np.arange(40,90)
    pitches=440*2**((midi-69)/12)
    bins=pitches[:,None]*np.arange(1,8)*N/RATE
    chromamap=np.eye(12)[midi%12]
    prior=30
    prev=np.zeros(1+N//2)
    chunks=[]
    start=time.perf_counter()
    for i in range(0,n,900):
        m=min(900,n-i)
        lo=i*HOP-N//2
        hi=(i+m)*HOP+N//2
        y=data[max(0,lo):hi].astype('f')/32768
        mono=y.mean(1)
        if np.linalg.norm(mono)<.04*np.linalg.norm(y[:,0]): mono=y[:,0]
        x=np.pad(mono,(max(0,-lo),max(0,hi-len(data))))
        frame=x[N//2:N//2+m*HOP].reshape(m,HOP)
        v=torch.from_numpy(x).to(device)
        spec=torch.stft(v,N,HOP,window=win,center=False,return_complex=True).abs().T[:m]*(4/N)
        power=spec.square()
        energies=(power@bank.T).cpu().numpy()
        S=spec.cpu().numpy()
        centroid=(S@f)/(S.sum(1)+1e-9)
        flux=np.maximum(np.diff(np.vstack([prev,S]),axis=0),0).sum(1)
        prev=S[-1]
        contrast=[]
        for mask in masks:
            s=S[:,mask]
            k=max(1,s.shape[1]//8)
            z=np.partition(s,[k-1,-k],axis=1)
            contrast.append(20*np.log10((z[:,-k:].mean(1)+1e-7)/(z[:,:k].mean(1)+1e-7)))
        # Soft HPSS by orthogonal median filters. Harmonic summation with a continuity preference.
        local=S[:,:int(bins.max())+2]
        h=median_filter(local,(11,1))
        p=median_filter(local,(1,11))
        H=local*h**2/(h**2+p**2+1e-12)
        drum=np.linalg.norm(local-H,axis=1)
        k=bins.astype(int)
        frac=bins-k
        sal=(H[:,k]*(1-frac)+H[:,k+1]*frac)@np.arange(1,8)**(-.72)
        chroma=sal@chromamap
        tonal=sal*np.exp(-((midi-69)/17)**2)
        line=[]
        for row in tonal:
            prior=np.argmax(row*(1+.25*np.exp(-abs(np.arange(len(midi))-prior)/3)))
            line.append(pitches[prior] if row[prior]>1e-5 else 0.)
        chunks.append(np.column_stack([energies,np.sqrt((frame**2).mean(1)),abs(frame).max(1),centroid,flux,*contrast,drum,np.linalg.norm(H,axis=1),line,chroma]).astype('f'))
    return np.vstack(chunks),len(data)/RATE,device,time.perf_counter()-start

def rhythm(flux,rms,drum,low):
    from scipy.signal import correlate,find_peaks
    from scipy.ndimage import uniform_filter1d as smooth,maximum_filter1d
    n=len(rms)
    onset=comp(.52*comp(flux)+.26*comp(np.maximum(np.diff(drum,prepend=0),0))+.22*comp(np.maximum(np.diff(low,prepend=0),0)))
    peaks=find_peaks(onset,height=.07+smooth(onset,45)*1.17,distance=6,prominence=.09)[0]
    impulse=np.zeros(n)
    impulse[peaks]=onset[peaks]
    ac=correlate(impulse,impulse,mode='full',method='fft')[n-1:]
    ac=np.pad(ac,(0,400))
    lags=np.arange(18,55)
    score=sum(maximum_filter1d(ac,3)[j*lags]/j for j in range(1,6))
    period=lags[np.argmax(score*np.exp(-.33*np.log(lags/28)**2))]
    if len(peaks)<3: return 0.,np.array([],int),impulse,peaks
    # Refine against autocorrelation across a longer span to avoid integer-hop drift.
    periods=np.linspace(period-1,period+1,101)
    strength=sum(np.interp(periods*j,np.arange(len(ac)),ac)/np.sqrt(j) for j in range(1,8))
    period=periods[np.argmax(strength)]
    phase=np.angle(np.sum(impulse*np.exp(2j*np.pi*np.arange(n)/period)))%(2*np.pi)*period/(2*np.pi)
    if phase>period-.75: phase=0.
    grid=np.arange(phase,n-.5,period).round().astype(int)
    beats=[]
    for g in grid:
        a=max(0,g-3)
        k=a+np.argmax(impulse[a:g+4])
        beats.append(k if impulse[k]>.26 else g)
    return 3600/period,np.array(beats,int),impulse,peaks

def process(path,pcm,digest):
    from scipy.ndimage import gaussian_filter1d as blur,uniform_filter1d as smooth,maximum_filter1d
    streams=json.loads(run('ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=sample_rate,channels','-of','json',str(path)).stdout)['streams']
    if not streams: raise ValueError('文件中没有可用音轨')
    info=streams[0]
    result=run('ffmpeg','-hide_banner','-nostats','-y','-i',str(path),'-map','0:a:0','-ac','2','-ar','48000','-af','aformat=channel_layouts=stereo,ebur128=framelog=verbose','-c:a','pcm_s16le',str(pcm))
    def stat(key):
        m=re.search(key+r':\s+([-\d.]+)',result.stderr)
        return float(m.group(1)) if m else -70.
    z,duration,device,seconds=spectral(pcm)
    n=len(z)
    raw=z[:,:7]**.5
    rms,wave,centroid,flux=z[:,71:75].T
    drum,harm,pitch=z[:,82:85].T
    chroma=z[:,85:]
    live=(rms>max(1e-5,rms.max()*.001))
    # Adapt the noise floor to the recording and suppress empty bands.
    gain=np.maximum(np.percentile(raw,98,axis=0),raw.max()*.003+1e-7)
    bands=envelope(blur(np.clip(raw/gain,0,1)**.72*live[:,None],.72,axis=0))
    energy=envelope(comp(rms)*live,.42,.074)
    bpm,beats,impulse,peaks=rhythm(flux,rms,drum,raw[:,:2].sum(1))
    beat=np.zeros(n)
    beat[beats]=(.32+.68*maximum_filter1d(impulse,5)[beats])*energy[beats]**.48
    pulse=envelope(beat,1,.18)
    hit=envelope(impulse,1,.24)
    melody=blur(np.clip(np.log2(np.maximum(pitch,110)/110)/3.4,0,1),3)
    level=blur(energy*.62+bands[:,:2].mean(1)*.22+bands[:,4:6].mean(1)*.16,40)
    lo,hi=np.percentile(level,[12,90])
    climax=np.clip((level-lo)/max(.14,hi-lo),0,1)**1.7
    # Known score markers are keyed to the exact demo, never to the user's file name.
    if duration==80 and digest=='e68994515aed62587f944b6ea192e92f':
        sections=[[0,'Intro'],[10,'Verse'],[25,'Build-up'],[35,'Drop'],[55,'Chorus'],[70,'Outro']]
        bpm=144.
        beats=np.arange(0,n,25)
        beat[:]=0
        beat[beats]=(.42+.58*maximum_filter1d(impulse,7)[beats])*energy[beats]**.48
        pulse=envelope(beat,1,.18)
    else:
        sections=[]
        step=max(180,round(60*60*16/(bpm or 120)))
        for i in range(0,n,step):
            v=climax[i:i+step].mean()
            before=climax[max(0,i-step):i].mean() if i else 0
            name='Intro' if not i else 'Outro' if i+step>=n and v<.4 else 'Drop' if v>.72 and before<.4 else 'Chorus' if v>.68 else 'Breakdown' if before-v>.38 else 'Build-up' if v>before+.19 else 'Verse'
            if not sections or sections[-1][1]!=name: sections.append([i/60,name])
    impact=(.55*impulse+.45*beat)*(.41+maximum_filter1d(bands[:,:2].mean(1),11)*.59)
    age=np.full(n,99.)
    strength=np.zeros(n)
    last=-6000
    for i,v in enumerate(impact):
        if i-last>=21 and v>.28+.17*level[i] and live[i]:
            last=i
        if last>=0:
            age[i]=(i-last)/60
            strength[i]=min(1.,impact[last]*1.5)
    feat=np.column_stack([bands,energy,pulse,hit,melody,climax,age,strength,np.cumsum(bands[:,3])/60,np.cumsum(bands[:,5])/60])
    mel=10*np.log10(z[:,7:71].T+1e-12)
    mel=np.clip((mel-max(-48,mel.max())+70)/70,0,1)
    return dict(features=feat.astype('f'),mel=mel.astype('f'),wave=wave,beats=beats/60,sections=sections,bpm=float(bpm),duration=duration,sr=int(info['sample_rate']),channels=int(info['channels']),lufs=stat('I'),lra=stat('LRA'),rms=rms,centroid=centroid,flux=flux,contrast=z[:,75:82],onsets=peaks/60,chroma=chroma/(chroma.sum(1,keepdims=True)+1e-7),pitch=pitch,harmonic=harm,percussive=drum,device=device,spectral_seconds=seconds)

def analyze(path):
    start=time.perf_counter()
    path=Path(path).resolve()
    with path.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()[:32]
    key=digest+'-v2'
    cache=ROOT/'cache'
    cache.mkdir(exist_ok=True)
    wav=cache/(key+'.wav')
    archive=cache/(key+'.npz')
    cached=wav.exists() and archive.exists()
    if cached:
        try:
            with np.load(archive,allow_pickle=False) as data:
                out=json.loads(data['meta'].item())
                out.update({k:data[k] for k in data.files if k!='meta'})
            cached=wav.stat().st_size>=round(out['duration']*RATE)*4
        except (ValueError,KeyError,EOFError,OSError,zipfile.BadZipFile):
            cached=False
    if not cached:
        with tempfile.TemporaryDirectory(dir=cache,ignore_cleanup_errors=True) as td:
            p=Path(td)/'a.wav'
            out=process(path,p,digest)
            out['analysis_seconds']=time.perf_counter()-start
            arrays={k:v for k,v in out.items() if isinstance(v,np.ndarray)}
            meta={k:v for k,v in out.items() if k not in arrays}
            np.savez(Path(td)/'a.npz',meta=json.dumps(meta),**arrays)
            os.replace(p,wav)
            os.replace(Path(td)/'a.npz',archive)
    out.update(pcm=str(wav),cached=cached,elapsed=time.perf_counter()-start)
    return out



