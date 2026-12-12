"""Integration check used only when --verify-playback is specified."""
import os,json,time,traceback
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
import numpy as np
def verify(w):
    log=Path('cache/playback.json')
    times=[]
    started=time.monotonic()
    def failed(msg):
        log.write_text(json.dumps({'error':str(msg)}))
        os._exit(1)
    w.error=failed
    def ready():
        if not w.data:
            if time.monotonic()-started>90:failed('Startup timeout')
            return QTimer.singleShot(250,ready)
        w.seek(0)
        w.fullscreen()
        w.stage.view.frameSwapped.connect(lambda:times.append(time.perf_counter()))
        w.toggle()
        QTimer.singleShot(500,check)
    def check():
        try:
            report=dict(t=w.t,playing=w.playing,elapsed=time.monotonic()-started,frames=len(times),size=[w.stage.view.width(),w.stage.view.height()])
            if len(times)>2:
                report.update(fps=(len(times)-1)/(times[-1]-times[0]),p95_ms=np.percentile(np.diff(times),95)*1000)
            log.write_text(json.dumps(report))
            if w.playing:
                if report['elapsed']>185:failed('Playback timeout')
                QTimer.singleShot(500,check)
            elif abs(w.t-80)<.001:
                w.close()
            else:failed(report)
        except Exception:failed(traceback.format_exc())
    ready()
