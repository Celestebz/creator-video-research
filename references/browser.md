# ego / Windows

先运行本机 `ego-browser skill` 并遵循其最新API。不要套用原抖音skill的useOrCreateTaskSpace等旧接口。

doctor 会寻找 PATH 及 Program Files/Citro Labs/ego lite/Application 下的CLI。当前会话可使用完整路径，不改系统PATH。

为每次频道研究建一个配置文件，绝对路径、UTF-8：

```json
{"space_name":"creator-research-HANDLE-YYYYMMDD","url":"https://www.youtube.com/@HANDLE/videos","output":"/path/to/creator-video-research/knowledge/youtube/HANDLE/browser-videos.json","max_scrolls":8}
```

在当前会话新建的round.mjs内写：

```js
globalThis.CREATOR_CONFIG = 'D:/absolute/config.json';
await import('file:////path/to/creator-video-research/scripts/ego_collect.mjs');
```

用指南规定的 `ego-browser nodejs -e "await import('file:///D:/absolute/round.mjs')"` 执行。脚本使用一个space和p1，提取当前页面的公开视频卡片；DOM随站点变化可能失效。列表无数据、登录墙或验证码时查看snapshot，在同一个space恢复或handOff，不自动重试刷页面。脚本只枚举当前videos标签，Shorts/直播需分别观察并记录，不把有限列表称为全量。

采集完成后：`python scripts/research.py import-catalog --channel 档案目录 --file browser-videos.json`。

视频页：先snapshot，根据实际UI找“显示转录稿”入口，读取带时间点的全文。必要时通过播放器控件定位时间并截图；不得把缩略图当成实操截图。可用page.evaluate操作已观察到的HTML video.currentTime并等待seeked/当前时间达标，截图后人工核实时间和画面。

每条素材的文件、页面时间与视频ID必须一起保存。页面获取失败时保留错误信息，继续不依赖该视频的研究，报告中列出缺口。
