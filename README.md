# video-editing

独立的视频素材分析与精华剪辑工具。原片、缓存、转写、导出视频存放在仓库外，不提交媒体、密钥或日志。

## 环境

Python 3.10+，`pip install -r requirements.txt`。FFmpeg 由 imageio-ffmpeg 提供。

## 当前项目

主题：GPT-5 + ScriptHookV，AI 有肉体陪玩｜11月4日。

原片：`E:\video\2026-11-04 15-38-46.mp4`，约 1:55:30，3840×1080 / 30 fps。

工作及输出目录：`E:\video\edits\2026-11-04-ai-companion`。

```powershell
python tools.py sheets 'E:\video\2026-11-04 15-38-46.mp4' 'E:\video\edits\2026-11-04-ai-companion\work\sheets'
python tools.py transcribe 'E:\video\2026-11-04 15-38-46.mp4' 'E:\video\edits\2026-11-04-ai-companion\work' --model small
```

画面索引用于人工筛选；转写需核对，不把语音识别结果当作事实。精华剪辑目标小于 15 分钟，保留原声和完整互动语境。
