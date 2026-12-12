import sys, json, threading, psutil
sys.path.insert(0,'.')
from audio_engine import analyze
from render_engine import *
d=analyze('music/demo.wav')
def monitor():
    psutil.cpu_percent()
    while not stop.wait(1):
        gpu=subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,utilization.encoder','--format=csv,noheader,nounits'],text=True)
        samples.append([psutil.cpu_percent(),*map(int,gpu.strip().split(',')[:3])])
for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else range(5)):
    cn,en,a,b=THEMES[i]
    name=en.replace(' ','_')
    out='output/'+(name if i else 'Stellar_Resonance')+'.mp4'
    params=dict(DEFAULTS,theme=i,primary=a,secondary=b,quality=3)
    Path('themes/'+name+'.json').write_text(json.dumps(params,indent=2))
    samples=[]
    stop=threading.Event()
    worker=threading.Thread(target=monitor,daemon=True)
    worker.start()
    begin=time.perf_counter()
    def report(frac,eta):
        if int(frac*100)//5>report.prev:
            report.prev=int(frac*100)//5
            print(name,round(frac*100),'% ETA',round(eta),'s',flush=True)
    report.prev=-1
    export_video(out,d,params,1920,1080,60,'h264',40,report,lambda:False,start=35 if i else 0,duration=10 if i else 80)
    stop.set()
    worker.join()
    stats={'seconds':time.perf_counter()-begin,'system_cpu_gpu_vram_encoder':samples}
    print(name,stats['seconds'],np.mean(samples,axis=0),flush=True)
    Path('docs/'+name+'.json').write_text(json.dumps(stats,indent=1))
