# kernel 提取 0915:aurax7「shop_router_reactive_v5」(91 票) + ahmedberatozer「V43 Recovering Lost Harvests」(56 票)

来源:`.claude/skills/nvidia-kaggle-skill/data/notebooks/_raw_aurax7_kaggriculture-shop-router-reactive-v5.txt`、`_raw_ahmedberatozer_kaggriculture-v43-recovering-lost-harvests.txt`(以及对应 .ipynb)。
上一版基线:0914 提取(RUNS.md「0914 21:00-23:00」段;intel_notes 里 `kernel_aurax7_..._v4.md` / `kernel_ahmedberatozer_..._v38...md` 是渲染原文而非笔记)。本次做法 = 解包 4 个版本的 main.py(v4/v5/V38/V43)逐行 diff + 解码路线 payload 逐日统计,不靠记忆。

**先说关系(重要)**:两本笔记是同一条代码谱系。aurax7 v5 的 main.py 首行 = 「EXP257: V39 base with funded atomic opening」(cell_1 L1),即 Ahmed 的 V39 底座 + V41 的开局/喂料合同(r124/r127/r128)+ aurax7 自己的 r60 深夜救畜;Ahmed V43 首行 = 「EXP260 combined; V41 remains the frozen primary control」并写明「Earlier reservation activation adapted from aurax7 Reactive V5」(cell_4 嵌入源 L1-2)。**V43 ⊇ V5 的全部反应层(除 r60)**,再加 0913 新路线表(V42)与 h23 溢出换卖(EXP277)。两家的「V39 底座」= yhay81 shop-router-0909 十三条整局录带 + 反应式外壳,这与我们 vT7 主干同源。

---

## A. aurax7 / kaggriculture-shop-router-reactive-v5

笔记本结构:4 个 code cell,0 markdown,0 输出。cell_0 工作目录;**cell_1 = `%%writefile main.py`(3,315 行,339 KB)**;cell_2 语法/入口自检;cell_3 打包 `submission.tar.gz`(CRLF→LF)。没有任何文字说明、没有分数——全部信息只能从代码注释读。

### A1. 相对上一版(v4, 0914 已读)的改动 —— diff 结果 +552/−3 行

| # | 位置(cell_1 main.py 行号) | 改动 | 性质 |
|---|---|---|---|
| 1 | L1-3 | 新头注:「EXP257: V39 base with funded atomic opening」「Opening assignment adapted from Rayk Kretzschmar, Rank Your Agent」 | 出处声明 |
| 2 | L961 `_R42_OPENING` | 开局市场单 **`BUY WHEAT 13 / BUY 30 / SELL 30` → `BUY WHEAT 5 / BUY WHEAT 10 / SELL WHEAT 60`**(覆盖全部路线 step0 的 market) | **动作**(低量开局;Ahmed 附录称「low-volume opening」来自 Rank Your Agent) |
| 3 | L2524 `_r85_feed` | 省饲判据里的 care 加成 `bonus=1+pending_care_bonus` → `bonus=_r88_feed_bonus_cost(tile,day)`(新函数 L2630-2655,EXP219):只有**明天是该畜的产出日**才把 banked 的 pending_care_bonus 计入;若今天的 care 在 d29 前已无下一个产出日则 care 计 0 | 判断规则 |
| 4 | L2658-2724 `_r95` (EXP226) | **d10-11 才生效**:把路线里的 `BUY_PRODUCT WHEAT` 削到「未来 48 步内 PICKUP WHEAT + SELL WHEAT 之和 + 6」的物理储备(若前两店 ≥2 毛线店再 +6/天 留给 d12 六羊项目);同回合若有 SELL WHEAT(洗单)则不动 | 判断规则(削减 d10 买麦 40、d11 买麦 21 的过量) |
| 5 | L2726-2854 `_r97` (EXP231) | **供料闸**(step 144-694):若下一步路线要 `PICKUP WHEAT` 而投影仓里麦不够 ⇒ 先把本回合 `SELL WHEAT` 减量,不够再把最后一个 `BUY WHEAT` 加量或追加一单;全程要求 `_r97_budget`(用「库存−2000」的保守报价算成本)≤ 现金,且不引入夜间溢出 | 判断规则 |
| 6 | L2856-2929 `_r124` | **d0 种子预算**:d0 买种前先扣掉「d1 路线里 HIRE 数的 fib 费用」(`_r124_labor_reserve` 读 native[24]),买不起就从最后一单种子往前逐个减;**原子种植**:同回合多单位 PLANT 同一作物而种子不够时,把无效的 PLANT 改 PASS,保留有效者并次步核对 | 判断规则(= 我们 0914「开局现金刀锋」同一伤口的对方修法) |
| 7 | L2931-3026 `_r127` (EXP258) | h23 若 PLANT 后当晚不能 watered ⇒ 删该 PLANT(「avoid unwatered last-hour plants」);**紧急买麦排到 market[0]**(下一步要 PICKUP WHEAT 且仓里不够时在首单位插 `BUY WHEAT shortage`,成本按「双方逐单位锁步」上界 `_r127_prefix_bound` 计) | 判断规则 + 引擎事实 |
| 8 | L3028-3174 `_r128` (EXP259) | **喂料服务顺序**:单位站在仓门格、命令是 FEED 但手上没麦、下一步路线是 PICKUP WHEAT ⇒ 本步改成 `PICKUP WHEAT q+1`,下一步改 FEED(swap);站仓门格 PASS 的单位若未来 ≤4 步内有 FEED 且手上无麦 ⇒ 提前 `PICKUP WHEAT`;**首单卖出可抵扣**:市场首单若是非麦 SELL,用「库存+2j」的保守价把其收入计入预算再跑 r97 | 判断规则 |
| 9 | L3305 | r60 注释「opening liquidity bypassed for v38 plans」→「v41 plans」 | 无行为变化(r60 开局流动性守卫仍不调用,只跑深夜救畜) |

未变:13 条路线 payload(base+12 patch;对 0-12 与 V43 逐步比对只有 step0 不同且都被 `_R42_OPENING` 覆盖)、店序表、d27 切路线 2、番茄/六羊/牛替羊项目、施肥束搜索、终局规划器。

### A2. 计划层(全部来自 payload 解码 `routes_v5.json`,逐日统计)

- **店序→路线表(cell_1 L951-959 `_router`,d6 h0 一次性判定,d27(step 648)全切路线 2)**:含毛线店的前两店才分支,否则路线 0:
  `BAKERY+YARN→3, BRUNCH+YARN→4, FARMERS+YARN→5, ICE_CREAM+YARN→6, PET_CAFE+YARN→5, PIZZA+YARN→7, SMOOTHIE+YARN→8, YARN+BAKERY→9, YARN+BRUNCH→9, YARN+FARMERS→1, YARN+ICE_CREAM→9, YARN+PET_CAFE→10, YARN+PIZZA→6, YARN+SMOOTHIE→11, YARN+YARN→12`。与 v4 相同,与我们 vT7 表同源。
- **畜群终态与买畜时刻**(所有路线 d0h1 牛2羊2、d2h17 牛1、d3h16 牛1 相同;分支从 d6h6 起):
  - 路线 0/2:牛8/羊6/鹅3 —— d6h6 牛2, d7 牛1+1, d8h4 羊2, d9 羊1+1, d10h1 鹅2, d11h1 鹅1
  - 路线 1/4/5(1 家毛线店,靠前的组合):牛6/羊10 —— d6h6 牛2, d7 羊1+1, d8h4 羊2, d9h1 羊1, d10h11-12 羊1+1, d11h0 羊1
  - 路线 3/6/7/8/10/11:牛6/羊11(3 是 d10h1 羊2;10 是 d8h3 羊2/d9h1 羊2/d10h1 羊2)
  - 路线 9(YARN 在前 + BAKERY/BRUNCH/ICE_CREAM):牛6/羊11 但 **d6h6 先买羊2、d7h5/h10 才牛1+1**
  - 路线 12(YARN+YARN):牛4/羊14 —— d6h6 羊2, d7 羊1+1, d8h3 羊1+羊2, d9h1 羊2, d10h1 羊2, d11h1 羊1
- **买地**:所有路线 d6h6、d11h1(两次;第三块只在 d18 番茄项目 / d12 六羊项目条件触发时买)。
- **作物配额**(全 13 条几乎相同):瓜 12(d0)、麦 163 次种植(d0 7 → d2-4 各 3-4 → d6-23 每天 4-14)、莓 33(d5 4/d6 8/d7 4/d8 4/d11 13)、萝卜 31(d24 4/d25 14/d26 11/d27 2);路线 9/12 麦 165 萝卜 28。
- **雇工数/日**(=该日最大 hands):d0 5, d1 3, d2 4, d3 5, d4-5 4, d6-7 7, d8-9 8, d10 11, d11 10, d12-14 9, d15 10, d16-18 11, d19 10, d20-21 11, d22-27 10, d28-29 11;毛线店路线 d16-21 多 1 人(11-12)。全局 HIRE 总次 260-277。
- **条件项目(代码,非录带)**:
  - d18 番茄(L1244-1264 `_v219_qualifies`,step 432 判一次):需 NW/NE/SW 已解锁且 SE 锁、**钱 ≥12,000、番茄价 ≥70、PIZZA/FARMERS 两类店合计 ≥3**、无番茄种/存/株、所有路线 d18 后无 BUY_LAND/PLANT TOMATO ⇒ `BUY_LAND + BUY_SEED TOMATO 10 + HIRE×n`(预算另留 3,000),(5..9,5..6) 十格,d24/d27 按价施肥(L2481 `_r79`:肥价 ≤30 直接施;否则 `bonus×番茄价 ≥ 2×(10×肥价+额外雇工)+100`),d26-29 收。
  - d12 六羊(L1933-1943 `_v233_eligible`):**前两店 ≥2 毛线店、毛价 ≥220、麦价 ≤45**、SE 锁、仓无羊 ⇒ `BUY_LAND + BUY_ANIMAL SHEEP 6 + BUY WHEAT 6 + HIRE×2`(预算 7,000+…,另留 3,000),两工各管 (5..7,5)/(5..7,6)。
  - d9 羊改牛(L1586-1595 `_v231`,step 216-227):路线单笔 `BUY SHEEP 1-2` 改牛,条件 **奶店(PIZZA/ICE_CREAM/SMOOTHIE)≥2 且无毛线店且奶价 ≥ 毛价**、已有牛 ≥4 羊 ≥2,上限 4 头。
  - d12-28 施肥工(L2106-2242 `_r51`+L2387 `_r68`):h1-3 用 8 宽束搜索给 ≤2 个新雇工规划「取肥→逐格施肥」路径,只算未来 3 天内有 WATER 且未收割的麦/萝卜格,**价值 ≥1.5×成本+50** 才雇。

### A3. 执行层机制

- 底盘(L221-936 `Chassis`):只开 `hand_align / weed_repair / sell_lead`(L949 `_SETTINGS`;budget_guard/room_guard/clamp_sells/dead_stock/terminal_liquidation/front_run 全关)。`weed_repair`:PLANT/BUILD 目标格是草 ⇒ 本步 DIG,把原动作排队,等该单位站原地且录带动作是 no-op 时回放;PLANT 只在下一步不是移动时回放(保证同日能浇)。
- 雇工出生格(L2371-2383 `_r62_input_start`、多处):「最空的仓门格,NWSE 序,平局取序首」;HIRE 在单位动作之后结算,新工下一步才能 PICKUP。
- 喂养:r85 省饲(d10-28,h≤21,`bonus×(产品价+5)×1.25 ≥ 麦价` 就跳过喂,且必须明天路线仍会喂该格 `_r86_next_feed`,且 consecutive_unfed==0);r128 喂料 swap/预取(见 A1);r60 深夜救畜(L3176-3315:d<29、h≥22,对「今天未喂且 consecutive_unfed≥1」的畜,按 `畜价+剩余产出×价` 排序,派最近的带麦单位走/FEED)。
- 施肥:番茄项目施肥工;r51 麦/萝卜施肥束搜索;r70 记录父项目取肥数(`max(10, 10+native_need−仓存)`)。
- 收割/防丢弃:d12-28 h23 `_r51_close_warehouse`(L2266-2315):用引擎单位模型精确模拟本步后仓+身上物 >100 ⇒ 按价从高到低加卖非麦/肥产品,麦只卖到「未来 PICKUP WHEAT 储备」之外;aurax7 EXP-154 room guard(L1103-1131):h23 仓+身上 >99 ⇒ 按价加卖(含麦肥)。h23 的 PLANT 若当晚浇不上直接删(r127)。
- 终局:step 712 `_shadow_terminal`+`plan_terminal`(L1022-1099;exec 串 `v5_exec_2.py` 392 行):影子重放路线 2 的 712-717(要求每步恰 9 单 SELL ≥100 的占位单),64 次模拟/4 提案/工人,只接受「工人改动 + 实体交付严格增加 + 各品卖量不减」的 7 步计划;718 卖光投影仓(按价值排序)。

### A4. 市场层

- **卖单提前(底盘 `_sell_lead`,L629-658)**:`step%4 != 0` 且下一步不是开店步(`(step+1)%72==0` 跳过)时,把**下一步**路线要 SELL 的非麦/肥品(仓里有、价 ≥2)提前到本步卖,下一步同量抑制(零量单保留槽位「keeps later market race slots intact」L612)。
- **多步预留 `_r36_reserve`(L1650-1694)**:**step 216-695**(v4/v5 都是 216 = d9;Ahmed V38 是 288,V43 改采 216)接管 sell_lead:把未来 `horizon` 步(默认 2;**step ≥288 恒 4**;336-647 相似度连续 ≥6 步也 3)内路线计划卖的非麦/肥品一次卖掉(遇到未来 PICKUP/BUY 该品即停,不跨 72 步块),记债后续抑制。
- **SELL 排 BUY 前 `_v224_sales_first`**:step ≥144(L1488-1495)与 ≥288(L1704)两处;不把 SELL 越过同品 BUY。
- **按对手砸价损失排序 `_r37_reorder_sales`(L1771-1816,step ≥288)**:同一连续 SELL 块内按 `now−later` 排序,`later` 假设对手先卖 `batch=clamp(对手可见成熟产量, 8, 24)` 件。
- **镜像探针 `_r44`**(L1822-1847):地块相似度 ≥0.9 且双方现金增量同向同额 ⇒ 判镜像,horizon→4(288 后本就 4)。
- 肥:r85(d6-28,仅本回合全是 SELL 单时)卖出「仓存 − max(14, 未来路线取肥递推 + 项目专用)」的多余肥。
- 买麦:路线本身 d0 48、d1 8、d4 6、d6 10、d8 21、d9 18、d10 40、d11 21(+r95 削减、r97/r127/r128 按需补);肥 d6 起零星买(总 46)。
- 开局(L961):`BUY 5 / BUY 10 / SELL 60` ⇒ step0 买 15 卖 15(净零库存),step1 录带 `SELL WHEAT 13 / BUY 5 / HIRE×5 / 牛2 羊2`(SELL 13 实际卖不出)。
- 终局 718:卖光投影仓。

### A5. 声称的分数/名次与证据

**无**。笔记本没有 markdown、没有输出、没有天梯分;唯一「证据」是代码注释里的实验编号(EXP219/226/231/257/258/259)。Kaggle 页面 91 票是提取时的元数据,非本文。

### A6. 对我们最有用的 3 条

1. **【判断/条件规则】喂料物理供给链(r97/r127/r128)**:把「下一步要 PICKUP WHEAT」当硬约束,本步就把麦买到仓里、买单排 market[0]、FEED 无麦先 PICKUP q+1、闲置单位提前取麦。我们 0909 的活体账里「牛出逃/雇工直线连喂」正是这类漏洞;可直接对照 `engine/compiler2.py` 派工判官加「取麦前置」检查。
2. **【判断/条件规则】d0 种子预算给 d1 雇工留 fib 费用(r124)+ 低量开局 `5/10/60`**:与我们 0914「开局现金刀锋」结论一致,对方的修法是「先扣明日雇工费再买种」而不是改开局单;我们 VT7_OPEN buy5 可对照。
3. **【判断】省饲 care 记账只在产出日计(r88)**:`pending_care_bonus` 只在「明天是产出日」时才算进喂的价值;末期 care 若在 d29 前无产出日则价值 0 ⇒ d27-28 少喂/少 care 的依据。

### A7. 覆盖率

读了 4/4 cell。cell_1 main.py:L1-220 Apache 许可证正文弃读;L221-3315 全读(其中 L942 路线 payload 123 KB、L999 单位模型 12 KB、L1001 终局规划器 23 KB 三个大串:payload 解码后逐日统计,单位模型全读,规划器读了头部+函数签名/接受判据,未逐行读中段模拟细节)。

---

## B. ahmedberatozer / kaggriculture-v43-recovering-lost-harvests

笔记本结构:13 cell(5 code / 8 markdown),无输出。cell_0 简介;cell_2 环境;**cell_4 = 以 `b'...'` 字节块嵌入的 main.py(SHA256 `919fc1d6…` 校验通过,3,366 行)**;cell_6 源码哈希/纯标准库/入口检查(⚠️ 明确写「Kaggle 取文件最后一个 callable」`get_last_callable`);cell_8 打包 `submission_competitive_v43.tar.gz` + manifest;cell_10 可选 4 局烟雾测试(默认关);cell_11 评估表;cell_12 归属/变更日志(V34→V43)。

### B1. 相对上一版(V38, 0914 已读)的改动 —— diff 结果 +757/−16 行

| # | 位置(main.py 行号) | 改动 | 性质 |
|---|---|---|---|
| 1 | L942-948 | 路线 payload 换成 `_R108_DATA{actions, routes, shops}`:**41 条路线 = 旧 0-12(yhay81 0909)+ 新 100-128(yhay81 Shop Router 0913, 缺 102)**,共享动作池 3,982 条;新增 `_R108_SHOP_ROUTES`(64 个店对→新路线)与 `_R110_OLD_SHOPS`(64 个店对→旧路线) | **新路线** |
| 2 | L951-959 `_router` | d6 判定改为:**前两店不含毛线店 ⇒ 新表(缺省 100);含毛线店 ⇒ 旧表(缺省 0)**;`state['expert']='EXP240'/'V39'` | 判断规则 |
| 3 | L961 `_R42_OPENING` | 同 A1-2:开局 `5/10/60` | 动作 |
| 4 | L1286-1293 番茄项目 | 请求截止从 h3 放宽:若已承诺且当日路线最后一次 HIRE 在 h4-6 ⇒ 截止 h6(EXP240 注:「New schedules finish native hiring at hour4 or6」;payload 实测:路线 105/101 在 d24-26 h3 多雇 1 人,路线 110 在 d19-26 h2 多雇 1-2 人,118 还有 d23 h2) | 兼容修补 |
| 5 | L1645/L1663 | **预留窗 288→216(d12→d9)**,注明采自 aurax7 V5 | 市场层 |
| 6 | L1956-1965 六羊项目 | EXP242:已承诺羊队的日常请求截止随路线雇工时刻放宽到 h6 | 兼容修补 |
| 7 | L2647-3191 | 并入 V5 的 r88/r95/r97/r124/r127/r128(逐字相同) | 见 A1 |
| 8 | L3193-3329 `_r148` (EXP277) | **h23 溢出换卖**(本笔记标题机制):用单位模型算出黎明入仓会被丢弃的「货物后缀」(按各单位物品入仓顺序),把**仓里同品同量**加为 SELL 单,使黎明后仓向量与原方案完全一致(「Sell only inventory replaced by otherwise destroyed dawn cargo」L3208);次步校验仓向量。`_r148_atomic`(同作物部分种子不足只删无效 PLANT)与 `_r148_seed_prefund`(为下一步 PLANT 预买种)已写但 **`_R148_SEEDS=False` 关闭** | 判断规则 |
| 9 | L3331-3366 | EXP278/279 性能:自制 deepcopy、终局规划器预计算回仓距离;宣称动作逐一相同(322,112 个动作复现) | 无策略 |
| 10 | ⛔ 未并入 | aurax7 的 r60 深夜救畜(「Its rescue wrapper is not incorporated」cell_12) | — |

### B2. 计划层

- **新的店序→路线/畜群表(V43 实际生效;数据来自 payload 解码)**。规律:**没有毛线店时按「奶店 vs 蛋店」再分**——ICE_CREAM/PIZZA/SMOOTHIE 组合走牛8/羊6/鹅3(路线 105/107/108/120-125,d6h6 买牛2),BAKERY/BRUNCH/PET_CAFE/FARMERS 组合走**牛6/羊6/鹅5(d6h6 改买鹅2,d10-11 再鹅3)**,BRUNCH+FARMERS 走牛8/羊4/鹅5(d9 买鹅替羊),FARMERS+BAKERY 牛7/羊6/鹅4(d6 牛1+鹅1),PIZZA+PIZZA 牛9/羊5/鹅3(d9h1 加牛):

| 前两店 (d3,d6) | V43 实际路线 | 畜群终态 | d6 起买畜时刻 |
|---|---|---|---|
| BAKERY+BAKERY / BRUNCH+PET_CAFE | 101 | 牛6/羊6/鹅5 | d6h6:鹅2 d7:牛1+1 d8h4:羊2 d9:羊1+1 d10h1:鹅2 d11h1:鹅1 |
| BAKERY+BRUNCH / BRUNCH+BRUNCH / PET_CAFE+BAKERY | 103 | 牛6/羊6/鹅5 | 同 101 |
| BAKERY+FARMERS / FARMERS+FARMERS | 104 | 牛6/羊6/鹅5 | 同 101 |
| FARMERS+BRUNCH 112 / FARMERS+PET_CAFE 113 / PET_CAFE+BRUNCH 116 / PET_CAFE+PET_CAFE 118 | 112/113/116/118 | 牛6/羊6/鹅5 | 同 101(118 萝卜 38 麦 156) |
| PET_CAFE+FARMERS | 117 | 牛6/羊6/鹅5 | d6h6:牛2 **d7:鹅1+1** d8h4:羊2 d9:羊1+1 d10h1:鹅2 d11h1:鹅1 |
| FARMERS+BAKERY | 111 | 牛7/羊6/鹅4 | d6h6:牛1+鹅1 d7:牛1+1 d8h4:羊2 d9:羊1+1 d10h1:鹅2 d11h1:鹅1 |
| BRUNCH+FARMERS | 110 | 牛8/羊4/鹅5 | d6h6:牛2 d7:牛1+1 d8h4:羊2 **d9:鹅1+1** d10h1:鹅2 d11h1:鹅1 |
| PIZZA+PIZZA | 123 | 牛9/羊5/鹅3 | d6h6:牛2 d7:牛1+1 d8h4:羊2 **d9h1:牛1** d9h10:羊1 d10h1:鹅2 d11h1:鹅1 |
| BAKERY+ICE_CREAM / BRUNCH+BAKERY / BRUNCH+ICE_CREAM / BRUNCH+SMOOTHIE / FARMERS+PIZZA / FARMERS+SMOOTHIE / ICE_CREAM+(BAKERY,BRUNCH,FARMERS,ICE_CREAM,PET_CAFE,SMOOTHIE) / PET_CAFE+ICE_CREAM / PET_CAFE+SMOOTHIE / PIZZA+BRUNCH / PIZZA+PET_CAFE / SMOOTHIE+(BAKERY,FARMERS,ICE_CREAM,PET_CAFE,PIZZA) | 105 | 牛8/羊6/鹅3 | d6h6:牛2 d7:牛1+1 d8h4:羊2 d9:羊1+1 d10h1:鹅2 d11h1:鹅1(= 旧路线 0 的畜群) |
| BAKERY+PET_CAFE 106 / BAKERY+PIZZA、BRUNCH+PIZZA、FARMERS+ICE_CREAM、PET_CAFE+PIZZA、SMOOTHIE+SMOOTHIE 107 / BAKERY+SMOOTHIE、ICE_CREAM+PIZZA 108 / PIZZA+BAKERY 120 / PIZZA+FARMERS、SMOOTHIE+BRUNCH 121 / PIZZA+ICE_CREAM 122 / PIZZA+SMOOTHIE 124 | 106/107/108/120/121/122/124 | 牛8/羊6/鹅3 | 同 105 |
| 任何含 YARN_STORE 的店对 | **旧表 3/4/5/6/7/8/9/1/10/11/12**(见 A2) | 牛6/羊10-11 或 牛4/羊14 | 见 A2;payload 里的新路线 109/114/115/119/125-128 **存在但未启用** |

- 新路线与旧路线 0 的差异位置(逐步比对):路线 100 只差 d8(雇 10 人不是 8;卖单改到 h1)与 d24-29;路线 105/107/101 从 d6/d9 起差 230 步左右,**d24-26 密集**(每天 22-24 步不同);路线 110 从 d10 起几乎每天都不同(d19-26 多雇 1 人,h2)。作物配额、买地(d6h6/d11h1)、d0-5 完全相同。
- 新路线卖量(step<712,剔除 ≥100 的终局占位单),路线 105 vs 0:麦 322/297、肥 356/362、毛 200/184、奶 270/258、蛋 88/81、莓 310/270、瓜 72/72、萝卜 47/47 —— 新带**多卖莓 40、奶 12、麦 25**;卖单小时分布 h0-1 占比更高(105: h0 34 + h1 48 单 vs 0: 29+46)。
- 其余条件项目与 A2 相同(番茄/六羊/牛替羊/施肥工),只放宽了截止小时。

### B3. 执行层机制(相对 A3 的新增)

- `_r148_overflow`(L3208-3242):h23,市场单 <10 且预算可负担 ⇒ 单位模型模拟本步后仓 `stock` 与黎明入仓 `loss`;按「各单位背包顺序」列出会被丢弃的尾巴 `tail`,逐件累加为 SELL(只卖仓里已有的同品,且不超过 10 单),取**黎明后仓向量与原方案完全相同**的最长方案;次步用 `_r148_same_stock` 校验。评估表称仓库损失 4,376 vs 5,713 件(cell_11)。
- 施肥/喂养/收割其余与 A3 相同;r60 未并入 ⇒ V43 **没有深夜救畜**。

### B4. 市场层(相对 A4 的差异)

- 预留窗起点 216(采自 V5);288 起 horizon 4、SELL 排前、砸价排序不变。
- 新路线录带自身的卖法差异(payload 数据,非反应层):① 卖单集中到 **h0/h1(黎明产出后即卖)**,如路线 100 d24h1 `SELL STRAWBERRY 10 / WOOL 7 / FERT 9 / EGG 6` 排在 HIRE 前;② **同回合把肥拆成多单**(d25h0 `SELL FERT 9 / 2 / 2 / 2`,d26h0 `4/3/3`)——引擎按订单序号与对手锁步逐号结算,拆单占用更多序号(用意待用 market_model 核:若逐单位定价则拆单不改总价,只改与对手同序号单的先后);③ 同回合 SELL 放在 BUY_SEED 前(旧带相反)。
- cell_12 明写 V35 曾评估并**拒绝** Rank Your Agent / Kunal Desale 的「卖单独立评分」思路;V36 采 tetsutani 的四步预留。

### B5. 声称的分数/名次与证据(cell_11 原文表,全部是**本地面板**,无天梯分)

| 组 | 胜/负/平 | 严格胜率 | 均钱差 |
|---|---|---|---|
| Development V43 | 99/0/13 | 88.39% | +7,169 |
| Development V42 | 87/3/22 | 77.68% | +7,011 |
| Independent V43 | 412/10/26 | 91.96% | +6,259 |
| Independent V42 | 375/14/59 | 83.71% | +6,135 |
| V43 vs V42 直接对打(独立) | 39/3/22 | 60.94% | +117 |
| Historical top recordings | 114/6/0 | 95.00% | +21,626 |
| Historical opponent recordings | 146/4/0 | 97.33% | +19,979 |

- 32 个保留世界配对:己方钱 +96、钱差 +125、积分 +4.58pp(bootstrap 95%:钱 [54,151]、差 [72,190]、分 [2.9,6.5]pp)。作者自述:反应面板只有 **7 个配置(含同血统路由器)**,「These are new game worlds, not seven independent elite teams」;**去掉 V42 自身对局后 384 局 V43 373/7/4 vs V42 370/9/5,积分差只 +0.65pp**;「not a major new production economy or a guaranteed ladder rating」。
- 时间:EXP277/278 在 Windows 冻结计时检查失败(71.66 / 52.16 ms),发布的 EXP279 通过(Windows 最大 43.81 ms、Linux 17.58 ms)。manifest(cell_8):`live_rating_guarantee: None`,`optional_game_checks: NOT RUN`。
- 对比我们的尺:他们的「Historical recordings 95-97%」= 对固定录带,与我们 ladder-same-seed-ruler 的「录带存活率随对手分单调降」教训一致,不能当强度证据。

### B6. 对我们最有用的 3 条

1. **【判断/条件规则】无毛线店局的畜群分支**(B2 表):我们 vT7 表对无毛线店对一律路线 0(牛8/羊6/鹅3);0913 血统在 BAKERY/BRUNCH/PET_CAFE/FARMERS 组合改 **d6h6 买鹅2 → 牛6/羊6/鹅5**,BRUNCH+FARMERS 牛8/羊4/鹅5,PIZZA+PIZZA 牛9/羊5/鹅3。可直接用 kagsim 同店序镜像验证(我们已有 d6 人群胜率表,先查库里这几条店序的最强整带是不是就是这种畜群)。
2. **【动作 + 判断】h23 溢出换卖(r148)**:与我们「仓 100 格满则买不进口粮 ⇒ 畜群全逃」是同一机制的另一面;规则可移植:黎明入仓前把「会被丢弃的后缀」等量换成仓内同品卖单,仓向量不变、白赚一笔。作者自评只 +0.65pp,别高估。
3. **【判断】预留窗提前到 d9(216)**:V43 唯一从 aurax7 V5 采纳的东西;我们 SELL_LEAD/LEAD_N=3 目前从何时起?若从 d12 起,可试 d9 起(2 步 horizon)——但注意我们 0914 市场层神谕「lead8 之上 <$1k/局」,预期收益小。

### B7. 覆盖率

读了 13/13 cell。cell_4 嵌入源 3,366 行:许可证 L1-222 弃读;L223-3366 中与 V5 逐字相同的部分以 diff 确认后按 A 部分的阅读覆盖,V43 独有段(L942-959、L1286-1293、L1956-1965、L3193-3366)全读;payload 解码并逐日统计;三个 exec 串同 A7(第三个 `_proposals` 60 行全读)。

---

## C. 与我们规则表(ENGINE_RULES.md / market_model.py)需核对的引擎数字(全部来自 cell_1 L999 exec 串 = 作者从 kaggle-environments 1.32.7 抽出的单位模型,以及 L1720 价格参数)

- 作物表:`WHEAT first 2 / max_yield_day 4 / max_yield 6`,`CARROT 2/3/4`,`TOMATO 8/8/interval 1/max 4 ongoing`,`STRAWBERRY 10/10/interval 2/max 4 ongoing`,`MELON 10/12/max 6`。
- **WATER 加产窗口(非 ongoing)**:`window_start=(max_yield_day+1)//2`,龄 ∈ [window_start, max_yield_day] 时每次浇 +1(施肥有效期内 +2),上限 max_yield;`yield_units` 初值 1。⇒ 麦龄 2-4 最多 +5 到 6;萝卜龄 2-3;**瓜龄 6-12 共 7 次机会,不施肥 5 次即满 6,施肥 3 次即满**(与我们「瓜施肥纯浪费」判决对照:施肥只省浇水次数不加件数)。
- FERTILIZE 有效期 `fertilized_until_day = max(旧, day+2)`(含当天 3 天);种植当天 `consecutive_unwatered=1`。
- 非 ongoing 作物寿命 `max_lifespan_step=(planted_day+max_yield_day+1)*24`,之后每 2 步 yield −1,≤0 变草。
- 动物:`GOOSE first 4 / interval 1 / max_held 4`,`COW 8/2/6`,`SHEEP 6/3/6`(r88 用同一表算产出日)。
- 单位可走进 LOCKED 格;DROP/PICKUP/PLACE(非畜)只需站四个仓门格;HIRE 出生格 = 最空仓门格 NWSE 序。
- 价格参数(L1720):WHEAT base 25 T400 sqrt/log 0.8/0.2;CARROT 35 T450 hinge/sqrt 1.0/0.7;TOMATO 60 T200 hinge/sqrt 0.4/0.6;STRAWBERRY 120 T100 sqrt/linear 0.7/1.6;MELON 250 T300 log/sq 0.2/3.6;EGG 50 T332 hinge/log 0.4/0.2;MILK 160 T122 sqrt/linear 0.6/1.6;WOOL 200 T105 log/sq 0.2/3.2;FERT 100 T200 linear/linear 0.4/0.4;I0 均 10000,hinge gain 8.0,地板 1 —— 与我们 market_model.py(验收 0/6471)逐项核一遍即可,预期一致。
- 买麦成本上界的锁步假设(L2939 注释):「Both players quote one unit before either commits」,己方第 j 单位前最多 j−1 己方 + j−1 对方购买已扣库存 ⇒ 与我们「两席同号订单同价锁步」一致。

## D. 本次生成的数据文件(scratchpad,可复制到 index/)

`…/scratchpad/nb/`:`routes_v5.json`(13 条)、`routes_v43.json`(41 条)、`shops_v43.json`(64 店对→新路线)、`route_summaries_v43.json`(逐路线畜群时刻/买地/雇工/种植/卖买逐日)、`shop_table.md`(完整 64 行店对表)、`diff_v4_v5.txt` / `diff_38_43.txt` / `diff_v5_43.txt`、`ahmed43_main.py`(SHA 校验过的 V43 源)、`aurax7v5_main.py`。
