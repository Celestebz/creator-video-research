# 分析文件格式与判断规则

单视频 analysis.json：

```json
{
  "video_id":"视频ID",
  "reviewed_at":"2026-12-12",
  "transcript_reviewed":true,
  "visual_reviewed":true,
  "coverage":"字幕全文；画面02:10–03:30及11:00–12:00，非全片观看",
  "summary":"基于已读内容的中文摘要",
  "evidence":[
    {"id":"e1","start_s":130,"end_s":150,"kind":"visual","claim":"实际观察到的具体事实","source":"frames/130.jpg"},
    {"id":"e2","start_s":660,"end_s":690,"kind":"transcript","claim":"作者表示已有设备，不是观察者推断","source":"transcript.json"}
  ],
  "equipment":[{"brand":"品牌","model":"型号或未知","ownership":"本人/借用/嘉宾/未知","operator":"本人/他人/未知","evidence_ids":["e1"]}],
  "limitations":["无法确认完整型号"]
}
```

kind 可为 transcript、visual、description、user_summary。用户提供摘要可以保存，但要明确非独立核实。claim 写简要转述，不复制大段受版权保护字幕。时间只从字幕或实际播放器取得，不编造。

频道 report.json：

```json
{
  "as_of":"2026-12-12",
  "scope":"近期及历史相关视频抽样，非全量；指标采集日期另列",
  "profile":"以视频事实描述频道的项目、作业规模及讲解方式",
  "findings":[{"text":"结论","evidence_refs":["视频ID:e1"]}],
  "matches":[{"sku":"TRS-1011","decision":"条件推荐","reason":"能力、需求与已有设备一起判断","evidence_refs":["视频ID:e1"],"questions":["是否需要较小机型"],"bundle":"可选组合或无"}],
  "metrics":[{"name":"指标名","value":"值或未知","source":"来源URL/用户提供文件","as_of":"日期","method":"样本与口径"}],
  "cooperation":[{"fact":"具体交付/沟通事实","source":"原记录地址","as_of":"日期"}],
  "open_questions":["目前没有确认的问题"]
}
```

设备操作能力、产品新增需求、内容表现、受众人口属性和合作配合度分别判断。已拥有高级设备既证明经验，也可能降低新增设备需求。看到买机器、卖原木、嘉宾发言，不等于亲自完整实操。品牌推广链接不是独立评测；合作过不等于高配合度；观看人群的兴趣方向不等于已证实人口画像。

每条findings和matches至少有一个有效证据引用；如果只是待核机会，decision写待确认并引用其相邻事实。组合推荐需逐个SKU有项目依据，不为凑2–3款强行添加。报告保留不推荐原因和需求缺口。

知识库结构：knowledge/index.json → youtube/频道键/channel.json、catalog.json、report.json、report.md、report.html → videos/视频ID/metadata.json、字幕原文件、transcript.json、media、frames、analysis.json。频道键是本地稳定目录，不根据名称自动重命名；channel_id可补充到channel.json。
