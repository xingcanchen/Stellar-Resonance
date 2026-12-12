from pathlib import Path
import os
import sys
from multiprocessing import freeze_support

if __name__ == '__main__':
    freeze_support()
    os.chdir(Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent)
    import qt_boot
    from app.studio import run
    if "--verify-playback" in sys.argv:
        from tests.playback import verify
        run(verify)
    else:
        run()



