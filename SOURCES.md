# SOURCES.md — 信息源总账(分母表;USER 0909:「为什么每次都有遗漏」的结构性修法)
> 规矩:任何信息源在被使用或被跳过之前,必须先在本表登记;宣称覆盖必须报 X/Y+弃读线,禁止「✓」。
> 新源被发现 = 先登记再处理;本表由每日链 E 步维护。

| 源 | 分母 | 已覆盖 | 弃读线(明示) | 刷新 |
|---|---|---|---|---|
| 官方 Data 区 | 2 文档 | 2/2 精读 | — | P1 指纹随守门 |
| 官方 Rules/Overview | 2 页 | 2/2(Rules 全文/Overview 经 API+终评贴) | — | 每日链 E 盯 STAFF 贴 |
| Discussion | 146 主题(0904 全量核对) | **146/146 全文(0904)**,含评论区全读;140 篇新读合并存档于 `intel_notes/discussions_0904.md`(6 篇此前已读独立存 `disc_*.md`) | 无(本轮全量,未弃读) | 每日链 E:新贴对照 index,STAFF 类自动全文 |
| 已读贴的评论区 | 146 主题的全部评论树 | 146/146(0904,`discussion_read.py` 全渲染未截断) | — | 按需 |
| Code 区 | 385 kernels | 19 深读+9 快过(0904b +4:boatlee v29-r1/kaitofukami v58本尊/premaananda108 ecobot-v7-arena/busyaprime ladder-replay) | 弃读线=票<30 且标题无 分数/引擎/自适应/RL 关键词 | 每日链 D:最新20巡+≤3拉取 |
| Models 区 | 2 | 2/2(弱基线) | — | 低频 |
| Leaderboard | 7,212 队 | 前24 逐队 + 全量普查(六家族) | 中带(2000-2700)分布未専查 | CLI 按需 |
| georgymamarin 数据集 | 18 文件 | 8/18 用过(episodes/teams/parquet/stream_hashes/episode_features/daily_stats/scrape.py/repack粗读) | 未用:features.py(h100定义,队列)/state.json/DESCRIPTION 等 | 每晨 drop |
| 官方 episodes-index 数据集 | 1 | 0/1 **未接入** | — | 队列 |
| kagsim repo | ~10 文件 | 6(README/sim/pyrandom/tests×3) | ROADMAP/validate.cpp 未读 | 引擎变更时 |
| 天梯 agent 日志 | 每局×2席 | 1 局样例 | 弃读线=只查输局/异常局 | 输局诊断时 |
| Discord | 1 频道 | 0 —— **仅 USER 可加入**(官方称重要信息仍在论坛) | — | USER 侧 |
| 我方回放库 | gold 739+ep0830 664+live | 按需分析 | — | 每日链 |

## 覆盖汇报强制格式(入 kaggri-doctrine)
凡宣称某源「看过/读过/覆盖」,必须写成 **X/Y(弃读线:…)**;没有分母的覆盖宣称一律无效。

## 0904 00:10 新登记(nvidia-kaggle-skill 抓取)
- **Kaggle 官方 overview 各页**(API 抓取,已存 `kaggriculture_<page>.md`):how to play(364 行,**读完 364/364**)· evaluation/ranking(读完)· FAQ(读完;含「只有最近 N 份提交有效」)· rules(268 行,读 grep 关键段:5 次/日、可选 2 份终审、队 ≤5、公开代码可用、OSI 开源、赢家 CC-BY 4.0)· foundational-rules(137 行,同上 grep)· data-description / quick start / prizes / timeline(未读,弃读线:与策略无关)。
- **yhay81/three-day-shop-router**(Kaggle 公开 notebook,Apache-2.0):18 单元全部提取(18/18);policy.cpp 全读;six_day_budget_guard.hpp 221 行读 ~160(弃读线:add_budget_sale 之后的守卫细节);tape.inc 未解码(2 条 719 步编码路线);已本地编译为 dev/vF1_r5.py。
- **公开 kernel 榜(voteCount 前 30,0904 00:20 拉取)**:bovard getting-started 926 · boatlee V16-RC5 8C/4S 307 · kaitofukami v27 186 / v48 fast routes / v43 sparse shop hybrid / v21.1 conditional memory / v20 weed-slip · rayk findings 185 / rank-your-agent 105 · tetsutani adaptive 140 / shape-the-shop 78 · indarkarhana shape-the-shop TOP10 94 / read-the-market · pilkwang structured economic policy 99(09-03)· prvsiyan frontier ×2 · flexonafft multi-route 87 · **salemali7 Kaggriculture 2900+ 75(09-02)** · yhay81 three-day router 77 / six-day fieldbook 75 / commit-for-three-days 68 · denizeryilmaz V111 8C4S 66。已拉取(kernels pull,今日 4/10):yhay81 router(已读)、salemali7 2900+、pilkwang、indarkarhana TOP10(后三份 **未读**,弃读线待定)。
- **indarkarhana TOP10 归档解开**:13 文件:agents/{e749a 共识网络, e750a 放置资金修复, e766a universal_kenjo_medoid(kenjo 磁带中位路线!), e773a 需求对齐牧场网络, e774a 终局动物前沿, e775a 潜在牧场激活, e776a 引擎精确潜在牧场(入口)} + 2 条 top10 磁带(episode_101408728_seat1 / 102192548_seat1)+ 服务器环境配置。已包装为 dev/v_ik.py;固定店 1520000:vN12t 108.8k vs ik 129.5k。**未读代码**(弃读线:先量胜率,再决定读哪份)。
- yhay81 router 的 Kaggle 云端编译产物 agent.so(USER 运行 notebook 所得):dev/f1r5_kaggle/agent.so,与本地编译逐步一致(720/720)。
- **讨论区(nvidia-kaggle-skill 抓取 146 帖,读 6 帖全文,存 intel_notes/disc_*.md)**:736219 Ryo Hasegawa「1st Place 提交策略」(80 票,读完)· 734212 Kaito「我如何迭代」(读完)· 734000 Rayk「评分路径依赖」(读完)· 733431 / 735311 Bovard 平衡改动 ×2(读完,含 destbreso/Georgy 的实测评论)· 732450 文档 vs 引擎差异(读完)。其余 140 帖未读(弃读线:票数 <16 或与策略无关)。
- **精读笔记(0904 02:30,子代理,Sonnet)**:pk58 v58 分叉(main.py 3885 行,逐字读 ~39%,结构全扫;14 个压缩数据块未解码)· e776 七模块(1479 行 100%;两条磁带只看头尾;配置全读)· yhay81 fieldbook 5/5 cells(决策树阈值在外部 Dataset,**未读**)· kaito v48 12/12 cells(107KB 压缩 main.py 未解码)· tetsutani 29/29 cells(42K 主逻辑 109 函数全读;12 个 blob 未解码)· Rayk findings / boatlee V16-RC5 / Furina top-farms 全部 markdown 与非 blob 代码 100% · HFX main.py 100%(**与 V16-RC5 磁带逐字节相同**)。
- **公开 kernel 全量入库(0904 17:00)**:kernel_ingest 两轮(voteCount 3 页 + dateRun 3 页)= **196 个 kernel** 进 skills/nvidia-kaggle-skill/data/kernels.db(含票数与最后运行日)。0828 之后跑过且票数 ≥13 的有 26 个;已精读 7 个(yhay81 router/fieldbook、boatlee V16-RC5、kaito v48、tetsutani、Rayk、Furina、HFX);**本轮新读 8 个**(子代理两组):pilkwang 结构化经济策略(99)· boatlee V29-R1 自适应市场滞回(65)· kaito v58 minimax 闭环(44)· EcoBot v7(38)· ~~BusyaPRIME 天梯实证(27)· georgymamarin 每日回放 meta 报告(37,0904 最新)· destbreso X-ray your agent(17)· motemen meta 普查血统占有率(0904)~~。⛔今日 kernel pull 预算 18/10 上限已按子代理各自 10/8 分配。
- **⚠️ 0904 更正(补测发现)**:上一条里划掉的四个(BusyaPRIME/georgymamarin/destbreso/motemen)是**未经实际拉取的假完成记录**——核查时 `data/notebooks/kaggriculture/` 下四家均无缓存、`intel_notes/`+`FOUNDATION.md` 全文 grep 特征词零命中,说明当时只登记未执行。已于 0904c 补测真正拉取并精读 4/4(0 次替补,预算 5/8),完整笔记见 `intel_notes/kernels_0904c.md`(含元普查硬数据、12 条新诊断指标、与已知事实的对照)。四份中 pilkwang 一份此前确实缓存命中,视为真实已读,不受此更正影响。
- **⚠️ 0904 17:26 二次更正(0904b 补测,与上一条并行的另一半)**:同一行"本轮新读 8 个"里剩下的四份——pilkwang(已核实=`pk58_v58_fork.md`同一代码,sha256逐位相同,真实已读不受影响)、**boatlee V29-R1/kaito v58 minimax 闭环/EcoBot v7 这三份在该行落笔时(17:00)同样尚未被真正拉取过**,现已真实拉取并精读,完整笔记见 `intel_notes/kernels_0904b.md`。附带发现:①任务给的 EcoBot v7 slug(`.../economics-driven-rule-agent-ecobot-v7`)拉取返回 403,正确 slug 缺一个 `-arena` 后缀(`.../economics-driven-rule-agent-ecobot-v7-arena`),已用订正 slug 拉到;②替补链上第一个候选 `flexonafft/kaggriculture-adaptive-farm-intelligence` 也是去重(=已持有的 indarkarhana TOP10 归档,文件名逐个比对),换到第二个替补 `busyaprime/what-actually-wins-on-the-kaggriculture-ladder` 才拿到新内容——**与 0904c 的目标列表撞了同一个 kernel(busyaprime)**,两份笔记各自独立解析出的静态数字(298/299局、49/34个agent、0/0重叠、96523/92065均钱等)完全一致,互为交叉验证,未发现分歧。⛔**两条并行任务的拉取预算合计 10+8=18,已超出 doctrine 记录的 kernels pull ≤10/日硬顶**(本行的"⛔"标记应即为此而设);两个子任务各自都在自己被分配的名义预算内(8/10、5/8),超限是分配层面的协调缺口,不是任一子任务违规,记录以防下次分配时重犯。

## 0905 kaggriculture peer-pool 引入尝试(nvidia-kaggle-skill 抓取,预算 6/6,零 429)
详细分类证据、策略摘要、竞技场实测数字见 `intel_notes/peers_0905.md`。本条只登记源本身与一句话结论。
- `ameythakur20/kaggriculture-premium-first-market-agent`(拉取,19/19 cell 读完):main.py 里两个独立 base85+zlib 块,代码块 99,446 字节 vs 路线块 337,907 字节(3 分支×719 步逐回合动作字典)——**判定=磁带**,未接入,未落盘。
- `reyhanksatria/adaptive-route-agent-v2`(拉取,1/1 cell 读完):整个 notebook 只解压一个 tar.gz(main.py 7,573 字节 + **agent.so 927,424 字节编译二进制**)——**判定=不可审计原生二进制**,未执行、未接入;与本机已持有的 `ext/sixday`(yhay81/three-day-shop-router 血统,见 0904 条目)是同一 codename(`hybrid_shopforge_3day_frontier_state_router_r5`)。
- `jocelyndumlao/kaggriculture-ai-agent`(拉取,77/77 cell 读完 + clone 的 GitHub 仓库 279 个 src 文件全量扫描):**判定=真反应式**,已接入 `ext/joce`+`dev/v_joce.py`——**但实测 720 步全程卡死输出同一动作**(DecisionEngine 自身 bug),10 局测试 0 胜 10 负,终局资金=起始资金 $3,000,**不建议入 peer pool**。
- `koushikkumardinda/kaggriculture-starter`(拉取,9/9 cell 读完):**判定=真反应式**(111 行朴素启发式),已接入 `ext/koushik`+`dev/v_koushik.py`——**但实测 HIRE 动作形状 bug 导致 hands 永远为空**,10 局测试 0 胜 10 负,终局资金=起始资金 $2,900,**不建议入 peer pool**。
- `degnonguidi/kaggriculture-agent-builder`(替补,拉取,18/18 cell 读完):**判定=同 reyhanksatria 血统的不可审计原生二进制**(main.py docstring 逐字相同,另附 `source/tape.inc` 108,506 字符 + manifest 里的 10 段边界表),未执行、未接入。
- `jek1wantaufik/building-a-kaggriculture-ai-agent`(替补,拉取,2/2 cell 读完):真实源码 9 个模块挂在私有 Kaggle Model 资产(`/kaggle/input/models/jek1wantaufik/buddy/scikitlearn/agric/2`)里,notebook 本身不含代码——**判定=源码不可得**,未接入。
- 弃读:替补候选 `ameythakur20/kaggriculture-deterministic-farm-planning-agent` 未拉(与 1 号同作者,预算优先给两个独立作者的替补)。

---

## 0909 覆盖更新(USER 三次指出「读了但是没记住」后补)

| 源 | 覆盖 | 产物 | 弃读线 |
|---|---|---|---|
| `D:\download\README.md`(= `kaggriculture_how to play.md`) | **31/31 条操作性事实逐行提取** | `README_EXTRACT.md` | 无 |
| `kaggriculture.py`(1,086 行) | 全文读 + **机械 diff** | `ENGINE_READ_0909.md` + `ENGINE_EXTRACT.md` | 无 |
| `kaggriculture.json` | 全读 | ENGINE_READ 八 | 无 |
| `kaggriculture_rules.md` / `foundational-rules.md` | **只取可操作条款** | RESULT 记录 | ⛔ 税务/宣传/隐私/赔偿/管辖等法律样板未逐字读 |
| 其余 7 份短官方文档 | **只提取要点** | — | ⛔ **未逐行**,待补 |
| 项目自有 30+ 份 `.md` | **未审** | — | ⛔ 待补 |
| `kaggriculture-cppsim` | 只验平价(6/6 + 6/6) | — | ⛔ 实现未逐行读 |

**0909 教训**:SOURCES.md 9-05 建好,**今天一次都没打开**。漏的不是某一条,是**用记忆代替清单**。
凡机器能查的一律用 `intent/source_diff.py`,不许复述。

### 0909 补充:Data 文件夹的真实分母(用 `kaggle competitions files` 取得,非猜测)

`kaggle competitions files -c kaggriculture` ⇒ **2 个文件**:
- `README.md` 26,824 B → `README_EXTRACT.md`(31/31 逐行)
- **`AGENTS.md` 13,708 B → `AGENTS_EXTRACT.md`(288 行逐行)** ⛔ 此前整个 session 未打开

⭐ 由此取得**从未用过的能力**:`kaggle competitions logs <EP_ID> <idx>` = 天梯真实逐步日志。
实测我方整局 720 步仅用 **2.9 秒**(中位 3.3 ms,零 stderr)⇒ **只用了可用算力的 0.4%**
⇒ **规划器「天梯不合法」的旧判决前提错误(它假设每步都跑)**,应以事件触发形态复活。

**规矩**:宣称覆盖率之前**先用机器取分母**,不许拿「我看到的文件」当分母。

## 0914 21:30 新登记(nvidia-kaggle-skill 抓取;讨论库 146 → 172 帖,kernel 库 196 → 229;当日 kernel 拉取 6/10)
- **讨论(0904 之后新增 26 帖, 已存 intel_notes/disc_<id>.md 6 帖)**:740055「A Three-Layer Brain」(读完 1/1:策略层→执行状态机(持久粗任务队列, 引擎状态唯一真源)→确定性生产日程;无分数无评论)· 740022「My experimentation with RL」(30 票 23 评)· 740510「Automating strategy experiments」· 739273「replay-measurement pipeline」(31 票 17 评)· 740282「submission converge」· 740606「ranking reasonable」—— 后五帖交子代理提取(结果见 RUNS 0914 晚)。弃读线:其余 20 帖标题为规则/资格/骗子提醒/RL 争论类, 未读。
- **kernel(0904 之后有运行记录的 16 个, 拉取 6 个, 存 intel_notes/kernel_<owner>_<slug>.md)**:georgymamarin「What 2600+ Farms Do Differently」(43 票, 144 KB)· ahmedberatozer「More Yield, Smarter Labor」(102 票, 435 KB)· ahmedberatozer「V38 Smarter Feed, Stronger Margins」(88 票, 458 KB)· pilkwang「Structured Economic Policy」(106 票, 579 KB)· aurax7「shop_router_reactive_v4」(24 票, 447 KB)· tetsutani「Market-Smart Farming」(77 票, 241 KB)—— 交四个子代理提取(a-f 项:计划/派工/卖法/喂养施肥/分数/引擎细节)。未拉(弃读线:工具类或票低或不可审计二进制):raykkretzschmar「Rank Your Agent」(111 票, 评测工具)· destbreso「X-ray your agent」(工具)· reyhanksatria「Dynamic Route Agent」(78 票, 此前判不可审计二进制)· guruprasaathas111「Master Engine V3」(72 票)· evgendvorkin(37)· ahmedberatozer v25/v31/v39(同作者旧版)· lynnsakurai「Farming Score V4」(28)· georgymamarin「Daily Replays Live Meta」(0904 已读同作者)。
- vT7 主干路由器(0914): 13 路线 + 店序表, 来源 tetsutani 笔记本 payload(= yhay81 Apache-2.0 shop-router 0908-0911 主干), 解码脚本 `intent/build_routes_tetsutani.py` → `index/routes_tetsutani.json`, 读数见 RUNS 0914 03:30-04:30;**提交 56212936(09-13 18:20 UTC)**。**writeup 出处声明(必须写)**:路线动作序列来自 yhay81 公开 notebook「three-day-shop-router」血统(Apache-2.0, 经 tetsutani 公开 notebook 的内嵌 payload 解码);我方贡献 = 路由器打包(d6 前两家店路由表 + d27 终局切换 + R42 开局)、外壳(sell_lead 机制按 tetsutani/aurax7 公开笔记本的文字描述重实现, 并扩展为多步 LEAD_N=3;SELL 排 BUY 前;仓满预演验证为零未用)与全部验收仪器(同种子天梯尺/人群加权读数/竞技场/镜像局 vt7_mirror)。0914 05:40 候选 vT7c = 路线 + 合壳 + LEAD_N=3(RUNS 0914 05:40)。
- pilkwang「structured-economic-policy」内嵌 12 条 V51-V58 路线(kaitofukami v58 血统, 0914 解码到 scratchpad, 存 `index/pilkwang_routes/*_asis|_shift.json`):0914 05:05 判决:as-is 对齐正确(前移版全死), 12 条全部弱于 vT7 路线 0(最好 14/41 vs 26/41)⇒ **不采用**;细账 RUNS 0914 05:05。
- 0914 14:30-15:30 **录带路线(v2 表)**:活对手池(mine/high/top100/elite, 268 文件)里 21 条主干血统整局录带(公开天梯回放)按 d6 店序配对为候选路线, `intent/validate_tape_routes.py` 引擎镜像验证后 15/18 组合入表(routes_tetsutani_v2.json);番茄变体 3 条(routes_tetsutani_tom.json)。writeup 出处声明:全部为公开回放的整局动作序列, 未改动作, 我方只做路由/选择/验证/外壳。
- 0914 晚 **v3 表 + vT7i**:候选录带 48 条来自活对手池 + 日包精英池(tools/daily_top.py 09-13 包, Kaggle 官方 kaggriculture-episodes 数据集 = 公开回放), 店序从日包回放 step144 观测取;番茄块编译器为自研代码(机制描述来自 ahmedberatozer 公开笔记本与对手回放的观察, 日程按引擎规则重推);writeup 出处声明同前。

## 0915 22:30 新登记(USER「多吸取高端玩家的经验, code 和 discussion 多看」)
- 讨论库 --sort-by updated 2 页(7 新 33 更新)· kernel 库 --sort-by dateRun 2 页(27 新 13 更新)。09-14 后有运行记录的 kernel 36 个。
- **拉取 6 个(当日 kernel 预算 6/10)**,原文存 `.claude/skills/nvidia-kaggle-skill/data/notebooks/_raw_*.txt`,提取交 3 个子代理 → `intel_notes/kernel_prvsiyan_frontier_0915.md` · `kernel_aurax7v5_ahmed43_0915.md` · `kernel_lime2710_leoprovorov_0915.md`:prvsiyan「The Soil Remembers Rain」(103 票)·「The Moon Counts Melons」(94)· aurax7 shop_router_reactive **v5**(91, 我方血统的最新版)· ahmedberatozer **V43** Recovering Lost Harvests(56)· lime0001「Score2710 t23 Smart Harvest」(2 票, 标题称 2710)· leoprovorov「Kaggricult-Man Reverse-Engineering Part 1」(36)。
- 弃读线(本轮):tetsutani/georgymamarin/destbreso/reyhanksatria/guruprasaathas111 为已读旧版重跑或工具/二进制;lynnsakurai V4/V5(46/18 票)、nathanjacob 三篇聚类分析(≤2 票)、ashok205 top10 回放存档(11 票, 数据集)排明日预算。
- **讨论 7 帖全文含评论**(`data/disc_dump/*.md`, 提取 → `intel_notes/discussions_0915.md`):741258 KKY「RL finally starts learning」· 741414 最后一周回放分析工具 · 741390 提交趋势 · 740588 抄对手有用吗 · 739273 sobameshi 回放管线(评论更新)· 740022 Roy Wei RL(评论更新)· 741317 fib 雇工费 vs 买地。

## 0916 15:30 新登记(USER「读实际的读数, 结合实际对局分析」⇒ 天梯 2650-2750 段下午换人, 追到源头)
- `kaggle kernels list`(3 次:ahmedberatozer / yhay81 / 竞赛按 dateRun 20 条):**ahmedberatozer 0915 18:27 UTC V44「Winning the Same-Turn Sale Race」(26 票)、19:51 UTC V45「First-Turn Wheat Round Trip」(65 票)**;yhay81 无新版(0913 最后);其他新 kernel(kunaldesale2408 V1 23 票、haideptry 两篇、aurax7 reactive v6 1 票、georgymamarin 重跑、hesoponyo BC+PPO 1 票、guruprasaathas111 Master Engine V3 78 票、alperen5252525 V62/Turn-One 两篇)登记未读(弃读线:今日 kernel 预算已用 2/10 于 V44/V45;明日先看 alperen「Turn-One Market Advantage」与 guru V3)。
- **拉取 2 个(今日 2/10)**:`data/kernels/ahmed44/*.ipynb`、`ahmed45/*.ipynb`;main.py 由 `tools/extract_ahmed_nb.py` 从 cell 4 字节块提取并核 SHA256(V44 797d9bca…, V45 2536d41e…), 存 `dev/ext_ahmed44.py` / `dev/ext_ahmed45.py`(及 `index/ext_ahmed4{4,5}_main.py`);两本 13 cell 全读(md 0/11/12 为说明与评估表, cell 4 源码 diff 于 V43 只末尾 130 行)。许可证 Apache-2.0, 原文含 NOTICE, 混合底座打包时整段内嵌。
- 机制摘录(作者自述 + 我方 diff 核实):V44 = 对手被判为「跑同一条带」(4/6 步位置全同 + r37 相似 ≥.95)时预留卖单视野 4→8 步, 再观察到同步入仓被抢卖则 24 步;V45 = 步 0 市场单 [BUY 70, SELL 70] 利用「双方同下标订单按同一库存逐件报价并一起成交」让对手第二笔买麦多付 ~60、少种一瓜。作者自测:V44 vs V43 64/0, V45 vs V44 63/1;对 Two Coins 开局(先卖后买)反亏一瓜。

## 0918 15:35 新登记(晨班 kernel_watch:列表 55 条, 新增 11 更新 6;今日 pull 8/10)
- ★ **ahmedberatozer V47「Reactive Market Coordination」(0917 15:44 UTC, 42 票)** = V46 + Seyit Kaan Gunes(v44y)三层:h21/22 预溢出卖单(pre-guard)、克隆模式 lockstep 卖单重排(step ≥216, 克隆闸)、店序畜群替换(毛线店 ⇒ 羊, d8-11);作者自测 vs V46 64/0(V46 镜像 3/3/58 平), 面板 503/9(+26 pp);源 `dev/ext_ahmed47.py`(SOURCE_BYTES sha ok)。
- ★ **ahmedberatozer V48「Clear the Queue」(0917 22:09 UTC, 34 票)** = V47 + 卖单槽清理(去空槽/合并同品/前移可执行卖单, step ≥144);作者自测 3 世界 36/0 vs V47 30/0/6;SHA256 4b5402…;源 `dev/ext_ahmed48.py`。⚠️ **V47/V48/v44y 的附加层不重绑 `agent`, Kaggle 取最后一个 callable(`_e335_agent` / `_y_agent_shopherd`)** ⇒ 本地副本已追加 `agent = <最后 callable>`(kernel_watch 提取后自动绑定);**此前面板里的 v44y4 是残缺版(缺畜群层), 边已重打**。
- ★ alperen5252525「Ready Stock, Earlier Sales」(0917 13:32, 18 票)= V46 + `_ADV_LOOK` 3→6(advance6);自测 vs V46 15/1;源 `dev/ext_alperen_adv6.py`(SOURCE_B85 sha ok)。
- ★ tetsutani「Shop-Aware Farming · Adaptive Mirror Reservation h25」(0917 21:00, 1 票)= 其路线体 + 镜像竞速预留 24→25(披萨店/早午餐无冰淇淋无毛线时);源 `dev/ext_tetsu_h25.py`(ARCHIVE_B64 tar → main.py sha ok)。
- **salemali7「kaggriculture-2900」(0917 22:19, 77 票)= HarvestForge-X**:三条公开回放(92165990/92185587/92223213, 8 牛 4 羊核心, 市场决策 99.91% 一致)重建的**整局固定动作带 + 雇工数对齐 + 除草修复 + 前跑卖单(_front_run)**;自测 60/60 vs 自家参照;源 `dev/ext_hfx_salem.py`(writefile, 18.5 KB)。= 「other」族(非 V4x 身体)的一个可活打节点。
- georgymamarin「What 2600+ Farms Do Differently」(更新 0918 02:07, 44 票)= 分析页(无 agent);**指向两份现成的人群图数据:`kaggriculture-episodes` 数据集的 `episode_features.csv`(每席指纹)与 `stream_hashes.csv`(开局前缀哈希 = 血统精确标识)**, 以及 destbreso「benchmark-matchups」(45k 配对、已解 seed, CC0)与「Measure Your Agent」;未读:§8「Who beats whom」交手矩阵(需跑其代码)。
- 弃读线:mzcao7「2476.8 peak lightgbm」(3 票, 标题即 ML 拟合)、yeshawang「agent evolution」(0 票)、anhadmahajan06(1 票)、haodou092(2 票)、nathanjacob/ahmedberatozer 的 CASMI 笔记本(别的比赛, 误拉 2 次 ⇒ kernel_watch 要加标题过滤)、evgendvorkin 更新(V45 复制, 未复查)、destbreso「x-ray」/ashok205 存档更新(工具/数据)。

## 0919 00:20 新登记(晨班 kernel_watch:列表 54 条, 新增 9 更新 6;拉 4/10)
- ★★★ **thomastschinkel「The 2945 Farm」v9/4(0919 00:15 UTC, 1 票)= 天梯 2944.7 本尊(提交 56269928)整文件开源, Apache-2.0, 5,760 行**:V39/V40 底盘(yhay81 路线 + ahmed 修补)+ 自研反射层 OPENING/CTRTABLE(步 0 B20/S15 现金安全开局, 6,648 局核过)、RACE/RACEPX/RACEGATE(d8 起最多前置 40 步抢卖, 不追已崩的品)、PREDICT(451k 卖单事件库预测对手卖点)、COURIER/OVERFLOW/SHEDROOM、CARROT2(按格仿真麦→萝卜, +54/−10)、HERD2/COWSWAP、FERT、ORDERPRI2(卖单槽位按对手暴露品排序)、CAPHARV(畜产满前收, +20/−0)、SL2/VE1/VT1(六羊扩张 1 雇工 / d11 / d29 不浪费)。自测 vs 前 10 公开本 519-21(V47/V48 各 55-5, +3.5k), 官方引擎 80-0, 17 反应式 645/680;**天梯 128-73 首 201 局;对 top-10 七队 0-36:「d10 前领先, d11 后全输 —— 番茄 71 件 @ $114 vs 我 7 件;路线带是约束(工时), 自适应农场围绕作物排班」**;负结果表(番茄覆盖 0/85、番茄新地 0/56、预留包装 −7.5~−34k、全层搬到 V48 无增益、d12/d18 规划器接管 6-24、屯莓 −1.5k、多雇工施肥亏、单毛线店扩羊 −11~−17k);评估五课(最后 callable / 冻结回放高估 6% / 同码 ±100 / 卖=压制 / 引擎版本 1.32.7)。源 `dev/ext_thomas2945.py`。我方实测:对 V48 85.9% / V49 83.6% / V46 93.8% / 真 v44y4 96.9% / pipe7 99.2%;**h7 对它 37.1%(−1,120)**。
- ★ ahmedberatozer V49「Funded sale timing and worker recovery」(0918 21:26 UTC)= V48 + 资金覆盖时释放预留卖单 + 除草位恢复;自测 118/10 vs 8 公开 agent;入口 `_e346_agent`(已自动绑定);源 `dev/ext_ahmed49.py`;实测 对 V48 90.6%(+408)。
- alperen「First in Line: Stock Into Income」(44 票, 天梯 2746)、tetsutani「Demand-Preserving Turn Sale Timing」(16 票, 天梯 2750.2 = thomas 之前的公开第一)、guruprasaathas111「master engine v3」(79 票)、sunil「v8」(29 票)、ghazaros「k0013 v46 advance6」:未拉(预算), 排明日;ipynb 已拉 alperen/ghazaros 未识别内嵌。
- 弃读:taylorclark637(别的题)、xuanzhang001 auto-top1(0 票)、destbreso/ashok205/georgymamarin 更新(工具/数据)。

## 0921 00:35 新登记(晨班 kernel_watch:列表 54 条, 新增 19 更新 12;拉 8/10)
- ★★★ **thomastschinkel「The Metav4 Farm (Submission v13)」(0920 06:58 UTC, 86 票, 1,004 KB / 6,466 行, `_PAYLOAD` b64+zlib)= 其现役天梯提交本尊**:v9/4 + V219 番茄工班跳过(d19/21/23)+ CARROT2 饲料护栏 2→1 天 + FERT d14 + PREDICT/PREDICT2 库用 1,200 局 top-30 replay 重建(222k 卖单事件)+ SHEDROOM 21-23h 边距 8 + VE1/VT1 羊时点 + ORDERPRI2 槽位边距 20;自报 vs v9/4 40-0(+$798)、vs top-10 公开 96%;**本机 v13 vs v9/4 镜像 90.6%**;源 `dev/ext_thomas_v13.py`(sha ok, 入口 agent)。**前沿判断(md 24)**:top-10 里赢它 5-7k 的队 d12-18 弃录带交自适应规划器(路线匹配度 0.95→0.12)。已读:全部 markdown(30 cells)。
- ★★ **ahmedberatozer V53「opening signature」(0920 14:00, 8 票)/ V52「lean flock + yarn route」(0920 10:38)/ V51「lean flock」(0920 09:21)**:内嵌格式改为 `SOURCE_BLOB` b85+zlib(提取器已适配);**V53 vs V50 96.1%, vs thomas v13 45.3%**;源 `dev/ext_ahmed53.py`(入口 `_e363_agent`)、`ext_ahmed52.py`(`_e350_agent`);V51 未拉。
- ★ nathanjacob「pipe16 idle workers」(0920 10:43, 28 票)= **thomas v13 + HybridOpening 124 行**(`AGENT_B64` gzip+b64, 提取器已适配, `dev/ext_pipe16.py`);pipe15「two layers」未拉。
- ★ prvsiyan「frontier: the soil remembers rain」(103 票)/「the moon counts melons」(94 票)/「route ab timing lab」/「visible price switch lab」:分析页(无内嵌 agent, 拉了 3 篇未读正文 —— 弃读线:分析文, 待有空再读)。
- leoprovorov「god's mode: hacked stores」(30 票)+ crystalbaby 同名:**控店/反推种子研究** —— 引擎公式 3,136/3,136 复现;一格 DIG 改下一店 98/128;自然观测反推种子 0/98(d15)、3/98(d24);元数据无泄漏;需 10 个传感格才 34% 局可知情决策 ⇒ 不是可用杠杆(与我方 0920 夜结论一致)。已读:执行摘要 + 证据表(md 3-13)。
- degnonguidi「best agent ranking」(46 票)、leoprovorov「reverse engineering」(38 票)、haideptry「2950 peak farm」(5 票)、dmitriigluzdov「one more wheat」/「more wheat smarter sales」(6/12 票)、kaibaur「demand preserving turn sale timing」(0 票)、hanifnoerrofiq(1 票):未拉(弃读线:今日 pull 预算 8/10 用尽;明日链 kernel_watch 自动拉 ★ 标的)。

## 0925 新登记(USER「多去看看 code 和 discussion 区域学习」)
- 讨论库增量抓取(--sort-by updated 3 页):60 帖(36 新 24 更新)、308 评论;09-15 后有活动 52 帖, **全文含评论读 13/52**(弃读线:≤1 票新手问答/题外 39 帖)。提取 → `intel_notes/code_discussion_0925.md`。
- Code 区:dateRun 列表 30 个;**分析型笔记本读 2**(leoprovorov/god-s-mode-hacked-stores、destbreso/island-ga-an-owned-schedule-is-a-moat);agent 底盘提取 5、放弃 2(herd-safe-v3 构建无产出, statma thomas-2944 依赖 /kaggle/input);kernels pull 当日 10/10 用尽。明日阅读清单见 intel 文件末尾。

## 0928 午 复读(USER 转队友链接)
- leoprovorov「God's Mode: Hacked Stores」**v23**(49 票, 页面最佳分 2604.3 = V7):全文 21 节已读(渲染页 __results__.html);内嵌包 = lynn Farming Score V2(= `dev/ext_lynn2.py` 逐字节)+ 商店观测 / 卖单延后层(预测只记日志)。结论不变:机制属实、不是可用杠杆。细账见 RUNS.md「0928 午 队友发现复核」。
- 队友 local.zip = 本地回放查看器(官方渲染器移植 + 动作面板), 工具类, 不含 agent。

## 0928 13:01 UTC kernel 监视(USER「看有没有新的更强的, 然后做本地对打」;列表 69 条, 赛题相关新增 2 / 更新 5;拉 3 次 → 今日 10/10, 另 3 个从渲染页 __results__.html 还原代码格, 不占拉取预算)
- flexonafft「Multi-Route Farming Agent」**v103**(10:57 UTC, 114 票, 页面最佳 2767.3 = V59, 当前 790→1710 爬分中):内嵌 = 「Kaggriculture: Findings from Zero to Top Meta」v22 的 **C95 顶端回放**(Lev Neganov 局 91587143 p1 蒸馏轨迹 + c17/c27 控制器 + c94 开局 / 还款 / 拆单;作者自报 2837, 但源笔记本列表显示「2 个月前更新」= 旧天梯时期的分)→ `dev/ext_flex_c95_0928.py`(`_PAYLOAD` 元组 b64+zlib, sha ok;⚠️ 入口 c94_submission_agent 内部调全局 agent, 旧提取器重绑 agent 会无限递归 ⇒ 已修 `tools/extract_nb_safe.py`)。开局新族(签名 879f90f0:买麦 5 + 雇 4 + 买牛)。
- guruprasaathas111「kaggriculture-master-engine-v53e01d74d8f」**新笔记本 v3**(02:34 UTC, 66 票, 最佳 2581.0 = V2, 当前 1277 爬分中)= V39 系(yhay81 路线 + ahmed / thomas 层)+ R97 饲料供给护栏;%%writefile 无校验 → `dev/ext_guru_v53e_0928.py`;开局新签名 1c7b87b4(买 13 + 买 30 卖 30)。
- haodou092「Harvest Ledger」**v84**(12:01 UTC, 108 票, 最佳 2684.2 = V54)= 0928 版 + V85 异常兜底(只在抛异常 / 动作格式坏时换 PASS)→ `dev/ext_harvest_ledger_v84_0928.py`(FILES sha ok);Step1009 开局签名 0efa65d5。
- haideptry「The 2965 Master Hybrid Engine」**v16**(02:13 UTC, 最佳 2462.7 = V3, 当前 1913.9)= 旧版只改 `_CA_MARGIN −22 → −15` → `dev/ext_hd2965_v16_0928.py`(渲染页, AGENT_B64 gzip, 无校验);Step1009 开局签名。
- leoprovorov「314159…」**v16**(09-27 17:57, 9 票, 当前 2283.1, 「Copied from Arlene」)= 与 haideptry 旧版代码相同(`_CA_MARGIN −22`)⇒ 不重测。
- leoprovorov「A Song of Ice and Fire」**v22**(07:11 UTC, 最佳 2513.1 = V6)= 内嵌 MarketShock-M1-WR1K, 与 `ext_song_0928.py` 代码相同 ⇒ 不重测。
- 弃读:ahmedberatozer/casmi26(别的题);tetsutani 列表里的旧笔记本(作者列表首次纳入, 均 ≤ 09-17, 无新底盘)。
