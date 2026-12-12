import sys, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
import qt_boot
from app.studio import *
from unittest.mock import patch
from PySide6.QtTest import QTest

def test(w):
    def wait():
        if w.job.isRunning() or not w.data:
            QTimer.singleShot(200,wait)
            return
        QTimer.singleShot(400,exercise)
    def exercise():
        print('Ready',w.size(),w.stage.view.size(),flush=True)
        w.grab().save('previews/Studio.png')
        w.toggle()
        QTimer.singleShot(1350,pause)
    def pause():
        w.pause()
        print('paused',w.t,flush=True)
        assert 12.3<w.t<15
        QTest.mouseClick(w.timeline,Qt.LeftButton,pos=QPoint(w.timeline.width()//2,40))
        print('seek',w.t,flush=True)
        assert abs(w.t-40)<.2
        for i,b in enumerate(w.themes):
            b.click()
            w.stage.view.grabFramebuffer()
            assert w.params['theme']==i
        w.controls['spin'][0].setValue(147)
        assert w.params['spin']==1.47
        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(ROOT/'cache/test.stellar'),'')):w.save_project()
        w.apply(DEFAULTS)
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(ROOT/'cache/test.stellar'),'')):w.open_project()
        QTimer.singleShot(500,verify)
    def verify():
        if w.job.isRunning():
            QTimer.singleShot(200,verify)
            return
        assert w.params['spin']==1.47 and w.params['theme']==4
        w.fullscreen()
        w.fullscreen()
        w.seek(79.)
        w.toggle()
        QTimer.singleShot(1800,finish)
    def finish():
        print('end',w.t,w.playing,flush=True)
        assert w.t>=79.99 and not w.playing
        import subprocess
        path=ROOT/'cache/星海 测试.flac'
        subprocess.run(['ffmpeg','-loglevel','error','-y','-ss','35.25','-t','4.3','-i','music/demo.wav',str(path)],check=True)
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'')):w.new()
        QTimer.singleShot(300,encode)
    def encode():
        if w.job.isRunning() or w.data['duration']>5:
            QTimer.singleShot(200,encode)
            return
        print('Import FLAC',w.data['device'],w.data['cached'],flush=True)
        w.done=completed
        w.settings=[0,1,0,0,8]
        w.export('cache/编码 测试.mp4',w.dimensions())
    def completed(ok,path):
        assert ok
        print('Export',path,flush=True)
        w.progress.reset()
        w.seek(2.)
        w.stage.view.grabFramebuffer()
        QTimer.singleShot(300,w.close)
    wait()

def fail(*a):
    traceback.print_exception(*a)
    os._exit(1)
sys.excepthook=fail
Studio.error=lambda self,msg:fail(RuntimeError,RuntimeError(msg),None)
run(test)


