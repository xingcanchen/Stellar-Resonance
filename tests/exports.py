from pathlib import Path
import sys, json, subprocess,tempfile
sys.path.insert(0,'.')
from render_engine import export_video
from audio_engine import analyze
d=analyze('music/demo.wav')
jobs=[(720,1280,24,'hevc'),(1440,1440,30,'av1'),(3840,2160,60,'h264'),(2560,1098,30,'hevc')]
Path('renders').mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir='renders') as folder:
    path=Path(folder)/'星海 共鸣.mp4'
    for w,h,f,c in jobs:
        result=[]
        ok=export_video(path,d,dict(quality=3),w,h,f,c,24,lambda x,y:result.append(x),lambda:False,start=35,duration=1)
        video,audio=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_streams','-of','json',path]))['streams']
        assert ok and result[-1]==1 and video['width']==w and video['height']==h and video['codec_name']==c and int(video['nb_frames'])==f and audio['channels']==2
        print('OK',w,h,f,c)
    previous=path.read_bytes()
    progress=[]
    ok=export_video(path,d,{},1280,720,30,'h264',12,lambda x,y:progress.append(x),lambda:len(progress)>1,duration=1)
    assert not ok and path.read_bytes()==previous
    print('Cancel kept previous file byte for byte')

