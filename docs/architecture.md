# 星海共鸣 · 技术架构

## 运行路径

预览需要即时调整参数，导出需要任意时间寻址与固定帧率。为保持场景一致，桌面版采用 PySide6 与 ModernGL，两个入口调用同一个 Renderer.draw。独立的 Blender 工程保留几何节点和材质的可编辑性。它与桌面版共享乐曲和特征，无法直接交换场景。Electron 和 WebGL 还需要处理 Python 通信与浏览器帧缓冲回读，双引擎实现会引入材质与光照差异，因此当前版本选择单一桌面渲染器。

- main.py 在导入应用之前调用 qt_boot.py，显式设置插件目录。Windows 路径含逗号时，Qt 内嵌配置曾误读目录前缀，导致 qwindows.dll 初始化失败。修复限于当前进程。
- audio_engine 使用 FFmpeg 解码、响度测量，分块进行 CUDA 频谱计算和 CPU 时序处理。每秒 60 个特征向量。详见 audio.md。
- render_engine 以绝对时间选择段落、镜头和参数。特征积分驱动轨道相位，局部均值控制高频抖动。三次 Hermite 插值在镜头内缓动，段落和乐句间允许硬切。整个曲目无需保留历史帧。
- shaders/world.frag 对球体和轨道平面求解析交点，三维多尺度噪声合成地表、云和能量裂纹，屏幕导数扰动法线。星云结合方向场、分层噪声及不同视差，黑洞用径向折射和光子环近似。大气和日冕是基于视角的近似，没有进行多次散射或相对论光线积分。
- shaders/dust.vert 根据顶点编号和种子在 GPU 上直接求轨道、湍动与喷射轨迹。一次点精灵绘制，球体深度遮挡，半透明轨道按交点顺序混合。景深和拖尾通过点精灵尺寸、亮度与拉伸近似。没有粒子碰撞或持久化多体求解器。
- shaders/post.frag 在 RGBA16F 缓冲区上采样多级模糊进行 Bloom，再做曝光、色调映射、标题与量化抖动。最终视频为 SDR BT.709，非 HDR 视频。极致导出每帧合成两个带亚像素位移的时间样本，模拟短快门运动模糊。
- 导出将 i/fps 映射到音频时刻，三块轮转缓冲经主存管道交给 FFmpeg。NVENC 编码，AAC 音频取自分析使用的同一 PCM。先写输出目录的临时文件，成功后原子替换。显存和原始帧内存不随视频长度增加。存在 GPU 到 CPU 回读及 CPU 色彩转换开销。

## 复现与维护

在工程根目录用 .venv 下的 Python 运行。scripts/render.py 可带主题序号 0 到 4 重建指定影片，默认重建全部并覆盖同名结果。scripts/look.py 生成开发用试帧。tests/bench.py 生成五张 4K PNG 并测试同一时刻再次渲染的一致性。tests/video.py 校验 output 中五段标准成片，新增的其他影片请另存。tests/timeline.py 从最终主片生成对照图。tests/exports.py 在临时目录测试编码、不同画幅和取消操作。

scripts/portable.py --runtime 从当前 Python 3.13 与项目虚拟环境复制依赖和 FFmpeg 到 output/Stellar_Portable。仅同步应用可省略 --runtime。启动器源码为 scripts/Launcher.cs，用系统 .NET Framework csc 编译为 winexe。便携目录仅供本地使用，第三方组件保留各自许可，未制作或上传公共发行包。
