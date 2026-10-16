# 0905 公开 kernel 引入尝试 — peers_0905

> 任务:从 kaggriculture 公开 kernel 里找 4 个"中等强度反应式规则 agent"接进本地竞技场当对手。
> 结果先说结论:**6 个 kernel 全部拉完(预算 6/6,无 429),0 个可以直接加进 peer pool**——2 个是伪装成"policy 架构"的冻结路线磁带、2 个是编译原生 `.so`(且与我们自己已持有的 `ext/sixday` 是同一血统)、1 个源码在私有 Kaggle Model 资产里拿不到、剩下 2 个是真的反应式代码但**各自带一个让它们在我们引擎里完全瘫痪的自身 bug**(己方 720 步全程卡死不动)。细节与证据见下。
> 时间戳:2026-09-05,kagsim 固定店模式(`kagsim.set_fixed_shops(True)`),配对种子 2510000/2520000。

## 拉取账本(预算 6/6,间隔 ≥3s,零 429)

| # | kernel ref | 角色 | 拉取结果 |
|---|---|---|---|
| 1 | `ameythakur20/kaggriculture-premium-first-market-agent` | 主目标 | 拉到,判定=磁带,排除 |
| 2 | `reyhanksatria/adaptive-route-agent-v2` | 主目标 | 拉到,判定=编译二进制,排除 |
| 3 | `jocelyndumlao/kaggriculture-ai-agent` | 主目标 | 拉到,判定=反应式,**但实测瘫痪** |
| 4 | `koushikkumardinda/kaggriculture-starter` | 主目标 | 拉到,判定=反应式,**但实测瘫痪** |
| 5 | `degnonguidi/kaggriculture-agent-builder` | 替补(补 1 号坑) | 拉到,判定=编译二进制,排除 |
| 6 | `jek1wantaufik/building-a-kaggriculture-ai-agent` | 替补(补 2 号坑) | 拉到,判定=源码不可得,排除 |

替补候选 `ameythakur20/kaggriculture-deterministic-farm-planning-agent` 未拉(同作者与 1 号同款嫌疑,预算优先给两个不同作者的替补,押对了——1、2、5 三个确实是同一血统)。

---

## 逐个分类与证据

### 1. `ameythakur20/kaggriculture-premium-first-market-agent` — **磁带,排除**

`%%writefile main.py`(cell 12,65,484 字符)先用 `base85decode+zlib.decompress` 解出 `_V43_MODULES`(解压后 99,446 字节,11 个具名模块:`v21_route_memory_search / v19_terminal / v22_market_impact / v22_weed_repair / v23.state_encoder / v23.simulator / v23.policy_library / v23.planner / v24.market_maker / v43.sparse_router`),看起来像正经的分层架构。**但**紧接着还有第二个独立的 base85+zlib 数据块 `_V43_ROUTES`,解压后 **337,907 字节(比代码块大 3.4 倍)**,内容是一个 dict:`{'default':[...719条], 'yarn_first':[...719条], 'yarn_second':[...719条]}`——每条都是形如 `{'farmer':[...],'hands':[...],'market':[...]}` 的**逐回合完整动作字典,长度恰好等于 720 回合的赛程**。解开 `v43/sparse_router.py` 看到 `build_sparse_shop_router()` 的机制:开局第一次观察到 YARN_STORE 出现的先后顺序,三选一锁定一条分支(`selected_route()`,只在游戏极早期判一次),然后整局回放该分支的 719 步冻结脚本;唯二的"反应"是一个逐帧跑的杂草修补器(把非法格子换成合法格子)和一个可选的、只在 BAKERY 可见后才启动的鸡蛋做市小插件。notebook 标题自己写"climb-safe common opening **with two observable shop branches**"——即官方自认就是"开局按店铺分支选一条录像"。
判据:**动作表按 step 索引、长度=赛程长度、三选一之后不再变化** ⇒ 磁带,不管代码架构包装得多像"policy library"。未执行、未接入竞技场。

### 2. `reyhanksatria/adaptive-route-agent-v2` — **编译原生二进制,排除(安全+同血统)**

整个 notebook 只有 **1 个 cell**(199,007 字符),内容仅仅是:`base64.b64decode` + `zlib.decompress` 一个 `PAYLOAD` 变量 → sha256 校验 → 写出 `submission.tar.gz`。本地解压(只读,未执行)得到 2 个文件:`main.py`(7,573 字节,ctypes 包装壳)+ **`agent.so`(927,424 字节,编译后的原生共享库)**。`main.py` 自己的 docstring:*"Kaggle entrypoint for the frozen **hybrid_shopforge_3day_frontier_state_router_r5** native policy."* 所有决策逻辑(`kag_submission_act`)都在这个不可读的 `.so` 里,`main.py` 只做 struct pack/unpack。
按安全规矩不执行未经审计的第三方原生二进制,因此**完全没有尝试运行**,也没法判断它内部是否反应式。
**关键发现**:这个 codename(`hybrid_shopforge_3day_frontier_state_router_r5`)与本机已有的 `D:\kaggle\kaggriculture\ext\sixday\`(`policy.cpp` 161,711 字节 + `six_day_budget_guard.hpp` 等,来自 0904 已拉取精读的 **`yhay81/three-day-shop-router`**,我们自己读源码本地编译成 `dev/vF1_r5.py`,SOURCES.md 0904 条目在案)是**同一血统**——差别是我们手上这份能读到 C++ 源码再自己编译(可审计),reyhanksatria 这份只给编译好的黑盒,信息量更少。即使能执行也是纯重复,不构成新增量。

### 3. `jocelyndumlao/kaggriculture-ai-agent` — **反应式,但实测在我们引擎里瘫痪**

notebook 本身不含策略代码,cell 2 执行 `git clone https://github.com/jcdumlao14/Kaggriculture-AI-Agent.git`,之后的 77 个 cell 都是对这个仓库做分析/测试/打包。仓库里 `src/` 下有 **279 个 `.py` 文件**,但从 `main.py -> Agent.act()` 往下追真实 import 闭包,**只有 12 个模块被实际用到**(`agent/parser/world/market/decision_engine/actions/planner/scheduler/constants/crop_strategy/crops/market_memory`),其余 ~267 个(含不少空文件、以及 `authentication_manager.py`/`resource_aware_execution_snapshot_trend_analyzer.py` 这类听着唬人但没被 import 的模块)是死代码脚手架。对全部 279 个文件做过危险模式扫描(`subprocess/eval/exec/socket/urllib/requests/ctypes/pickle` 全部干净)。
**策略概述(3-5 行)**:`ObservationParser` 把 obs 转成内部结构 → `World`/`Market` 建状态 → `DecisionEngine.next_task()`(靠 `planner.py`+`scheduler.py`+`crop_strategy.py` 的作物获利排序)每回合选**一个**任务 → `ActionBuilder` 把任务转成 farmer/hands/market 动作字典。架构上是正经的按 obs 决策。
**接入**:复制 `src/`(279 文件原样)+ 精简版 `main.py`(仅加了 2 行 `sys.path` shim,让 `from src.agent import Agent` 能在非 Kaggle cwd 下解析——这是我们加的唯一改动,注释里写明);`dev/v_joce.py` 用 try/except 兜底 `agent()` 只接受 1 个参数(没有 `configuration`)的签名差异,与本仓库已有的 `dev/v_ik.py` 同款写法。
**实测**:手动单步打印发现从 **step 0 开始就卡死输出同一个动作 `{'farmer':['PLANT','MELON'],'hands':[],'market':[]}`,连续 8 步验证过,后续 20 局测试全部只会这一个动作**——从不买种子、不雇人、不移动、不卖货。10 局测试(vN12u×2 席 + v_eco×2 种子×2 席 + vN12q×2 种子×2 席)全部以起始资金 **$3,000** 收场,**0 胜 10 负**。根因在他们自己的 `DecisionEngine.next_task()`——选中任务后不校验是否真的执行成功/是否需要换任务,不是 obs схема 不匹配也不是我们 wrapper 的问题(按任务要求,这类"超出 trivial import shim"的 bug 不修)。

### 4. `koushikkumardinda/kaggriculture-starter` — **反应式,但实测在我们引擎里瘫痪**

单个 `%%writefile submission.py`(111 行),全自包含:fibonacci 雇佣成本表、2 条写死的手部巡逻路线、"需求窗口"(`hour%4==0`)才卖高价品、day≥27/29 触发清仓。没有任何压缩块,没有危险模式。
**策略概述**:按 shed 库存与"需求窗口"决定卖什么;wheat 种子低于 10 就补;按 fibonacci 递增成本预算雇最多 2 个额外劳力;巡逻两条固定六格环路,站在 COOP/PASTURE 上就 FEED/CARE;day 27 起手部停手,day 29 起清空 shed。是一个朴素但读得懂的反应式起手式样例。
**实测**:单步打印发现 bug——`manage_labor_and_liquidity()` 返回 `["HIRE"] * n`(一串裸字符串),被 `market_queue.extend(...)` 拍平成 `[...,'HIRE','HIRE']`,而市场动作要求每条都是**子列表**(如 `['HIRE']`);这个畸形的 HIRE 订单被 kagsim 静默丢弃 ⇒ `hands` 永远是空列表 ⇒ 依赖 hands 的巡逻/喂养/照料逻辑一次都没跑过 ⇒ farmer 又被写死永远 `PASS`。结果 10 局测试全部卡在起始资金 **$2,900**,**0 胜 10 负**。这是他们自己代码里的一行数据形状 bug(`["HIRE"]*n` 应为 `[["HIRE"]]*n`),同样按要求不修。

### 5. `degnonguidi/kaggriculture-agent-builder`(替补)— **编译原生二进制,同血统,排除**

18-cell C++ 构建流程:`%%writefile` 出 `source/policy.cpp`(4,621 字符,注意比我们已持有的 `ext/sixday/policy.cpp` 161,711 字节小得多,像是精简/占位版而非完整策略)、`source/include/six_day_budget_guard.hpp`(8,103 字符)、**`source/tape.inc`(108,506 字符,文件名直接叫"tape")**、`policy_plugin_abi.hpp`、`runtime_types.hpp`、`submission_bridge.cpp`,编译成 `agent.so`。生成的 `main.py`(7,593 字符)docstring **与 2 号 kernel 一字不差**:*"frozen hybrid_shopforge_3day_frontier_state_router_r5 native policy"*。构建末尾的 manifest cell 直接暴露了分段结构:`"boundaries": [0, 72, 144, 216, 288, 360, 432, 504, 576, 648, 719]`(10 段、每段 72 回合)+ `"decision_step": 360` + 硬编码 `"public_rules"` 分支条件——即一个显式的分段索引磁带。
与 2 号同理由排除:不执行未审计 `.so`,且与我们已有的 `ext/sixday`/`dev/vF1_r5.py` 是同一血统的第三个分身,零增量。

### 6. `jek1wantaufik/building-a-kaggriculture-ai-agent`(替补)— **源码不可得,排除**

只有 2 个 cell。第一个 cell 声称要把 9 个模块(`state.py, board.py, actions.py, economy.py, market.py, scheduler.py, search.py, planner.py, agent.py`)拼成 `submission.py`,但这些模块的真实路径是 `/kaggle/input/models/jek1wantaufik/buddy/scikitlearn/agric/2`——**一个私有挂载的 Kaggle Model 资产**,不在 notebook 里,也不在任何我们能定位到的公开仓库。第二个 cell 只是 `kaggle_environments` 冒烟测试(`env.run([agent,"random"])`)。我们没有任何办法拿到这份代码的真实内容;即使去拉这个 Kaggle Model(不同的资源类型,不在本次 kernel-pull 预算范围内),`scikitlearn` 路径段暗示里面可能是 pickle 序列化的模型文件,不会在未审计的情况下反序列化执行。判定:不可得,未接入。

---

## 竞技场实测总表(usable = 不崩溃;两个都不建议入池,理由见下)

固定店模式,配对种子 2510000/2520000,双席位。`vN12u` 只做了 smoke(2510000,两席);`v_eco`/`vN12q` 跑了完整 2 种子×2 席矩阵。

| candidate | 状态 | vs vN12u money(cand / opp) | vs v_eco W-L / mean money(cand / opp) | vs vN12q W-L / mean money(cand / opp) | 总战绩 |
|---|---|---|---|---|---|
| `v_koushik.py` | 运行不崩溃,但**己方全程无效动作** | 2,900 / ~142,200 | 0-4 / 2,900 / 105,429 | 0-4 / 2,900 / 147,450 | **0胜-10负**,己方 10 局全部定格 $2,900(=起始资金) |
| `v_joce.py` | 运行不崩溃,但**己方全程无效动作** | 3,000 / ~142,200 | 0-4 / 3,000 / 105,429 | 0-4 / 3,000 / 147,450 | **0胜-10负**,己方 10 局全部定格 $3,000(=起始资金) |

两者之间几乎无法排名——$2,900 vs $3,000 的差距就是两份代码各自的起始资金常量差异,不代表任何策略强弱。二者与真正的场上强度(v_eco 均钱 ~105k、vN12q 均钱 ~147k、vN12u 均钱 ~142k)相差 35-50 倍,不在 1000-1400 天梯段该有的量级上——这不是"弱"而是"没在打"。

## 结论:该不该加入 peer pool

**一个都不加。** 逐条理由:
- kernel 1、2、5(磁带/编译二进制家族):要么本来就该排除(磁带),要么是我们已经持有的 `ext/sixday` 同一血统的重复/劣化版本(编译二进制、无源码可审计),加入没有任何信息增量。
- kernel 6:源码根本拿不到,无法加入。
- kernel 3、4(joce/koushik):**技术上"能跑"(不崩溃、不返回 0 分),但各自有一个把整局变成 no-op 的自身 bug**,720 回合从不产生有效经济动作。把它们塞进 1000-1400 段的对手池只会变成两个"送分虫"(白给任何候选 +$100k-150k 的分差),污染而不是丰富 peer pool,也不符合任务要求的"中等强度反应式规则 agent"定位。
- 按任务指示("do not try to fix their code beyond trivial import shims"),两个 bug(HIRE 动作形状 / DecisionEngine 任务卡死)都超出了"trivial import shim"的范围,没有修——如果之后想用这两份代码,需要先决定要不要动用"读源码后按机制重新实现"这条 doctrine 允许的例外(不是嫁接、是重写),那已经超出本次任务范围。

## 本次唯一的免费副产品

确认了 `reyhanksatria/adaptive-route-agent-v2` 与 `degnonguidi/kaggriculture-agent-builder` 都是 `hybrid_shopforge_3day_frontier_state_router_r5`(= `yhay81/three-day-shop-router` 家族)的分身——本机 `ext/sixday`/`dev/vF1_r5.py` 已经是这条血统里信息量最大的一份(有可读 C++ 源码),不需要为这条血统再做任何事。

---

## 落盘清单

- `D:\kaggle\kaggriculture\ext\koushik\main.py`(111 行,提取自 koushikkumardinda kernel cell 6,已去掉 `%%writefile` magic 行,内容逐字未改)
- `D:\kaggle\kaggriculture\ext\joce\main.py` + `D:\kaggle\kaggriculture\ext\joce\src\*.py`(279 文件,克隆自 `github.com/jcdumlao14/Kaggriculture-AI-Agent`;`main.py` 加了 2 行 sys.path shim,注释标明是我们加的,其余逐字未改)
- `/home/mio/kaggriculture/dev/koushik_pkg/main.py`、`/home/mio/kaggriculture/dev/joce_pkg/{main.py,src/}` (WSL 侧副本)
- `/home/mio/kaggriculture/dev/v_koushik.py`、`/home/mio/kaggriculture/dev/v_joce.py`(wrapper)
- `/home/mio/kaggriculture/tools/_peer_intel_matrix.py`(本次跑分矩阵脚本,可复用)
- 未落盘(被排除,只在 scratchpad 只读检查过):amey 的解压模块与 `_V43_ROUTES.json`、reyh 的 `main.py`+`agent.so`、degnonguidi 的构建源
