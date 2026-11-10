# 2026-11-10 港口踩点（GTA5 剧情模式 + AI 陪玩）

素材：`C:\Users\Administrator\Videos\2026-11-10 19-52-30.mp4`（39:21）与 `20-36-09.mp4`（25:18），1704×960/30fps 单屏，自带中文字幕与右上角 AI 陪玩角标。另有 14 秒录制工具启动片段未采用。

成片：`E:\video\edits\2026-11-10-ai-companion\2026-11-10-port-scout.mp4`，308 秒，7 章节。

内容：Trevor「Scouting the Port」码头侦查任务（搬运集装箱、混上吊机、拍照货船、撤离定计）+ 第二段素材的作战会议（A 货船 / B 离岸方案板）与给 Michael 打电话（飞行课伏笔）。

选取依据 `work/t1`、`work/t2` 转写与 `work/sheets*` 画面索引：保留任务前因后果的对白段，砍掉纯操作等待与片尾挂机/查网页段。AI 陪玩的中文语音散落在各段对话间隙，随片段保留。

`render.py` 本次扩展：片段可带独立 `source`/`source_duration`（多源混剪），`frame: "scale"` 用于单屏素材（默认 `crop_left` 保持双屏旧行为），片头主副标题走 `intro_title`/`intro_sub`。
