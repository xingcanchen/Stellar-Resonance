"""Build a private, directory-based deployment from the current Windows installation."""
from pathlib import Path
import sys, shutil, re
root=Path(__file__).resolve().parents[1]
dest=root/'output'/'Stellar_Portable'
runtime=dest/'runtime'
base=Path(sys.base_prefix)
def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if src.is_dir():
        shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','site-packages','*.pyc','*.whl'))
    else:shutil.copy2(src,dst)
if '--runtime' in sys.argv:
    for name in ('Lib','DLLs','python.exe','pythonw.exe','LICENSE.txt'):
        copy(base/name,runtime/name)
    for f in base.glob('*.dll'):copy(f,runtime/f.name)
    for exe in ['ffmpeg','ffprobe']:
        copy(Path(shutil.which(exe)),runtime/(exe+'.exe'))
    for lib in (base/'Lib/site-packages',root/'.venv/Lib/site-packages'):
        for f in lib.iterdir():
            if re.match(r'^(?:torch|functorch|torchgen|numpy|scipy|soundfile|_soundfile_data|_soundfile|_cffi_backend|cffi|pycparser|PIL|pillow|sympy|mpmath|filelock|typing_extensions|jinja2|markupsafe|networkx|fsspec|setuptools|packaging|psutil|glcontext|_?moderngl|PySide6|pyside6_essentials|shiboken6|_?sounddevice|_sounddevice_data)(?:$|[-.])',f.name,re.I) and f.suffix!='.whl':
                copy(f,runtime/'Lib/site-packages'/f.name)
    (runtime/'python313._pth').write_text('Lib\nDLLs\nLib/site-packages\n.\n..\nimport site\n')
for name in ['app','assets','audio_engine','render_engine','themes','shaders','music','qt_boot.py','main.py','README.md','启动星海共鸣.bat','docs']:
    if (root/name).exists():copy(root/name,dest/name)
for name in ['tests/__init__.py','tests/playback.py']:copy(root/name,dest/name)
for name in ['presets','cache','output','assets']:(dest/name).mkdir(exist_ok=True)


if (root/'Tidal_Letters.stellar').exists():
    copy(root/'Tidal_Letters.stellar',dest/'Tidal_Letters.stellar')
if (root/'README.md').exists():
    full=(root/'README.md').read_text(encoding='utf-8-sig')
    (dest/'README.md').write_text('# 星海共鸣 · Windows 便携版\n\n请双击 StellarResonance.exe。复制到其他位置时保留整个文件夹。若启动失败可运行同目录的「启动星海共鸣.bat」查看错误。请将文件放在可写目录。\n\n[详细操作](docs/ui.md) · [性能测试](docs/performance.md) · [音乐分析](docs/audio.md)\n\n## 使用步骤\n\n1. 运行程序，等候默认音乐加载。\n2.'+full.split('\n2.',1)[1].split('## 环境和维护')[0]+'\n关闭应用后可清空 cache。这里保留了音乐解码副本，分享文件前应排除该目录。Blender 工程、成片与开发测试位于外层工程。',encoding='utf-8')

