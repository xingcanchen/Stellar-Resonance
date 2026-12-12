import sys, json
sys.path.insert(0,'.')
from render_engine import *
from audio_engine import analyze
d=analyze('music/demo.wav')
c=gl.create_standalone_context(require=430)
r=Renderer(c)
f=c.simple_framebuffer((1920,1080))
results=[]
for quality,count in enumerate([100000,200000,300000,1000000]):
    p=dict(quality=quality,count=count)
    r.draw(f,35,d,p)
    c.finish()
    samples=[]
    begin=time.perf_counter()
    for i in range(600):
        before=time.perf_counter()
        r.draw(f,35+i/60,d,p)
        c.finish()
        samples.append(1000*(time.perf_counter()-before))
    wall=time.perf_counter()-begin
    assert c.error=='GL_NO_ERROR'
    row=dict(count=count,quality=quality,seconds=wall,fps=600/wall,ms_p95=np.percentile(samples,95))
    print(row,flush=True)
    results.append(row)
r.draw(f,17,d,{})
a=f.read()
r.draw(f,44,d,{})
assert a!=f.read()
r.draw(f,17,d,{})
assert a==f.read()
Path('docs/bench.json').write_text(json.dumps(results,indent=2))
for i,theme in enumerate(THEMES):
    f=c.simple_framebuffer((3840,2160))
    r.draw(f,37.15,d,dict(theme=i,quality=3,primary=theme[2],secondary=theme[3]))
    Image.frombytes('RGB',f.size,f.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save('previews/'+theme[1].replace(' ','_')+'_4K.png')
    f.release()
