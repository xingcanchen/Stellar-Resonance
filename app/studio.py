import qt_boot
import os, sys, time, json, traceback
from pathlib import Path
import numpy as np
import moderngl
import sounddevice as sd
import soundfile as sf
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from render_engine import DEFAULTS, THEMES, Renderer, export_video

STYLE="""
QWidget {color:#dbe4f4;font:13px 'Microsoft YaHei UI';}
QMainWindow,QDialog {background:#0a0d14}
QFrame#panel,QScrollArea,QScrollArea>QWidget>QWidget {background:#131823;border:0}
QFrame#bar {background:#10141e;border-bottom:1px solid #252c3b}
QPushButton,QComboBox,QSpinBox {background:#1e2636;border:1px solid #2a3344;padding:6px 10px;border-radius:5px}
QPushButton:hover,QComboBox:hover{background:#273750;border-color:#526589}
QPushButton:checked {background:#172f49;border-color:#55bcff}
QPushButton#cta {background:#66caff;border:0;color:#071421;font-weight:700;padding:8px 18px}
QPushButton#cta:hover{background:#a3e7ff}
QPushButton#icon {background:transparent;border:0;font:17px 'Segoe UI Symbol'}
QPushButton#icon:hover {background:#283145}
QAbstractItemView{background:#151c2a;selection-background-color:#255890;outline:0}
QSlider::groove:horizontal {height:4px;background:#2b3446;border-radius:2px}
QSlider::sub-page:horizontal {background:#62baff;border-radius:2px}
QSlider::handle:horizontal {width:10px;margin:-3px 0;background:#c4e8ff;border-radius:5px}
QScrollBar:vertical{width:6px;background:#121721}
QScrollBar::handle:vertical{background:#354158;border-radius:3px;min-height:25px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
QToolTip {background:#172033;color:white;border:1px solid #49618c}
"""
def panel(horizontal=False,m=10,gap=7,name='panel'):
    box=QFrame()
    box.setObjectName(name)
    lay=(QHBoxLayout if horizontal else QVBoxLayout)(box)
    lay.setContentsMargins(m,m,m,m)
    lay.setSpacing(gap)
    return box,lay

def label(s,color='#91a1bb',px=12,bold=False):
    w=QLabel(s)
    w.setStyleSheet(f'color:{color};font-size:{px}px;font-weight:{700 if bold else 400}')
    return w

def button(s,action,style='',tip=''):
    b=QPushButton(s)
    b.setObjectName(style)
    b.clicked.connect(lambda:action())
    b.setToolTip(tip)
    b.setFocusPolicy(Qt.NoFocus)
    return b

def stamp(t):
    return f'{int(t)//60:02d}:{int(t)%60:02d}.{int(t*100)%100:02d}'

def combo(values):
    box=QComboBox()
    box.addItems(values)
    return box

def scroll(box):
    s=QScrollArea()
    s.setWidget(box)
    s.setWidgetResizable(True)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    return s

class Job(QThread):
    result=Signal(object)
    failed=Signal(str)
    progress=Signal(float,float)
    def run(self):
        try:self.result.emit(self.work())
        except Exception:
            self.failed.emit(traceback.format_exc())

class View(QOpenGLWidget):
    def initializeGL(self):
        self.ctx=moderngl.create_context(require=430)
        self.ctx.gc_mode=None
        self.render=Renderer(self.ctx)
        self.frames=0
        self.start=time.monotonic()
    def paintGL(self):
        w=self.window()
        if not getattr(w,'data',None):return
        # Qt owns this FBO. Renderer releases its own attachments on resize.
        fb=self.ctx.detect_framebuffer(self.defaultFramebufferObject())
        self.render.draw(fb,w.t,w.data,w.params)
        self.frames+=1
        elapsed=time.monotonic()-self.start
        if elapsed>.48:
            w.fps.setText(f'{self.frames/elapsed:.0f} FPS' if w.playing else '已暂停')
            self.frames=0
            self.start=time.monotonic()

class Stage(QFrame):
    def __init__(self):
        super().__init__()
        self.view=View(self)
        self.ratio=16/9
        self.setStyleSheet('background:#030508')
    def resizeEvent(self,e):
        w,h=self.width(),self.height()
        W=min(w,round(h*self.ratio))
        H=min(h,round(w/self.ratio))
        self.view.setGeometry((w-W)//2,(h-H)//2,W,H)
    def mouseDoubleClickEvent(self,e):self.window().fullscreen()

class Timeline(QWidget):
    def __init__(self):
        super().__init__()
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(143)
        self.cache=None
    def mouseMoveEvent(self,e):
        w=self.window()
        if w.data:w.seek(max(0,min(1,e.position().x()/max(1,self.width())))*w.data['duration'])
    def mousePressEvent(self,e):
        self.resume=self.window().playing
        self.window().pause()
        self.mouseMoveEvent(e)
    def mouseReleaseEvent(self,e):
        if self.resume:self.window().toggle()
    def backdrop(self,d,W):
        pic=QPixmap(W,self.height())
        pic.fill(QColor('#101520'))
        p=QPainter(pic)
        dur=d['duration']
        x=lambda t:int(W*t/dur)
        p.setFont(QFont('Segoe UI',8))
        step=next((v for v in [1,2,5,10,15,30,60,120,300,600,1800,3600] if v*W/dur>65),3600)
        for i in range(0,int(dur)+1,step):
            p.setPen(QColor('#8795b0'))
            p.drawText(x(i)+4,14,stamp(i)[:-3])
            p.drawLine(x(i),12,x(i),19)
        for i,(t,name) in enumerate(d['sections']):
            end=d['sections'][i+1][0] if i+1<len(d['sections']) else dur
            rect=QRect(x(t),22,max(0,x(end)-x(t)-2),22)
            c=QColor(['#1b5166','#244477','#453a77','#663858','#32526f'][i%5])
            p.fillRect(rect,c)
            p.setPen(QColor('#d4e4ff'))
            p.drawText(rect.adjusted(8,0,-2,0),Qt.AlignLeft|Qt.AlignVCenter,name.upper())
        p.setPen(QColor('#2b3548'))
        for t in d['beats']:p.drawLine(x(t),46,x(t),102)
        a=np.abs(np.ravel(d['wave']))
        a=a/max(.001,float(a.max()))
        vals=np.maximum.reduceat(a,np.arange(W)*len(a)//W)
        for i,v in enumerate(vals):
            h=round(v*25)
            p.setPen(QColor('#5dbdf0' if v<.7 else '#a3dcff'))
            p.drawLine(i,74-h,i,74+h)
        a=d['mel'][::-1, np.arange(W)*d['mel'].shape[1]//W]
        rgb=np.ascontiguousarray(np.stack([20+230*a**3,24+155*a**2,42+171*a],axis=-1).astype('uint8'))
        img=QImage(rgb.data,W,len(a),3*W,QImage.Format_RGB888)
        p.drawImage(QRect(0,104,W,39),img)
        p.end()
        return pic
    def paintEvent(self,e):
        w=self.window()
        if not w.data:return
        if not self.cache or self.cache.width()!=self.width():
            self.cache=self.backdrop(w.data,self.width())
        p=QPainter(self)
        p.drawPixmap(0,0,self.cache)
        x=int(self.width()*w.t/w.data['duration'])
        p.setPen(QColor('#ffe9b8'))
        p.drawLine(x,0,x,self.height())
        p.fillRect(x-4,0,9,6,QColor('#ffce88'))
        p.end()


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.data=None
        self.t=0.
        self.playing=False
        self.stream=None
        self.job=None
        self.full=False
        self.params=DEFAULTS.copy()
        self.settings=[1,0,2,0,36]
        self.setWindowTitle('星海共鸣  ·  STELLAR RESONANCE')
        self.resize(1530,929)
        self.setMinimumSize(1010,620)
        body,layout=panel(False,0,2,'base')
        self.setCentralWidget(body)
        self.bar,top=panel(True,10,8,'bar')
        layout.addWidget(self.bar)
        logo=QPixmap(40,32)
        logo.fill(Qt.transparent)
        p=QPainter(logo)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(20,16)
        p.rotate(-28)
        p.setPen(QPen(QColor('#6acaff'),2))
        p.drawEllipse(QPoint(0,0),11,11)
        p.drawEllipse(QPoint(0,0),19,4)
        p.fillRect(3,-8,4,4,QColor('#fff1cc'))
        p.end()
        self.setWindowIcon(QIcon(logo))
        mark=QLabel()
        mark.setPixmap(logo)
        top.addWidget(mark)
        top.addWidget(label('S T E L L A R   R E S O N A N C E','#edf5ff',14,True))
        top.addWidget(label('星海共鸣','#6abfff',13,True))
        top.addSpacing(20)
        for name,fn in [('新建',self.new),('打开',self.open_project),('保存',self.save_project)]:
            top.addWidget(button(name,fn))
        self.project=label('未命名项目')
        top.addStretch()
        top.addWidget(self.project)
        top.addStretch()
        top.addWidget(button('输出设置',lambda:self.options(False)))
        top.addWidget(button('导出视频  ↗',lambda:self.options(True),'cta'))
        row=QHBoxLayout()
        row.setSpacing(2)
        layout.addLayout(row,1)
        box,left=panel(False,13,9)
        self.left=scroll(box)
        self.left.setFixedWidth(230)
        row.addWidget(self.left)
        left.addWidget(label('音频素材    /    AUDIO'))
        self.file=label('读取素材…','#edf4ff',14,True)
        self.info=label('')
        left.addWidget(self.file)
        left.addWidget(self.info)
        left.addWidget(button('＋  导入音乐',self.new))
        left.addSpacing(8)
        left.addWidget(label('视觉主题    /    THEME'))
        self.themes=[]
        for i,(cn,en,c1,c2) in enumerate(THEMES):
            b=button('',lambda i=i:self.theme(i))
            b.setCheckable(True)
            b.setFixedHeight(56)
            bl=QHBoxLayout(b)
            bl.setContentsMargins(7,5,6,5)
            pic=QLabel()
            thumb=QImageReader(str(Path('assets')/(en.replace(' ','_')+'.jpg')))
            thumb.setScaledSize(QSize(144,82))
            im=thumb.read()
            if im.isNull():
                pic.setStyleSheet(f'background:{c1}')
            else:
                pic.setPixmap(QPixmap.fromImage(im).scaled(68,40,Qt.IgnoreAspectRatio,Qt.SmoothTransformation))
            pic.setFixedSize(68,40)
            bl.addWidget(pic)
            lines=QVBoxLayout()
            lines.setSpacing(0)
            lines.addWidget(label(cn,'#ecf3ff',13,True))
            lines.addWidget(label(en,'#9cabc3',11))
            bl.addLayout(lines,1)
            left.addWidget(b)
            self.themes.append(b)
        left.addStretch()
        left.addWidget(label('场景镜头    /    CAMERA'))
        self.shot=combo(['自动运镜 · 随乐段','正面远景','近地环绕','穿越星环','逆光日出','星海穿梭','星球俯视','微观拉远','高潮全景','尾声远离'])
        self.shot.currentIndexChanged.connect(lambda v:self.change('scene',v))
        left.addWidget(self.shot)
        pair=QHBoxLayout()
        pair.addWidget(button('载入预设',self.load_preset))
        pair.addWidget(button('存为预设',self.save_preset))
        left.addLayout(pair)
        mid=QVBoxLayout()
        mid.setSpacing(0)
        row.addLayout(mid,1)
        self.caption,cap=panel(True,9)
        self.status=label('正在加载…','#99caef')
        cap.addWidget(self.status)
        cap.addStretch()
        self.fps=label('已暂停')
        cap.addWidget(self.fps)
        mid.addWidget(self.caption)
        self.stage=Stage()
        mid.addWidget(self.stage,1)
        self.transport,tr=panel(True,7)
        self.clock=label('00:00.00   /   00:00.00','#c3d4ed',13)
        self.clock.setStyleSheet('font:14px Consolas;color:#c3d4ed')
        tr.addWidget(self.clock)
        tr.addStretch()
        tr.addWidget(button('↤',lambda:self.seek(0),'icon','回到开头  Home'))
        self.play=button('▶',self.toggle,'cta','播放 / 暂停  Space')
        tr.addWidget(self.play)
        tr.addWidget(button('↦',lambda:self.seek(self.data['duration']) if self.data else None,'icon','到结尾'))
        tr.addStretch()
        self.res=label('1920 × 1080   60p')
        tr.addWidget(self.res)
        tr.addWidget(button('⛶',self.fullscreen,'icon','全屏  F11'))
        mid.addWidget(self.transport)
        box,right=panel(False,14,8)
        self.right=scroll(box)
        self.right.setFixedWidth(266)
        row.addWidget(self.right)
        head=QHBoxLayout()
        head.addWidget(label('视觉控制','#e6edff',15,True))
        head.addStretch()
        head.addWidget(button('重置',lambda:self.apply(DEFAULTS)))
        right.addLayout(head)
        self.quality=combo(['基础','中等','高级','极致 · 导出双采样'])
        self.quality.currentIndexChanged.connect(lambda v:self.change('quality',v))
        right.addWidget(self.quality)
        self.controls={}
        self.colors={}
        pair=QHBoxLayout()
        for k,title in [('primary','主色'),('secondary','辅色')]:
            b=button(title,lambda k=k:self.color(k))
            self.colors[k]=b
            pair.addWidget(b)
        right.addLayout(pair)
        for spec in [
            '01    星球与轨道',('size','星球大小',50,150),('spin','自转速度',0,300),('rings','星环数量',1,8,1),('tilt','星环倾角',-75,75,1),
            '02    粒子与空间',('count','粒子数量',1,100,.0001),('speed','运动速度',0,300),('trail','拖尾长度',0,300),('nebula','星云密度',0,250),
            '03    灯光与后期',('bloom','辉光',0,250),('exposure','曝光',20,300),('range','动态范围',25,250),
            '04    音乐响应',('bass','低频',0,300),('mid','中频',0,300),('high','高频',0,300),('beat','鼓点',0,300),
            '05    摄影机',('camera','镜头速度',0,200),('cuts','切换频率',25,300)]:
            if isinstance(spec,str):
                right.addSpacing(7)
                right.addWidget(label(spec,'#79bff0',12,True))
                continue
            k,name,lo,hi,*unit=spec
            scale=unit[0] if unit else 100
            sl=QSlider(Qt.Horizontal)
            sl.setRange(lo,hi)
            sl.setFocusPolicy(Qt.StrongFocus)
            val=label('','#c5d6ee')
            val.setFixedWidth(46)
            val.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
            line=QHBoxLayout()
            title=label(name,'#c5d1e1')
            title.setFixedWidth(55)
            line.addWidget(title)
            line.addWidget(sl,1)
            line.addWidget(val)
            right.addLayout(line)
            self.controls[k]=(sl,scale,val)
            sl.valueChanged.connect(lambda v,k=k:self.slide(k,v))
        right.addWidget(label('随机种子'))
        self.seed=QSpinBox()
        self.seed.setRange(0,999999)
        self.seed.valueChanged.connect(lambda v:self.change('seed',v))
        right.addWidget(self.seed)
        self.title=QCheckBox('片尾显示中英文片名')
        self.title.toggled.connect(lambda v:self.change('title',v))
        right.addWidget(self.title)
        right.addStretch()
        self.timeline=Timeline()
        layout.addWidget(self.timeline)
        for k,fn in [('Space',self.toggle),('Home',lambda:self.seek(0)),('F11',self.fullscreen),('Escape',lambda:self.fullscreen() if self.full else None),('Ctrl+O',self.open_project),('Ctrl+S',self.save_project),('Ctrl+I',self.new)]:
            QShortcut(QKeySequence(k),self,activated=fn)
        self.timer=QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.apply(DEFAULTS)
        self.load(Path('music/demo.wav'),12)

    def slide(self,k,v):
        sl,scale,val=self.controls[k]
        n=v/scale if scale==100 else round(v/scale)
        val.setText(f'{v} 万' if k=='count' else f'{n:.2f}' if scale==100 else str(n)+('°' if k=='tilt' else ''))
        self.change(k,n)
    def change(self,k,v):
        self.params[k]=v
        self.stage.view.update()
    def theme(self,i):
        _,_,a,b=THEMES[i]
        self.apply(dict(self.params,theme=i,primary=a,secondary=b))
    def color(self,k):
        c=QColorDialog.getColor(QColor(self.params[k]),self)
        if c.isValid():self.apply(dict(self.params,**{k:c.name()}))
    def apply(self,params):
        self.params={**DEFAULTS,**params}
        for i,b in enumerate(self.themes):b.setChecked(i==self.params['theme'])
        for k,(sl,scale,lab) in self.controls.items():
            sl.setValue(round(self.params[k]*scale))
            self.slide(k,sl.value())
        for k,b in self.colors.items():
            b.setStyleSheet(f'border-left:18px solid {self.params[k]}')
        self.shot.setCurrentIndex(self.params['scene'])
        self.quality.setCurrentIndex(self.params['quality'])
        self.seed.setValue(self.params['seed'])
        self.title.setChecked(self.params['title'])
        self.stage.view.update()


    def fullscreen(self):
        self.full=not self.full
        for w in (self.bar,self.caption,self.left,self.right,self.timeline,self.transport):
            w.setVisible(not self.full)
        if self.full:
            self.wasMax=self.isMaximized()
            self.showFullScreen()
        elif self.wasMax:self.showMaximized()
        else:self.showNormal()

    def busy(self):
        if self.job and self.job.isRunning():
            self.status.setText('请等待当前任务完成')
            return True
        return False

    def error(self,msg):
        self.status.setText('操作未完成')
        QMessageBox.warning(self,'星海共鸣',str(msg)[-1500:])

    def new(self):
        if self.busy():return
        path=QFileDialog.getOpenFileName(self,'选择音乐','','音乐 (*.wav *.flac *.mp3 *.m4a *.ogg *.aac)')[0]
        if path:
            self.project.setText('未命名项目')
            self.load(Path(path))

    def load(self,path,t=0,config=None):
        if self.busy():return
        from audio_engine import analyze
        self.pause()
        self.status.setText('正在分析音乐…')
        self.job=Job(self)
        self.job.work=lambda:analyze(path)
        self.job.result.connect(lambda d:self.ready(d,path,t,config))
        self.job.failed.connect(self.error)
        self.job.start()

    def ready(self,d,path,t,config):
        self.data=d
        self.path=path.resolve()
        self.timeline.cache=None
        if config:
            self.apply(config['params'])
            self.settings=config['settings']
            self.dimensions()
        self.file.setText(self.file.fontMetrics().elidedText(path.name,Qt.ElideMiddle,190))
        self.file.setToolTip(str(self.path))
        self.info.setText(f"{d['sr']/1000:g} kHz   ·   {d['channels']} ch   ·   {d['lufs']:.1f} LUFS")
        self.status.setText(f"●   {d['bpm']:.1f} BPM    /    {d['device']}    /    {'已缓存' if d['cached'] else '分析完成'}   {d['elapsed']:.2f} s")
        self.seek(t)

    def seek(self,t):
        if not self.data:return
        resume=self.playing
        self.pause()
        self.t=min(max(0,t),self.data['duration'])
        self.tick()
        if resume and self.t<self.data['duration']:self.toggle()

    def tick(self):
        dur=self.data['duration']
        if self.playing:
            stamp0,base=self.anchor
            self.t=min(dur,max(self.t,base+self.stream.time-stamp0))
            if self.t>=dur:self.pause()
        self.clock.setText(stamp(self.t)+'  /  '+stamp(dur))
        self.timeline.update()
        self.stage.view.update()

    def pause(self):
        self.timer.stop()
        self.playing=False
        if self.stream is not None:
            self.stream.abort()
            self.stream.close()
            self.stream=None
            self.source.close()
        self.play.setText('▶')
        self.fps.setText('已暂停')

    def toggle(self):
        if self.playing:return self.pause()
        if not self.data:return
        if self.t>=self.data['duration']:self.t=0.
        try:
            self.source=sf.SoundFile(self.data['pcm'])
            sr=self.source.samplerate
            self.source.seek(round(sr*self.t))
            self.anchor=(float('inf'),self.t)
            def cb(out,n,clock,status):
                pos=self.source.tell()
                self.source.read(n,dtype='float32',always_2d=True,out=out,fill_value=0)
                if pos<len(self.source):self.anchor=(clock.outputBufferDacTime,pos/sr)
            self.stream=sd.OutputStream(samplerate=sr,channels=2,dtype='float32',latency='low',callback=cb)
            self.stream.start()
        except Exception as ex:
            self.pause()
            self.error(ex)
            return
        self.play.setText('Ⅱ')
        self.playing=True
        self.timer.start(16)

    def save_project(self):
        if not self.data:return
        path=QFileDialog.getSaveFileName(self,'保存项目',self.path.stem+'.stellar','星海项目 (*.stellar)')[0]
        if path:
            try:
                try:rel=os.path.relpath(self.path,Path(path).parent)
                except ValueError:rel=str(self.path)
                cfg=dict(audio=rel,params=self.params,settings=self.settings,time=self.t)
                Path(path).write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf8')
                self.project.setText(Path(path).stem)
            except Exception as ex:self.error(ex)

    def open_project(self):
        if self.busy():return
        path=QFileDialog.getOpenFileName(self,'打开项目','','星海项目 (*.stellar)')[0]
        if path:
            try:
                cfg=json.loads(Path(path).read_text(encoding='utf8'))
                self.validate(cfg['params'])
                r,a,f,c,b=cfg['settings']
                assert all(type(i)==int and 0<=i<m for i,m in zip((r,a,f,c,b),(4,4,3,3,301))) and b>=1
                self.load(Path(path).parent/cfg['audio'],float(cfg['time']),cfg)
                self.project.setText(Path(path).stem)
            except Exception as ex:self.error(f'无法读取项目 {ex}')

    def save_preset(self):
        Path('presets').mkdir(exist_ok=True)
        path=QFileDialog.getSaveFileName(self,'保存预设','presets/custom.json','JSON (*.json)')[0]
        if path:
            try:Path(path).write_text(json.dumps(self.params,indent=2),encoding='utf8')
            except Exception as ex:self.error(ex)

    def validate(self,p):
        import re
        for k,m in [('theme',5),('quality',4),('scene',10),('seed',1000000)]:
            if type(p[k])!=int or not 0<=p[k]<m:raise ValueError(k)
        for k in self.colors:
            if not re.fullmatch('#[a-fA-F0-9]{6}',p[k]):raise ValueError(k)
        for k,(sl,scale,_) in self.controls.items():
            if not sl.minimum()<=round(p[k]*scale)<=sl.maximum():raise ValueError(k)
        if set(p)!=set(DEFAULTS):raise ValueError('参数版本不匹配')

    def load_preset(self):
        path=QFileDialog.getOpenFileName(self,'载入预设','presets','JSON (*.json)')[0]
        if path:
            try:
                p=json.loads(Path(path).read_text(encoding='utf8'))
                self.validate(p)
                self.apply(p)
            except Exception as ex:self.error(f'无法读取预设 {ex}')

    def dimensions(self):
        r,a,f,c,b=self.settings
        w,h=[(1280,720),(1920,1080),(2560,1440),(3840,2160)][r]
        w,h=[(w,h),(h,w),(h,h),(w,2*round(w*9/42))][a]
        self.stage.ratio=w/h
        self.stage.resizeEvent(None)
        fps=[24,30,60][f]
        self.res.setText(f'{w} × {h}   {fps}p')
        return w,h,fps,['h264','hevc','av1'][c],b

    def options(self,export):
        if self.busy() or not self.data:return
        self.pause()
        d=QDialog(self)
        d.setWindowTitle('导出视频' if export else '输出设置')
        d.setMinimumWidth(360)
        form=QFormLayout(d)
        items=[]
        for i,(name,vals) in enumerate([('基准分辨率',['1280 × 720','1920 × 1080','2560 × 1440','3840 × 2160']),('画幅',['16:9','9:16','1:1','21:9']),('帧率',['24 fps','30 fps','60 fps']),('NVENC 编码',['H.264','H.265','AV1'])]):
            w=combo(vals)
            w.setCurrentIndex(self.settings[i])
            form.addRow(name,w)
            items.append(w)
        rate=QSpinBox()
        rate.setRange(1,300)
        rate.setSuffix(' Mbps')
        rate.setValue(self.settings[-1])
        form.addRow('目标码率',rate)
        form.addRow(button('选择文件位置并导出' if export else '应用设置',d.accept,'cta'))
        if not d.exec():return
        self.settings=[w.currentIndex() for w in items]+[rate.value()]
        args=self.dimensions()
        if export:
            path=QFileDialog.getSaveFileName(self,'导出视频','output/'+self.path.stem+'_MV.mp4','MP4 (*.mp4)')[0]
            if path:self.export(path,args)

    def export(self,path,args):
        self.pause()
        data,params=self.data,self.params.copy()
        self.progress=QProgressDialog('正在初始化渲染…','取消',0,1000,self)
        self.progress.setWindowModality(Qt.WindowModal)
        self.progress.setWindowTitle('星海共鸣  /  导出')
        self.progress.setMinimumWidth(385)
        self.progress.setAutoClose(False)
        self.progress.setAutoReset(False)
        self.progress.show()
        job=self.job=Job(self)
        self.progress.canceled.connect(job.requestInterruption)
        job.work=lambda:export_video(path,data,params,*args,job.progress.emit,job.isInterruptionRequested)
        job.progress.connect(self.progress_update)
        job.result.connect(lambda ok:self.done(ok,path))
        job.failed.connect(lambda msg:(self.progress.reset(),self.error(msg)))
        job.start()

    def done(self,ok,path):
        self.progress.reset()
        if ok:QMessageBox.information(self,'导出完成',str(path))
        else:self.status.setText('已取消导出')

    def progress_update(self,f,eta):
        self.progress.setLabelText(f'正在渲染   {f:.1%}     预计剩余   {stamp(eta)[:-3]}')
        self.progress.setValue(round(f*1000))

    def closeEvent(self,e):
        if self.busy():
            e.ignore()
            return
        self.pause()
        e.accept()

def run(test=None):
    fmt=QSurfaceFormat()
    fmt.setVersion(4,3)
    fmt.setProfile(QSurfaceFormat.CoreProfile)
    QSurfaceFormat.setDefaultFormat(fmt)
    app=QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    w=Studio()
    w.showMaximized()
    if test:QTimer.singleShot(500,lambda:test(w))
    sys.exit(app.exec())




