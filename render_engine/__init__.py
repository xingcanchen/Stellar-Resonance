"""Stellar Resonance • time-addressable OpenGL renderer."""
from pathlib import Path
import time, subprocess, os, math
import numpy as np
import moderngl as gl
from PIL import Image, ImageFont, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
THEMES=[('苍蓝起源','Azure Genesis','#37bbff','#ffbe89'),
        ('恒星熔炉','Solar Inferno','#ff4914','#ffcf62'),
        ('紫色奇点','Violet Singularity','#954aff','#ff51bd'),
        ('星海樱落','Celestial Sakura','#829bff','#ffadce'),
        ('事件视界','Event Horizon','#bfccd8','#ffd18a')]
DEFAULTS=dict(theme=0,quality=2,scene=0,primary='#37bbff',secondary='#ffbe89',size=1,spin=1,rings=4,tilt=15,count=300000,speed=1,trail=1,nebula=1,bloom=1,exposure=1,bass=1,mid=1,high=1,beat=1,camera=1,cuts=1,range=1,seed=42,title=True)


def smooth(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)

def camera(t,d,p,kick):
    # Cubic Hermite camera tracks in orbital coordinates, one edit per phrase
    sections=d.get('sections') or [[0,'Verse']]
    i=max([i for i,(s,_) in enumerate(sections) if s<=t] or [0])
    start,label=sections[i]
    end=sections[i+1][0] if i+1<len(sections) else d['duration']
    shots={'Intro':[1],'Verse':[1,4,6],'Build-up':[2],'Drop':[8,3,6],
           'Chorus':[5,7,8],'Bridge':[4,2],'Breakdown':[3,7],'Outro':[9]}
    length=max(.1,end-start)
    bars=960/max(40,d.get('bpm') or 120)
    period=bars/max(.05,p['cuts'])
    if label in ('Intro','Build-up','Outro'):period=length
    n=max(1,round(length/period))
    period=length/n
    idx=min(n-1,int((t-start)/period+1e-7))
    seq=shots.get(label,[1,4,2])
    shot=p['scene'] or seq[idx%len(seq)]
    u=smooth((t-start)/period-idx)
    if p['scene']:u=.5-.5*math.cos(.26*t*p['camera'])
    # dolly distance, elevation, azimuth, roll bias, framing
    paths=[(),(6.7,3.95,.38,.18,-.43,.15,0,.04),
       (3.65,1.66,.29,.10,.16,1.03,-.16,.32),
       (3.35,1.89,.23,-.13,-.6,.16,.11,-.23),
       (4.6,3.26,-.11,.27,.49,1.16,.08,.24),
       (10.,3.51,-.26,.23,-.75,.12,-.12,.12),
       (4.7,3.7,.78,1.38,.17,.82,.17,0.),
       (2.04,6.1,-.11,.37,.61,-.51,-.18,-.21),
       (3.35,5.25,.11,.51,.11,-.81,-.09,0.),
       (4.6,12.5,.33,.12,.1,-.31,.03,0.)]
    a,b,c,e,g,h,roll,shift=paths[int(shot)]
    if label=="Verse" and shot==1 and not p["scene"]:
        a,b,c,e,g,h,roll,shift=3.54,4.5,.47,.13,-.85,-.17,-.04,-.18
    speed=p['camera']
    yaw=g+(h-g)*u*speed+.08*math.sin(t*.13*speed)+[0,.45,-.32,.21,-.46][p['theme']]
    el=c+(e-c)*u
    dist=max(p['size']+.43,(a+(b-a)*u)*max(.84,p['size']**.62))-.014*kick
    z=np.array([math.sin(yaw)*math.cos(el),math.sin(el),math.cos(yaw)*math.cos(el)])
    x=np.array([math.cos(yaw),0.,-math.sin(yaw)])
    y=np.cross(z,x)
    angle=math.radians(p['tilt'])+roll+.055*math.sin(t*.19*speed)
    right=x*math.cos(angle)-y*math.sin(angle)
    up=y*math.cos(angle)+x*math.sin(angle)
    offset=shift*(u if shot in (2,3) else 1-u)
    f=-z*math.cos(offset)+right*math.sin(offset)
    return tuple(z*dist),tuple(np.concatenate([np.cross(f,up),up,f]))

def titlemap():
    im=Image.new('L',(2048,512))
    draw=ImageDraw.Draw(im)
    for words,font,size,y,spacing in [('STELLAR RESONANCE','bahnschrift.ttf',122,189,32),('星海共鸣','msyhl.ttc',77,357,66)]:
        face=ImageFont.truetype(str(Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'/font),size)
        widths=[face.getlength(c)+spacing for c in words]
        x=(im.width-sum(widths)+spacing)/2
        for c,w in zip(words,widths):
            draw.text((x,y),c,255,font=face,anchor='lm')
            x+=w
    return im

def rgb(c):
    return tuple((x/255)**1.75 for x in bytes.fromhex(c.lstrip('#')))

class Renderer:
    def __init__(self,ctx):
        self.ctx=ctx
        self.size=None
        self.steps=[]
        shader=lambda name:(ROOT/'shaders'/name).read_text(encoding='utf-8-sig')
        common=shader('common.glsl')
        tri='void main(){gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0.,1.);}'
        for name in ('world','dust','post'):
            v=shader('dust.vert') if name=='dust' else tri
            program=ctx.program(vertex_shader=common+v,fragment_shader=common+shader(name+'.frag'))
            self.steps.append((program,ctx.vertex_array(program,[])))
        rng=np.random.default_rng(603)
        self.field=ctx.texture3d((128,)*3,1,rng.bytes(128**3))
        self.grain=ctx.texture((1024,)*2,3,rng.bytes(1024**2*3))
        self.grain.build_mipmaps()
        im=titlemap()
        self.letters=ctx.texture(im.size,1,im.tobytes())
        self.letters.repeat_x=self.letters.repeat_y=False
        self.letters.build_mipmaps()

    def draw(self,fbo,t,data,params):
        p=DEFAULTS|params
        ctx=self.ctx
        w,h=fbo.size
        if self.size!=(w,h):
            if self.size:
                for obj in (self.target,self.hdr,self.depth):obj.release()
            self.size=w,h
            self.hdr=ctx.texture(self.size,4,dtype='f2')
            self.hdr.repeat_x=self.hdr.repeat_y=False
            self.depth=ctx.depth_renderbuffer(self.size)
            self.target=ctx.framebuffer([self.hdr],self.depth)
        j=min(len(data['features'])-1,max(0,round(t*60)))
        f=data['features'][j].copy()
        f[:7]=data['features'][max(0,j-5):j+1,:7].mean(axis=0)
        f[10]=data['features'][max(0,j-17):j+1,10].mean()
        f[14:16]*=smooth(t/10.)
        low,md,high=p['bass'],p['mid'],p['high']
        eye,cam=camera(t,data,p,float(f[8])*p['beat'])
        left=data['duration']-t
        names='lo bass body mid hi air top energy kick snap note peak age force orbit drift'.split()
        weights=[low,low,md,md,high,high,high,1,p['beat'],p['beat'],1,1,1,p['beat'],1,1]
        u=dict(zip(names,[float(a)*b for a,b in zip(f,weights)]))
        u.update(jitter=p.get("_jitter",(0.,0.)),res=self.size,cam=cam,eye=eye,A=rgb(p['primary']),B=rgb(p['secondary']),
            t=t,zoom=.99*min(1.,w/h*1.19),seed=p['seed']%100003*.17,
            radius=p['size'],cloud=p['nebula'],contrast=p['range'],
            fade=smooth(t/2.8)*smooth(left/2.5),
            title=float(p['title'] and data['duration']>=15)*smooth((6.-left)/1.5)*smooth(left/1.4),
            field=0,grain=1,lettering=2,hdr=3)
        for key in ('spin','speed','trail','bloom','exposure','theme','quality','rings'):u[key]=p[key]
        for prog,_ in self.steps:
            for key in prog:
                if key in u:prog[key].value=u[key]
        self.field.use(0);self.grain.use(1);self.letters.use(2)
        self.target.use()
        ctx.viewport=(0,0,w,h)
        ctx.enable_only(gl.DEPTH_TEST)
        self.target.depth_mask=True
        self.target.clear()
        self.steps[0][1].render(vertices=3)
        ctx.enable(gl.PROGRAM_POINT_SIZE|gl.BLEND)
        ctx.blend_func=gl.ONE,gl.ONE
        self.target.depth_mask=False
        self.steps[1][1].render(gl.POINTS,vertices=int(p['count']))
        self.target.depth_mask=True
        ctx.enable_only(0)
        fbo.use()
        ctx.viewport=(0,0,w,h)
        self.hdr.build_mipmaps(0,min(8,int(math.log2(max(w,h)))))
        self.hdr.use(3)
        self.steps[2][1].render(vertices=3)



def export_video(path,data,params,width,height,fps,codec,mbps,progress,cancel,*,start=0,duration=None):
    """Frame-indexed offline rendering. Atomically publish only successful encodes."""
    import tempfile
    path=Path(path).resolve()
    path.parent.mkdir(parents=True,exist_ok=True)
    duration=min(data['duration']-start,duration or data['duration'])
    frames=math.ceil(duration*fps-1e-6)
    if frames<1 or codec not in ('h264','hevc','av1'): raise ValueError('无效的导出范围或编码')
    ctx=gl.create_standalone_context(require=430)
    ctx.gc_mode='context_gc'
    r=Renderer(ctx)
    fbo=ctx.simple_framebuffer((width,height),components=4)
    ultra=params.get("quality",2)==3
    if ultra:
        color=ctx.texture((width,height),4)
        extra=ctx.framebuffer([color])
        avg=ctx.program(vertex_shader="#version 430\nvoid main(){gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0.,1.);}",
             fragment_shader="#version 430\nuniform sampler2D src;out vec4 dst;void main(){dst=vec4(texelFetch(src,ivec2(gl_FragCoord.xy),0).rgb,.5);}")
        quad=ctx.vertex_array(avg,[])
    buffers=[ctx.buffer(reserve=width*height*4) for _ in range(3)]
    began=time.perf_counter()
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        out=Path(folder)/'render.mp4'
        args=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
              '-s',f'{width}x{height}','-r',str(fps),'-i','pipe:0','-ss',str(start),'-t',str(duration),'-i',str(data['pcm']),
              '-vf','vflip,scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709',
              '-color_trc','bt709','-c:v',codec+'_nvenc','-preset','p5','-b:v',f'{mbps}M','-c:a','aac','-b:a','320k',
              '-movflags','+faststart',str(out)]
        with open(Path(folder)/'log.txt','w+b') as log:
            pipe=subprocess.Popen(args,stdin=subprocess.PIPE,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:
                for i in range(frames+2):
                    if cancel():return False
                    if i<frames:
                        stamp=start+i/fps
                        if ultra:
                            r.draw(extra,stamp+.42/fps,data,dict(params,_jitter=(.25,.25)))
                            r.draw(fbo,stamp,data,dict(params,_jitter=(-.25,-.25)))
                            color.use(0)
                            ctx.enable(gl.BLEND)
                            ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
                            quad.render(vertices=3)
                            ctx.disable(gl.BLEND)
                        else:
                            r.draw(fbo,stamp,data,params)
                        fbo.read_into(buffers[i%3],components=4)
                    if i>=2:
                        pipe.stdin.write(buffers[(i-2)%3].read())
                        if i%6==0:
                            elapsed=time.perf_counter()-began
                            progress((i-1)/frames,elapsed*(frames-i+1)/(i-1))
                pipe.stdin.close()
                if pipe.wait():raise BrokenPipeError()
                os.replace(out,path)
                progress(1.,0.)
                return True
            except BrokenPipeError:
                pipe.wait()
                log.seek(0)
                raise RuntimeError(log.read().decode(errors='replace')[-2000:])
            finally:
                if pipe.poll() is None:pipe.kill()
                pipe.wait()
                ctx.finish()
                ctx.release()



