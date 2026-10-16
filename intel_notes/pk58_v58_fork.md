# Intel: `pk58` — Pilkwang Kim 的 v58 分叉(base: Kaito Fukami "238/238 Known Streams | v58 Minimax Closed Loop")

**读取对象**
- Agent 源码:`\\wsl.localhost\Ubuntu\home\mio\kaggriculture\dev\pk58\main.py`(3885 行,Apache-2.0,fork 声明见文件头 1-25 行)。
- Notebook 说明文字:`pilkwang_kaggriculture-structured-economic-policy.ipynb`(7 个 markdown cell,已全读)。
- 上游:`kaitofukami/238-238-known-streams-v58-minimax-closed-loop` Version 11,sha256 `b041058ec187a8d0a01edc0eab8de068b53deca3e6c1973faf74ace6916ddcb9`,fork 作者 2026-09-02 拉取,仅加了一个 loader shim(main.py 14-21 行自述),**其余一行未改**。

⚠️ 总体判断先说在前面:这份代码**不是运行时树搜索**。标题里的 "Minimax" 是**离线选路时的用词**(notebook 原话,见下),真正在跑的是"公开状态签名匹配 → 从预先算好的 10 条 719 步全局动作带(tape)里挑一条替换"。跟我们现在关心的"在线前瞻搜索"几乎不相关,但它在"低延迟前提下如何组织离线产出的执行力"这件事上有干货。

---

## 1. 架构总览

### 1.1 分层结构(俄罗斯套娃,一层包一层)

文件是历史版本 v50→v51→v54→v55→v56→v57→v58 层层叠加而成,**每层都重新定义模块级 `agent`,Python 允许重复定义,所以最终生效的是最后一层**(v58,再被 fork 的 loader shim 包一层)。用 `grep '^def \|^class \|_V\d.*ROUTE'` 扫过全文档确认结构如下:

```
_V51_BASE_SOURCE (40-1648行, base85+zlib 压缩的完整 v49/v50 模块源码, exec 进一个虚拟 sys.modules["_v51_frozen_v50"])
  └─ 内含 v49.residual_controller.ResidualConfig / v50.hybrid.build_route_value_hybrid / v50.hybrid.safe_action
     (这三个是全部版本共用的"底座策略引擎",具体实现在压缩块里,未解码)
_V51_ROUTE (1656-1811行, 压缩 JSON) + _V51_RESIDUAL_CONFIG (1817) → agent v51 (1821-1825)
_V54_ROUTE (1833-1988行) + _V54_CONFIG (1988) → 覆盖 agent(仍是 v51 结构,只换路线/config)
_V55_LIVE_ROUTE (1993-2143行) → 又一次覆盖 agent
v56: _V56_BACKBONE_ROUTE=_V55_LIVE_ROUTE(复用,不是新数据), _V56_YARN_ROUTE(2148-2298行)
  → agent v56 (2320-2337): 按 step 72 + 首个公开商店名分支
v57: _V57_PET_ROUTE(2357-2510行) → agent v57 (2522-2549): 再加 step 144 + 第二商店分支
v58: 7 条新路线(2562-3617行,见下)+ 10 路命名路由表 _V58_POLICY_ROUTES(3618-3629)
  → agent v58 (3804-3863): 公开状态"签名"精确匹配 + 镜像/克隆检测
loader shim (3874-3885,fork 作者所加): 把最后一层的 agent 改名 _v58_policy,再重新定义 agent 去调用它
```

### 1.2 每回合控制流(v58 最终生效的 `agent`,3804-3863 行)

1. **座位识别与状态重置**(3809-3813):`seat = 1 if obs.player==1 else 0`;若 `step==0` 或 `step <= 上次记的 last_step`(说明是新的一局/新的座位),重置该座位的状态字典 `{mode, mirror_streak, clone_selected, known_yarn}`。**状态是按座位存的模块级全局字典 `_V58_STATES`,不是按局存的**——这意味着同一进程如果连打多局,靠 `step<=last_step` 这个"回绕"信号来分辨新局开始(工程上是个隐患点,但不是我们要抄的东西)。
2. **控制器暖机**(3815-3816,`_v58_advance_extra_policies`,3635-3651):**每次调用只新建 1 个策略控制器**,直到 10 个全部建好;新建的控制器会先把之前存的所有历史 `(obs, visible)` 重放一遍再输出当前动作,保证它的内部状态(比如已完成路线段进度)跟已经跑了几步的老控制器同步。10 个控制器分别对应 10 条命名路线,所以**前 10 步(约不到 1 天)是纯粹的"建仓"期**,建完后清空历史缓存。→ notebook markdown 第 3 节明确点出这是**为了不在单个回合内超时**(one-per-turn amortization),不是搜索预算,是"构造 10 个重放引擎"的预算。
3. **基座动作**(3818,`_v58_base_action`,3668-3682):这其实就是 v56/v57 的分支逻辑原样内嵌:step<72→backbone;首店=='YARN_STORE'→yarn 路线;首店=='PET_CAFE' 且 step≥144 且第二店在 {YARN_STORE,PET_CAFE}→pet 路线;否则一律 backbone。
4. **v58 增量分支**(3827-3861):
   - `step==72` 且 mode 未定:调用 `_v58_recovery_mode`(3715-3749)**用一个精确元组签名**匹配 8 种已知开局(见第 2 节列表),命中就把 mode 定成对应字符串,之后**整局都固定在这个 mode**(除非重置)。
   - `step==96` 且首店=='YARN_STORE':调用 `_v58_known_yarn`(3752-3772)用另一套 2 元组签名判断"已知的 yarn 分支子情形",命中后 `state["known_yarn"]=True` 并**从此以后**(`step>=96`)一直走 known_yarn 路线。
   - **镜像/克隆检测**(3852-3860):只要 `step>=72` 且首店=='YARN_STORE',每步比较己方与对方的"公开可见农场字段"(`money, farmer, hands, unlocked_quadrants, tiles`,`_v58_public_farm` 3775-3783)是否**逐字段完全相等**;相等则 `mirror_streak+=1`,不等则清零。到 `step==360` 那一刻判定 `mirror_streak>=240` 就"坐实"是克隆局(`clone_selected=True`),此后(`step>=360`)改走专门的 clone 路线。
   - 没有任何签名命中 → 回落到 `base_action`(v56/v57 分支)。
5. **异常兜底**:v51~v58 每一层的 `agent` 都用 `try/except Exception: return _v51_safe_action(obs)` 包住(1821-1825, 2336-2337, 2548-2549, 3862-3863)——**同一个 `safe_action` 函数贯穿全部版本**,任何一层出错都退回它,保证不会因为某条路线/签名逻辑崩溃而扔非法动作或抛异常。
6. **Loader shim**(fork 作者加,3874-3885):把最终 `agent` 改名 `_v58_policy` 再删掉 `agent` 绑定,然后重新定义 `agent` 去调用它——纯粹是为了适配这个平台的"取文件里最后一个可调用对象"加载器,和策略逻辑无关。

### 1.3 tape("动作带")清点

- 压缩块总数:**14 个** base85+zlib blob。
  - 1 个是"冻结基座模块源码"(`_V51_BASE_SOURCE`,40-1648行,约 1606 行 base85 文本,`zlib.decompress(base64.b85decode(...))` 后当 Python 源码 `exec` 进一个假的 `sys.modules` 条目里,提供 `ResidualConfig` / `build_route_value_hybrid` / `safe_action` 三个跨版本复用的函数/类——这是"策略引擎"本体,不是动作带)。
  - 13 个是**动作路线("known stream")**,`json.loads(zlib.decompress(base64.b85decode(...)))`,类型上是 719 步(0-719,一整局)的离线动作序列先验。逐个列出(变量名/行号/notebook 里给的人类可读标签):
    | 变量名 | 起始行 | 备注(代码注释里的标签) |
    |---|---|---|
    | `_V51_ROUTE` | 1656 | 无标签,v51 基础路线 |
    | `_V54_ROUTE` | 1833 | `r025-1-evidence-h2q8`("train-only route residual override") |
    | `_V55_LIVE_ROUTE` | 1993 | `e103819410-islet-full`("train-only live candidate") |
    | `_V56_YARN_ROUTE` | 2148 | v56 新增的第二条("Islet backbone + shop continuation at step 72") |
    | `_V57_PET_ROUTE` | 2357 | v57 新增第三条("delayed PET decision at the second public shop") |
    | `_V58_RECOVERY_ROUTE` | 2562 | v58 新增 |
    | `_V58_SMOOTHIE_ROUTE` | 2707 | v58 新增 |
    | `_V58_CLONE_ROUTE` | 2858 | v58 新增,专门应对镜像局 |
    | `_V58_KNOWN_YARN_ROUTE` | 3017 | v58 新增 |
    | `_V58_ICE_MINIMAX_ROUTE` | 3164 | v58 新增 |
    | `_V58_BAKERY_YARN_ROUTE` | 3313 | v58 新增 |
    | `_V58_PIZZA_RECOVERY_ROUTE` | 3467 | v58 新增 |
  - `_V56_BACKBONE_ROUTE = _V55_LIVE_ROUTE`(2147 行)是**别名复用**,不是新数据。
  - 最终 v58 的 10 路命名表(3618-3629):`base_backbone`(=v55 live)、`base_yarn`(=v56 yarn)、`base_pet`(=v57 pet)、`recovery`、`smoothie`、`clone`、`known_yarn`、`ice_minimax`、`bakery_yarn`、`pizza_recovery`——**每条名字对应一个独立的 719 步全量动作序列 + 一个用同一套 `ResidualConfig` 参数构造出来的"残差修正"控制器**(`_v51_build_policy(route, _V54_CONFIG)`,3641 行),不是 10 个纯粹回放器。
  - 按任务要求**未解压这 13 段路线数据本身的内容**(只看外层结构:zlib+b85 编码、json 数组/字典、被 `_v51_build_policy` 消费),因此**路线里具体是哪一步做什么动作,本笔记看不到,也不应该看**。

### 1.4 "minimax" 具体指什么

Notebook 第 2 节(markdown cell 4)原话(意译):v58 保留"离线承诺一整条 719 步方案"的结构,但在**少数几个可观察的检查点(72/96/144/360 步)**上,只用**公开状态**(揭示的商店、双方公开现金、对手可见农场资产、公开市场库存)在几条**兼容的延续方案**里选。"当相同的公开状态可能对应两种相反的最优应对时,选择在已知几种可能性上**最坏情况价值最高**的那条延续,而不是去猜一个不可观测的后续。" —— **这个 minimax 是离线选路时的比较标准(在有限几条候选延续里选 worst-case 最优),不是运行时的博弈树搜索**;代码里也确实找不到任何在线展开/评估对手应对的逻辑(全文 grep `time|budget|timeout` 只命中 docstring 一句话,没有搜索循环)。

### 1.5 分支点与所用公开特征(逐一核实)

- **Step 72**:v56/v57/v58 共用的第一分支点,判据 = `obs.town.unlocked_shops[0]`(首个揭示的商店名),v58 额外在这一步用 `_v58_recovery_mode` 做**精确签名匹配**(见 1.2 第4点、第2节)。
- **Step 96**:仅当 `shops[0]=='YARN_STORE'` 时触发,判据同 recovery 签名,但用另一套 2 元组(`_v58_known_yarn`)。
- **Step 144**:v57 引入,判据 = `obs.town.unlocked_shops[1]`(第二个商店,仅在首店=='PET_CAFE' 时才检查);v58 的 bakery/pizza 分支也复用 step 144 + 第二店名判据(3831, 3839, 3843)。
- **Step 360**:仅 v58,判据 = 到这一刻累计的"镜像连续计数"`mirror_streak`(逐步比较双方**完全公开的**农场字段是否逐字节相等)。
- 用到的公开特征全集(逐行核实):`town.unlocked_shops`(商店解锁列表及顺序)、`farms[seat].money` / `farms[1-seat].money`(双方现金)、`market.inventory.WHEAT`(市场小麦库存,唯一被读的库存字段)、对方 tile 里 `COW/SHEEP/GOOSE/WHEAT/MELON/STRAWBERRY` 的计数(`_v58_counts`,3697-3705,但**签名元组只用了 COW/SHEEP/WHEAT/MELON 四项**,GOOSE 和 STRAWBERRY 统计了却没用在任何签名里)、以及镜像检测时的 `money/farmer/hands/unlocked_quadrants/tiles` 五个字段完全比较。**没有读取 obs 里任何非公开字段、没有用 configuration 里的 seed**(`_v56_visible_configuration`,2304-2311,显式把 `seed`/`randomseed` 键从 configuration 里剔除后才往下传——这是刻意的"不作弊"卫生措施)。

### 1.6 weeds/collisions/终局回合怎么处理

**全文(除 13 段未解压 blob 外)没有任何 weed/collision/terminal 相关代码**(`grep -i 'weed|collision|terminal|liquidat'` 零命中)。这类逻辑如果存在,只可能在未解压的路线数据本身(离线规划时已经算进 719 步序列里)或冻结基座模块 blob(`v50.hybrid.build_route_value_hybrid` 内部)里,**本笔记无法证实其存在或具体规则**,如实标注为"未观测到,不代表不存在"。

### 1.7 市场层(sell/hold/buy/budget guard)

**同样在未解压的基座模块 blob 里,main.py 可见部分完全看不到市场决策的具体算法**。唯一能看到的是"残差配置"(`_V51ResidualConfig`)的**参数名和数值**(见第 2 节),从命名和 docstring("Runtime decisions use only the public observation to repair drift and control market timing/quantity")可以推断其**功能**——在固定的 719 步动作先验之上,运行时:
- 判断"已排定的卖单"是否要提前("front" 系列参数);
- 判断是否要在预算/供给条件满足时"抢跑"("preempt" 系列参数),抢跑批量有上限;
- 是否要按"临近程度"给排定的供给量加权,以及这个加权是否自适应("near"/"adaptive" 系列参数,v54 比 v51 新增了自适应置信度衰减机制)。

**但这只是基于参数名的推断,不是读到了实现代码,报告时务必带着这个限定。** notebook 第 1 节给出的是**引擎级**(不是这个 agent 独有的)市场定价公式,供参考:公开库存 $I_{r,t}$,双方共享;报价
$$p_r(I)=\max(1,[b_r+a_r^-f_r^-(I_0-I)])\ (I<I_0),\quad p_r(I)=\max(1,[b_r-a_r^+f_r^+(I-I_0)])\ (I\ge I_0)$$
其中 $I_0=10{,}000$,形状函数族 $\{x, x^2,\sqrt x,\log(1+x),\text{hinge}\}$ 按品类和方向各选一个;三种产品(notebook 原文举例 carrot/tomato/egg——**与 main.py 里 `_v58_counts` 实际统计的 WHEAT/MELON/STRAWBERRY/COW/SHEEP/GOOSE 品类名不完全对应,notebook 这节像是用引擎公开文档里的示例品类做说明,不确定是否 1:1 对应到我们游戏里的具体产品枚举,这里如实存疑**)在稀缺侧用 hinge(拐点 $I_0-T_r$ 之前线性、之后二次陡增)。批量 $x$ 件按逐件累加定价 $R(x|I)=\sum_{i=0}^{x-1}p_r(I+i)$,**是路径依赖的**(谁先卖决定了后卖的人吃到的价格更差)——这点直接支撑了 preempt/front 参数存在的动机。

---

## 2. 具体规则与数字(全部标注行号)

**残差控制配置**(v51 基线,main.py:1817):
```
front_existing_sells=True, front_on_near=True,
front_money_deficit=4500.0, front_supply_threshold=3.0,
preempt_enabled=True, preempt_horizon=2, preempt_maximum_batch=8,
near_scheduled_supply_weight=1.0, adaptive_near_schedule_weight=False,
preempt_money_deficit=4000.0, near_distance=8.0, near_streak_required=12
```
**v54 覆盖配置**(main.py:1988,其余同上,列出差异项):
```
near_scheduled_supply_weight=0.0 (从 1.0 改为 0)
adaptive_near_schedule_weight=True (从 False 改为 True)
+ adaptive_confidence_alpha=0.35
+ adaptive_confidence_negative_alpha=0.55
+ adaptive_confidence_decay=0.99
+ adaptive_confidence_minimum_events=2
+ adaptive_confidence_activation_threshold=0.3
```
(v54 之后的 v55/v56/v57/v58 全部复用 `_V54_CONFIG` 构建残差控制器,main.py:3641)

**Step 72 "recovery mode" 精确签名表**(main.py:3733-3748,元组 = `(首店名, 己方money, 对方money, 市场WHEAT库存, 对方COW数, 对方SHEEP数, 对方WHEAT数, 对方MELON数)`):
| 签名 | → mode |
|---|---|
| `("FARMERS_MARKET",141,193,9974,3,2,7,12)` | `farmers-recovery` |
| `("BAKERY",145,195,9975,3,2,7,12)` | `recovery` |
| `("SMOOTHIE_SHOP",145,193,9975,3,2,7,12)` | `recovery` |
| `("BAKERY",142,142,9973,3,2,7,12)` | `recovery` |
| `("ICE_CREAM_SHOP",142,191,9974,3,2,7,12)` | `recovery` |
| `("ICE_CREAM_SHOP",145,195,9975,3,2,7,12)` | `ice-minimax` |
| `("BAKERY",141,193,9974,3,2,7,12)` | `bakery-second-shop` |
| `("PIZZA_SHOP",141,193,9974,3,2,7,12)` | `pizza-second-shop` |
| 其他任何签名 | `base`(回落基座路线) |

**Step 96 "known yarn" 精确签名**(main.py:3763-3772,仅当首店=='YARN_STORE' 才检查,元组少了店名一项):
```
(214,214,9982,4,2,7,12) 或 (215,125,9979,4,2,7,12) → known_yarn=True(从此 step>=96 全程走 known_yarn 路线)
```

**分支路由的商店集合常量**:
- `_V56_CONTINUATION_SHOPS = {'YARN_STORE','PET_CAFE'}`(main.py:2301,step 72 首店判据)
- `_V57_PET_SECOND_SHOPS = {'YARN_STORE','PET_CAFE'}`(main.py:2514,step 144 第二店判据)

**镜像/克隆判定**(main.py:3852-3860):`mirror_streak` 每步(仅在首店=='YARN_STORE' 且 step≥72 期间计数)按双方公开农场字段完全相等与否 +1/清零;`step==360` 时若 `mirror_streak>=240` → `clone_selected=True`;`step>=360` 且 `clone_selected` → 走 `clone` 路线。**240/288≈83%** 的严格阈值(检测窗口理论上限是 step72→360 共 288 步,要求其中至少 240 步双方公开状态逐字段完全相同)。

**控制器暖机节奏**(main.py:3635-3651):**每次 agent 调用最多新建 1 个策略控制器**,共 10 条命名路线(3618-3629)要建满,新控制器建好后立即重放此前存下的全部历史 `(obs, visible)`;全部 10 条建完后清空历史缓存,之后每步只是"10 个控制器各跑一次拿动作,按 mode 选一个返回"。

**动作带/路线总数**:14 个压缩数据块(1 基座源码 + 13 条 719 步动作路线,其中 1 条是复用别名,故 v58 最终命名路由表里去重后是 10 条独立可选路线)。

---

## 3. 取长(对我们弱项的启发,逐条给可迁移性判断)

1. **产量执行力差距(莓 6.3 vs 7.9、水肥覆盖 66% vs 95%)** —— 该 agent 达成高覆盖率的**具体机制在未解压 blob 里,读不到**。但架构本身给了一个明确的间接结论:**它把"怎么走位/怎么施肥浇水"这类组合优化问题完全放到离线("719 步方案是离线提议先验"),运行时只做残差修正("只修市场时机和数量漂移")**。可迁移的不是代码,是**分工原则**——如果我们能有一个离线搜索/vcode 规划器把"开局到某个检查点"的走位-照料顺序算到接近最优,再固化成一段可重放的动作序列,运行时只需要按公开状态在几条这样的序列里选、加薄薄一层市场修正,理论上就能把执行力问题一次性解决而不必在线每回合重新解一次组合优化。**可迁移性:中等**——原理可迁移,但我们没有它的离线路线生成器/求解质量,自己搭建这一层是相当的工程量,不是"抄一个函数"能解决的。

2. **走路效率(1.44 vs 0.98 moves/工作动作)** —— 同上,数字是路线数据里"隐含"的产物,看不到具体路径规划算法。**可迁移性:低(只有原理,没有算法)**。

3. **少牛少奶** —— 代码没有显示任何"针对性多养牛"的逻辑;v56/v57/v58 的分支是**按己方能解锁到的商店**(YARN_STORE/PET_CAFE 等)分流到不同预案,而不是按"要不要跟对手拼某个产品"决策。**这条对我们弱项没有直接启发,不要过度联想**。

4. **后期(d21-29)资金差距** —— 719 步方案覆盖整局(到 step 719,约合 30 天×24 步),说明**终局清算是和开局同一个离线方案里规划好的,不是运行时另外加一段"terminal liquidation"补丁**。可迁移的是这个**分工原则**(终局纳入统一规划而非事后打补丁),不是具体数值。**可迁移性:中等,偏原理**。

5. **产品同质化导致互相砸价** —— 这是本次读到的**最具体、最可迁移**的一条。`preempt_*`/`front_*` 残差参数组合(preempt_horizon=2、preempt_maximum_batch=8、preempt_money_deficit=4000-4500、near_distance=8、near_streak_required=12)配合 notebook 第 1 节强调的"批量成交按逐件累加、价格路径依赖、谁先卖谁吃到好价"这一机制,共同指向一个具体可抄的**行为模式**:**当满足某个资金缺口/临近排定卖单的条件时,允许把"计划中稍后才卖"的量提前到当前回合卖出(有批量上限),而不是死等固定的小时节拍**——这直接针对"我们的小时级 sell-all 层如果和对手的节拍撞在一起,会同时把同一产品倾销进同一个浅市场"这个已知弱项。**可迁移性:高**——这是一个可以直接在我们的 dispatcher/市场层里实现的具体触发规则(见第 5 节 H1),不依赖对方的离线路线数据。

6. **无在线前瞻(4ms/1000ms)** —— 这份代码本身**也没有在线前瞻**,"minimax" 只是离线选路标准。它提供的启发是"控制器暖机"节奏:**把新增的重型初始化摊到前 10 步而不是第 0 步一次性做完**(3635-3651)。如果我们想把当前几乎闲置的算力预算(996ms)花在一个更贵的离线/半离线规划器上,这个"每回合只建 1 个、边建边补历史重放"的摊销手法是一个具体可抄的工程模式,能在不破单步延迟预算的前提下,把原本要一次性花掉的初始化成本摊薄。**可迁移性:高(工程模式,和策略内容无关,风险低)**。

7. **异常兜底**(全版本共用 `safe_action`,任何一层出错都退回合法动作)——**可迁移性:高、成本低、几乎没有下行风险**,建议直接对照检查我们自己的 `main.py` 是否每条决策路径都有类似兜底(注意:USER 记忆里已经记过 "`main.py` 吞异常退回 fallback" 这件事,说明我们已经有类似机制,这里只是确认这是行业通用的稳健实践,不是这份代码独有)。

---

## 4. 不学(避短,逐条给理由)

1. **不要抄"精确签名匹配"这个机制本身**。`_v58_recovery_mode` / `_v58_known_yarn` 用的是**对特定已知对手在特定种子/特定打法下产生的精确整数元组做逐字段相等匹配**(8+2=10 个具体签名,数值精确到个位)。这本质上是"记住了训练时遇到的几个特定对手的指纹",**任何签名不完全匹配的对手(几乎是全部真实天梯对手)都会直接落回 `base`,完全吃不到这套"known-floor continuation"的好处**——即 kaggri-doctrine 里警告的"旧规则/语境依赖"陷阱的代码版:高度拟合训练时见过的特定局,泛化性存疑,而且这种签名会随对手版本更新、随机种子变化迅速过期(我们自己的记忆里也有"磁带新鲜度半衰期 ~2 天"的教训)。**不要抄这个模式,哪怕抄它的"思路"也要非常谨慎**——如果要做"按开局特征分支",应该用**统计意义上稳健的粗粒度特征**(比如"哪个商店先开"这种离散、低基数、天然稳定的信号,即 v56/v57 那层),而不是"对方农场里恰好有 3 头牛 2 只羊且现金恰好是 193"这种脆弱的精确匹配。

2. **不要抄"镜像/克隆检测"**。`mirror_streak`/`clone_selected` 这套逻辑是为了应对"被同一批公开 known-stream agent 互相撞上、可能演化成逐字节相同打法的镜像局"这个**特定竞赛子生态**的问题(多个人都在用同源的"已知流"agent,互相对上时容易踩进相同的分支从而产生近乎自我博弈的镜像局)。这跟我们的处境完全不相关(我们不是被克隆的一方,也没有"被识破后要不要报复"的博弈需求),抄这段代码没有意义,而且这类"检测对手是不是在模仿自己"的逻辑一旦判断错(比如把正常的巧合相似判成镜像),后果是整局换错路线,属于自找风险。

3. **不要照抄具体的签名数值/常量本身**(4500/4000/8/12/240 等)。这些数字全部是**对这份代码自己的固定路线族、固定 `ResidualConfig` 结构、以及它自己观察到的对手分布**标定出来的,换到我们的引擎参数尺度、我们的对手池下没有任何理由直接生效。第 5 节的可测假设里如果要落地类似机制,常量必须在我们自己的仪器上重新标定,不能"抄数字"。

4. **不要因为它叫"Minimax"就误以为它做了在线搜索,进而拿它当"我们该怎么做在线前瞻"的参考**。已经在第 1.4 节确认:这里的 minimax 是离线选路比较标准,代码里没有运行时展开对手应对的痕迹。这条不是"避短"意义上的风险,而是**避免误读**——不要把这份 intel 错误地当成"在线搜索该怎么实现"的样板,它其实是"在线搜索的一种替代方案"(拿离线预算换在线预算),两者是不同的技术路线,不要混着抄。

5. **固定 719 步全局方案 + 少量分支点** 这个总体范式,和我们现在"每小时全局价值拍卖 + 每日采购计划"的**逐步在线决策**范式是两种不同的哲学。全盘转向"预先规划好整局"对我们来说是架构级的改动,且我们完全不掌握它离线怎么把方案算出来(核心求解器在未解压 blob 里),**贸然照抄架构而抄不到求解器,只会得到一堆我们自己也不知道好不好的固定路线**,风险很高。这条建议是:只借用"可观测粗粒度信号 + 少量分支 + 运行时轻量修正"的**局部模式**(第 3 节已经列出可迁移项),不要整体架构迁移。

---

## 5. 可测假设(≤6 条)

1. **H1 · 卖单抢跑(对应弱项:产品同质化互砸价)**
   改动:给我们的小时级 sell-all 市场层加一个"抢跑"触发——当(a)距下一次排定的该产品卖出还剩 ≤N 回合(参照 preempt_horizon=2,按我们游戏节奏换算),或(b)预计到下次计划性大额支出前会出现资金缺口(参照 preempt_money_deficit 思路,用我们自己的现金流量表定阈值)时,允许把原计划稍后卖的批量提前卖出,批量设上限(参照 preempt_maximum_batch=8,按比例换算到我们的库存规模)。
   预期方向:提前卖出能抢到价格曲线更优的一段、减少与对手同拍倾销造成的互砸,预期该产品「配对钱差」和「实现单价」双双上升或至少不降。
   测量:配对种子双席竞技场(kaggri-doctrine §一),对手池含反应式公开 bot + 我方现任冠军,≥3 个种子块;主指标 = 该产品配对钱差 + 对手均钱(不能只看我方均钱,防止是压制而非增产),辅指标 = 该产品逐日成交均价。

2. **H2 · 按首开商店/首个可观察信号做粗粒度开局分支(对应弱项:早期执行力/覆盖率)**
   改动:参照 v56/v57 "首店名→选延续方案" 的模式,为我们当前唯一的开局采购/照料计划增加 2-4 个按早期离散信号(如首个解锁的商店、或对手前几步的可见购买类型)分流的变体,而不是一套参数打天下。
   预期方向:主要降低"抽到不利开局条件"时的下限,不一定拉高均值。
   测量:双席配对竞技场按"首开商店类别"分层统计胜率与配对钱差,每类别 ≥3 种子块;重点看方差/下界是否改善而非仅看均值。

3. **H3 · 摊销式重型初始化(对应弱项:算力利用率 4ms/1000ms)**
   改动:仿照 `_v58_advance_extra_policies` 的"每回合只建 1 个、边建边补历史重放"节奏,把我们打算引入的离线/半离线规划器的构建成本摊到前若干回合,而不是要求在单回合内完成。
   预期方向:允许我们承担更重的规划器而不违反单步延迟预算。
   测量:先过四层提交自检里的"单步延迟 vs actTimeout"一项(硬性门槛,不过不采用);再看是否解锁了 H1/H2 或其他更贵改动的可行性,用同一套双席竞技场测整体钱差/胜率。

4. **H4 · 决策路径统一异常兜底(对应:稳健性,不针对具体弱项但优先级高、成本低)**
   改动:检查我们 `main.py` 每条决策分支是否都有"任何异常 → 返回一个已知合法动作"的兜底(而不只是外层一个大 try/except),仿照该 agent 全部 4 层都复用同一个 `safe_action`。
   预期方向:非崩溃局面下分数不变;新颖观测形状下不再出现被判负/非法动作的极端案例。
   测量:滚动窗口内天梯上的强制退出/异常局数量(目标趋近 0);冒烟测试跑满 720 步 0 异常(precheck.py 现有的第2层自检)。

5. **H5 · 遇到市场已被同类产品挤到浅侧时临时切换生产/采购重心(对应弱项:产品同质化)**
   改动:当共享市场里我们主打产品的库存已经被推向明显供过于求一侧(某个可观测阈值,需自行标定)时,未来 N 回合的新增产量/采购适度转向另一种我们有产能余量的产品。
   预期方向:不确定——可能减少互砸损失,但也可能放弃我们在原产品上的价格优势,净效应需要实测,不能想当然认为是正的。
   测量:market_autopsy 式逐日库存-价格-成交量对照(kaggri-doctrine 强制要求的仪器),配对钱差 + 双方均钱,同时设自我对照组(不开该规则的我方旧版本)排除样本内过拟合;≥3 种子块。

6. **H6 · 终局清算并入统一价值派工而非独立开关(对应弱项:d21-29 资金差距)**
   改动:让当前的每小时全局价值拍卖派工器,随着 day 29 临近,让"卖出"选项的估值自然随剩余天数上升(而不是用一个硬编码的"进入终局清算模式"开关做突变切换)。
   预期方向:更平滑的过渡可能减少硬开关切换点附近的效率损失,缩小 d21-29 的资金差距,但幅度未知。
   测量:day-by-day 资金轨迹(d21-30)与当前基线对照,配对种子双席竞技场,≥3 种子块;同时报终局(d30)钱差作为主判据。

---

## 6. 覆盖率

- **main.py**:全文 3885 行(`wc -l`)。
  - 逐字直读(Read 工具全文本读取,非摘要):约 1-1000、1600-1838、1988-1998、2140-2200、2295-2360、2505-2565、3618-3886,合计约 **1500 行(~39%)**。
  - 结构化全文扫描(Grep,pattern 覆盖 `^def |^class |_V\d.*ROUTE|^# ` 以及 `weed|collision|terminal|liquidat`、`time|budget|timeout|latency` 等关键词,对全部 3885 行生效,不是抽样):**100% 行**过了这几类模式匹配,确认除下面列出的压缩数据块外,文件里不存在其他未被本笔记记录的 `def`/`class`/路由赋值/顶层注释/weed-collision-terminal-timing 相关代码。
  - **弃读线(按任务要求,故意不解码)**:14 个 base85+zlib 压缩数据块,合计约 **3400 行(全文 ~87%)**——
    - `_V51_BASE_SOURCE`(40-1648 行,≈1606 行,冻结的 v49/v50 基座模块源码,内含市场/照料/走位等具体算法,未解压);
    - 13 个动作路线块(`_V51_ROUTE`/`_V54_ROUTE`/`_V55_LIVE_ROUTE`/`_V56_YARN_ROUTE`/`_V57_PET_ROUTE`/`_V58_RECOVERY_ROUTE`/`_V58_SMOOTHIE_ROUTE`/`_V58_CLONE_ROUTE`/`_V58_KNOWN_YARN_ROUTE`/`_V58_ICE_MINIMAX_ROUTE`/`_V58_BAKERY_YARN_ROUTE`/`_V58_PIZZA_RECOVERY_ROUTE`,合计 12 段独立数据 + 1 段别名复用,共≈1796 行),只记录了变量名、行号、注释标签、被谁消费(`_v51_build_policy`)、以及被哪套分支逻辑选中,**没有解压查看具体动作内容**。
  - 只读了前 300 字符左右的非 agentfile 代码单元格片段来确认其用途(pip 安装、cell magic 抓取、kaggle_environments 验证跑图、市场位置图绘制、gzip/tar 打包),这几段本来就属于"评估/绘图"范畴,任务已预先允许跳过。

- **kaggriculture-structured-economic-policy.ipynb**:
  - 7 个 markdown cell —— **全部读完(100%)**,逐字抄录见上文相关小节。
  - 7 个 code cell —— agentfile 那一格(cell 6,317575 字符)**在 main.py 里读了源码本体,不重复解码 notebook 里的副本**;其余 6 格(pip 安装、cell magic 定义、验证跑图、动画渲染、市场位置图、gzip/tar 打包)只看了片头确认用途,按任务要求跳过其余部分。
