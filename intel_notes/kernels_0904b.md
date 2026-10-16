# Kernel intel 0904b — 4 篇高票 kernel 精读(含 2 次去重发现 + 2 次替补)

> 读法:`nvidia-kaggle-skill/scripts/kernel_read.py`,`--competition-id kaggriculture`,7 次成功拉取 + 1 次 403,共 8 次 API 调用,间隔 ≥3s,无 429/限速。
> 先读 `FOUNDATION.md`(前150行)+ `intel_notes/DIGEST_0904.md`,本note只记「新增或矛盾」,不复述已知机制。
> 证据分级按 kaggri-doctrine 〇:本文所有 kernel 自报数字一律 **[外部]**,落地前须本机复现。

## 0. 矛盾旗标(先说最重要的两条)

**① 任务给的「pilkwang 未读」是误判,不是新证据。**
`pilkwang/kaggriculture-structured-economic-policy` 抓下来一读,markdown 第一句就是 "This version ships a fork of Kaito Fukami's public v58 agent...unchanged except for a loader shim",main.py 头部断言 `EXPECTED_SOURCE_SHA = b041058ec187a8d0a01edc0eab8de068b53deca3e6c1973faf74ace6916ddcb9`,cell 数(14=7code+7md)与我方 `intel_notes/pk58_v58_fork.md`(0904 02:30 精读,来源标注 "Version 11, sha256 b041058ec187...")逐项对上。**这就是同一份代码**,不是新内容。判断:上次索引记的是内部代号「pk58」,没人把它反查回完整 slug,所以这次任务分派时被当成"未读"派下来了——不是数据本身变了。本 note 对 kernel 1 只做**轻量复核**(见 §1),没有重跑 39% 逐字精读。

**② 替补 1(flexonafft)也是去重,不是新内容。**
按任务给的替补清单拉了 `flexonafft/kaggriculture-adaptive-farm-intelligence`,markdown 只有一句 "Exact, self-contained packaging of the public Farming Score V5 timing route",代码是单个 gzip+base64 tar 包。包内 `EXPECTED_MEMBER_HASHES` 列出的文件名——`e749a_niklita_consensus_network.py` / `e750a_place_funding_repair.py` / `e766a_universal_kenjo_medoid.py` / `e773a_demand_aligned_pasture_network.py` / `e774a_terminal_animal_frontier.py` / `e775a_latent_pasture_activation.py` / `e776a_engine_exact_latent_pasture.py` / `artifacts/e706_top10_tapes/episode_101408728_seat1.py` / `artifacts/e751_current_top10_tapes/episode_102192548_seat1.py` / `configs/server_environment_20260807.json`——与 `SOURCES.md` 里"indarkarhana TOP10 归档"的文件清单逐个相同。**这是我方已持有归档的另一层打包壳**,不解码(遵守任务指示),换第二个替补。

**③ premaananda108 给的 slug 打不开(403),不是弃读——是 slug 缺后缀。**
任务给的 `premaananda108/economics-driven-rule-agent-ecobot-v7` 拉取返回 `403 Forbidden`。本地 `kernels.db` 缓存查到正确 slug 是 `premaananda108/economics-driven-rule-agent-ecobot-v7-arena`(标题 "Economics-Driven Rule Agent (EcoBot v7) + Arena",票数 38,与任务给的票数吻合),换正确 slug 后成功拉取。**未启用任务给的替补清单**,因为这明显是同一个 kernel 的正确地址,不是内容不存在。

**实际取样**:kernel 2(boatlee)· kernel 3(kaitofukami 原始笔记本)· kernel 4(premaananda108,slug 已订正)· 替补 2(busyaprime)= **4 篇真正新读**。kernel 1(pilkwang)与替补 1(flexonafft)记为去重确认,附简报,不占"4 篇新读"名额。

---

## 1. `pilkwang/kaggriculture-structured-economic-policy`(99 票,轻量复核)

**(a) 是什么**:kaitofukami v58 的逐字节分叉(fork 作者自称"only added a loader shim"),102 votes notebook wrapper。架构 = 5 层历史版本(v51→v54→v55→v56→v57→v58)俄罗斯套娃叠加,最终生效 v58:10 条命名 719 步动作带 + 4 个可观测检查点(72/96/144/360 步)做"minimax 延续选路"(离线选路标准,不是在线搜索,见 §3)。完整架构已在 `intel_notes/pk58_v58_fork.md` 记录。

**(b)-(e)**:见 `pk58_v58_fork.md`,本次复核未发现该文件与本次抓取内容有任何字节级差异(sha256/cell 数/markdown 首句全部对上)。**新增的唯一信息**是原笔记本自己没写的一句话——这次抓到的 markdown 明确写了它 fork 自 "kaitofukami/238-238-known-streams-v58-minimax-closed-loop"(见 §3,现在我们手上有这条上游本身的一手笔记本了)。

---

## 2. `boatlee/v29-r1-adaptive-market-hysteresis`(65 票,新读)

**(a) 是什么**:一个纯市场层控制器包在一个"三象限高产量生产程序"外面。2 cell(1 md + 1 code),code cell **整体是一个 gzip+base64 tar 包**(`PAYLOAD` 变量,约 290 行 base85 文本,`EXPECTED_SOURCE_SHA`/`EXPECTED_ARCHIVE_SHA` 两个哈希断言),**未解码**(遵守任务指示,只记角色/大小)。生产路线本身**不是 boatlee 原创**——markdown 直说 "The production trace was reconstructed from completed public replays of RngRng submission 55948382, including episodes 104679155, 104689164 and 104691666",boatlee 在其上叠加的是"adaptive market hysteresis"这层。这再次印证了本项目已知的"榜顶是少数血统互相转手"的结构(不算新发现,是又一个实例)。

**(b) 具体规则(全部来自 markdown 原文,无法核对到代码里的具体数值,因为 main.py 是密文块)**:
- **Inventory pressure**(库存压力):综合 shed 库存、随身库存、计划中的需求、公开市场库存;"pressure must persist before it changes a sale"——即需要压力**持续**若干回合才触发动作,防止单回合噪声来回翻转策略(hysteresis 的字面含义)。
- **Price-gated tranches**(分批限价出货):MILK/WOOL/STRAWBERRY/MELON 按"有界批次"出货,逐品种的储备量随赛季**渐进收缩**,同时有一道"价格闸"防止在低价区就倾销;"every extra unit is charged against a per-item budget"。
- **Public market flow**(公开市场流量估计器):对公开市场库存变化做**衰减估计**(decaying estimate of external supply),这个估计值改变的是"出货阈值",不改变生产路线本身。
- **Mirror-safe hysteresis**(镜像安全滞回):当双方公开可见的生产形态/劳力/地块在某检查点接近时,**保持保守的计划出货路径**,不去追同一个公开信号——"避免两个相似的农场对同一个公开信号做出同样超量的出货反应"。
- **Progressive liquidation**(渐进清算):赛季末储备与价格门槛逐步放松,切到"有界的尾部清算"(bounded tail liquidation),防止有价值的库存卖不出去。
- **评测协议原文声明**:`kaggle-environments==1.32.7`——**这是当前/最新版本**(08-15 补丁),不是过期数据,不用打"平衡补丁前"的弃读标。

**(c) 证据质量**:全部 [外部] 自报,无法核实到代码。给出的表格:
```
Version   Games  W/T/L      Paired +/0/-  Mean margin   P10        Worst
V29-R1    108    106/0/2    53/0/1        +23,314.9     +6,447.1   -20,220
V24-RC1   108    87/8/13    42/6/6
```
以及分层同日天梯读数(Top-20/score-stratified 1500-2799/higher-fidelity/8 个 V28 online-loss families 四个面板,规模 91-310 局不等,自称 W/T/L 全部零负或近零负)。**评价**:自报规模不小(千余局量级),但完全没有第三方可核验渠道,且候选池构成(V19/V20/V21/Moon V56/Kaito V37/48/Nikita/HealthStone/Rayk C18)全是**同类公开血统互测**,不是真人天梯——doctrine 铁律"自家血统互打不构成强度证据"直接适用。

**(d) 取长**:上面 5 条市场层原则(压力持续性/分品种限批出货+渐进储备/衰减外部供给估计器/镜像感知滞回/渐进转尾部清算)**全部是原理级、可迁移到我方自己的市场层,或迁移到给一条固定磁带(如 yhay81 r5)加一层市场修正**——这正是任务上下文里"改进公开磁带 agent 的市场层"要找的那类东西。其中"mirror-safe hysteresis"直接对上我方已知的**未解开的问题**(`kaggriculture-lane.md`/FOUNDATION §"同策略同时买同种会撞":镜像局两席同时补羊→毛塌→$38k,标注"L3 未解题")——这是本次读到的**最有价值的单条**,见综合意见 #1。

**(e) 不学**:①具体数值(压力持续多少回合、批次上限、衰减系数)全部锁在密文块里,拿不到,**不要臆测常数**;②它的生产路线本身是"嫁接"来的(RngRng 磁带),不要把整个 V29-R1 当模板抄——doctrine 嫁接定律只允许"选择或读源码后重新实现",这份源码读不到;③千余局的自报胜率不构成任何决策依据,只作为"这套市场层原理值得一测"的动机来源。

---

## 3. `kaitofukami/238-238-known-streams-v58-minimax-closed-loop`(44 票,新读——v58 本尊,非分叉)

**(a) 是什么**:v58 本尊的作者一手笔记本,11 cell(8 md + 3 code),比 pilkwang 的分叉多 4 个 markdown cell 的作者自述,信息密度显著更高。架构与 `pk58_v58_fork.md` 记录的**完全一致**(sha256 逐位相同,已在 §0① 核实),本读的价值在于**markdown 里的开发者自述**,pk58 笔记当时只读了分叉版精简过的说明文字,没有这些内容。

**(b) 具体规则/数字(全部来自 8 个 markdown cell,逐 cell 全读)**:
- **v57 的失败清单**(cell "1. What failed in v57"):Alex Paul(FARMERS/PIZZA)−1,465、UncleWKTK(BAKERY/BAKERY)−1,433、One Zero001(SMOOTHIE)−858、guoziyi123456(YARN/BRUNCH)0——4 场记录在案的负/平局,margin 精确到个位。
- **四个检查点的判据一览表**(与 pk58 笔记核对一致):step 72=店+双方现金+对手资产+市场库存;step 96=两种已知 YARN 状态;step 144=第二店延续(当 step 72 判据不明确时);step 360=公开农场逐字段镜像持续。
- **"minimax" 具体案例**(cell "2. The hard part"):Pico/Refrain/xiongrui/edteoh 四个对手在 step 72 的 ICE 分支上**公开签名完全相同**,但最优应对相反——v57 backbone 对 Pico −462、对 xiongrui +1,429;"direct recovery" 对 Pico +3,721、对 xiongrui −4,781(regression 更大)。v58 的解法 = 在所有兼容延续里选 worst-case 最优的一条,**代价是把 step 689 的一笔 15 单位 SELL 挪到 690**——就这一处改动,四个原本互斥的对手 margin 变成 Pico +333/xiongrui +2,126/Refrain +2,104/edteoh +1,936,全部转正。
- **诚实的动态评测(cell "4. Evaluation contract")**——**这是本次读到的最罕见、最有价值的一条**:作者自己额外跑了 6 个新种子的动态对局,结果 v58 vs v57 12 局 = **2 胜 8 平 2 负,win value 50.0%,mean margin +998**;v58 vs 自己 6 局 = **全平**。作者原话:"So v58 preserves the predecessor dynamically; it does not establish universal dominance."——即headline 的"238/238"只在**回顾性、已知冻结流**上成立,一旦换成真正陌生的动态种子,v58 相对 v57 只是打平(50% win value),自我对局甚至完全对称。
- **溯源链**(cell "6. Public provenance"):Islet(episode 103819410,骨干路线来源)、Yukino(episode 103808285,兼容延续族来源)、Georgy Mamarin(方法论:**"team- or seed-grouped validation can leak the same turn-200 action stream across folds"**——按队伍/种子分组做验证会在不同 fold 间泄漏同一条 turn-200 动作流)、Rayk Kretzschmar、beicicc(C20 Exact Replication Control)、prvsiyan。**Georgy Mamarin 这条方法论提醒与我方 doctrine 搜索三条硬规矩①"训练块/验证块/判决块永久分离"是独立收敛的外部佐证**,不是矛盾,是加强。
- **精确工件契约**(cell "7. Exact artifact contract"):main.py 315,484 字节,SHA-256 `b041058ec187...`,**"embedded routes: 719 × 9"**——注意这与 pk58 笔记数出的"12 段独立压缩块、去重后 10 条命名路线"**不完全对得上**(9 vs 10),推测是命名路由表里有条目共享同一段底层动作数组(只是残差控制器配置不同),没有进一步解压核实,原样记录这处数字分歧,不强行调和。decision checkpoints 72/96/144/360(与 pk58 笔记一致)。依赖仅 Python 标准库。**延迟实测**:0.27s import,0.23s 最坏 warm-up action——具体数字比 pk58 笔记里"低于 1s"的定性描述更精确。
- **最后一个 code cell**是官方 loader 冒烟测试:`get_last_callable` 加载、`make("kaggriculture", configuration={"seed": 580902})`、断言 `action` 含 `farmer/hands/market` 三个 list——标准动作 schema,与我方已知一致,无新信息。

**(c) 证据质量**:**本次 4 篇里最诚实的一份**。headline 数字(58/58、238/238)明确自称"retrospective, not holdout"(作者原话),并且**主动补充了一组会拉低自己结论的动态数据**(50% win value vs 前代、自我对局全平)。这种"自曝短板"的自报比 boatlee 的纯正面表格可信度更高一档,但仍是 [外部],且仅 12+6=18 局动态样本,规模远不够定论。

**(d) 取长**:①Georgy Mamarin 的验证泄漏提醒(见上,加强我方既有纪律,不是新动作项);②控制器摊销预热模式(每回合建 1 个、边建边补历史重放)在 pk58 笔记里已经取过(H3),不重复列入本次综合意见;③"诚实动态评测"本身是一种**可以直接照抄的自我审计习惯**——我们评审自己候选时,除了对已知语料的回归測試,也应该像这样对一小批全新种子跑一次"对上一代"和"对自己镜像"的诚实对照,并把结果原样写进候选记录,即使它拉低我们自己的headline。这是流程建议,不是参数,未列入综合意见的 5 条(那 5 条要求"exact change"),但值得记一笔。

**(e) 不学**:与 `pk58_v58_fork.md` §4 完全一致(精确签名匹配/镜像克隆检测/具体常数/把"minimax"误读成在线搜索),不重复展开。

---

## 4. `premaananda108/economics-driven-rule-agent-ecobot-v7-arena`(38 票,新读——**唯一一份非磁带的反应式规则 agent**)

**(a) 是什么**:与前三个完全不同的架构——**没有任何动作带/压缩块**,15 cell(9 code + 6 md),`%%writefile main.py` 单文件、纯标准库、完全可读的 Python(约 2780 行 main.py + 一个独立的 `arena.py` 竞技场脚本)。核心是"每小时从 obs 现开"的纯反应式规则系统:①一次性 Day-0 开局爆发;②每回合重算的宏观规划器(NPV 贪心分配,不是"每日"或"事件触发"重算,是**每次调用都重算**);③一次性 50% 畜群下修阀门;④真正的 VRP 每日调度(parallel cheapest insertion,不是优先队列);⑤按空间容量触发的地块扩张(非日历门控);⑥四阶段作物传送带(瓜→莓→麦→清算);⑦二分搜索限幅出货。模块划分清晰:`constants.py`/`market.py`/`navigation.py`/`farm.py`/`dispatch.py`/`evaluator.py`/`main.py`(cell 行号即模块注释标注的行号,下同)。

**(b) 具体规则与数字(全部来自单个 main.py cell,按模块列出)**——**本次读到的数字密度最高的一份**:

*constants.py*:`TOTAL_DAYS=30` `TURNS_PER_DAY=24` `PURCHASE_HOUR=21`(全天只在这一小时做 BUY_SEED/BUY_ANIMAL/BUY_LAND 决策,理由是"等到当日 SELL 收入到账后再评估,而不是拿 24 次里凑出来的零散现金决策")`MAX_MARKET_ORDERS=10` `MAX_HANDS=13` `I0=10000` `TOWN_SHOP_UNLOCK_INTERVAL=3` `MAX_SHOP_UNLOCKS=8` `RECOURSE_PROBABILITY_THRESHOLD=0.5` `LIQUIDATION_DAY=28` `LAST_DAY=29` `MELON_LAST_PLANT_DAY=18` `STRAWBERRY_LAST_PLANT_DAY=14` `WHEAT_LAST_PLANT_DAY=26` `PASTURE_RESERVATION_LAST_DAY=16` `MAX_TOTAL_HERD=18` `HAND_COST_PER_ANIMAL_DAY=2.0` `SEED_PURCHASE_CASH_RESERVE=200.0`(仅第4-27天生效,0-3天和28-29天不留现金储备)`FEED_WHEAT_RESERVE=4` `FEED_WHEAT_RESERVE_MIN_RATIO=2` `FEED_WHEAT_SELL_RATIO=4`。

*CROPS 表*(seed_cost/base_price/first_yield_day/max_yield_day/其余):WHEAT(10/25/2/4,max_units 4→6施肥)、CARROT(20/35/2/3,max_units 3→4)、TOMATO(50/60,ongoing,yield_days=[8,9,10,11])、STRAWBERRY(100/120,ongoing,yield_days=[10,12,14,16])、MELON(80/250/10/10,bonus_start_day=6,max_units 6→6,施肥不加量,与其余作物"施肥提升上限"模式不同)。**这些数字与我方 FOUNDATION 已知的官方 How-to-Play 数字(麦2-4/max6、莓龄10/12/14/16、番茄8-11)逐项对上,MELON/CARROT/TOMATO 的 seed_cost/base_price 是新增的具体数字**。

*MARKET_PARAMS 表*(base/T/below_func/below_target/above_func/above_target,below=库存低于 I0 的稀缺侧,above=过剩侧):
```
WHEAT       25  T=400  below=sqrt  0.80  above=log    0.20
CARROT      35  T=450  below=hinge 1.00  above=sqrt   0.70
TOMATO      60  T=200  below=hinge 0.40  above=sqrt   0.60
STRAWBERRY 120  T=100  below=sqrt  0.70  above=linear 1.60
MELON      250  T=300  below=log   0.20  above=sq     3.60
EGG         50  T=332  below=hinge 0.40  above=log    0.20
MILK       160  T=122  below=sqrt  0.60  above=linear 1.60
WOOL       200  T=105  below=log   0.20  above=sq     3.20
FERTILIZER 100  T=200  below=linear 0.40 above=linear 0.40
```
**T 值与 FOUNDATION 里"官方 How to Play"给出的莓/奶/毛/瓜/麦/蛋/肥 T 值(100/122/105/300/400/332/200)逐项精确对上**——这是独立信源的强交叉验证,不是矛盾。但**每个品类"稀缺侧/过剩侧具体用哪个形状函数"这层颗粒度是本次新增**,比 FOUNDATION 现有的定性描述("稀缺侧用hinge")更细,且实际并非所有品类稀缺侧都用 hinge(WHEAT/STRAWBERRY/MILK 稀缺侧是 sqrt,MELON/WOOL 稀缺侧是 log)——**这套具体函数分配是这份 kernel 自己反推/调参出来的,[外部] 级,未经我方引擎验证,不能直接当真值抄,但值得作为一组已标定候选去对照验证**。

*FIBONACCI_HIRE_COSTS*:`(1,1,2,3,5,8,13,21,34,55,89,144,233,377,610,987,1597,2584,4181,6765)`——20 项,比我方已知到第 12 项(144)更长,后续 8 项(233...6765)是新增。

*market.py*:`market_price()` 公式与 FOUNDATION 记录的官方公式一致(I0 中心、below/above 分段);hinge 具体实现 `u=x/T; hinge(x,T)=u+8*max(0,u-1)^2`——**8 这个系数是本次唯一给出具体数值的 hinge 参数**,此前 FOUNDATION 只知道"拐点后二次陡增"的定性描述。

*evaluator.py*(核心,cell 行号约 1679-2780):
- **需求乘数**:`demand≥12→×1.6`,`demand≥6→×1.3`,否则若`稀缺度>0.6×T→×1.4`,否则`×1.0`。
- **AP(劳力预算)边际雇工成本**:`_DAILY_AP_USAGE={COW:3.3, SHEEP:3.25, GOOSE:4.0, STRAWBERRY:1.5, TOMATO:1.5, CARROT:1.6, WHEAT:1.5}`(未列品类默认1.5);每个雇工预算 **22 AP/天**(`hands_before=ceil(current_ap/22)-1`);买入某候选前先算它会不会把总 AP 推过下一个雇工门槛,若会,则把新增雇工的边际 fib 成本**倒扣进这个候选的 NPV**——即"这只羊/这块地看起来利润为正,但买了它会逼你多雇一个人,这个人的工资要算在这只羊头上"。
- **畜群/作物贪心分配循环**:每回合最多循环 60 次,每次挑当前候选池里 `daily_profit` 最高且 `npv>0` 的一项"买入"(累加进内存计数器,不是真下单),直到无正收益候选或触达 `planned_tile_capacity`,循环结束后才把累加结果转成真实 `BUY_*`/`BUY_SEED` 订单——是一个**逐日重算、不记忆昨日决策**的贪心背包分配器。
- **畜群上限分层**(COW):`milk_demand<6→(4 若店概率≥0.5 否则 2)`;`<12→6`;否则 `min(14, 2+⌊demand/6⌋×4)`。(SHEEP):`0家YARN店→(4 若店概率≥0.5 否则 2)`;`1家→4`;`≥2家→min(8, 店数×4)`;**若 COW 的 NPV 已经算出为负,且(有YARN店 或 WOOL需求≥6),则 SHEEP 上限直接放宽到 MAX_TOTAL_HERD(18)**——"牛不赚钱就all-in转羊"的替代品切换阀门。(GOOSE):无蛋店时若开店概率≥0.5 则下限设 2,上限 `max(蛋需求, 下限)`,同时被鸡舍容量卡住。
- **未开店但高概率的处理**:`shop_type_probability = 1-(1-成员店数/8)^m`,`m`=到某截止日为止还剩几次开店抽签(每 3 天一次,共 8 次)——**这是二项分布闭式解**,比我方 FOUNDATION 已知的"未开店×类型概率×半权"(vN9f)启发式精确。
- **地块扩张触发**:`is_capacity_constrained` = (`总需求地块≥当前容量 且 利用率≥0.8`)或(`空地≤2`)或(`已占牧场超过牧场簇容量`)或(`鹅数超过 2×已开象限数`)——四个 OR 条件任一命中,且现金覆盖下一象限成本时触发。
- **地块成本表**:`{1:1000, 2:2000, 3:4000}`(买第 n+1 个象限时,n∈{1,2,3} 对应的价格),**开象限固定顺序 NE→SW→SE**。逐行读代码发现:触发第 4 象限(SE)购买的分支条件是 `target_quads>=4`,但 `target_quads` 的计算逻辑**只在已解锁象限数<3 时才会把它设成"当前数+1"**——已解锁 3 个之后这段代码整体跳过,`target_quads` 永远停在 3,**第 4 象限在这份代码里事实上永远不会被买**(不确定是刻意还是遗留 bug,原样记录)。这与我方 doctrine 已知的"第四象限全负"(Rayk 450局)结构性吻合,算独立佐证,不是新发现。
- **化肥出货储备**:`fert_to_sell = max(0, 仓内肥 - (今天到期数 + 明天到期数))`——只精确保留今明两天的施肥需求量,其余全卖。这是一个比"市场肥料库存阈值"更精细的公式化版本。
- **限幅出货(节流阀)**:`_THROTTLED_SELL_ITEMS={MELON, WOOL, STRAWBERRY, WHEAT}`,`_SELL_PRICE_DROP_LIMIT=0.15`;对这四个品类的每笔卖单先用**二分搜索**找到"卖出后价格跌幅 ≤15%"的最大件数再下单,清算日(day≥28)起这条限制完全解除。
- **一次性 50% 畜群下修**(`_CULL_CONSECUTIVE_DAYS=2`):某畜种连续 2 天 `revenue_day - cost_day < 0`(逐日收入按当前市场价+化肥收入估,成本按麦价+$2/天人工估)则把该畜种保有上限砍到 `ceil(现有数量×0.5)`,**整季只触发一次**,之后不再重新评估该畜种。

*Day-0 开局爆发(hour 0,仅当仓内羊=0 且场上无任何动物时触发)*——**⚠️与自己的 markdown 摘要不一致**:markdown 写"2 cows + 2 sheep + 12 melon seeds + 9 wheat seeds",但代码实际执行的是 `HIRE×4` + `BUY_ANIMAL SHEEP 1` + `BUY_ANIMAL COW 3`(=1羊3牛,不是2+2)+ `BUY_SEED MELON 10`(不是12)+ `BUY_SEED WHEAT 8`(不是9)+ `BUY_PRODUCT WHEAT 4`(这条对得上)。`DispatchHints` 里的 `crop_limits={"MELON":10,"WHEAT":8}` 与代码执行数字自洽,**说明是 markdown 手误/过期,不是代码有 bug**,但提醒:**这份 kernel 的文字描述不可直接引用,一切以代码为准**。

*终局*:`LIQUIDATION_DAY=28` 起限幅出货解除、`final_buffer=2`(LAST_DAY 当天每小时可用行动预算减 2)、`reserve_final_drop=True` 触发路线末尾强制一次 DROP 入仓。markdown 提到的"day 29 hour 15 起强制清仓"字面阈值**未在读到的代码段里直接定位到**(可能是通过 final_buffer/budget 机制间接实现,没有一个字面的 `hour>=15` 判断),本条按"未证实"处理,不采信具体的"15"这个数字。

**(c) 证据质量**:**本次 4 篇里唯一一份 markdown 完全不给自报战绩数字的**——连"238/238"这种自吹都没有。可见的评测手段只有:①48 回合 vs "random" 冒烟测试(catch崩溃用);②720 回合 vs 官方 "starter" 基线(代码注释"expectation: bank > 100,000",没有写实际跑出的数字);③自带的 `arena.py`(对称配对循环赛脚本,含 Wilson 风格统计——脚本质量本身不低)在可见 cell 里只被调用成 `--bots main.py starter --games 2 --workers 4`,**即只对官方裸基线跑了 2 局,从未在 notebook 里对任何有竞争力的公开 agent 测过**,也没有任何结果被留存进文本。**代码可读性/工程质量是本次 4 篇里最高的,但自证的"能打"程度是最低的**——38 票更多反映的可能是"代码干净、可学习性强",不是"战绩服众"。

**(d) 取长**:这是任务明确要的"non-tape agent"类别唯一样本,取长面最广,具体候选见综合意见(下)。额外两条不进 top5 但值得记录:①`_DAILY_AP_USAGE`+22-AP/人 的边际雇工成本核算法,是把"雇人"这个离散、有台阶的成本平滑摊回到每个采购候选的干净手法,可用于校准我方统一价值派工里的雇工估值项;②VRP 式"parallel cheapest insertion"每日调度(dispatch.py,任务打包同站点原子化,如 PLANT+WATER 绑定、BUILD+PLACE 绑定)是比我方"每小时贪心拍卖"更结构化的路径规划范式,但改造成本高,不列入本次可测清单。

**(e) 不学**:①markdown 的战绩性文字(Day-0 数字已证实与代码不符,不要相信这份 kernel 的自我描述,只信代码);②MARKET_PARAMS 里每个品类的具体 below/above 形状函数分配是这份 kernel 自己反推的,不是引擎源码验证过的真值,套用前必须自己核实;③畜群上限分层里的具体常数(4/6/14、4/8、22 AP、0.5 概率阈)全部是这份 kernel 自己的调参结果,没有自证性能支撑,不能直接搬,只能当起点去测。

---

## 5. `flexonafft/kaggriculture-adaptive-farm-intelligence`(替补 1,已放弃——去重)

已在 §0② 说明:整个 code cell 是一个 gzip+base64 tar 包(`ARCHIVE_B64`,约 950 行 base85 文本,`EXPECTED_ARCHIVE_SHA256`),markdown 仅一句方法说明。**未解码**。包内 13 个成员文件名与我方已持有的"indarkarhana TOP10"归档一致(`SOURCES.md` 记录该归档"已包装为 dev/v_ik.py",其中 e776 模块已 100% 精读入 `ik_e776_network.md`,其余 e749a/e750a/e766a/e773a/e774a/e775a 六个文件仍标注"未读,弃读线:先量胜率,再决定读哪份")。**结论:这个 kernel 不提供任何新代码或新数字,是同一份已知归档的又一层马甲**,放弃继续读,换替补 2。

---

## 6. `busyaprime/what-actually-wins-on-the-kaggriculture-ladder`(替补 2,新读——回放实证分析)

**(a) 是什么**:与前 4 篇完全不同类型——**不是 agent,是一份从真实天梯回放里现场解析统计的分析笔记本**,22 cell(11 code + 11 md),可 fork 后指向任意一天重新计算,笔记本反复强调"every number below comes from parsing the actual 720 turn games, not from the game manual...no pasted figures"。作者即 FOUNDATION 已引用的 "Busya"(34.4% 城无 YARN 店的 6435 城全枚举结论出自同一作者的另一篇笔记本,本篇是其"从回放读战绩"姊妹篇)。方法:抓 `/kaggle/input` 下的数字命名 `.json` 回放(单份约25MB,超过 300 局做 `random.seed(0)` 采样封顶),解析 `rewards`/`TeamNames`/`steps[i][seat].action`,按 agent 名聚合胜率(Wilson 区间)、逐动作计数(plant/sell/hire/harvest/fert/buy_animal/buy_land)、主种作物、以及对接官方"每日指数" manifest.csv 做跨天回归。

**(b) 具体规则/数字**——**区分"笔记本正文里写死的静态数字"与"需要跑代码才能看到的动态输出",只有前者能在不执行 notebook 的情况下引用**:

*静态、写在 markdown 正文里的(可信引用)*——两次运行的横向对比表(section 4,作者原话"Only quantities that come from the two fixed dated replay dumps are quoted here"):
```
read                          2026-08-15   2026-09-01
decisive games parsed              298          299
distinct agents seen                49           34
agents shared with the other read    0            0
mean profit, winning side        96,523       92,065
mean profit, losing side         89,958       85,715
```
**"两次相隔 17 天的天梯读数里,能打进各自 tier list 的 agent 集合完全没有交集(0/0)"**——这比我方已知的"磁带新鲜度半衰期~2天"(单血统级)证据更宏观(整个可辨识 agent 集合级、17天窗口),是独立方法(回放解析,不是自报)得出的**同向加强证据**,不是矛盾。同时"胜方均钱"从 96,523 降到 92,065、"负方均钱"从 89,958 降到 85,715——**双降**。
- markdown 正文另有一句关键定性结论(section 4 标题"The ladder stopped climbing"):按官方每日指数 manifest 拟合,天梯**日中位分从 2026-08-10 见顶,此后持续走低**,作者用两段线性回归(见顶前/见顶后)现场拟合斜率、p 值、置信区间,原文断言"the decline is large enough to separate from zero"、"the gap between the top agent and the median has compressed several times over"。**具体的斜率/p值/压缩倍数数字是代码运行时现算现打印的(section 4 最后一个 code cell),笔记本正文没有把这些数字冻结成静态文字**,我们没有执行这份 notebook,**这几个具体数值本次读不到,只能引用"见顶后下降、且下降显著、gap 收窄"这个定性结论**,不能编造具体斜率数字。
- section 2 标题"Do winners just do more? Mostly not"+ 正文明确写:winners 和 losers 在 plant/hire/harvest/fert 这几项上"within a per cent of each other","the only column that separates them at all is selling"——**唯一有区分度的动作类别是"卖出频次"**,这与我方已知"少量多次卖优于囤一夜倾销"结论**同向**,是独立回放证据的加强,不是新方向。
- section 3(主种作物 win-rate)、section 5(动作指纹热图)、section 7(相关系数矩阵)、section 8(top3 雷达图)——**这几节的具体数字全部是现场计算打印/画图产生的,notebook 正文没有冻结任何一个数字**,本次读不到,只记录这些分析框架本身存在、可 fork 复用。
- **收尾段落**明确点出两个姊妹笔记本(未读,仅记录存在,不占用本次 kernel 名额):"The best thing to farm has a market of 59 units"(引擎侧参考表分析,提到"羊在深度成交表里领先、且羊市场在价格触底前能吸收 59 单位"——与 FOUNDATION 已知"毛卖30均183/卖60→$1"量级吻合,不矛盾)与"One town in three has no yarn store at all"(=FOUNDATION 已引用的"34.4%城无YARN、6435城全枚举"那篇,确认同一作者)。

**(c) 证据质量**:**本次 4+2 篇里方法论最扎实的一份**——不是自报战绩,是对真实回放做**可复现、可 fork 重跑**的现场统计,带 Wilson 置信区间、相关系数、线性回归 p 值,并且作者自己在收尾段落明确写了方法边界("one day of ladder replays, read it as a snapshot, not a law"、"Correlation is not cause")。仍然是 [外部] 级(不是我方自己在自家引擎上复现的),且**单日 298-300 局的采样**(还做了随机降采样封顶 300),跨天可比性依赖官方 manifest 数据集是否挂载。**没有发现与我方已知机制矛盾的内容**,主要价值是**给"磁带血统快速轮替""卖出频次是真正分水岭"这两条已知结论提供了独立方法学的加强证据**,以及"天梯中位分见顶回落、头部与中位差距收窄"这条**新的宏观走势信息**。

**(d) 取长**:这篇不产出可直接实现的"规则/阈值",取长落在**策略优先级**层面而非代码层面——"field has converged, gap between top agent and median compressed"若属实,意味着"复制当前榜顶某条具体血统"的边际收益正在下降,与我方现有"24城holdout+5家族对手池"的评测方法论(不押注单一榜顶血统,看跨家族加权胜率)方向一致,算是对我方现有评测设计的一次外部确认,不构成新的可测代码改动,因此**不列入下面 5 条综合意见排名**,但作为背景写入。

**(e) 不学**:section 4 的具体斜率/p值/压缩倍数数字**没有读到**,不要在后续汇报里编造这些数字;section 3/5/7/8 的具体图表数值同理,需要真正执行 notebook(本任务要求只读不跑)才能拿到。

---

## 综合意见:5 条最高价值、可测试的改动(跨 4 篇新读排序)

判据(按任务要求):24城holdout区块、5家族公开对手池、加权胜率增量,**bar = ≥+5pp**。

### #1 · 相似形态出货错峰(mirror-safe sale desync)
- **确切改动**:检测"我方与对手在某个检查点(如每日固定时刻)公开可见的生产规模/劳力数/已占地块 相近"时,对本方计划中的大额出货,主动**错峰/放缓**而不是照常执行——不追对方同一时刻的公开信号做同样规模的出货反应。来源:boatlee "mirror-safe hysteresis"(原理级,无具体常数)。
- **适用对象**:**我方自己的 agent**(直接命中我方 doctrine 里标注"L3 未解题"的已知开放问题:vN9f 镜像局两席同时补羊→毛塌→$38k)。
- **预期方向与幅度**:主要在"对手与我方阵容/节奏相近"的对局子集里减少同品共振倾销,预期在这类对局上胜率/钱差**正向**;对阵容差异大的对手预期**无影响或轻微负**(多了一次"该卖时观望"的判断开销)。因为只在子集生效,整体 5-family 加权胜率增量预期**中等(2-6pp 量级)**,需要按对手相似度分层报告,不能只看总胜率。
- **判据**:24城holdout,**按"与对手的生产规模相似度"分层**统计胜率与配对钱差(kaggri-doctrine §一.9 面板体检要求的"同族去重"同款方法论可以复用);主判据 = 相似度高的子集里胜率/钱差是否正向,不能被相似度低子集的噪声稀释。

### #2 · 出货限幅二分搜索(price-impact-capped throttled sell)
- **确切改动**:对浅市场品类(莓/毛/瓜/麦,可扩展到奶/肥——FOUNDATION 深度排序里排在莓/奶/肥之前的毛/瓜也未必不需要),每笔 SELL 先用二分搜索找"当笔跌幅 ≤X%(候选起点 15%,来自 premaananda108 的 `_SELL_PRICE_DROP_LIMIT`,需要在我方尺子上重新标定)"的最大件数,超出部分推迟到下一小时/下一决策点再卖;清算窗口(参照我方已知 d26+ 或 d28+)完全解除限制。三个独立来源收敛到同一方向(premaananda108 的具体二分实现、boatlee 的"price-gated tranches"、pk58/kaito 的 preempt/front 系列参数),但只有 premaananda108 给出了可直接抄的算法(二分搜索本身,不是常数)。
- **适用对象**:**我方自己的市场层**,或**给 yhay81 r5 的"市场肥料库存+预算守卫"层加一道通用限幅**(任务背景明确点名的可迁移目标)。
- **预期方向与幅度**:预期减少我方主动倾销对自己卖出均价的反噬(FOUNDATION 已知"莓d22后$13"式塌价),对浅市场品类实现单价**正向**;可能的代价是当日部分库存推迟卖出、占用仓容(需要与仓容压力阀门联动,doctrine 已知"仓满100丢货"陷阱)。整体加权胜率增量预期**中等偏上(3-7pp)**,是本次最容易独立验证(单变量、有明确对照:开/关这条限幅)的一条。
- **判据**:24城holdout,主指标 = 浅市场品类的**配对钱差 + 逐日成交均价**,辅指标 = 仓容溢出丢货次数(防止限幅把问题从"卖太贱"换成"卖不出去溢出");≥3 个种子块。

### #3 · 开店概率闭式解替换半权启发式
- **确切改动**:把我方 vN9f 现有的"未开店×类型概率×半权"替换成 premaananda108 给出的二项分布闭式解:`P(某类店在第D天前至少开一次) = 1-(1-该类店数/8)^m`,`m` = 到第D天为止剩余的开店抽签次数(每3天一次、共8次)。这是纯粹的公式替换,不改变套用这个概率值的下游逻辑。
- **适用对象**:**我方自己的 agent**(直接替换 vN9f 里的常数半权)。
- **预期方向与幅度**:大部分时间点这个闭式解和"半权"数值接近(因为多次独立抽签的补集概率本就收敛),预期是**小幅、大概率非负**的改动——真正价值在于**消除一个人工调参常数**,让后续换牲畜品类/换店铺表时不用重新调"半权"这个数,属于**降维护成本**型改动,不是大increment型改动。
- **判据**:24城holdout,分早期(d0-16,PASTURE_RESERVATION_LAST_DAY窗口内)畜群决策的胜率与配对钱差,与半权基线做配对对照;因为预期效应量小,≥3 种子块是硬要求,不能单块下结论(doctrine §一.3)。

### #4 · 连续两日负毛利即减半畜群(one-time cull)
- **确切改动**:逐畜种追踪"当日预估收入(市场价×产出速率+化肥收入) − 当日预估成本(麦价+人工$2/天)",连续 2 天为负则把该畜种保有上限砍到现有数量的一半(向上取整),整季只触发一次、之后不再重新放开。来源:premaananda108 `update_cull_state`。
- **适用对象**:**我方自己的 agent**(现有统一价值派工的 `_V` 估值参数体系里可以加一个"畜种日度毛利"追踪器,不需要新增分支,符合 doctrine 10b"派工层只准以估值参数进入"的纪律)。
- **预期方向与幅度**:这是一条**安全阀**而非增益杠杆——正常情况下我方估值驱动的畜群规模决策应该已经隐含盈利性判断,这条规则主要在"店铺表长期不给该畜种开店"这类极端场景下止损。预期整体胜率增量**小(0-3pp)**,但下行保护价值高(FOUNDATION 已知"奶店数决定奶经济生死:4/3/1/0家⇔solo $77.6k/$72.6k/$31.8k/$35.0k",这条规则正对着"0家店"这种最坏情形)。
- **判据**:24城holdout,**按"该畜种对应的城镇店铺可得性(0店/1店/2+店)分层**统计胜率与钱差,重点看 0-1 店的最坏分层是否改善,不要求总体大幅提升。

### #5 · 化肥出货储备 = 精确的"今明两日到期量"
- **确切改动**:把化肥出货阈值从"库存超过某常数阈值就卖"改成 `可卖量 = max(0, 仓内肥 - (今天到期施肥的地块数 + 明天到期施肥的地块数))`,精确按施肥到期表算,不是拍一个常数。来源:premaananda108 `_plan_sells` 里的 `fert_reserve`。
- **适用对象**:**给 yhay81 r5 的"市场肥料库存"层做参数化改造**(任务背景点名的具体目标),或我方自己的肥料出货逻辑。
- **预期方向与幅度**:预期方向**正向但小**——比常数阈值更精确地避免"该留的肥被卖掉导致明天断肥"和"该卖的肥攒着占仓位"两类误差,量级取决于当前常数阈值离精确值有多远(未知,需要先测常数阈值当前设的是多少)。
- **判据**:24城holdout,主指标 = 因缺肥导致的"该次施肥未执行"次数(仪器可直接数,doctrine 已有 fert_tile_trace 同类仪器)+ 化肥配对钱差;这是本次 5 条里**改动面最小、最适合当"一步一测"的第一块试金石**。

---

## 覆盖率

| Kernel | 票数/日期 | 结果 | cell 数 | 读取深度 | 弃读线 |
|---|---|---|---|---|---|
| 1 `pilkwang/kaggriculture-structured-economic-policy` | 99/09-03 | 成功拉取,**判定为已读内容的重复**(=`pk58_v58_fork.md`,sha256核对) | 14(7code+7md) | 全部 markdown 复核(7/7),code cell 未重新精读(已有39%精读记录在案,本次只核对哈希/cell数/结构一致性) | 不重复精读 main.py 的密文块(pk58笔记已记录:14个base85+zlib块,约87%全文,含1个冻结基座源码+13段动作路线,角色/位置已知,内容未解压) |
| 2 `boatlee/v29-r1-adaptive-market-hysteresis` | 65/09-02 | 成功,**新读** | 2(1code+1md) | markdown 1/1 全读;code cell 是单个gzip+base64 tar包(约290行base85正文),**未解码** | 密文块角色=main.py整体打包+双重sha256校验,大小≈290行base85(解压后大小未知,未解码故无法估计原始main.py字节数);不解码原因=任务指示+doctrine嫁接禁令(即便解压也不构成"重新实现") |
| 3 `kaitofukami/238-238-known-streams-v58-minimax-closed-loop` | 44/09-01 | 成功,**新读**(v58本尊,非分叉) | 11(3code+8md) | markdown 8/8 全读;code cell 1(evaluation dataframe,约25行)全读;code cell 3(loader冒烟测试,约35行)全读;code cell 2(agentfile本体,约6270行)**未重新精读**,已knowが与pk58分叉内容sha256相同,結構已在`pk58_v58_fork.md`记录 | code cell 2 的14个压缩块=`pk58_v58_fork.md`已记录的同一批(1个冻结基座+13段路线,约3400行/87%全文),本次不重复解压;仅核对了payload的分片打包风格与pilkwang版不同(更多小分片拼接vs.命名变量),判断为无实质差异的格式差异 |
| 4 `premaananda108/economics-driven-rule-agent-ecobot-v7-arena` | 38/09-01 | **任务给的slug 403,订正slug后成功**,**新读** | 15(9code+6md) | markdown 6/6全读;9个code cell里:pip安装/冒烟测试/720轮测试/日诊断/arena.py调用/AST校验/清理这几个短cell全读;`%%writefile main.py`巨型cell(约2714行,占比87%)**逐段精读**(constants/market/navigation/farm/dispatch/evaluator全部模块级通读,未逐函数抄写dispatch.py的VRP求解细节) | dispatch.py内部的_solve_day具体插入算法(cheapest-insertion的距离矩阵/路径重建代码,约400-500行)只读了结构性注释与常量定义,未逐行读完整求解器实现(判断:求解算法本身细节对本次"取长"目标边际价值低,已提取的"urgency分层+premium同日入仓+VRP非优先队列"这几条结构性事实足够) |
| 5 `flexonafft/kaggriculture-adaptive-farm-intelligence`(替补1) | 未知/未知 | 成功拉取,**判定为已持有归档的重复**(=indarkarhana TOP10,文件名逐个比对) | 3(1code+2md) | markdown 2/2全读;code cell(单个gzip+base64 tar包,约950行base85正文)**读取了尾部的EXPECTED_MEMBER_HASHES文件清单(13个文件名+sha256)用于比对去重判断,未解码任何文件内容** | 13个成员文件内容全部未解码(角色已知=与SOURCES.md记录的indarkarhana TOP10归档一致,其中e776已在`ik_e776_network.md`精读,其余6个文件仍是SOURCES.md标注的"未读"状态,本次未改变这一状态) |
| 6 `busyaprime/what-actually-wins-on-the-kaggriculture-ladder`(替补2) | 未知/未知 | 成功,**新读** | 22(11code+11md) | markdown 11/11全读;11个code cell的**源码**全读(解析逻辑/统计方法/绘图代码结构全部看到);**cell的执行输出(实际图表/打印数字)本任务未运行notebook,故section 3/4(部分)/5/7/8的具体数值不可见**,只有markdown正文里手动写死的静态数字(见§6b)可引用 | 未执行notebook代码(任务要求read-only、不运行agent);因此regression斜率/p值/压缩倍数/主种作物胜率/相关系数矩阵/雷达图具体数值均**不可得**,已在正文明确标注,未编造 |

**拉取计数**:7 次成功 + 1 次 403(premaananda108 错误slug)= 8 次 API 调用,占用日预算 8/10(nvidia-kaggle-skill 口径;kaggri-doctrine 的 kernels pull ≤10/日 硬顶同样口径,未超)。间隔全部 ≥3s。全程无 429/限速提示。**未执行任何 kernel 代码,未运行任何 agent,未触碰 kaggle competitions submit。**
