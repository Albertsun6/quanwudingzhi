/**
 * 长尾词推广 · 全栈流水线
 *
 * 30 agent / 5 阶段 / ~25-35 分钟 / ~70-80 万 tokens
 *
 * 阶段：
 *   1. 调研  — 5 并发（抖音/小红书/视频号/快手/通用 SEO），每平台 30+ 真实长尾词
 *   2. 分析  — 综合打分，每平台 TOP 8
 *   3. 报告  — 写 02_推广策略报告.md
 *   4. 内容  — 20 并发：4 平台 × 各 TOP5 关键词 = 20 个发布包
 *   5. 汇总  — 00_总目录与使用说明.md + 目录树
 *
 * 启动：Workflow({scriptPath: ".claude/skills/长尾词推广/scripts/full-pipeline.js"})
 * 恢复（断网后）：加 resumeFromRunId: "<prior_run_id>"，已完成 agent 走缓存秒过
 *
 * 业务上下文：与 ../business-context.md 同步。改业务画像后，记得同步 BUSINESS_CONTEXT 常量。
 */

export const meta = {
  name: 'longtail-promo-fullstack',
  description: '全屋定制（广深惠）长尾词推广全流程：4平台调研→打分筛选→策略报告→20份发布包',
  phases: [
    { title: '关键词调研', detail: '5 并发 agent 调研抖音/小红书/视频号/快手/通用 SEO' },
    { title: '关键词分析', detail: '综合打分，每平台筛 TOP 8' },
    { title: '策略报告', detail: '生成 02_推广策略报告.md' },
    { title: '内容生成', detail: '20 并发：4 平台 × 各 TOP5 关键词的发布包' },
    { title: '汇总打包', detail: '生成总目录说明 + 目录树' },
  ],
}

const WORKDIR = '/Users/yongqian/Desktop/长尾关键词推广'

// 与 ../business-context.md 内容保持一致
const BUSINESS_CONTEXT = `
业务背景：
- 行业：全屋定制（衣柜、橱柜、护墙板、榻榻米、电视柜、书柜等）
- 服务城市：广州、深圳、惠州（粤港澳大湾区）
- 核心卖点：
  ① 价格透明 / 性价比：明码标价、按延米或投影面积计算、不增项、报价当场出
  ② 板材环保：使用爱格 EGGER、克诺斯邦 KRONOSPAN 等进口板材，ENF / F4 级，提供检测报告
  ③ 工厂直营 / 自有产线：无中间商加价、工厂可参观、交期可保障
- 目标客户：广深惠新房业主（毛坯+二手房翻新）、对性价比敏感但又在意板材健康的中产、25-45 岁
- 推广平台：抖音、小红书、视频号、快手
`

const KEYWORD_SCHEMA = {
  type: 'object',
  required: ['platform', 'keywords'],
  properties: {
    platform: { type: 'string' },
    keywords: {
      type: 'array', minItems: 30,
      items: {
        type: 'object',
        required: ['keyword','category','intent','estimated_search_volume','competition','rationale','source_hint'],
        properties: {
          keyword: { type: 'string' },
          category: { type: 'string', enum: ['价格预算型','板材材质型','工厂直营型','风格设计型','地域型','避坑对比型','户型场景型','其他'] },
          intent: { type: 'string', enum: ['信息型','比价型','决策型','本地服务型','避坑型','展示型'] },
          estimated_search_volume: { type: 'string', enum: ['极低','低','中','高','极高'] },
          competition: { type: 'string', enum: ['低','中','高'] },
          rationale: { type: 'string' },
          source_hint: { type: 'string' },
        },
      },
    },
  },
}

const KW_ITEM = {
  type: 'object',
  required: ['keyword','score','reason','category','intent'],
  properties: {
    keyword: {type:'string'}, score: {type:'number'}, reason:{type:'string'},
    category:{type:'string'}, intent:{type:'string'},
  },
}

const ANALYSIS_SCHEMA = {
  type: 'object',
  required: ['platform_top_keywords','cross_platform_insights'],
  properties: {
    platform_top_keywords: {
      type: 'object',
      required: ['douyin','xiaohongshu','weixin_channel','kuaishou'],
      properties: {
        douyin:        { type:'array', minItems:5, items: KW_ITEM },
        xiaohongshu:   { type:'array', minItems:5, items: KW_ITEM },
        weixin_channel:{ type:'array', minItems:5, items: KW_ITEM },
        kuaishou:      { type:'array', minItems:5, items: KW_ITEM },
      },
    },
    cross_platform_insights: { type: 'string' },
  },
}

// ========== Phase 1 ==========
phase('关键词调研')

const PLATFORMS = [
  { key:'douyin',     name:'抖音',     focus:'抖音搜索的全屋定制相关长尾词。关注：搜索下拉、视频标题高频词、热门话题（#全屋定制 #装修避坑 #全屋定制多少钱 #广州全屋定制 等）、爆款博主用词。视频 30-90 秒，钩子最重要。' },
  { key:'xiaohongshu',name:'小红书',   focus:'小红书搜索的全屋定制长尾词。关注：搜索下拉、爆款笔记标题、热门 tag、风格词（侘寂/奶油/法式/日式）、面积词（80平/100平/120平/loft）。' },
  { key:'weixin',     name:'视频号',   focus:'视频号的全屋定制长尾词。客群 35-50 岁家庭决策者，关注：板材健康、售后保障、品牌信任、本地服务、装修日记。文案稳重不浮夸。' },
  { key:'kuaishou',   name:'快手',     focus:'快手的全屋定制长尾词。下沉市场+本地化强，关注：便宜全屋定制、本地工厂、老板亲自出镜、性价比对比、装修翻车救援。' },
  { key:'general',    name:'通用渠道', focus:'通用 SEO 渠道：百度指数、5118、站长之家、爱站、知乎搜索、行业站（齐家网、土巴兔、好好住、住小帮）的全屋定制热搜词、相关推荐词、问答长尾。给出真实可验证的数据来源。' },
]

const discoveryResults = await parallel(PLATFORMS.map(p => () => agent(
  `你是中文 SEO / 短视频选词专家。任务：为「全屋定制」行业在 ${p.name} 渠道挖掘长尾关键词。

${BUSINESS_CONTEXT}

平台聚焦：${p.focus}

操作要求：
1. 先用 ToolSearch 加载 WebSearch 和 WebFetch（query 形如 "select:WebSearch,WebFetch"）。
2. 做真实网络调研，不要凭空编造。至少跑 6-10 次搜索（"全屋定制 长尾关键词 ${p.name}"/"全屋定制 5118"/"全屋定制 百度指数"/"广州 全屋定制"/"爱格板 全屋定制" 等）。
3. 优先收集真实出现过的关键词（视频标题、笔记标题、搜索下拉、行业报告里），来源写到 source_hint 字段。
4. 必须覆盖 8 大类型每类至少 4 条。
5. 至少返回 30 条（schema 强制）。

按 schema 返回 JSON。`,
  { label: `调研:${p.name}`, schema: KEYWORD_SCHEMA, phase: '关键词调研' }
)))

const validResults = discoveryResults.filter(Boolean)
const totalKw = validResults.reduce((s, r) => s + (r.keywords?.length || 0), 0)
log(`Phase 1: 5 平台调研到 ${totalKw} 条长尾词`)

await agent(
  `把以下原始调研数据按平台分文件写入 ${WORKDIR}/01_关键词调研原始数据/。

${JSON.stringify(validResults, null, 2)}

步骤：
1. mkdir -p "${WORKDIR}/01_关键词调研原始数据"
2. 按 platform 字段映射文件名：抖音→douyin_keywords.json / 小红书→xiaohongshu_keywords.json / 视频号→weixin_keywords.json / 快手→kuaishou_keywords.json / 通用渠道→general_keywords.json
3. 同时写 _all.json 汇总。
4. 完成回复 "raw-saved"。`,
  { label: '保存:原始数据', phase: '关键词调研' }
)

// ========== Phase 2 ==========
phase('关键词分析')

const analysis = await agent(
  `你是中文短视频投放与 SEO 分析专家。

${BUSINESS_CONTEXT}

5 渠道原始关键词调研数据：
${JSON.stringify(validResults, null, 2)}

任务：
1. 汇总去重（语义相近合并，保留来源标记）。
2. 按 4 个发布平台分别评分，每平台选 TOP 8。
3. 评分维度（0-100）：搜索量(30%) + 竞争度反向(20%) + 商业转化意图(25%) + 平台契合度(15%) + 卖点契合度(10%)
4. 每平台 TOP 8 至少包含：1 条地域词、1 条价格词、1 条板材词、1 条避坑/对比词。
5. 写「跨平台洞察」300-500 字：用户决策路径、4 平台差异、本地化打法核心抓手、爆款公式建议。

按 ANALYSIS_SCHEMA 返回。`,
  { label: '分析:综合打分', schema: ANALYSIS_SCHEMA, phase: '关键词分析' }
)

if (!analysis?.platform_top_keywords) {
  log('警告：分析阶段无效结果，终止')
  return { error: 'analysis-failed' }
}

const topByPlatform = analysis.platform_top_keywords
log(`Phase 2: 抖音 ${topByPlatform.douyin?.length||0} / 小红书 ${topByPlatform.xiaohongshu?.length||0} / 视频号 ${topByPlatform.weixin_channel?.length||0} / 快手 ${topByPlatform.kuaishou?.length||0}`)

await agent(
  `把分析结果写入 ${WORKDIR}/01_关键词调研原始数据/_analysis.json：
${JSON.stringify(analysis, null, 2)}
写完回复 "analysis-saved"。`,
  { label: '保存:分析结果', phase: '关键词分析' }
)

// ========== Phase 3 ==========
phase('策略报告')

await agent(
  `你是中文短视频投放策略专家。写一份「全屋定制长尾关键词推广策略报告」到 ${WORKDIR}/02_推广策略报告.md。

${BUSINESS_CONTEXT}

原始数据：${JSON.stringify(validResults, null, 2)}

分析结果：${JSON.stringify(analysis, null, 2)}

章节结构：
- # 一、执行摘要（3-5 句话）
- # 二、市场与平台分析（行业搜索特征 / 4 平台调性差异表 / 用户决策路径）
- # 三、关键词矩阵（按平台 4 个子章节，每个一张 Markdown 表）
- # 四、关键词分级策略（核心/引流/长尾/防御）
- # 五、内容公式建议（每个平台 1-2 套爆款公式）
- # 六、本地化打法（广州/深圳/惠州 分别怎么做，各 ≥200 字）
- # 七、30 天发布节奏与跨平台联动
- # 八、ROI 与避坑提示
- # 附录 A：完整 TOP 32 关键词清单
- # 附录 B：跨平台洞察

要求：表格用 Markdown，结构清晰、有数据、可执行。不要 emoji。3000-5000 字。完成回复 "report-done"。`,
  { label: '撰写:策略报告', phase: '策略报告' }
)

// ========== Phase 4 ==========
phase('内容生成')

const platformMap = {
  douyin:        { name:'抖音',   dir:'抖音' },
  xiaohongshu:   { name:'小红书', dir:'小红书' },
  weixin_channel:{ name:'视频号', dir:'视频号' },
  kuaishou:      { name:'快手',   dir:'快手' },
}

const safeSlug = (s) => s.replace(/[\\/:*?"<>|\s\n\r\t]+/g, '_').replace(/_+/g, '_').slice(0, 40)

const contentTasks = []
for (const [pkey, pmeta] of Object.entries(platformMap)) {
  for (const kw of (topByPlatform[pkey] || []).slice(0, 5)) {
    contentTasks.push({ platformKey: pkey, platformName: pmeta.name, platformDir: pmeta.dir, ...kw })
  }
}

log(`Phase 4: 生成 ${contentTasks.length} 个发布包`)

await parallel(contentTasks.map(t => () => agent(
  `你是中文短视频/小红书爆款内容创作者。为「全屋定制」品牌产出一份发布包。

${BUSINESS_CONTEXT}

【目标平台】${t.platformName}
【关键词】「${t.keyword}」（类别 ${t.category} / 意图 ${t.intent} / 综合分 ${t.score}）
【选词理由】${t.reason}

任务：把发布包写入 ${WORKDIR}/03_发布包/${t.platformDir}/${safeSlug(t.keyword)}/

先 mkdir -p。然后用 Write 写以下文件：

${t.platformName === '小红书' ? `
### 1) 标题与正文.md
- 5 个候选标题（≤20 字，小红书算法偏好数字+悬念+利益点）
- 正文 300-500 字：钩子段→痛点段→真实案例数据段→卖点段（自然带 2 个）→互动 CTA
- 15-20 个 hashtag 大中小词混合

### 2) 9宫格图文prompt.md
- 封面 1 + 内页 8 的设计 brief：每张写明构图、文字版面、风格（侘寂/奶油/原木）、色调、AI 绘图 prompt（中英文）
- 封面文字 5-9 字强钩子

### 3) 发布配置.md
- 最佳发布时间（小红书周二/周四/周日 20:30-22:00）
- 笔记类型（攻略/避坑/案例/对比）
- 第一条置顶评论建议
- 关键词布点（标题/前 2 行/hashtag）
` : `
### 1) 标题与文案.md
- 5 个候选标题（${t.platformName === '抖音' ? '冲突感' : t.platformName === '视频号' ? '稳重' : '接地气'}）
- 视频描述 120-300 字
- 8-12 个话题标签

### 2) 口播脚本.md  60 秒带时间轴：
  0:00-0:03 钩子｜0:03-0:15 痛点｜0:15-0:35 卖点+案例（自然带 2 个：价格透明/爱格克诺斯邦/工厂直营）｜0:35-0:50 对比/避坑/数据｜0:50-0:60 CTA
  每段标语气、停顿、强调词

### 3) 分镜表.md  表格 8-12 行：时间｜画面｜口播文字｜字幕大字｜BGM｜转场

### 4) 封面图prompt.md  5-9 字强钩子标题 + 中英文 AI 绘图 prompt

### 5) 发布配置.md
- 最佳发布时间
- ${t.platformName === '抖音' ? 'Dou+ 投放建议（人群定向/出价/时段）' : t.platformName === '视频号' ? '朋友圈引流+搜一搜玩法' : '本地推广+老铁互动玩法'}
- 置顶评论
- 关键词布点
`}

写作要求：
- 自然融入关键词「${t.keyword}」，不堆砌不硬广。
- 卖点至少自然带出 2 个（价格透明 / 爱格克诺斯邦 / 工厂直营）。
- 城市用「广州/深圳/惠州」三选一最贴合该词的。
- 平台调性：${t.platformName === '抖音' ? '强钩子+冲突感+快节奏' : t.platformName === '小红书' ? '干货+真诚+精致' : t.platformName === '视频号' ? '稳重+信任+专业' : '亲和+老板出镜+性价比'}
- 不用 emoji。
- 不出现极限词（最/第一/绝对/百分百/100%/唯一）。

完成只回复 "ok"。`,
  { label: `${t.platformName}/${t.keyword.slice(0,14)}`, phase: '内容生成' }
)))

log(`Phase 4: 完成 ${contentTasks.length} 个发布包`)

// ========== Phase 5 ==========
phase('汇总打包')

await agent(
  `汇总最终产出：
1. 用 Write 在 ${WORKDIR}/00_总目录与使用说明.md 写：
   - 项目概述（一段话讲清楚做了什么）
   - 目录结构表
   - 使用流程 5 步
   - 跨平台联动链路（小红书种草→抖音搜索→视频号信任→私域转化）
   - 后续行动 Checklist
2. 跑 find "${WORKDIR}" -type f | sort 打印目录树
3. 回复 "all-done"`,
  { label: '总目录+目录树', phase: '汇总打包' }
)

return {
  workdir: WORKDIR,
  original_keywords: totalKw,
  content_packages: contentTasks.length,
  platforms: Object.values(platformMap).map(p => p.name),
  cities: ['广州','深圳','惠州'],
}
