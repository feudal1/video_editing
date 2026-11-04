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
python ocr_subtitles.py 'E:\video\2026-11-04 15-38-46.mp4' 'E:\video\edits\2026-11-04-ai-companion\work\ocr' --step 5
```

画面索引用于人工筛选；转写需核对，不把语音识别结果当作事实。精华剪辑目标小于 15 分钟，保留原声和完整互动语境。

## 导出

剪辑清单 JSON 包含 `title`、`source`、`source_duration`、`output` 和 `segments`。每个片段包含以秒计的 `start`、`end` 和 `chapter`，数组顺序即成片顺序，可先放精彩预告再回到时间线。

```powershell
python render.py projects/2026-11-04-ai-companion.json --check
python render.py projects/2026-11-04-ai-companion.json
python verify.py projects/2026-11-04-ai-companion.json
# 无 NVIDIA 显卡时使用 --encoder cpu
```

当前导出构图专用于这段双屏素材：裁取左侧 1920×1080 游戏画面，保留原声与已有中文字幕，烧录主题、片段标题，附 MP4 章节。片段切换有极短音频淡入淡出，画面直接切换；不添加背景音乐压住对白。

字幕 OCR 只识别左屏下方黄色文字。它用关键帧及固定间隔采样辅助人工选片，可能漏掉短字幕，时间为近似位置，不能代替逐帧字幕制作。`--start` / `--duration` 支持分段分析。语音转写支持 `--device cuda` 和本地模型目录；首次下载模型需网络，CUDA 运行库需可用。
