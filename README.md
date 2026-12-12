# STELLAR RESONANCE · 星海共鸣

Windows GPU 音乐可视化工作室。导入歌曲，选择五种星海主题，实时预览并用 NVENC 导出 MV。支持 PyTorch CUDA 音频分析、OpenGL 实时渲染和独立 Blender 工程。

![星海共鸣工作室](previews/Studio.png)

## 先看成片

[下载全部演示视频与 4K 主题截图](https://github.com/xingcanchen/Stellar-Resonance/releases/tag/v1.0.0)

- [苍蓝起源 · 主片](https://github.com/xingcanchen/Stellar-Resonance/releases/download/v1.0.0/Stellar_Resonance.mp4) 为 80 秒、1920 × 1080、60 fps、H.264 和 48 kHz 双声道 AAC。
- [恒星熔炉](https://github.com/xingcanchen/Stellar-Resonance/releases/download/v1.0.0/Solar_Inferno.mp4) · [紫色奇点](https://github.com/xingcanchen/Stellar-Resonance/releases/download/v1.0.0/Violet_Singularity.mp4) · [星海樱落](https://github.com/xingcanchen/Stellar-Resonance/releases/download/v1.0.0/Celestial_Sakura.mp4) · [事件视界](https://github.com/xingcanchen/Stellar-Resonance/releases/download/v1.0.0/Event_Horizon.mp4) 各取同一首乐曲的第 35 至 45 秒。
- [原创配乐《潮汐来信》](music/demo.wav) · [界面截图](previews/Studio.png) · [音画时间轴](previews/sync.png) · [分镜抽查](previews/story.jpg) · [Blender 编辑版](blender/Azure_Genesis.blend)

## 开始使用

1. 从 GitHub 下载源码后，请先按下方「环境和维护」配置 Python 环境，再双击 **启动星海共鸣.bat**。若使用本地构建的便携版，请运行 **StellarResonance.exe** 并保留整个便携目录。公开仓库不含第三方运行库和预编译安装包。
2. 软件默认载入示范曲，暂停在第 12 秒。按 Home 回到起点，空格播放或暂停，单击或拖动底部波形定位。F11 进入全屏，Esc 退出。首次运行可能需要等待驱动载入和音频分析。
3. 用 **导入音乐** 选择自己的 MP3、WAV、FLAC、M4A、AAC 或 OGG。音频只在本机解码和分析。顶部显示估算 BPM 和计算设备。底部依次为时间刻度、估计乐段、节拍及波形、Mel 频谱。无音频输出设备时请先配置 Windows 默认播放设备。
4. 点左侧主题，选择自动运镜或固定镜头类型。右侧滚动调整参数。希望节奏更清楚时先提高鼓点或低频，若行星过亮先减小曝光和辉光。粒子数量与画质独立，建议从高级、30 万开始。极致档离线导出启用双采样。
5. **保存** 将配置、音频路径和当前时间写入 .stellar 文件。工程不嵌入音频，同盘优先相对路径。移动项目时保留相对目录。**存为预设** 只保存视觉参数，便于给下一首歌套用。themes 文件夹内是五套示范预设。
6. **导出视频** 选择基准分辨率、画幅、帧率、编码和码率，选择 MP4 保存位置。完整音轨从零开始导出。方形取基准短边，竖屏交换长宽，超宽保留宽度并将高度取偶数。标题开关只对 15 秒以上（含）的乐曲生效。取消会保留之前的同名文件。

## 环境和维护

针对有 NVIDIA 显卡、OpenGL 4.3、NVENC 和中文字体的 Windows x64 电脑制作。在本机 RTX 4090 验证。便携版依赖系统显卡驱动、Windows 字体和 .NET Framework，未在另一台设备验证。EXE 是便携启动器，若无响应可改用同目录 BAT 查看控制台。切勿只复制 EXE。

源码版依赖本机 FFmpeg、FFprobe 及 Python 3.13 的 CUDA PyTorch。按以下步骤创建的 .venv 通过 --system-site-packages 复用该环境，不会替换已有 CUDA 库。移动源码后请重新创建虚拟环境。已有 GPU 版 Torch 时可用以下命令。

```powershell
python -m venv --system-site-packages .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

- [操作细节](docs/ui.md) · [技术架构和测试命令](docs/architecture.md) · [音乐分析](docs/audio.md) · [性能与验证](docs/performance.md) · [Blender 工程](docs/blender.md)
- 关闭程序后可清理 cache。此处保留导入歌曲的 PCM 副本和特征，不要连同私人音乐分享。重新导入时会重算。
- 主片从第 35 秒进入 Drop，第 55 秒进入旋律高潮，第 70 秒开始退场。音乐分析器使用原曲哈希匹配谱面标记。其他曲目根据音频估计节奏和段落，可能出现半速、倍速与段落误判。用户已知详细拍点的歌曲，后续可增加可编辑的节拍和镜头轨。
- 星云、引力透镜、散射和运动拖尾采用实时近似。近距离过环仍可能出现细小闪点。复杂光路与可编辑几何适合使用独立的 Blender 工程。桌面主题与 Blender 材质不能直接互换。
- 现版只支持 NVENC 视频导出。未来可增加软件编码回退、显存直连编码、分段变速跟踪以及跨机器兼容性测试。

