import sys
sys.path.insert(0,'.')
from render_engine import *
from audio_engine import analyze
d=analyze('music/demo.wav')
ctx=gl.create_standalone_context(require=430)
r=Renderer(ctx)
w,h=1920,1080
fbo=ctx.simple_framebuffer((w,h))
sheet=Image.new('RGB',(1440,405*5))
for i,(theme,t) in enumerate([(0,12),(0,32),(0,35.24),(0,47),(0,51),(0,76),(1,37),(2,37),(3,37),(4,37)]):
    p=dict(theme=theme,primary=THEMES[theme][2],secondary=THEMES[theme][3])
    r.draw(fbo,t,d,p)
    im=Image.frombytes('RGB',(w,h),fbo.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    im.save('previews/frame%d.jpg'%i,quality=96)
    sheet.paste(im.resize((720,405)),(i%2*720,i//2*405))
sheet.save('previews/check.jpg',quality=94)
start=time.perf_counter()
for i in range(180):r.draw(fbo,37+i/60,d,{})
ctx.finish()
print(ctx.error,180/(time.perf_counter()-start))
