# 讨论区提取 2026-09-15(7 帖全文含评论)

> 读取:2026-09-15 19:0x 本地。原文 = `.claude/skills/nvidia-kaggle-skill/data/disc_dump/<id>.md`(纯文本渲染, 共 730 行)。
> 覆盖:**7/7 帖正文 + 全部评论逐条读完**。弃读线:帖内图片(741258 三张训练曲线、741390 三张榜面截图、741414 一张海报)在文本 dump 里只剩文件名, **无法读图**, 涉图的结论一律标〔图不可见〕。
> 证据级别:本文件全部是〔纸面/外部〕级(他人战报), 按 doctrine 〇 须本机复现后才能进决策;凡本地已有实测的地方注明「本地对照」。
> 评分/终评机制的官方原文以 `kaggriculture_competition_overview.md` + `kaggriculture_timeline.md`(0904 抓取)为准, 帖内说法只作旁证。
> 与 0914 的关系:739273 / 740022 两帖主贴 0914 已读(见 RUNS 0914 晚 · `intel_notes/disc_739273.md` / `disc_740022.md`);本文对这两帖只补 **0914 之后新增的评论** 并把全帖的数字集中列一遍。

## 0. 一页速览

| 帖 | 作者(票/评, 日期) | 一句话 | 对最后两周的影响 |
|---|---|---|---|
| 741258 | KKY(21/11, 09-14) | RL 管线终于学到东西, 但对静态对手、300M 步后**饱和在终局钱 8 万** | RL 线截止前无威胁 |
| 741414 | RamónLópez(0/1, 09-15) | 推广自建网页回放分析器;**声称赛季 09-23 结束**(与官方 09-30 冲突) | 只值一件事:今天复核截止日 |
| 741390 | nofreewill42(0/1, 09-14) | 自家提交分数冲高后回落〔图不可见〕;「榜面是 Codex/Claude Code 士兵的战争」 | 回落 = 人群升级的常态, 用同段位胜率判提交 |
| 740588 | Varadaraj Borkar(2/14, 09-10→14) | 逐步复制对手不能保平;**destbreso:克隆队系统性地「卖单提前一回合」, 且在军备竞赛** | 镜像局胜负手 + 平局对高分方净负 |
| 739273 | sobameshi(34/18, +1 评) | 公开实现是单调梯子;**新增 Nathan Jacob:v40 血统 3/4 负局 = d1 牛死, 修复版已公开 fork-and-submit** | 人群灾难局将消失;藏牌者自述;刷带节奏 3 天 |
| 740022 | Roy Wei(30/24, +1 评) | 端到端 RL 90k vs 静态录带 122k, <10% 课程;新增评论零信息 | RL 线无威胁 |
| 741317 | Shair Khan(0/0, 09-14) | 新进者问「雇 >3 人是否值得 / 是否有人压对手卖单到 $1」, 无人答 | 无影响;问题在人群里早已解决 |

---

## 1. 741258 KKY「RL finally starts learning something!」(21 票 / 11 评, 09-14)

**(1) 一句话主张**:自建 RL 训练管线终于出现上升曲线;但对手是静态的, 作者自评「仍是笨策略」, 且不确定截止前能否调出有竞争力的版本(硬件 dgx spark「太慢」)。

**(2) 数字/证据**
- 纵轴 = 终局钱:「around 80,000 on 300M env steps」(KKY, 09-15 答 JJ)。
- 09-15 UPDATE:「policy seems to be saturated at 80,000 final money level」(KKY)— 300M 步饱和在 8 万, 已开新实验。
- 用时:「two weeks, 100+ exps」(KKY 答 Ankith Savio)。
- 训练设置:「trained with a static opponent」(KKY 主贴 UPDATE);无 BC 与否未说。
- 本地对照:8 万是**对静态对手的单席终局钱**。我方 j1cp 天梯双人局中位 99.6k(对手 83.0k, `ladder_0915.md`), 强录带对静态 ~122k(740022)。⇒ 该 RL 离 2000+ 段还差一档以上。

**(3) 评论里的策略/判断规则**
- BillDoser(▲2, 榜位未知):逐步 PPO 的早期动作拿不到未来回报的部分信用, 重启数次后改为 **「RL 只定当天计划, 交给确定性过程执行」**, 「This changes the game to 30 turns」。无分数。本地对照:与我方三层教义(意图/适应/执行)和 ARCH_0914「每日 h0 用引擎 rollout 选宏计划」是同一形态, 独立收敛。
- nofreewill42:「rooting for you, for a solo gold」— 暗示 KKY 在圈内被看好;KKY 当前榜位〔不确定, 帖内未给〕。
- 其余 8 条为祝贺, 无信息。

**(4) 对最后两周提交策略的影响**:无评分机制新信息。RL 线(本帖 80k 饱和 + 740022 的 90k)截止前不会进入 2400+〔推断〕;「日级决策 × 确定性执行」是多人独立到达的架构, 但本帖没有任何人拿出分数证明它在天梯上成立。

---

## 2. 741414 RamónLópez「Final week tool: replay analyzer to squeeze points」(0 票 / 1 评, 09-15)

**(1) 一句话主张**:推广自建网页工具 Kaggriculture Ops Lab(浏览器内解析回放 JSON:按作物/畜的净利、「decisions that cost you points」、多回放批量对比、榜面追踪与「campaign gallery」;自称 14 个分析脚本、8 种语言、开源)。唯一评论是作者本人引用 sobameshi 帖标题再贴一次链接 ⇒ 推广帖, 无第三方验证, 0 票。

**(2) 数字/证据**
- ⚠️「with the season closing on 23 September」(RamónLópez)。**与官方 timeline 冲突**:`kaggriculture_timeline.md`(0904 抓取)= Final Submission Deadline **September 30, 2026**, 23:59 UTC;10-01 至约 10-15 继续跑局至收敛。〔不确定〕可能是作者笔误或自设目标;但官方保留改期权 ⇒ **今天去 Overview > Timeline 复核一次**(见结论 3)。
- 其余无数字(海报图不可见)。

**(3) 策略内容**:无。

**(4) 对最后两周的影响**:工具功能(按品类净利、失分决策、批量对比)我方已有等价物(market_autopsy / `intent/replay_autopsy2.py` / `tools/ladder_readout.py`), 且外部网页不可审计, **不采用**。本帖唯一价值 = 提醒核对截止日。

---

## 3. 741390 nofreewill42「submission trend — is everyone catching up that fast really?」(0 票 / 1 评, 09-14)

**(1) 一句话主张**:三张截图(08-20 / 昨夜 / 今天)展示自家提交分数趋势, 文字只有「already started going down」「going down already」— 提交冲高后回落, 质疑全场是否真追得这么快。〔图不可见, 具体分数与幅度未知〕

**(2) 数字/证据**:无可读数字。唯一评论(作者自己, ▲2):「a war of Codex and Claude Code soldiers?」— 认为榜面是 LLM 编码代理在互卷。

**(3) 策略内容**:无。

**(4) 对最后两周的影响**
- 与 sobameshi 的波浪计时(源头公开后 ~1 天到峰、数天内衰退)和我方「录带半衰期 ~2 天」(doctrine 三.4)一致:**提交后分数回落是人群升级的常态, 不是自身退化**;判一份提交只看同段位胜率(`tools/ladder_readout.py` 已按段位读), 不看绝对分的走势。
- LLM 代理普及 ⇒ 公开的修补(如下文 Nathan Jacob 的 v40 修复)会在 ~24 小时内被人群吸收(Timbs 在 739273 的自述)。

---

## 4. 740588 Varadaraj Borkar「does copying opponent help?」(2 票 / 14 评, 09-10 → 09-14)

**(1) 一句话主张**:楼主问「局内能看到对手每一步动作, 逐步复制能否至少保平(平局也得分)」。评论共识:不能——看不到对方农场状态、同回合同时行动、杂草随机、镜像倾销双输;且平局不涨分。

**(2) 数字/机制说法**
- De DQ(榜位未知;后有 istinetz 评「thanks, Claude」暗示其回答是 LLM 生成, **可靠性低**):只见动作不见状态(钱/作物/地);「you see their action next turn, not same turn」;把对手动作当行情信号——对手上回合买 50 麦 → 供给 ~3 回合后到 → 先卖;「build a solid market-timing bot first」, 对手建模是 Tier 2。
- 守银摄金难铜(▲1):「A draw causes the higher-rated player to lose points」, 差距小时影响不大 — 与官方「Ties will generally pull ratings closer together」一致。
- Roy Lampe:杂草随机长出, 对手能种的格你可能要先 DIG ⇒ 逐步复制会断链。
- Omkar Kadam(09-14):抄代码不改的人很多, 「score will fall as other people are also copying」。

**(3) 资深选手(destbreso, X-ray 工具作者, 09-11)的判断规则 — 本帖最值钱**
- 「Draw simply means... the opponent is playing the same agent as you」:平局 = **确定性地检测到镜像**, 「an easy feature to exploit」。
- 最常用的利用法:「simply to advance the sales by one turn」— 卖单提前一回合, 对手同品价格被你压低, 每笔小赚;前提是提前的那笔卖单「doesn't break the financing chain」。
- 「the cloning teams are doing this systematically」, 「easy to verify」;并有「arms race」:克隆 A 加反制 → 克隆 B 反反制 → ...;「other, more sophisticated ways」未展开。
- 本地对照:这正是我方 0914 合壳(SELL_LEAD + SELL_FIRST + lead8 跨排水)的机制, 镜像 80/80(memory `mirror-match-sell-shells-0914`);引擎根据 = `ENGINE_RULES.md` L568-584 逐件锁步、p0 先于 p1 提交。destbreso 的增量信息是:**人群里 lead-1 已是标配, 且在互相反制** ⇒ 我方 lead8 对「也提前」的对手是否仍占优〔待本机复现〕。

**(4) 对最后两周的影响**:2300-2400 段对手大多同血统(j1cp 8 负里 7 局同血统, 差 1-5k;`ladder_0915.md`), 镜像局 = 顶端主战场;平局对高分方是净负 ⇒ 不能出现确定性平局;卖单提前是镜像局胜负手, 而对手的壳也在演进。

---

## 5. 739273 sobameshi「I came here to build a farming agent...」(34 票 / 18 评;0914 读时 31 票 / 17 评)

**(1) 一句话主张**(0914 已读):公开实现之间是一把**单调的梯子**而非石头剪刀布——更新的强经济几乎总是胜过旧的, 排序 ≈ 平均终局钱;录带波浪由极少数源头驱动;作者两个提交 = 录带路由器(~400 名)+ 自研实时 agent(1640 分 ≈ 2000 名)。

**(2) 数字/证据(全帖集中, 含 0914 已读)**
- 循环赛:「14 public implementations... 96 fresh seeds, both seats」;「no intransitive triple」;91 个时序对里「the newer implementation beat the older one in 86」;「Adjacent generations typically won 60–80%」, 隔两代 90-100%;排序与平均终局钱高度一致(sobameshi 主贴)。
- 日包:19 个日包里开局占比一旦 <5% 从未回升;波峰在源头公开后 ~1 天, 数天内衰退;09-02 日包最常见开局来自一支强队的单局回放, 18 队在放, 少数逐字放满 720 步。指纹 = 前 120 个动作。
- sobameshi 09-13:录带路由器 ~400 名, **每 ~3 天更新一次、每次 ~30 分钟**, 流程 = 取一个更强的公开基线 → 固定修改管线 → 提交;实时 agent「around 1640 score, roughly around rank 2000」;「even against an opponent that simply PASSes」, 实时 agent 终局钱仍输强录带 ⇒ 转攻 market interpretation / capital allocation / worker efficiency。
- Prema Ananda(09-13):自研实时 bot ~1200 分。cygn(09-03):自己曾 top 10, 「85% of people do it like this」(录带)。
- **★ 新增(09-14, Nathan Jacob)**:看 Ahmed v40 血统的天梯回放, 「3/4 of losses had the same bug」= d1 两头牛死, 因录带漏了一次 FEED;「Each dead cow = $12–32K lost」;自建「LB-identical games」本地竞技场后「4 fixes kept, 12 reverted」;「patched v40 beats Ahmed's new v41 23-7 in H2H」— v41 用保守融资(少赚钱)绕开牛死, 补丁版直接把牛喂上。公开了 fork-and-submit 笔记本 `nathanjacob/no-cow-left-behind-v40-autopsy-fix` 与测试框架 `nathanjacob/colosseum-876-2600-agent-testing-framework`(名字暗示一个 876-2600 分的对手面板)。
  - 本地对照:与我方 0914「开局现金刀锋」同一症状族(血统 d1 牛损失;memory `opening-cash-knife-0914`:d0 剩 $22 → d1 雇工 $4 被拒 → 牛出逃, 天梯 3/16 局中招)。他说的机制是「漏 FEED」, **是否与我方查到的雇工被拒是同一根因〔不确定〕**。「4 留 12 回退」与我方 15 旋钮 14 负同型。

**(3) 顶尖/高票评论的判断规则**
- Yusuke Hayashi(▲3;疑为 yhay81 = 我方 vT7 路线血统的 shop-router 作者〔未核实〕):自己也做录带类 agent, 但希望人群尽快爬到天花板, 让录带收益递减、实时 agent 相对增值。
- sobameshi(▲1):「the interaction surface between two agents is simply smaller than it looks」;「strong underlying economy first, then a relatively thin adaptive layer」;针对录带/近镜像对手加的小反应层让那些对局明显好打, 但「That reactive layer alone has never been enough」进 top 100。
- Michael Timbs(09-08):「the entire field copied me within 24 hours」, 于是一周多不再提交 — **藏牌者的自述**;并指出 SpaTaro 是 top 10 里第一个非录带者, 每一局都打出不同策略。本地对照:RUNS 0914 前十 = 反应式 6 / 路线 4, SpaTaro 在反应式组。
- Chris Is Kaggling(09-05):靠录带最终取胜 = 「early-game winning streak luck」+ 「late-game rock-paper-scissors luck among same-generation tapes」;预计终局是实时 agent 与其录带共存。
- Justin Gao(09-08):planner/scheduler/worker 三层实时系统仍达不到录带效率, 称之为「the paradox of this game」;sobameshi 回:有效改进都要跨层同时改, 归因变难;新一代公开非实时方案已是「tape + mechanism」(路由器/状态依赖逻辑选轨迹)。

**(4) 对最后两周的影响**
- **人群升级节奏**:中游队伍 ~3 天刷一次带、30 分钟一次 ⇒ 每出现新公开强经济(aurax7 v5 / Ahmed V43 / Nathan 修复版 v40), 2000-2400 段整体上一级, 峰值滞后 ~1 天。
- **藏牌是实存行为**(Timbs 停交一周以上) ⇒ 榜面是下限(与 memory `hidden-field-doctrine` 一致), 决赛周会有未见过的对手。
- **Nathan Jacob 的 fork-and-submit 修复** ⇒ v40 血统的 d1 牛死灾难局会在几天内从人群里消失, 我方靠对手自爆拿到的胜局减少;他的 23-7 只在 v40 vs v41 之间, 不是对我方的读数。
- 终评是锁定后 ~2 周的 Bradley-Terry 锦标赛(官方 overview):Chris 说的「同代录带石头剪刀布运气」在 BT 大样本下会被部分抹平〔推断, 不确定〕。

---

## 6. 740022 Roy Wei「My experimentation with RL」(30 票 / 24 评;0914 后仅 +1 评)

**(1) 一句话主张**(0914 已读):端到端 RL(RTX 3090, 无 BC)对一条公开静态录带训练, 钱差在收窄, 350M 步 <10% 课程, 远未收敛;无自博弈/无测试基准, 作者自己也「couldn't vouch that RL works」。

**(2) 数字/证据**
- 「model ~90K v.s. static ~122K」;「350M env steps... less than 10% of the whole curriculum」(Roy Wei 主贴)。
- 「70K against the static agent published yesterday」(Roy Wei, 09-08, 对 09-07 公开的静态 agent, 未拟合)。
- Timme:「just broke 30k without behavioural cloning」。
- 下一步:对多条录带组 league 训练;c-number 问是否测过对 yhay81 shop-router-0909 的胜率 → 「Not yet」(09-10)。
- **0914 之后新增评论仅 1 条**:オグリキャップ(09-15)重复 Gengsr 的中文提问「你是用强化学习到现在的排名吗」, 无回答, **零新信息**;票数不变(30)。

**(3) 高票评论的判断**
- Mengfei Li(▲7;若与天梯 #2 反应式 agent 作者同名同人〔未核实〕):「I'd rather invest time in RL」而不是从回放逆向工程 — 顶端反应式作者表态看好 RL, 但没有给出自己的 RL 结果。
- JB Bryant(▲4):「I think I may have found the signal」, 无细节。
- destbreso:对静态录带训练有「representation bias」, 建议从回放片段合成会反应的对手来训练。

**(4) 对最后两周的影响**:两条 RL 线(Roy Wei 90k / KKY 80k)都停在对静态对手的单席终局钱 ≤90k, 无 league/自博弈, 截止前进入 2400+ 的概率低〔推断〕;我方不为此分配算力。

---

## 7. 741317 Shair Khan「Quick math check on fib(n) labor scaling vs land amortization」(0 票 / 0 评, 09-14)

**(1) 一句话主张**:楼主的本地自博弈分成两派——「lean single-farmer animal compounding」vs「multi-hand aggressive land clearing」;认为 fib 雇工费让 >3 人「drain 12+ coins/day just on startup」;问 (a) d10 后多雇工是否净正、还是该把钱锁进买地($1k/$2k/$4k)+ 高阶畜产品;(b) 顶级策略是否利用「1-unit-at-a-time concurrent market queue resolution」把对手卖单压到 $1 地板;求「Day-15 marginal utility threshold per tile」。**无人回答**。

**(2) 数字/证据**:fib(n)=1,1,2,3,5,8,13(与 `ENGINE_RULES.md` L293 一致;累计 1,2,4,7,12,20 ⇒ 「12+」对应第 5 人);象限价 1000/2000/4000(与 L279 一致);24 步/天。其余全是提问, 无数据。

**(3) 顶尖回复**:无。本地已知答案(**不是帖内信息**):顶端全部多雇工——keiz 12 人 d11 起、Riva d0 雇 7、j1cp 负局对手 10.6 人/日;fib 前 6 人合计仅 $20, 相对 $25-250/件的产品可忽略 ⇒ 2000+ 段不存在「单人畜群复利派」。问题 (b) 的答案 = destbreso 在 740588 的「卖单提前一回合」, 机制在 ENGINE_RULES 逐件锁步。

**(4) 对最后两周的影响**:0 票 0 评 ⇒ 无。它只说明新进者仍在纠结人群早已解决的问题, 尾部人群两周内不会威胁 2000+ 段。

---

## 对我们的 3 条可执行结论

1. **镜像局军备竞赛要重验**(destbreso 740588 + j1cp 负局结构):2300-2400 段对手多为同血统, 而「卖单提前一回合」已是克隆队标配且在互相反制。动作:用 vt7_mirror + h2h 尺(SE ~480), 对手换成最新公开壳(aurax7 v5、Ahmed V43、Nathan 的 patched v40)和「lead-1 / lead-2 版本的自己」, 量 lead8 是否仍 ≥80%;同时确认没有任何对局会退化成确定性平局(平局对高分方净负)。不过闸的壳不进终版。
2. **人群将在几天内上一级, 先换对手池再评候选**:sobameshi 的刷带节奏(3 天/次, 峰滞后 1 天)+ Nathan Jacob 09-14 公开的 fork-and-submit 牛死修复 + aurax7 v5 / V43 已公开 ⇒ 我方靠对手 d1 自爆拿到的胜局会消失。动作:把 patched v40 / V43 / v5 加进 elite 留出池(FIX_SHOPS=1), 重读 j1cp 与 t5 系候选的同段位胜率;按明日 kernel 预算拉 `nathanjacob/colosseum-876-2600-agent-testing-framework`(**先读代码是否写文件, 不直接执行**), 看其 876-2600 面板能否补我方标定面板(memory `local-ruler-vs-ladder`)。
3. **提交节奏:藏到最后窗口, 但先把截止日核实**:Timbs 停交一周以躲抄袭、Chris 指出录带终局靠同代运气、终评是锁定后 ~2 周的 BT 锦标赛(官方 10-01 至 ~10-15)。动作:(a) **今天核对 Overview > Timeline**——741414 说 09-23, 缓存(0904)说 09-30, 若真提前则 PRIZE_PLAN「09-27 前交终版」整体前移一周;(b) 终版两份继续不公开、不早交, 按 PRIZE_PLAN 窗口提交, 提交前跑 `tools/precheck.py` 四层;(c) RL 线(KKY 80k 饱和 / Roy Wei 90k)截止前无威胁, 不分配算力。提交仍须 USER 明示批准(doctrine 六.1)。
