# prvsiyan「Kaggriculture Frontier」两份 notebook 提取(0915)

> 源文件:`.claude/skills/nvidia-kaggle-skill/data/notebooks/_raw_prvsiyan_kaggriculture-frontier-the-soil-remembers-rain.txt`(103 票, 25 cell)与 `..._the-moon-counts-melons.txt`(94 票, 38 cell)。两份都是 ipynb JSON 原样 dump、**无任何 output**(execution_count 全 null),所有数据都藏在 `json.loads(lzma.decompress(base64.b64decode(...)))` 载荷里——本次全部本地解码后只看结构与汇总,未执行任何 notebook 代码(cell 12 会往工作目录写几十个对手文件)。证据级别一律 **[外部]**(见 kaggri-doctrine 〇)。

## 0. 总判决(先读这段)

1. **两份 notebook 的 `AGENT_SOURCE`(cell 3)字节相同**:sha256 `02b1fee4b0e48027…`,89,193 B,1,161 行。它 = **yhay81「Shop Router 0909」原封 13 条 719 步路线 + (前两家店)→路线 的店序表**(main.py L1-244,作者自注「No routing, repair, sale, or liquidation rule has been changed」)**+ prvsiyan 自己叠的 7 层补丁**(V216/V217/V218/V219/V224/V226/V231,L451-1161)。
2. **13 条路线与店序表和我方 vT7 主干逐步相同**:与 `D:\kaggle\data\index\routes_tetsutani.json`(R42 覆盖前的原始 base+patches)比对,13 条 × 719 步 **0 步差异**,15 条店序表逐项相同。⇒ **计划层对我们没有任何新信息**;这两份 notebook 的价值全在:(a) 补丁层的「条件化项目块」写法,(b) **我方血统在真实公开局上的失败解剖**(同一骨架!),(c) 161 条公开局录带 + 种子 + 双席可复现奖励的现成对手池。
3. **没有任何天梯名次/分数声称**。唯一官方数字:被撤下的「双 Yarn 羊圈附件」两次完成提交得分 **600.0 / 696.1**(两份 cell 0 原话「two completed official samples of 600.0 and 696.1」),作者据此撤回。其余全是本地配对对局(V224C「No public rating」、V226A「No public rating is attached」,moon cell 7/19 载荷 qualification 字段)。
4. 两份共用同一套实验基建(runner、对手包、审计器);**soil = 作物/劳动/羊圈线**,**moon = 卖单时序/饲料修复/牛群替换/市场流重建线**。以下分开记。

---

## A. 「The Soil Remembers Rain」(103 票, 25 cell)

### A1. 是什么
- **agent 类型:路线(录带)路由器 + 观测触发的有界修补**。d6 h0(step 144)按前两家店选 13 条录带之一,d27 h0(step 648)切终局带 2;每步照抄录带,只做:杂草修复(L95-111)、卖单提前一步(L167-191)、末步清算(L194-202)。补丁层再加 7 个「有界」规则(见 A3/A4)。
- **可运行提交代码**:是。cell 4 exec `AGENT_SOURCE` 取出 `_INLINE_TAPES`/`SHOP_PLANS`;cell 5 `rebuild_agent` 断言 <100,000 B 后写 `main.py`;cell 15 打成 `submission.tar.gz`(只含 main.py)。文件末尾 `kaggle_agent = agent`(L1161)——与我方「Kaggle 取最后一个 callable」认知一致;runner 里还断言 `get_last_callable(...) is globals['agent']`。
- **声称的分数/名次**:无。cell 0/2:默认策略「restores the V232Late feed baseline」= feed_baseline(V226A)+ 后期牛群替换(V231, cap 4);V233/V234 羊圈附件因官方 600.0/696.1 与「fresh holdout with no outcome gain」被禁用。
- ⚠️ 不一致:soil 的 DEMO_JOBS(cell 12 载荷)sha 是 `6c1f6dfa…`(标签 V235Combined = 后期牛 + 羊圈),与已发布 `AGENT_SOURCE`(`02b1fee4…`)不符;runner 会因 sha 不匹配自动丢弃 expected 奖励断言,所以 notebook 能跑,但「六局复现」的期望值实际是旧版本的。
- 真实公开局(moon cell 7 载荷 REPORT.new_public.soil,soil 部署版):107191723 66,310 vs 67,647(负)· 107194627 **72,884 = 72,884(平)** · 107195459 **82,678 = 82,678(平)** · 107196599 120,285 vs 120,290(**负 $5**)。⇒ 镜像局到 $1 级别分胜负,和我方「镜像局 = 顶端主战场」判断一致。

### A2. 计划层(= yhay81 0909 路线,与我方 vT7 逐步相同;这里只留骨架供核对)
从 13 条录带直接统计(cell 3 `_INLINE_TAPES`;我方 `routes_tetsutani.json` 同):
- **路线 0(默认/非 Yarn 对)**:牛 8(d0h1 ×2, d2h17 ×1, d3h16 ×1, d6h6 ×2, d7h1 ×1, d7h8 ×1)· 羊 6(d0 ×2, d8h4 ×2, d9 ×1+1)· 鹅 3(d10h1 ×2, d11h1 ×1);**买地 d6h6 与 d11h1**(13 条全同);瓜 12 格全在 d0;莓 33 格 d5-8 + d11;麦 163 格 d0-27 滚动;胡萝卜 31 格 d24-27;建 14 牧场 + 5 鸡舍;**雇工/日** 5,3,4,5,4,4,7,7,8,8,11,10,9,9,9,10,11,11,11,10,11,11,10,10,10,10,10,10,11,11(合计 260);买麦 155、买肥 46。
- **Yarn 分支(路线 3-8,10,11)**:牛 6(取消 d7 两头)· 羊 10-11(d7 起分批:d7 ×2, d8 ×2, d9 ×1-2, d10 ×1-2, d11 ×1)· 鹅 0;17 牧场 + 1-2 鸡舍;雇工 275-277(d16/d18/d20 上到 12)。路线 9/12(Yarn 在前):d6h6 改买羊 2;路线 12 牛 4 羊 14,d11 一次买 23 莓种、d9 起麦种按日 8-11 批买。路线 1(YARN→FARMERS_MARKET):牛 6 羊 10、麦少种。
- 店序表(L44-60)与我方 `table` 逐项相同;未列的店对 → 路线 0;d27 一律切路线 2。
- 录带里的 SELL 数量是「卖光」式超额挂单(路线 0 全局 SELL WHEAT 累计 18,280),不是真实卖量,**不要拿来当卖单配额**。

### A3. 执行层(补丁层机制,逐条;行号 = 解码后 main.py)
- **yhay81 基座**:`repair_weeds`(L95-111)——当步动作是 PLANT/BUILD_COOP/BUILD_PASTURE 而脚下是 WEED 时插入 DIG,该工人后续动作在**当日内**顺延(队列每天清空 L98-100);`projected_shed`(L114-149)只对「在仓旁 2×2 格」的工人估算 PICKUP/DROP/PLACE 对仓的影响;`liquidate`(L194-202)末步 718:在仓旁且有货的工人 DROP,按 价格×数量 降序卖光投影库存。
- **V216 首日雇佣金储备**(L451-475):仅 step 23;从录带 step 24 数 HIRE 单数 k(1-5),所需 = (1,1,2,3,5)[:k] 之和 × `farmHandCostMult`;若 0 ≤ 钱 < 所需 且 投影仓麦 ≥ 3 且 麦价 ≥ 缺口(且录带 step 23 本无市场单)⇒ 市场单改为 `SELL WHEAT 1`。**= 我方 0914「开局现金刀锋」(d1 雇工 $4 被拒即牛出逃)的同一漏洞、更小的修法。**
- **V217 农夫空闲救饿**(L478-574):h16-21、每局最多 2 次、农夫当步为 PASS、录带当日剩余无 FEED;目标 = `consecutive_unfed ≥ 1` 且未喂的动物;规划「(PICKUP WHEAT)→走→FEED→原路回」且每步都落在录带 PASS 上,位置不符即弃。
- **V218 终局捡肥**(L577-732,致谢 Dmitrii Gluzdov「Seven-Turn Rescue」):step 712 且路线 2 且 **肥价 == 1** 且录带 712-718 无买/种/建/捡肥;≤3 个空闲工人各 ≤7 步(捡 ≤3 格肥后回仓 DROP),先算「物理产量上界」(仓+背+肥格+作物上限:麦 12/胡萝卜 8/瓜 12,番茄/莓按 `yield_units`)> 100 则放弃。在镜像平局里就是 ±$1-3 的分胜负手段。
- **V219 番茄项目**(L735-943):**d18 h0(step 432)判资格**:10×10 且已解锁恰 {NW,NE,SW} · 钱 ≥ 12,000 · 番茄价 ≥ 70 · 已开店里 PIZZA_SHOP+FARMERS_MARKET 计数 ≥ 3 · SE 象限 y∈{5,6}×x∈{5..9} 仍 LOCKED · 无番茄种/库存/作物 · 录带 d18-29 无 BUY_LAND、无 PLANT TOMATO。**d18 h≤3 下单**:`BUY_LAND` + `BUY_SEED TOMATO 10` + HIRE×n;n = 作物工 (d19-23,d25 且 h≤2:1;d26-28:3;其余 2)+ 施肥工(d27);d24/d27 且肥价 ≤ 30 再 `BUY_PRODUCT FERTILIZER 10`;预算 = fib 雇佣 + 4,500(地+种)+ 肥 + 录带本步其他买单,**钱 < 预算+3,000 则放弃**。工人规则:d18 无作物则 PLANT(WEED 先 DIG);之后每日 WATER(d<29)、`fertilized_until_day < day+2` 且背有肥则 FERTILIZE、`yield_units>0` 则 HARVEST;`step ≥ 718−距离` 回仓 `PLACE TOMATO`(不用 DROP,仓满不丢);番茄每步追加 `SELL TOMATO 投影量`。**这就是我方 0914 记的「番茄块 = d18 买第 4 象限 + 加雇 + 10 格番茄」的原始出处。**
- **V228/V229 胡萝卜项目**(soil `carrot_labor.py`,cell 12 载荷 EXTRA_SOURCES;非默认):d12 h0(step 288)判资格:钱 ≥ 12,000 · 胡萝卜价 ≥ 40 · 需求分 = 1+6×Σ(PET_CAFE 2 / FARMERS_MARKET 1) ≥ 31 · SE 上两行 10 格 LOCKED · 录带 d12-29 无 BUY_LAND、h≥3 无 HIRE。d12/15/18/21/24 各买 10 胡萝卜种(5 批 50 格),收割日 15/18/21/24/27 雇 4 人、d12 雇 2、其余 1;**收割条件 `day − planted_day ≥ 3 且 yield_units>0`**;工人 `step%24 ≥ 23−距离` 回仓 PLACE。V229 = 同物少雇 2 人(省 $610)。实测:50 格 → 150 单位;三条公开局 −3,545→+3,299 / −5,936→−8,220 / +3,725→+1,454(cell 8 表)。
- **V233/V234 羊圈项目**(`sheep_repaired.py`;已禁用):d12 判资格:`unlocked_shops.count('YARN_STORE') ≥ 2`(店可重复!)· 毛价 ≥ 220 · 麦价 ≤ 45 · SE (5..7,5..6) 6 格 LOCKED · 录带 d12 后无买羊/买地。d12 下单 `BUY_LAND`+`BUY_ANIMAL SHEEP 6`,**d12-29 每日** `BUY_PRODUCT WHEAT 6` + HIRE×2;预算 7,000(地 4,000 + 羊 3,000)+ 麦 + fib,储备 3,000/1,000;仓容 `投影+入库 > 100` 拒;两名工人各管 3 格:建牧场→DIG→PLACE→FEED→CARE→HARVEST→COLLECT_FERTILIZER,h≥23−距离 回仓 PLACE;V234 再加「饿羊 − 背麦 − 仓麦 = 缺口(≤6/日)就买麦」救援。**结果:毛 81→108、六羊全喂全照料,但自家现金 −15,818/−17,616;对手掉更多,钱差 −22,980→−8,507 仍是负局**(cell 19-20)。

### A4. 市场层
- **卖单提前一步**(yhay81 `advance_sales` L167-191):把录带**下一步**的 SELL 提前到本步;跳过条件:下一步是 718 之后、`next_step % 72 == 0`(开店日 h0 前一步)、以及 `step % 4 == 0 且 step < 144`(V224 前是全程跳 %4 步);**永不提前 WHEAT/FERTILIZER**;要求价 ≥ 2;总单 ≤ 10;本步提前的量下一步从录带单里扣掉(L152-164)。
- **V224 卖单前置**(L947-976,step ≥ 144):SELL 冒泡到 HIRE/BUY_LAND/其他买单之前,但**不越过同品 BUY_PRODUCT/BUY_ANIMAL**;丢弃数量 ≤ 0 的单。(= 我方合壳 SELL_LEAD + SELL_FIRST 的同源机制。)
- **V226 麦补货**(L980-1046):step 24-695、非 h23、非开店日前一步;市场单无任何买单/无 WHEAT 单、录带下一步也无买单;需求 = 下一步**将在仓旁**的工人的 `PICKUP WHEAT` 数(含 V217 任务);缺口 = 需求 − 投影仓麦,**0 < 缺口 ≤ 4、每日 ≤ 8、仓 ≤ 100、钱 ≥ 100 + 缺口×(价+10)** 才 `BUY_PRODUCT WHEAT 缺口`。
- **V231 后期牛替羊**(L1048-1158):**d9 h0-11(step 216-227)**、已开店 ≥ 3、奶店(PIZZA/ICE_CREAM/SMOOTHIE)≥ 2、**无 YARN_STORE**、奶价 ≥ 毛价、场上牛 ≥ 4 羊 ≥ 2、录带本步恰一条 `BUY_ANIMAL SHEEP 1-2` ⇒ 改成 COW(累计 ≤ cap=4);之后把录带的 `PICKUP SHEEP`/`PLACE SHEEP` 改成 COW(先确认仓里真有牛);多出的奶只**并入既有 `SELL MILK` 单**,不新开单。moon 版早期闸是 step 195-227、cap 2。
- 番茄:d24/d27 买肥 10(价 ≤ 30);番茄每步卖投影量。羊圈:多出的毛/肥只按「实际收获记账」追加卖单。

### A5. 与引擎相关的具体数字(只记新的或可能与我方不同的)
- **雇佣费**:当日第 k 次雇佣 = fib(k),k 从 0 起 1,1,2,3,5,8,13,21,34,55,89,144(L748-751);12 人/日 = $376/日;有 `farmHandCostMult` 配置项。
- 预算表:COW 400 / SHEEP 500 / GOOSE 300;种子 WHEAT 10 / CARROT 20 / TOMATO 50 / STRAWBERRY 100 / MELON 80(L826-827;公开局账本平均价逐项吻合)。**买地:公开局两次共 $3,000(1,000+2,000),控制器给第三块预算 4,000 ⇒ 疑似逐次翻倍 [推断]**。
- 配置键:`boardSize 10 / turnsPerDay 24 / shedCapacity 100 / maxMarketOrdersPerTurn 10 / farmHandCostMult 1`(L990-991)。
- 观测字段(tile):`kind`(WEED/PASTURE)、`animal`、`fed_today`、`cared_today`、`consecutive_unfed`、`fertilizer_available`、`yield_units`、`planted_day`、`placed_day`、`watered_today`、`fertilized_until_day`、`crop`;farm:`hires_today`、`unlocked_quadrants`;town `unlocked_shops` **可含重复店名**。
- 作者假设的单格施肥上限:WHEAT 12 / CARROT 8 / MELON 12(L613);胡萝卜 ≥3 天可收(`carrot_labor.py` `_v228_worker` 里 `day−planted_day≥3`);番茄 d18 种 → 产出窗 d26-29(L797 注释)。**未在引擎里核实,只作交叉核对线索。**
- 公开局 107426389 账本(moon cell 26 载荷,与我方骨架同一路线 0):我方 8 牛 6 羊 3 鹅,奶 245 件均价 $214.9、毛 161 件均 $68.3、莓 249 件均 $94.9、麦卖 305 件均 $43.4、肥卖 349 件均 $41.4、买肥 46 件均 $38.5、雇 260 人次 $3,630;对手 **20 牛**(d0 2, d2 1, d3 1, d6 2, d11 6+1, d13 3+3, d14 1, d19 1)2 羊 4 鹅,奶 **420 件均 $211**,番茄 91 件均 $99.9,雇 299 人次 $7,539,买麦 345。**同一局双方合计奶 665 件均价仍 ~$212** ⇒ 我方「奶 319 = 整局双方合计容量」的固定数在多奶店城镇不成立,容量随开店组合变 [外部,待 kagsim 按店序复核]。

### A6. 对我们最有用的 3 条
1. **[判断/条件规则] 「多产 ≠ 多钱、赢局常来自对手掉得更多」三连实证**:羊圈 +27 毛自家 −15.8k;胡萝卜 +150 件把一局负 −5,936 打成 −8,978;饲料修复赢下 107191256 是自家 −912、对手 −5,088。作者的验收口径(每次改动必报:实际收获/喂食/直接成本/**双方**终钱/得失局)与我方「配对钱差 + 对手均钱」规矩一致,可直接借它 0.6 MB 的配对实验记录(EVIDENCE/LIVESTOCK_PAIRED_ROWS 等载荷)当反面教材库。
2. **[动作] V216 首日现金闸 + V226 麦补货**:两者都是我方 vT7 同骨架的已知漏洞(d1 雇工被拒→牛出逃;空仓 PICKUP→FEED 失败→两日未喂牛出逃)。V226 的机制可直接按「预测下一步在仓旁工人的 PICKUP WHEAT 需求」重实现;作者实测 rank-5 录带:牛出逃消失、奶 218→245、钱差 −11,816→−2,566(仍负)。
3. **[判断/条件规则] 项目块的资格闸模板**(番茄/胡萝卜/羊圈/牛替羊四个同构):`固定判定日 h0 一次判资格(地块 LOCKED + 现金 ≥ X + 目标品价 ≥ P + 已开店组合计数 + 录带未来无冲突单) → 当日 h≤2-3 一次性下单(地/种/畜/雇)→ 专属工人索引 → 只卖实际记账的增量`。这是把「看店/看价的决策」塞进录带路由器而不破坏录带的最小侵入写法,正是我方 0914「缺口在看价格的决策」要做的层。

### A7. 覆盖率
- 读了 **25/25 cell**(11 md 全读;14 code 全读源码,cell 3 解码为 1,161 行 main.py 全读)。
- 载荷:12 个 lzma 变量全部解码并按结构汇总(EVIDENCE 206 行、PHYSICAL 64 行、SHEEP_CASH_RECORDS 6、LIVESTOCK_SUMMARY 4 面板、LIVESTOCK_PAIRED_ROWS 592 行只做分组聚合、HISTORY/ABLATION/REACTING/DEMO/SHEEP_JOBS 只看标签与期望值)。
- **弃读线**:① `EXTRA_SOURCES` 六个变体源只做 diff(sheep_repaired / carrot_labor 的新增段全读;baseline.py、sheep_first.py 未逐行);② `REACTING_FILES`(aurax7 v2 / tetsutani market_smart / evgen v226 三家第三方 agent,11.8 MB)只看文件头;③ `FIXTURE_DATA` 12 条公开局原始动作带只统计买单,未逐步读;④ Apache 许可证正文(L247-448)跳过;⑤ 未执行任何 cell。

---

## B. 「The Moon Counts Melons」(94 票, 38 cell)

### B1. 是什么
- 与 soil **同一个 `AGENT_SOURCE`**(cell 3 字节相同,ORIGINAL_CANDIDATE_SHA 相同),同一套 cell 4/5/13/15 打包链;moon 的 DEMO_JOBS sha 与发布源一致(标签 V232Late = feed_baseline V226A + V231 cap 4),六局复现期望:vs aurax7_v2 种子 9413601 135,245:132,765;vs raw_e107426389 113,893:110,562;vs raw_e107442173 110,826:133,806 / 110,521:138,361。
- 类型同上:路线路由器 + 有界修补。**无分数/名次声称**;cell 7 载荷 `qualification`:「No public rating for V224C」;cell 19:「No public rating is attached to this source」。
- 真实公开局(REPORT.new_public.moon,moon 部署版,均为负):107191256 73,665:77,538 · 107191357 108,789:114,042 · 107191873 96,629:116,659 · 107194205 109,840:114,557 · 107195462 122,311:127,324。soil cell 23 另记 moon v39 首负 107488643 −7,350(奶 266 件 $50,205 vs 对手 347 件 $63,671;对手 13 牛/280 人次 vs 我 9 牛/260)。
- 版本谱系(按载荷标签):V215 → V218(终局捡肥)→ V221B(番茄)→ V224A/B/C(卖单时序三消融)→ V226A(麦补货,成为基线)→ V231C2/C4(牛替羊)→ V232Late(默认)。

### B2. 计划层
- 同 A2,逐步相同,不重复。moon 独有的是 cell 29-33「牛群发现臂」:把录带 d9 的 1-2 只羊单改牛(cap 2/4),其余全按录带。

### B3. 执行层
- 同 A3(同一源码)。moon 额外给出 **V224 三消融的定义**(cell 12 载荷 EXTRA_SOURCES diff):V224A = 只前置 SELL;V224B = 只把「跳过 %4 步」限制到 d6 前;V224C = 两者合一。
- cell 26-28 **公开局现金审计器**(`public_cash_audit.py`,7.7 KB 全读):用官方 `interpreter` 的「工人+市场」前缀对每一步独立重放,逐步核对双方现金与非黎明私有状态(1,438 次现金核对、1,380 次私有状态核对),把终钱差拆到 `op:item` 粒度。**它取动作用的是 `replay['steps'][step+1][seat]['action']`——独立印证我方 0910「录带错位一步」的修正方向。**

### B4. 市场层
- **V224 证据**(cell 7 载荷 EVIDENCE 900 行 + REPORT):
  - 时序发现集 12 局:V221B 2-10(均 −2,915)→ V224A 2-10(−2,601)→ V224B 4-8(−2,586)→ **V224C 4-8(−2,081)**。
  - 「Fresh reacting」48 局(aurax7 v2 与 tetsutani market_smart 两家**同血统**对手,12 新种子双席):V221B **22-26** → V224C **48-0**(均差 2,419→5,420,最差 −2,976→+889)。
  - 250 条公开局:211-39 → 218-32(+8/−1);128 条「guarded rank routes」:128-0 → 126-2(**−2 局**,fresh_r3 +80→−532)。
  - ⇒ 与我方合壳结论同向:**卖单前置/提前对同血统镜像是决定性的,对异血统只是小正**;且有具体反例(r3 录带)。
- **市场流重建**(cell 10,`FLOW_RESEARCH` 全文读):从公开市场库存 I、已知城镇消耗 D 与自家仓变化 S−S′ 反推 `对手净供给 = I′−I+D−(S−S′)`。第一版 24 局 89,208 次转移 928 次不符,原因:**引擎 `_commit_unit` 只在成交价 > $1 时把货加进市场库存,$1 地板卖出是「销毁」不进库存**;修正后 86,268 次转移 0 不符(2,994 次非零对手流全中,2,940 次地板歧义排除)。文中的配置假设:「four-step shop demand and 24-step town-center demand」(店每 4 步、镇中心每 24 步消费)。**[外部] 两条都值得 grep sim.hpp 直证升级。**
- **供给预测器判死**(cell 22):用 24 步前对手正供给预测下一步:45,277 次预测精确率 28.06% / 召回 13.99%,准确率 96.38% **低于「永远预测无事件」的 97.03%**;「可见收割→回仓」观察器 42.90%/23.82% 同样输给基线;拿它做时序闸的候选 42 局 +2/−2、均差 5,241→3,886,判死。⇒ 与我方「卖单时序层 lead8 之上只剩 <$1k/局」的神谕上界互相印证。
- **饲料修复**(cell 18-19):机制同 A4 V226;rank-5 录带上 4 麦分两次买消掉 2 次空仓拾取与 4 次无麦喂食,牛不出逃,奶 218→245(产=收=卖),现金流分解:奶 +5,137、莓 +1,303、蛋 +308、肥 +234、毛 +401、麦卖 −546、买麦 −150;对手奶 −1,229、肥 −310、莓 −588。318 条公开局 +4/−0(实为两条历史双席);「Fresh reacting」48-0 双方**逐字节相同**(规则未触发)。
- **对手池去重**(cell 22):Dynamic Route Agent = Aurax v2 逐字节相同;Most Powerfull Route = SevenTurnWide 只差 JSON 空白;Evgen 底盘不同但 13 条路线全等 Shop0909。⇒ 我方对手池同族去重规矩的外部印证。

### B5. 引擎数字(moon 独有)
- `_commit_unit` 的「>$1 才入市场库存」[外部];店 4 步/镇中心 24 步消费 [外部];黎明有「automatic inventory returns」改变仓(雇工消失时背货自动回仓)[外部,与我方「畜产品直接入仓」相关,待核]。
- 现金审计器统计口径:HIRE 事件按 `len(hands)` 增加计数,BUY_LAND 按 `unlocked_quadrants` 增加计数,`_commit_unit` 每件一事件(可直接移植到我方 ledger 工具)。
- 牛群发现臂结果(cell 33 载荷,4 条公开局双席):107426389 −4,253 → **+9,138(cap2)/ +15,060(cap4)**;107424452 +20,068 → +23,533/+23,872;107427389 +19,721 → +22,484;107423497 不变。后期闸(step 216-227)在 fresh 72 局 **0 次触发、0 得 0 失**,新公开负局 12 局 0 得 0 失(107442106 −19,318→−13,711 仍负)。
- 分段对照(cell 19 载荷 `current_rank_population.by_rank`,每档 4 局,对手为该名次的「guarded route」):r1 4-0(+35k)、r2 4-0(+2.4k)、r3 4-0、r4 2-2、**r5 2-2(最差 −11,816)**、r6 2-2、r7-r10 4-0、**r50 0-4(−3.8k)**、r150-r7000 4-0。⇒ 这套骨架对录带池「越靠前越难」不成立(r7 +45k、r50 全负),再次说明录带池排序 ≠ 天梯。

### B6. 对我们最有用的 3 条
1. **[判断/条件规则] 后期牛替羊的资格闸是我方缺的「看店决策」最小样本**:d9 h0-11、奶店 ≥ 2 且无 Yarn 且奶价 ≥ 毛价 ⇒ 把录带里 1-2 只羊改牛,其余动作不动。单局 +13k,但总体几乎不触发——说明**触发条件写得太窄**(需要录带恰好在那 12 步有羊单);我方若做,应把「按店序改畜群构成」放在 d6 路由选择里而不是事后改单。
2. **[判断] 奶容量随开店组合变**:107426389 双方合计奶 665 件均价 ~$212、莓 358 件、毛 199 件;107488643 奶 613 件。要用 kagsim 按该局店序复核我方「奶 319」的市场悬崖表,改成「按店组合」的容量表。
3. **[动作] 现成对手池**:moon `FIXTURE_DATA` 161 条 + soil 12 条公开局原始动作带(含 719 步动作、sha、可复现奖励与种子的 636 条 job 记录,期望自家终钱 42,932-181,274,中位 99,497),已导出到 scratchpad `prvsiyan_public_pool_moon.json`。可按我方「真局种子 + 席位 + 店序固定」规矩并入留出池(⚠️ 先用 kagsim 验 3 局逐美元复现,再谈入池)。

### B7. 覆盖率
- 读了 **38/38 cell**(19 md 全读;19 code 源码全读,cell 3 同 soil)。
- 载荷:24 个 lzma 变量全部解码汇总;`FLOW_RESEARCH` 与 `PUBLIC_CASH_AUDITOR` 全文读;`CATTLE_CONTROLLER` 与发布版 diff 全读(只差 cap 与闸步);`FEED_AGENT_SOURCE` sha = soil `feed_baseline.py`,未重读;EVIDENCE 900 行只做分组统计;HISTORY_JOBS 636 条只做统计。
- **弃读线**:① `REACTING_FILES` 三家第三方 agent 只看文件头;② `FIXTURE_DATA` 161 条原始动作带只抽 107426389 一条统计买单/雇工;③ `PUBLIC_CASH_EXAMPLE.events` 逐笔事件未读(只读汇总表与时间线);④ `REPORT.transfer.cases`/`largest_regressions` 只看前几条;⑤ 未执行任何 cell。

---

## C. 与我方台账的对接(行动建议,均为 [外部] 级,动手前过 `intent/preflight.py`)
1. **不必再解码/比对 yhay81 0909 路线**:已证与 `routes_tetsutani.json` 逐步相同(本次比对脚本在 scratchpad `decode_agent.py`/plans.json)。
2. 我方 vT7 外壳对照清单:V216(d0 h23 卖 1 麦保雇工)↔ 我方现金闸 v2;V224(SELL 前置 + %4 步只在 d6 前跳)↔ 合壳 SELL_FIRST/SELL_LEAD——**核对我方 lead 是否也在 step%4==0 与 next_step%72==0 处跳过**;V226 麦补货 ↔ 我方是否有「下一步 PICKUP WHEAT 缺口」闸(memory 只记了仓容/喂食截断修复);V218 终局 $1 捡肥 ↔ 镜像平局的 tie-break。
3. 三个可复核的引擎命题:`_commit_unit` 地板卖不入库存;店 4 步/镇中心 24 步消费;黎明背货自动回仓。grep `sim.hpp` / 官方 `kaggriculture.py` 直证后写进 `ENGINE_RULES.md`。
4. 奶/毛/莓的市场容量改为按开店组合建表(用 107426389 / 107488643 两局做校准点)。
