"""Measure 1080p Qt playback with the timeline and controls active."""
import sys,time,json,os,traceback
from pathlib import Path
sys.path.insert(0,'.')
from app.studio import run, QFileDialog,QTimer,Studio
from unittest.mock import patch
import numpy as np
def error(*a):
    traceback.print_exception(*a)
    os._exit(1)
sys.excepthook=error
Studio.error=lambda self,msg:error(RuntimeError,RuntimeError(msg),None)
def exercise(w):
    frames=[]
    def play():
        if w.job.isRunning() or not w.data:return QTimer.singleShot(200,play)
        w.stage.view.setFixedSize(1920,1080)
        w.theme(3)
        w.controls['count'][0].setValue(100)
        with patch.object(QFileDialog,'getSaveFileName',return_value=('cache/test-preset.json','')):w.save_preset()
        w.apply({})
        with patch.object(QFileDialog,'getOpenFileName',return_value=('cache/test-preset.json','')):w.load_preset()
        assert w.params['theme']==3 and w.params['count']==1000000
        w.apply({})
        w.seek(35)
        w.stage.view.frameSwapped.connect(lambda:frames.append(time.perf_counter()))
        w.toggle()
        QTimer.singleShot(11000,stop)
    def stop():
        w.pause()
        v=w.stage.view
        spans=np.diff([t for t in frames if t-frames[0]>1])
        result=dict(width=v.width()*v.devicePixelRatioF(),height=v.height()*v.devicePixelRatioF(),fps=1/spans.mean(),p95_ms=np.percentile(spans,95)*1000,frames=len(spans)+1,end=w.t)
        print(result,flush=True)
        assert result['width']==1920 and result['height']==1080 and 45<w.t<47
        Path('docs/studio_rate.json').write_text(json.dumps(result))
        w.close()
    play()
run(exercise)
