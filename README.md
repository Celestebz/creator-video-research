# creator-video-research｜红人视频与频道研究

让 Agent 结合多个 YouTube 视频，研究创作者的真实项目、设备使用及内容能力，用于竞品案例核实、品牌合作和单品/组合产品匹配。支持不同品牌，不附带默认品牌 SKU。

## 使用

将仓库下载到 Agent 的技能目录，或让 Agent 先阅读 `SKILL.md`：

```text
使用 creator-video-research 分析这个频道：<频道链接>。
结合相关视频判断是否适合我的产品，列出推荐理由、时间点链接和需要确认的项目条件。
```

Python 辅助工具需要 Python 3.10+：

```text
python -m pip install -r requirements.txt
python scripts/research.py doctor
python scripts/research.py init --url <频道链接> --name <名称>
```

浏览器、模型和音频转录工具由 Agent 环境提供；本包不捆绑这些能力。使用 ego-browser 时先读取其当前版本指南；本地视频抽帧可用 ffmpeg/imageio-ffmpeg。

默认输出直接回复和本地 JSON 知识库；只有明确要求时才导出文件。`render` 现有命令会同时生成 Markdown 和 HTML。

## 两个独立技能

- [video-analyst](https://github.com/Celestebz/video-analyst)：分析指定视频的内容、观点和演示。
- 本仓库：跨视频研究整个频道和创作者，不默认下载或观看所有历史作品。

`knowledge/`、虚拟环境、下载媒体和环境凭据不上传。需要复用已有研究时在本地配置知识库。当前只支持 YouTube；字幕读取与关键片段观察不等于完整观看全部视频。
