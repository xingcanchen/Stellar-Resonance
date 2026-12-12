import sys,time,json
sys.path.insert(0,'.')
from app.studio import QApplication,QMainWindow,View,QSurfaceFormat,QTimer,QLabel,DEFAULTS
from audio_engine import analyze
from pathlib import Path
fmt=QSurfaceFormat()
fmt.setVersion(4,3)
fmt.setProfile(QSurfaceFormat.CoreProfile)
fmt.setSwapInterval(1)
QSurfaceFormat.setDefaultFormat(fmt)
app=QApplication([])
w=QMainWindow()
w.data=analyze('music/demo.wav')
w.params=DEFAULTS.copy()
w.playing=True
w.t=35.
w.fps=QLabel()
v=View()
w.setCentralWidget(v)
w.resize(1920,1080)
times=[]
def after():
    t=time.perf_counter()
    times.append(t)
    w.t=35+(t-times[0])%10
    if len(times)==20:print('physical',v.width()*v.devicePixelRatioF(),v.height()*v.devicePixelRatioF(),flush=True)
    if t-times[0]>7:
        import numpy as np
        ticks=np.diff([i for i in times if i-times[0]>1])
        report=dict(fps=1/ticks.mean(),p95_ms=np.percentile(ticks,95)*1000,count=len(ticks),width=v.width()*v.devicePixelRatioF(),height=v.height()*v.devicePixelRatioF())
        print(report,flush=True)
        Path('docs/qt_rate.json').write_text(json.dumps(report))
        app.quit()
    else:v.update()
v.frameSwapped.connect(after)
w.show()
QTimer.singleShot(16000,app.quit)
app.exec()
