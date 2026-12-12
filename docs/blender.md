# 苍蓝起源 · Blender 5.3 编辑版

直接打开 [Azure_Genesis.blend](../blender/Azure_Genesis.blend)。工程内嵌 48 kHz 立体声音轨，时间轴 1–4800 帧，60 fps。当前画面停在第 2161 帧，按 Shift + 左方向键回到开头。实体视图适合编辑几何，按 F12 查看 Cycles 材质和合成效果。建议在偏好设置的系统选项中启用 OptiX 和 RTX 4090。

这是一套独立的苍蓝主题美术方案，与桌面版共用音频分析。它使用独立材质和一条连续环绕轨迹，无法直接还原桌面版的主题切换、特效、剪辑和参数。桌面版导出无需 Blender。

## 场景编辑

- **Pelagos** 集合中的三层球壳分别承载海岸与板块裂隙、卷云、大气边光。着色器编辑器里的 Continental elevation 和 Luminous shallows 控制海岸位置与颜色。两颗小卫星为独立网格。
- **Caelum** 的 Inclination 空物体控制星环倾角。八条冰带共享 95,320 个实例位置，按轨道半径分组公转。可替换几何节点中的二十面体原型，或编辑各网格的 grain 属性调整碎冰大小。四组独立曲线提供轨道流光。
- **Lyra** 包含 13,570 颗实例化远星。世界节点用两层噪声合成背景气体，远星随镜头产生视差。
- **Observatory** 包含三盏面光源、焦点和摄影机。默认镜头 54 mm，光圈 f/4.5，快门 0.34 帧。移动 Focus 可调整取景和对焦点。
- 低频与节拍驱动地表和边缘亮度，中频积分控制自转和星环角速度，高频与瞬态控制流光。发光值逐帧写入，缓慢的旋转每 12 帧、灯光与镜头每 30 帧设置关键帧。可在曲线编辑器里修改。直接改带动画的数值时请同步修改关键帧。
- 时间轴标记对应 0、10、25、35、55、70 秒，帧号为秒数乘 60 再加 1。默认渲染输出为工程旁 frames 目录下的 16 位 PNG 序列。整段渲染前请检查存储空间。

## 更换音乐

在项目根目录运行以下 PowerShell 命令，先把路径替换成实际文件。默认 Blender 路径为 D 盘的 blender 目录，可用环境变量覆盖。选择尚不存在的输出文件名，以保护手工修改过的工程。

~~~powershell
$env:STELLAR_BLENDER = 'D:\blender\blender.exe'
.\.venv\Scripts\python.exe blender\build.py 'D:\音乐\我的曲目.flac' 'blender\MySong.blend'
~~~

脚本读取桌面版特征缓存，必要时重新分析，再以后台方式启动 Blender，将音轨、标记和动画烘焙到新工程。镜头节奏按总时长比例调整，未针对每个新段落重新编排。脚本仅在子进程中选择 GPU 并使用临时用户目录。直接在 Blender 内替换音轨不会更新已有动画。

## 复核记录

重开工程后在 Blender 5.3.0、RTX 4090 OptiX 下以 12 采样、960 × 540 检查了[第 301 帧](../blender/frame_301.png)、[第 2041 帧](../blender/frame_2041.png)和[第 2161 帧](../blender/frame_2161.png)。分别对应前奏、渐强近景和 Drop，星环前后关系与球面纹理可见。工程有 24 个动画动作。完整 80 秒 Cycles 视频未渲染。

使用 check_audio.py 对重开后的工程执行 WAV 混音。第 5、35、75 秒开始的各一秒左声道与原曲互相关峰值偏移均为 0 采样。Blender 混音文件尾部额外输出 1,024 个采样点，约 21.3 ms。如自行合成示范视频，可直接使用 music/demo.wav，或将混音裁到 80 秒。此测量只验证 Blender 音轨。

~~~powershell
.\.venv\Scripts\python.exe blender\check_audio.py
& 'D:\blender\blender.exe' -b --factory-startup blender\Azure_Genesis.blend --python-exit-code 1 -P blender\verify.py
~~~

第二条命令将重新生成上述三张测试图。脚本按 Blender 5.3 编写，尚未验证 6.0 的节点和音轨接口。
