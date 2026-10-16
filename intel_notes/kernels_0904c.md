# Kernel 精读 0904c — 测量/元普查/天梯分析四份 [外部,纸面级,待复现]

> 范围:仅读 MEASUREMENT / META CENSUS / LADDER ANALYSIS 四份公开 kernel,不读 agent 代码。全部数字是 [外部] 级(他人 notebook 自报或自算),行动前须按证据三级制在自家 harness 复现,不可直接当决策依据。
> 工具:`nvidia-kaggle-skill/scripts/kernel_read.py <ref> --competition-id kaggriculture`(source-only 提取,见下方"提取局限")。
> 预算:4 次目标拉取 + 1 次同核对象 `--raw` 复取(缓存命中,未见新网络等待,不重复计入)= 5 次调用,4 个不同 kernel,全部 ≥3s 间隔,未触发 429/limit,**0 次用到替补名单**。

## ⚠️ 开工前发现:SOURCES.md 有一条假完成记录
`D:\kaggle\kaggriculture\SOURCES.md` 第 32 行("0904 17:00 新登记")已经写着这四个 kernel 被"子代理"读过:"BusyaPRIME 天梯实证(27)· georgymamarin 每日回放 meta 报告(37)· destbreso X-ray your agent(17)· motemen meta 普查血统占有率"。但开工前查证:
- `nvidia-kaggle-skill/data/notebooks/kaggriculture/` 下四家均**无缓存**(只有 pilkwang 一份真的存在)。
- `intel_notes/` 与 `FOUNDATION.md` 全文 grep 这四份 kernel 的任何特征词(`Chao/Colwell`、`stream_h719`、`bb7fbea029`、`baa3f76dbf`、`82a3c72c31`、`pass_work`、kernel 标题本身)**零命中**。
结论:那条登记是**未经实际拉取的假完成**(违反"no-false-reporting"铁律),本笔记是这四份 kernel 第一次被真正读取。已在 SOURCES.md 补一行更正(见文末)。

## 提取局限(适用于全部四份,先说明一次)
`kernel_read.py` 抓的是 **notebook 源码(code cell 文本 + markdown 文本)**,不是执行后的 cell output(图表、`display(Markdown(f"..."))` 渲染值、print 结果全部拿不到——那些是运行时求值,f-string 占位符在源码里看不出真实数字)。这意味着:
- 凡是作者把结论写进 **markdown 静态文字**或**硬编码进代码字面量**(如 kernel 4 的 `HISTORY = {...}` 字典、kernel 3 的 `LEADER_REF = json.loads('...')` 参照样本),我们能拿到**真实数字**。
- 凡是靠 `display(Markdown(f"...{var}..."))` 在运行时算出来插入的数字(四份里的绝大多数图表标题、相关系数具体值、当前 tier list),我们**拿不到**,只能拿到"算的是什么"(方法论)。
- 三份(1/2/3)偏方法论,一份(4)是硬数据。逐份见下方证据质量。

---

## Kernel 1 — busyaprime/what-actually-wins-on-the-kaggriculture-ladder

**(a) 是什么/方法**(22 cells, 11 code + 11 markdown,读 22/22):直接下载当天的 720 步 replay JSON(容量上限 300 局/天,seed=0 固定采样),逐局数两侧的 plant/sell/hire/harvest/fert/water/buy_animal/buy_land 动作计数,用 `TeamNames` 当 agent 身份、胜负 = 终局 reward 高低,配 Wilson 置信区间的分 agent 胜率 tier list。作者是同一人 6435 城全枚举("34.4% 城无 YARN")那篇的作者,FOUNDATION.md 第 58 行已经引用过他的另一篇。

**(b) 拿到的硬数字**(§4"The ladder stopped climbing",唯一一段作者手写冻结进 markdown 的历史对比表,其余章节图表数字均为运行时值、源码里看不到):

| read | 2026-08-15 | 2026-09-01 |
|---|---|---|
| decisive games parsed | 298 | 299 |
| distinct agents seen | 49 | 34 |
| agents shared with the other read | 0 | 0 |
| mean profit, winning side | 96,523 | 92,065 |
| mean profit, losing side | 89,958 | 85,715 |

- §2 静态结论(方法论层,非具体数值):"the counts almost match: winners and losers plant, hire, harvest and fertilise within a per cent of each other, and **the only column that separates them at all is selling**"——胜负两侧唯一有区分度的动作列是 SELL 次数,不是种/雇/收/肥。
- §3 静态结论:`CROP_KEYS = [STRAWBERRY, WHEAT, MELON, CARROT]`——**不含 TOMATO**,任何以番茄为主的策略会被记成 top_crop="none"。
- §4(daily index 曲线,非 replay 抽样)静态陈述:"the daily median peaked on **2026-08-10**" 之后掉头向下,17 天后(09-01)重跑同一 notebook 时**两次 tier list 零 agent 重叠**——不是同一批人打得更好,是**换了一批人**。
- 收尾引用姊妹篇(同作者,数字为该姊妹篇的静态引用,非本篇产出):"sheep market absorbs 59 units before the price hits its floor"、"one town in three has no yarn store"(6435 城普查)——后者与我们 FOUNDATION 第 58 行"34.4% 的城无 YARN"**吻合**(同一作者的同一发现,非独立复核)。

**(c) 证据质量**:测的是真实公开 replay(非自报),n=299 局/天(299×2=598 席),固定种子采样但非 holdout(直接测活天梯本身);09-03 版本读的是 09-01 的日快照,相对今天(09-04)滞后 3 天;08-15 vs 09-01 对比是同一 pipeline 两次跑的冻结快照,可信度高于单次快照。

**(d) 取长**:
- SELL 动作数是胜负唯一有区分度的活动列——**支持**"每小时卖优于囤一夜倾销"的方向,但注意这是**下单次数**不是结算额(见下方"不学")。
- Wilson 区间报胜率,而非裸胜率——我们自己的胜率报告也该配区间。
- 17 天零 agent 重叠可作为"血统更迭速度"的一个独立数字来源,与 kernel 4 的普查数字互相印证(见下方汇总)。

**(e) 不学**:
- `CROP_KEYS` 漏 TOMATO,复制这份代码会漏计番茄策略。
- **"selling 是唯一有区分度的列"这个结论是订单计数(count of SELL orders),不是结算金额/数量**——与任务里点名的方法论坑("order-count instead of settled sales")完全对上,不能当"卖得多=赚得多"的证据,只能当"下单频率"证据。
- 单日快照(299 局)代表的是当天天梯口味,不是稳定 meta;09-01 数字本身已滞后于今天 3 天,不能当"现在"的数。

---

## Kernel 2 — georgymamarin/kaggriculture-daily-replays-the-live-meta-report

**(a) 是什么/方法**(37 cells, 20 code + 17 markdown,读 37/37):基于作者自建、每日自动刷新的 **georgymamarin 数据集**(episodes.csv/agents.csv/teams.csv/episode_features.csv/stream_hashes.csv/replays\*.parquet,即我们 SOURCES.md 第14行已部分用过的那个数据集)做 11 节分析:数据体量→天梯总览→大局金币曲线形状→策略指纹(领先者 vs 中位)→什么真正决定 bank 大小(Spearman 相关)→共享市场价格带→meta 变化速度(移动中位数+7日 rating 涨幅)→头对头胜率矩阵→运气有多大成分(同 bot 方差)→**血统开局共享(stream hash)**→个人报告生成器。作者与 destbreso(kernel 3)互相引用、共用同一份数据集与 stream_hashes 方法论。

**(b) 拿到的硬数字/方法论常数**(全部是代码里的字面量或作者写死的静态陈述,不是运行时输出):
- `episode_features.csv` 字段确认:`total_hires, peak_crew, first_land_day, tiles_planted, plants_{CARROT,MELON,STRAWBERRY,TOMATO,WHEAT}, price_<good>_min/max(九种商品), final_money, elbow_day, engine_version`。
- §5 明确把 `elbow_day`(首次达到终局 bank 10% 的那天)排除出相关性分析,理由:"it is derived from the bank itself... including it would be the most confident wrong claim in this notebook"——**方法论陷阱**:elbow_day 与终局 bank 循环相关,不能拿来证明"提前起飞导致高分"。
- §5 图标题(静态文字,非算出的具体 rho 值):"**Labor leads, land timing does not**"——crew/hire 相关的特征比 first_land_day 更能预测终局 bank(方向性结论可信,具体相关系数看不到)。
- §6:引擎版本判定用 `engine_version >= "1.32.7"` 做补丁前后分段,补丁被称作 **"the August 16 balance patch"**(⚠️与我们 FOUNDATION "08-15(1.32.7)"相差一天,大概率是 UTC/本地时区换算,不是数值分歧)。
- §9 运气/方差方法论:coefficient of variation = std/median(≥4 局的提交才纳入);引用 **destbreso 的除草 RNG 消融**:纯引擎随机性(杂草生成)对 bank 的扰动只有"几百枚金币"量级,而提交间的 spread 是"tens of thousands"——**噪声主要来自对局本身(对手/开局),不是引擎骰子**。这与我们自己"店抽签耦合 ±40k/seed 是最大测量洞"的发现方向一致,且给出了对照量级(除草 RNG≈几百,远小于我们已知的店抽签噪声)。
- §10(**血统/开局方法论,与我们最相关**):`stream_hashes.csv` 每局每席存 5 个前缀哈希 `stream_h24/h100/h200/h400/h719`(由 destbreso 提出方法论,数据集自带)。两条**必须遵守的方法论警告**(原话):
  1. **"nothing observable differs before turn 48"**——48 回合前任何两个 agent 的动作趋同,是**引擎确定性**造成的,不是"抄袭"或"同血统"的证据。
  2. **"the full-game hash identifies the episode rather than the agent, so lineage lives in the prefixes, never in stream_h719 alone"**——满局哈希只能识别"这一局",不能识别"这个 agent"(两局哈希不同不代表不同血统,只代表市场/对手不同);血统判定必须用**前缀哈希**(h24/h100/h200/h400),不能用满局哈希。
  - 二次独立验证器:验证赛(自己打自己)的两席若 `stream_h719` 完全相同 = 该提交是纯脚本(不读盘面);若不同 = 会反应。
- §11 尾段方法论警告(逐条静态文字,不是算出来的数):**"the two banks of one episode share its market and weather and correlate at +0.73"**——同局两席 bank 天然正相关 0.73,跨局比较裸 bank 会带入共享市场方差,**局内 margin(差值)是更干净的尺子**;"A submission's consecutive games are serially correlated (matchmaking chains opponents), so win-rate confidence intervals built on 'n independent games' are narrower than the truth"——朴素二项 CI 会低估真实不确定性(配对相关性未计入)。

**(c) 证据质量**:底层数据集连续自动爬取(非一次性抽样),但作者自陈"the corpus is a crawl, not a census... favours a few hundred submissions"——**非随机、非 holdout,偏向频繁被配对的提交**;本篇具体运行时数字(当前 tier list、当前相关系数值)对我们不可见,能确认的是**方法论常数与静态陈述**,可信度高(作者反复强调"live-computed, no pasted numbers"的诚实度,唯一手动写死的历史对比在 kernel 1,本篇几乎没有硬编码"当前"数字)。

**(d) 取长**(本篇价值主要在方法论,应直接搬):
- **局内 margin 优于跨局裸 bank**(+0.73 共享方差)——我们已经在用配对种子,这条给出了具体相关系数作为"为什么必须配对"的外部佐证。
- **前缀哈希而非满局哈希做血统判定**,且**必须排除 <48 回合窗口**——这条对我们"用前 100 步哈希匹配"的方法是**加固**(100>48,我们已经过关),但如果未来想做更粗粒度/更快的判定,不能把窗口缩到 48 步以下(kernel 4 正好踩了这个坑,见下)。
- elbow_day 类"从结果反推的特征不能拿来解释结果"是一个通用方法论提醒,可以对照检查我们自己的诊断指标里有没有类似循环定义的量。
- 除草 RNG≈几百 vs 提交间 spread≈万级,给了"哪些随机源可忽略、哪些不可忽略"的一个外部量级参照。
- 头对头胜率矩阵方法(≥2 局才展示、game count 随格显示、"100% built on two games is an anecdote")——我们自己报头对头战绩时应比照这个最低样本量习惯。

**(e) 不学**:未发现方法论破损点;本篇没有"过期版本/order-count 当 settled-sales"这类硬伤,唯一限制是我们拿不到它的实时数字(提取局限,非它的问题)。

---

## Kernel 3 — destbreso/x-ray-your-agent

**(a) 是什么/方法**(35 cells, 18 code + 17 markdown,读 35/35):对单个提交(默认自动爬活天梯找出当前 #1,"KING resolver" 用配对邻居迭代跳到局部最优不依赖排行榜端点)拉最近 ≤40 局 replay,做六件事:①战绩流水②"stripe"逐回合纹理图(与自己众数比对,farmer/hands 不同=navy,只市场不同=amber)③按 GLOBAL vs WITHIN-WORLD(前两家开的店组成的"世界")双重分类(PURE_REPLAY/REPAIRING_SCRIPT/ADAPTIVE/ROUTING)④与所有交手对手的"亲缘度"(plan agreement 阈值 0.95=镜像、0.50-0.95=兄弟,barcode 逐日指纹定位分叉日)⑤宏观经济体检(对比 #1 的参照分布)⑥rating 是否已"收敛"到可以引用。方法论密度全场最高,与 kernel 2 互相引用同一套 stream-hash/turn-48 发现(应视为同一原始来源,非两次独立验证)。

**(b) 拿到的硬数字**:

*采样规模建议(基于 Chao/Colwell 稀疏度外推,静态注释,非运行时值)*:"the dense board layers stabilise by n=16 (half-split r 0.99), but 40 games still see only ~40% of the field's distinct behaviours and ~71% of its shop pairs... Raise it to **~73 to cover the worlds, ~184 for behaviours**"——**这是本次读到的唯一一个"该测多少局才够"的定量外部建议**:64 世界(2 店分支)覆盖到七成需要 ~73 局,覆盖对手行为多样性需要 ~184 局。

*"世界"分层定义*:世界 = (第 72 回合揭晓的店, 第144回合揭晓的店)有序对;8 种店类型 ⇒ 两店分支 = 64 世界,三店分支 = 512 世界。引用第三方(未指名,应为 kaito v48/v54 或某路由器作者)"priced the second branch at **+0.136 points of rating per game** over his own **24,000-game census**"[三手引用,外部自报,未核实]。

*分类判据(代码字面量,可直接复用)*:
```
PURE_REPLAY:      varying == 0(全字节相同)
REPAIRING_SCRIPT: plan_moves==0 且 frac<0.25,或 frac<0.10
ADAPTIVE:         其余(GLOBAL 读到 ADAPTIVE 但 WITHIN-WORLD 稳定 ⇒ 实际是 ROUTING,不是真反应式)
```
kinship 阈值:plan agreement ≥0.95 = 镜像,0.50–0.95 = 兄弟;世界内前 144 回合 plan agreement ≥0.98 做并查集聚类 = "genetic groups"。

*Leader 参照画像(LEADER_REF,2026-08-30 抓取,n=245 真实局,写死在代码里的完整分布,非估计值)*——**这是全部四份里唯一的大样本"顶级 agent 执行力"硬数据**:
| 指标 | 中位数 | 范围(约) | 备注 |
|---|---|---|---|
| 2nd quadrant 解锁日 | **day 5** | 几乎恒为 5 | 245 局中绝大多数精确等于 5,极度稳定/脚本化 |
| 3rd quadrant 解锁日 | **day 8** | 8-10,以 8 为主 | 同样高度稳定 |
| CARE 动作数 | **~280** | — | 全季 |
| 牛(COW)购入中位 | **7** | — | 羊/鹅未给中位参照 |
| endgame fallow tiles (d25-29) | **13** | 0-30 | 终局前一周仍空着的地块 |
| stranded $ at the bell | **442** | 0-~2000,右偏、大量 0 | 终局未卖库存按终局价估值——**连 #1 也不是 0**,即完美清仓不是常态 |
| pass-with-work unit-turns(有活可干却闲置) | **~325-330**(区间 313-361) | 245 局窄分布 | **#1 也有相当闲置**,执行力顶点≠零浪费 |

*Productivity buckets 的一条关键跨 agent 对照数字(静态陈述,非本次运行输出)*:"Measured on 40 episodes of a leader against 40 of a mid-table agent, **the leader spent 53.8% of all its unit-turns walking and 3.8% standing still, against 42.9% and 11.8% for the other**. The ten points of movement the weaker agent did not spend came back as idling in place."——**leader 走路占比反而高于中游(53.8% > 42.9%),两者差距全部体现在 idle(3.8% vs 11.8%),不在 work 本身**。

*全场用工节奏参照(490 seat-seasons = 245 局双席,静态陈述)*:"4 hands to day 4, **8 by day 6**, **11 by day 10**, **12 from day 13 to the bell**; IQR 0-2 hands all season"——全场对用工节奏高度一致(四分位距只有 0-2 人),偏离这条曲线是需要解释的异常而非正常风格差异。

*Rating 收敛判据(代码字面量)*:`THRESH=1.0 pts/episode`;WARMING UP = |drift|>阈值且 0 次变号;SETTLED = |drift|≤阈值且≥1 次变号;否则 SETTLING。回放索引约定复核:"the action decided at turn t is stored at steps[t+1]"——**与我们 FOUNDATION 第124行独立记录的偏移量完全一致**(交叉验证通过,非新发现)。

**(c) 证据质量**:x-ray 主体本身只测≤40+12 局(小样本,单提交单快照);但 LEADER_REF 是 n=245 的扎实静态数据集,写死在代码里可直接使用,惟已滞后当前 5 天且"rank is a timestamp, not a property"(作者原话自警);全部为**直接测量**(replay JSON 逐帧解析),无自报数字;方法论有专门的可靠性自检(half-split correlation ≥0.9 门槛、chi-square/dof、Chao/Colwell 外推引用)——四份里方法论最严谨的一份。

**(d) 取长**(建议优先级最高的一份):
- **GLOBAL vs WITHIN-WORLD 双重分类**是判断"这是路由器还是真反应式"的唯一靠谱办法——全局看很花但世界内稳定 = 路由器不是智能;这条应该用来重新审视我们自己对 r5/v48 等对手"反应式 vs 磁带"的判断,不能只看全局动作方差。
- **73/184 局的 Chao/Colwell 覆盖率建议**——可与我们自己的 24-town/96-town holdout 设计对照,如果我们的世界分层(店对)覆盖率没到 70%,说明当前局数不够看全对手行为谱。
- **世界=店对定义(day3+day6 店)**——如果我们还没有把"店对"当成正式的分层变量,这是一个该补的分层轴。
- **stranded-$-at-bell / shed-at-cap-turns / floor-sells / pass-with-work / fallow-tiles-d25-29 / 2nd-3rd-quadrant-settle-day** 六个诊断量都是我们当前指标集没有的(逐条见文末清单)。
- **crater(共享市场践踏)算法**:找决定性局里最大的几笔卖单,检查对手是否在 24 回合窗口内把同商品卖进被砸低的价格区间,damage=受害方数量×吃到的降价——这是我们"共享市场解剖"的一个可直接复用的具体算法。
- **rating 收敛三件套(drift+sign flip+n,阈值明示)**——用来判断"现在读到的天梯分是不是还在预热",比我们目前"带时间戳就行"的规矩更严格,值得吸收。
- leader 走路占比高于中游、差距全在 idle 不在 work——**提醒我们重新检视"走路占比高=差"这个假设**(见下方"与已知对照")。

**(e) 不学**:LEADER_REF 是 2026-08-30 单一时间点的画像,不能当"当前 #1"的参照(作者自己反复强调);+0.136分/局那条是三手引用(某匿名路由器作者自报的 24,000 局普查),证据链断在"外部的外部",不可当数字使用,只当方向性提示。

---

## Kernel 4 — motemen/kaggriculture-meta-census-lineage-occupancy

**(a) 是什么/方法**(仅 2 cells:1 markdown + 1 code,读 2/2,含 `--raw` 复核一次确认无隐藏 cell):血统 = 该席前 24 步动作的 SHA-256 前 10 位 hex("opening signature");occupancy = 每天各签名占席位比例;只有当"该公开 notebook 抽出的 agent 在本地镜像复现出同一签名"时才贴公开作者标签,其余全部留作裸哈希。**核心价值不在代码逻辑,而在硬编码在源码里的 11 天历史普查数据**(`HISTORY` 字典,2026-08-23 至 09-02,逐日逐血统席位计数,这是四份里唯一大段可直接使用的原始数据而非方法论描述)。

**(b) 拿到的硬数字**(本地用 Python 精确解析 `HISTORY` 字典算出,非目测估计;完整过程见 scratchpad/analyze_census.py):

逐日总览:

| date | 总席位 | 血统数 | 当日最大血统 | 占比 | 身份 |
|---|---|---|---|---|---|
| 08-23 | 160 | 15 | cb8e6be117 | 51.9% | flexonafft "Multi-Route Farming Agent" |
| 08-24 | 1384 | 15 | baa3f76dbf | **74.0%** | 未标注 |
| 08-25 | 1376 | 16 | baa3f76dbf | **80.1%** | 未标注(全场峰值占比) |
| 08-26 | 1374 | 19 | baa3f76dbf | 60.2% | 未标注 |
| 08-27 | 1392 | 23 | 50bead8d1b | 35.3% | 未标注 |
| 08-28 | 1352 | 30(峰值多样性) | bb7fbea029 | 35.3% | Kaito Fukami "v54 Strict Flow" |
| 08-29 | 1334 | 21 | bb7fbea029 | **58.0%** | Kaito Fukami "v54 Strict Flow" |
| 08-30 | 1328 | 19 | bb7fbea029 | 38.3% | Kaito Fukami "v54 Strict Flow" |
| 08-31 | 1330 | 18 | e9c9700032 | 28.9% | 未标注 |
| 09-01 | 1328 | 24 | b12654cf75 | 18.4% | 未标注 |
| 09-02(数据最新一天) | 1320 | 29 | 82a3c72c31 | 31.1% | 未标注 |

- 全 11 天出现过 **89 个不同血统哈希,仅 3 个(3.4%)被贴上公开 notebook 标签**,其余 86 个身份不明(可能是私有 agent,也可能是公开代码的本地改版导致哈希不同)。
- **血统更迭波形**(逐波兴衰,验证"血统多快换代"):
  - flexonafft "Multi-Route":08-23 占 51.9%→08-24 骤降至 8.7%→08-25 归零。
  - **baa3f76dbf**(未标注,疑似最大嫌疑):从 08-23 的 6.9% 一天内暴涨到 08-24 的 74.0%(clone 潮式扩散),08-25 峰值 80.1%,随后 60.2%→23.9%→7.0%→0.4%→0(08-26 至 08-29 归零),**完整兴衰周期约 6-7 天**。
  - Kaito "v54 Strict Flow":08-26 的 0.9% 起步,08-29 峰值 58.0%,随后 38.3%→7.1%→15.2%(小反弹)→**09-02 归零**,兴衰周期约 7 天。
  - Indar Karhana "Shape the Shop":仅存在于 08-29(5.7%)—08-31(5.1%,中间 08-30 峰值 14.5%),3 天短波,09-01 起归零。
  - **到数据最新的 09-02,三个已标注血统全部归零**,当前占比最高的是又一个新的未标注哈希 82a3c72c31(31.1%)。
- **日度换手率**(集合层面 new/vanished/persisted,直接量出"多快换代"):最近两组尤其剧烈——08-31→09-01 新增 14、消失 8(总量 18→24);**09-01→09-02 新增 19、消失 14(总量 24→29)**,即最新一天里过半血统名单是新面孔。

**(c) 证据质量**:样本量大(~1,300-1,400 席/天 × 11 天,08-23 那天仅 160 席,像是流水线刚启动的不完整日);底层是官方"daily excerpt of top-band games"数据集,**明确是高分段子集不是全天梯**(选择偏差方向:偏强,这点是好事,更接近我们想比的"金区"口径,但作者未给出具体分段阈值);哈希是直接对真实 replay JSON 计算,非自报;HISTORY 字典是本次唯一能在源码层面**完整复核**的硬数据(已用独立脚本重新算过,不是抄作者的图表读数)。

**(d) 取长**:
- **HISTORY 字典本身**——11 天的 89-血统逐日普查是我们目前没有的外部数据点,可直接作为"血统更迭速度"的参照量级(单一血统兴衰周期 ~6-7 天,而非我们此前印象里的"数周")。
- "只在本地镜像复现哈希时才贴标签"的严谨态度值得学——不瞎猜未标注哈希的身份。
- 89 个哈希只标 3 个公开 notebook,提醒我们:**天梯上大多数血统身份对外界(包括他们)都是黑箱**,我们自己"疑似 r5 主导"的判断同样应该保持"疑似"而非"已证实"的措辞,除非真的做了哈希级复现。

**(e) 不学 / 重大方法论隐患**:**核心签名窗口只取前 24 步(=第 1 天),而 kernel 2/3 两份独立(但同源于 destbreso)明确警告"turn 48 之前引擎确定性主导,任何两个 agent 在此之前的一致都不构成同源证据"**——motemen 的窗口(24 步)完整落在这个被点名的"噪声区"内。这意味着:①"baa3f76dbf 占 80.1%"这类极端数字的**方向**大概率真实(单一哈希吃掉 4/5 席位,巧合撞出同一开局的概率对随机策略而言极低),因为量级过大不太可能是纯粹的"大家开局都差不多"造成的假阳性;但②**具体边界和"哪两个哈希算不算同一血统"的判定精度存疑**——如果两个实际不同的 agent 只是都选择了同一种"显然最优"的开局套路(比如都在 d0 全下羊+全田瓜),24 步窗口会把它们误判成同一血统。**不要把 24 步窗口的做法复制到我们自己的血统判定里**;如果要做类似普查,窗口至少要用 kernel 2/3 verified 的 ≥100 步(我们现有方法已经是 100 步,比这份更稳,不需要改)。

---

## 元普查数字汇总(任务要求的"打印在最终消息"内容,这里先落盘)

- **活跃血统数**:11 天区间内 15-30 个/天(逐日在增多,08-23的15→09-02的29),累计 89 个不同哈希曾出现,仅 3 个可归因到公开 notebook。
- **头部血统占有率**:观测到的极值是单一血统 **80.1%**(08-25,baa3f76dbf,未验证身份),常态峰值血统占比在 **18%-58%** 区间浮动。
- **血统更迭速度**:单个头部血统从起势到归零约 **6-7 天**一个完整周期;最近两个相邻日的血统名单换手率达到"新增数≈消失数≈总量的一半"(09-01→09-02:新19/消失14/总29)。
- **当前(数据集最新一天 09-02)头对头赢家**:占比最高的血统是未标注哈希 `82a3c72c31`(31.1%,411/1320 席),其次 `b7d0048499`(11.8%)、`15d5638b8b`(9.5%)、`8cf2dce726`(8.0%)、`4a66ccad44`(7.7%)——**没有一个是已知的三个公开 notebook 之一**;三个已知公开 notebook 血统(Kaito v54 / Indar Karhana shape-the-shop / flexonafft multi-route)到 09-02 全部归零。
- 单独的另一佐证(kernel 1,busyaprime,不同方法/不同口径):以 TeamNames 计的"不同 agent 数"从 08-15 的 49 降到 09-01 的 34,且**两次快照零 agent 重叠**——与 kernel 4 的血统快速换代结论方向一致(不同的度量单位:TeamNames vs 动作哈希,互相印证但非同一指标)。
- **⚠️ 未解决的关键问题**:`baa3f76dbf`(08-24/08-25 占 74-80% 的最大嫌疑血统)**未被 motemen 标注**,不确定是否等于我们内部认定的 yhay81 r5。建议后续用 motemen 的确切哈希公式(`sha256(json.dumps([steps[t+1][seat]["action"] for t in range(24)], sort_keys=True)).hexdigest()[:10]`,seat=0 且在一个真实城镇里跑)对我们本地的 r5 build(`dev/vF1_r5.py`)算一次,看是否等于 `baa3f76dbf`——这是本次读的四份里唯一一个可以立刻本机验证、成本很低的具体行动项。

## 诊断指标清单——我们当前没有算的(任务要求的"打印在最终消息"内容)

对照任务给的现有指标集(生产夜水肥覆盖率、未喂动物夜数、按产品的产销件数、DIG/DROP/PICKUP/移动计数、单位工时产出型 vs 管理开销型、走路距离分布、逐日在产地块数),以下是四份 kernel 里出现、我们没有的:

1. **终局未清库存的 $ 价值**("stranded $ at the bell"= 终局仓+手上未卖库存 × 终局市价;destbreso,#1 参照中位数 $442,非零)。
2. **仓容触顶时长**("shed-at-cap turns" = 非动物类仓储 ≥100 的回合数,直接量化溢出丢货的暴露面,而非只数丢货事件本身)。
3. **地板价成交次数**("floor sells" = 卖单成交价 ≤2 的次数,衡量卖在崩盘市场的比例)。
4. **有活可干却闲置的单位-回合数**("pass-with-work unit-turns",比我们现有的"产出型vs管理开销型"更precise:专指"明明有未浇水/待收割/仓有余量却选择 PASS 或人力过剩")。
5. **终局前一周(d25-29)特定的空地计数**(不是全程"逐日在产地块数",是专门盯终局收尾阶段、且条件是"手上还有种子却不种"的空地)。
6. **分象限(2nd/3rd quadrant)解锁日**,而不只是"首次买地日"——精细到每一次地块扩张的时点。
7. **共享市场"陷坑"(crater)算法**:决定性局里,一方大额卖单砸价后,另一方在 24 回合内把同商品卖进这个坑,量化 damage = 受害方数量 × 吃到的降价——这是"配对钱差"背后更细粒度的因果链条,而不只是最终钱差数字。
8. **board occupancy/presence 热力图的可靠性自检**(chi-square/dof 对比均匀分布 + 半分相关系数,r<0.9 时判定该热力图是"当季噪声"不可读)——用于验证我们自己任何空间类诊断(DIG/DROP/PICKUP位置分布)是否统计上站得住,而非只看它"看起来有结构"。
9. **精确到动词的四桶工时分类**(work/carry/move/idle,逐动词映射表见上方 destbreso §8)——可用来审计我们自己"产出型 vs 管理开销型"两分法的动词归类是否有遗漏/误判。
10. **按天的用工人数(hands on board)轨迹**,与全场同期 IQR band 对比——不是总雇工数,是"当天棋盘上有几个人在干活"的时间序列。
11. **天梯分数是否已"收敛"的正式判据**(drift per episode + sign-flip 计数,阈值 1.0分/局)——用于判断我们引用任何天梯分数时,那个分数是否还在预热期。
12. **验证赛自我对局哈希一致性检测**(同一提交两席在验证赛里 stream hash 是否相同)——快速鉴别一个对手是纯脚本还是会反应,成本极低(不需要额外拉真实对局)。

---

## 与"已知事实"的对照(只列有出入或值得注意的,其余五条均被印证,不重复罗列)

- **"几个知名公开血统统治榜顶,回放冻结 719 步磁带"**——kernel 4 的普查数字是这句话迄今为止见过的最强定量支持(单血统日占比可达 80.1%),但 destbreso 的分类框架建议**更精确的措辞**:头部架构更接近"按开局店面路由、在多条预存路线间选择"(ROUTING,如 v48/v54 的路线库设计,与我们 FOUNDATION 对 v48 的架构解读一致),而非单一无条件的"一条磁带打到底"(PURE_REPLAY 只是四类之一)。建议内部表述从"回放冻结磁带"细化为"按开局条件路由的路线库"。
- **"我们验证的顶级集群是 yhay81 r5"**——四份里最相关的是 kernel 4 的 `baa3f76dbf`(08-24/08-25 占 74-80%),但**未获独立确认**(motemen 自己都没标注这个哈希),仍是待验证的候选而非确证,见上方"未解决的关键问题"。
- **1.32.7 补丁日期**:georgymamarin kernel 2 代码注释称其为"the August 16 balance patch",我们 FOUNDATION 记的是"08-15(1.32.7)"——一天之差,大概率是 UTC vs 本地时区,不影响补丁内容判断(两边都同意目标是番茄/胡萝卜/蛋的稀缺定价),仅记录以防后续对表时踩坑。
- **走路占比的解读方向可能需要修正**:我们现有认知(FOUNDATION"执行器蓝图"节)是"tetsuya 39% vs 我们 66-76%"、隐含"走路占比越低越好";但 destbreso kernel 3 §8 的独立测量显示**它测的"leader"走路占比(53.8%)反而高于中游对手(42.9%)**,差距完全体现在 idle(3.8% vs 11.8%)而非 work 本身,原话"Movement is the cost of reaching a wide board; PASS is the thing with nothing on the other side of it"。这不直接推翻 tetsuya 的参照(不同 agent、不同测量口径),但提醒我们:**优化目标应该是压低 idle 而不是简单压低走路占比**——如果我们的执行器为了"少走路"牺牲了该走的路,可能是缘木求鱼。建议后续拿我们自己的 idle% 单独对照这份的 3.8%/11.8% 两个锚点。
- **最终评分是两份仍在役提交间全部历史对局的 Bradley-Terry**——四份 kernel 全部在测**活天梯的实时 rating(Elo 式)**,没有一份触及终评用的 BT 重算;destbreso 的"收敛"章节测的也是实时 rating 的漂移,不是 BT。用这四份数字时要记住:**它们衡量的是过程指标,不是最终会计分的那个指标**,两者按官方规则不保证单调对应。

---

## 覆盖表(任务要求格式)

| kernel | 计划读 | 实际读 | cells | 弃读线 | 拉取次数 | 备注 |
|---|---|---|---|---|---|---|
| busyaprime/what-actually-wins-on-the-kaggriculture-ladder | ✓ | ✓ 22/22 | 11 code+11 markdown 全读 | 无弃读(全篇短,完整读完) | 1 | 数据快照 09-01,滞后今天 3 天 |
| georgymamarin/kaggriculture-daily-replays-the-live-meta-report | ✓ | ✓ 37/37 | 20 code+17 markdown 全读 | 无弃读 | 1 | 运行时数字不可见(见提取局限),方法论价值为主 |
| destbreso/x-ray-your-agent | ✓ | ✓ 35/35 | 18 code+17 markdown 全读 | 无弃读 | 1 | LEADER_REF 硬数据 n=245,已提取完整 |
| motemen/kaggriculture-meta-census-lineage-occupancy | ✓ | ✓ 2/2(含 `--raw` 复核 1 次确认无隐藏 cell) | 1 code+1 markdown 全读 | 无弃读 | 2(第二次为同对象 `--raw`,缓存命中未产生新等待) | HISTORY 字典已用独立脚本重新解析验证,非目测 |
| 替补(lynnsakurai / stpeteishii / ashok205) | 备用 | **0 次触发**(四个目标全部成功,无需替补) | — | — | 0 | — |

**预算**:5 次调用 / 上限 8 次;0 次 429/limit;全部间隔 ≥3s。**未执行任何 `kaggle competitions submit`,未运行任何 agent 代码。**

---

## 已对 SOURCES.md 做的更正
在 `D:\kaggle\kaggriculture\SOURCES.md` 第 32 行后追加一行更正,注明该行"本轮新读 8 个"里涉及这四份 kernel 的部分是**未经实际拉取的假完成记录**,真实精读产出见本文件 `intel_notes/kernels_0904c.md`(0904 补测)。
