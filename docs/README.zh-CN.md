# YouTube Reporter

<p align="center">
  <a href="../README.md">한국어</a> |
  <a href="README.en.md">English</a> |
  <b>简体中文</b>
</p>

**YouTube Reporter 可以把 YouTube 链接转换成带来源依据、可被 Agent 读取和复用的报告。**  
默认使用轻量的 transcript-first 流程；当用户需要截图、幻灯片、代码、图表、UI demo 或视觉证据时，再升级到 sparse visual capture，只截取关键画面并和时间戳段落连接起来。

- 保存 YouTube metadata、手动/自动字幕和带时间戳的 transcript。
- 将 transcript 切成带 evidence span 的 section。
- light mode 默认不下载完整视频。
- visual mode 只截取高价值关键帧。
- 生成 `capture_plan.json`，方便 Agent 后续按需补抓截图。
- 预留 Google Drive `drive_assets` 映射，适合构建视频知识库。

## 快速安装

把下面这段提示词复制给 Codex、Claude Code、Antigravity 或其他编码 Agent：

```text
请查看这个 GitHub 仓库并安装 YouTube Reporter agent skill:
https://github.com/Oscar-V4/youtube-reporter-skill

请检测你当前运行的 agent 环境。
- 如果是 Codex，请安装到 ~/.codex/skills/youtube-reporter。
- 如果是 Claude Code，请安装到 ~/.claude/skills/youtube-reporter。
- 如果是其他 agent，请确认它是否支持基于 SKILL.md 的 skill 文件夹，并安装到最接近的用户级 skill 目录。
- 如果有内置 skill installer，请优先使用；否则 clone 这个 repo，并把 skills/youtube-reporter 复制到用户 skill 目录。

安装后，请阅读 skills/youtube-reporter/SKILL.md 和 README.md，然后告诉我：
1. 什么时候应该使用 $youtube-reporter
2. light mode 和 visual mode 的区别
3. 三个适合第一次测试的提示词
```

Codex 直接安装：

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo Oscar-V4/youtube-reporter-skill \
  --path skills/youtube-reporter
```

或者 clone 仓库后运行：

```bash
./install.sh --target codex
```

安装后重启你的 Agent 应用，然后用 `$youtube-reporter` 调用。

## 运行依赖

| 功能 | 依赖 |
|---|---|
| 基础 transcript-first 提取 | Python 3.10+、网络连接、`yt-dlp` Python package |
| 关键帧截图 visual mode | 基础依赖 + `ffmpeg` |
| Google Drive 存储 | Google Drive API/OAuth 或 Drive connector |
| 没有字幕的视频 | OpenAI transcription API、Whisper 或其他 ASR 工具 |
| 截图 OCR/vision 分析 | OpenAI vision 等支持视觉的模型 |

本地环境示例：

```bash
cd skills/youtube-reporter
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
```

macOS 上使用 visual mode：

```bash
brew install ffmpeg
```

## 什么时候使用

| 场景 | 可以这样说 |
|---|---|
| 快速理解 YouTube 视频 | `$youtube-reporter 总结这个视频里我需要知道的内容，并附上时间戳依据: <URL>` |
| 准备课程或会议 | `$youtube-reporter 从这个 orientation 视频里提取所有提交物、准备事项、截止时间和 checklist: <URL>` |
| 生成 Agent 可读报告 | `$youtube-reporter 把这节课转换成带 evidence span 的 source-grounded report。` |
| 画面内容很重要 | `$youtube-reporter 这个视频依赖幻灯片和图表。请用 visual mode 提取关键帧: <URL>` |
| 先轻量归档 | `$youtube-reporter 先轻量提取，并留下后续可能需要截图的 capture plan。` |
| 需要 Drive-backed vault | `$youtube-reporter 生成适合保存到 Google Drive 的 transcript、frames 和 digest manifest。` |

## 输出形式

Extractor 会为每个视频创建一个文件夹：

```text
<output-dir>/<video_id>-<title>/
├── manifest.json
├── metadata.json
├── transcript.json
├── transcript.vtt
├── sections_draft.json
├── capture_plan.json
├── digest_skeleton.md
├── frames/              # visual mode only
└── frame_index.json     # visual mode only
```

Agent 通常会把这个 evidence pack 转成：

- **Goal Answer**：直接回答用户目标
- **Timestamped Checklist**：任务、提交物、准备事项、截止时间
- **Evidence Notes**：每个具体条目的 transcript 时间戳依据
- **Unknowns / Verify**：字幕错误或需要确认的政策细节
- **Visual Evidence**：visual mode 中实际检查的截图和路径
- **Next Capture Plan**：后续值得补抓截图的时间戳

## 兼容性

这个仓库按 `SKILL.md` agent skill 结构打包。Codex 和 Claude Code 这类支持用户 skill 目录的 Agent 可以直接安装；其他 Agent 也可以通过读取 `skills/youtube-reporter/SKILL.md` 使用同一套指令，但自动发现规则会因产品而异。

## 安全边界

YouTube Reporter 默认使用公开或用户可访问视频的 metadata 和字幕。不要在没有确认存储位置和共享策略的情况下，把私人或有版权风险的材料上传到共享存储。非官方字幕提取可能会受到 YouTube 变更影响，因此输出应保留 transcript source 和不确定性。
