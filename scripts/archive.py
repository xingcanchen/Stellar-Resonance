from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
root=Path(__file__).resolve().parents[1]
(root/'output').mkdir(exist_ok=True)
project=dict(audio="music/demo.wav",params=json.loads((root/'themes/Azure_Genesis.json').read_text()),settings=[1,0,2,0,40],time=12.0)
(root/'Tidal_Letters.stellar').write_text(json.dumps(project,indent=2))
with ZipFile(root/'output'/'Stellar_Source.zip','w',compression=ZIP_DEFLATED,compresslevel=4) as z:
    for name in ('app','assets','audio_engine','blender','docs','music','render_engine','scripts','shaders','tests','themes','previews'):
        for f in (root/name).rglob('*'):
            if not f.is_file() or '__pycache__' in f.parts or f.suffix=='.log':continue
            if name=='previews' and f.name not in ['Studio.png','sync.png','story.jpg']:continue
            z.write(f,Path('Stellar_Resonance')/f.relative_to(root))
    for f in root.iterdir():
        if f.is_file() and f.suffix in ('.py','.stellar','.md','.txt','.bat'):z.write(f,Path('Stellar_Resonance')/f.name)
    for name in ('cache','output','presets','renders'):z.mkdir('Stellar_Resonance/'+name+'/')

