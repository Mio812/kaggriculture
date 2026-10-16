# 两份公开 kernel 提取:lime0001「Score2710 t23 Smart Harvest」· leoprovorov「Kaggricult-Man Reverse-Engineering Part 1」(0915)

> 原文:`.claude/skills/nvidia-kaggle-skill/data/notebooks/_raw_lime0001_score2710-t23-kaggriculture-smart-harvest.txt`(单 cell 脚本, 2,896 行)· `_raw_leoprovorov_kaggricult-man-reverse-engineering-part-1.txt`(14 cell, 12 md + 1 code + 附件图 5 张)。
> 证据级别:凡未标注者一律 **[外部]**;标 **[本机对照]** 的是我用本机文件/天梯快照核过的。引用格式:lime 用原始 dump 行号 `L###`;leoprovorov 用 `cell N` 或解码出的包内文件 `file:行`。
> 本机对照材料:`/d/kaggle/data/index/routes_tetsutani*.json`(vT7 路线库)、`intent/market_model.py`、`ENGINE_RULES.md §5`、天梯快照 `/d/kaggle/data/leaderboard/0915_1349/kaggriculture.zip`(2026-09-15 03:49 UTC)、`/d/kaggle/data/ladder_56221560/rows.json`。

---

# A. lime0001 — Score2710 t23 Kaggriculture Smart Harvest(2 票, 最后运行 2026-09-14 00:27 UTC, kernel_type=script)

## A1. 是什么
- **agent 类型**:录带路由器 + 反应外壳(ahmedberatozer 血统)。整份脚本 = ahmedberatozer 笔记本 build 出来的 `main.py` 原样上传成 script kernel(L2-19 头注:「Kaggriculture EXP-167 candidate. Not submitted automatically」「Kaggriculture v31 / EXP-157, Ahmed Berat Ozer, September 9 2026」)。作者署名链:thomastschinkel · yhay81 · destbreso · aurax7 · tetsutani · prvsiyan · Dmitrii Gluzdov · lucifer19 · Steven Lee Hans(L2-19, L1139-1203, L1729, L2521)。lime0001 本人**零原创代码**——全文找不到任何 lime/smart-harvest 字样(L1 之外)。
- **版本定位** [本机对照]:含 EXP239/240/241/242(L941-960),不含 V43 里的 EXP257-279 ⇒ 落在 ahmedberatozer **V40「Plans That Fit the Shops」(09-13 12:12)~ V41「Review Candidate」(09-13 22:21)** 之间;kernels.db 里 V41 79 票、V43 56 票。
- **可运行提交**:是。末尾 `__main__` 块把自身打包成 `submission.tar.gz`(L2880-2895);`agent=globals().pop('agent')` 保证最后一个 callable 是导出策略(L1726, L2874,呼应我们记的「Kaggle 取最后一个 callable」坑)。
- **「2710」的证据**:**笔记本内没有**——无输出 cell、无截图、无日期,只有标题。[本机对照] 天梯快照 09-15 03:49 UTC:`lime0001` TeamId 16699165 **第 567 名 2598.2**(2 次提交, 最后一次 09-14 13:31 UTC),低于银牌线 2640.5;≥2710 的队只有 324 支。⇒ 标题分数**当前不成立**(可能是某一时刻的峰值,无法核)。「t23」含义未知。
  - 同快照:ahmedberatozer 队「track」**2767.2(第 183)**、lucifer19 2695.8、aurax7 队 2628.5、tetsutani 2614.5、yhay81 2543.7、Thomas Tschinkel 2954(第 17)。⇒ 这条血统的**作者本人版**在银牌线之上,lime 的复制版在线下。
  - [本机对照] 我方 vT7i(56221560)与 lime0001 的 sub 56227965 真打过 1 局:ep 108976923(09-14 17:07 UTC)**我 82,706 vs 他 124,047(−41k)**,当时他分 2045 上升期。回放未下载。
- **血统**:yhay81 路线(0909 v3 的 13 条 + **0913 新 28 条**)+ Gluzdov E182 终局规划器 + prvsiyan 番茄/羊/牛项目 + lucifer19 报价重排 + leoprovorov 镜像探针 + aurax7 仓满守卫 + tetsutani 死库存/草修补。是已知公开路线 **yhay81** 的改版;与 tetsutani/kaitofukami 只是共享机制,不是同一份带。
- **与 RUNS.md L4059 已记的 tetsutani 卖单机制同源**(_r36/_v224/_r37/_dead_stock/_clamp_sells/_front_run/_r44 全部在本文件里,行号见 A4),本条不重复展开,只记增量。

## A2. 计划层(全部来自解码后的 `_R108_DATA` 路线负载 L944;统计脚本在 scratchpad,不入库)
**路线集 = 41 条 719 步带**:0-12 = yhay81 shop-router-0909 v3([本机对照] 与 vT7 底库 `routes_tetsutani.json` 13 条**除第 0 步外逐步相同**);**100-128 = yhay81 shop-router-0913 新时刻表(L941「EXP239 native schedules: yhay81 Shop Router 0913」),28 条,[本机对照] 我方 10 个路线文件(v2-v7/tapes/tom)里一条都没有**。

**路由规则**(L955-965 `_router` + L950-953 EXP241):
- step 144(d6 h0)读前两家店有序对;`use_new = 前两店无 YARN_STORE`;无毛线店 ⇒ 查 `_R108_SHOP_ROUTES`(64 个有序对全覆盖, 缺省 100);有毛线店 ⇒ 查旧表 `_R110_OLD_SHOPS`(= vT7 的 15 条毛线店表, 其余 0)。
- L950-952 原话:「fixed two-policy choice, learned with five whole-team held-out folds」「all five fold trees use only first-two-shop YARN_STORE count」⇒ 他们用整队留出的 5 折 CV 学了一棵树,树只用「前两店毛线店个数」这一个特征来选 V39(旧)还是 EXP240(新)。
- step 648 一律切路线 2(终局带);[本机对照] 3-12 与 100-128 在 ≥648 与路线 2 逐步相同 ⇒ 切换对它们是空操作,只对路线 0/1 有 11/68 步差。

**共同骨架(路线 0, = 我们记忆里的人群主干时刻表, 数字核对一致)**:牛 d0 2/d2 +1/d3 +1/d6 +2/d7 +2 = 8;羊 d0 2/d8 +2/d9 +2 = 6;鹅 d10 2/d11 1 = 3;买地 step 150(d6 h6)$1000、265(d11 h1)$2000,SE 象限整局不买;作物种植次数 麦 163 / 莓 33 / 瓜 12 / 萝卜 31;买麦 172 买肥 46;雇工/日 d0 5, d1 3, d2 4, d3 5, d4-5 4, d6-7 7, d8-9 8, d10 11, d11 10, d12-14 9, d15 10, d16-18 11, d19 10, d20-21 11, d22-27 10, d28-29 11;最多 11-12 人。

**0913 新路线的畜群分支(按前两店;只在无毛线店时启用)**:
| 前两店(有序) | 路线 | 牛/羊/鹅 | 备注 |
|---|---|---|---|
| 缺省(表外) | 100 | 8/6/3 | d8 才与路线 0 分叉 |
| BAKERY/BAKERY, BRUNCH/PET | 101 | 6/6/5 | 鹅 d6 2 + d10 2 + d11 1;d6 h6 分叉 |
| BAKERY/BRUNCH, BRUNCH/BRUNCH, PET/BAKERY | 103 | 6/6/5 | **麦泵**:d12-26 买麦 3,463 卖 3,4xx(每步买 60-63 再卖) |
| BAKERY/FARMERS, FARMERS/FARMERS | 104 | 6/6/5 | 买麦 571;肥 102 次 |
| 21 个奶店类组合(ICE/SMOOTHIE/PIZZA 混合等) | 105 | 8/6/3 | d6 h1 分叉;肥 91 次 |
| BAKERY/PET | 106 | 8/6/3 | |
| BAKERY/PIZZA, BRUNCH/PIZZA, FARMERS/ICE, PET/PIZZA, SMOOTHIE/SMOOTHIE | 107 | 8/6/3 | |
| BAKERY/SMOOTHIE, ICE/PIZZA | 108 | 8/6/3 | 肥 102 |
| BRUNCH/FARMERS | 110 | **8/4/5** | 肥 116 次、买肥 101 |
| FARMERS/BAKERY | 111 | 7/6/4 | |
| FARMERS/BRUNCH | 112 | 6/6/5 | 麦泵 1,536 |
| FARMERS/PET, PET/BRUNCH, PET/FARMERS, PET/PET | 113/116/117/118 | 6/6/5 | 118 萝卜 38 |
| PIZZA/BAKERY, PIZZA/FARMERS, SMOOTHIE/BRUNCH, PIZZA/ICE | 120/121/122 | 8/6/3 | |
| PIZZA/PIZZA | 123 | **9/5/3** | |
| PIZZA/SMOOTHIE | 124 | 8/6/3 | 麦泵 1,086(d21 起) |
| 毛线店组合(109/114/115/119/125-128) | — | 6/11/0 · 7/8/2 · 8/9/0 · 6/6/5 · 8/6/3 | **在表里但 lime 路由器不用**(EXP241 判旧表更好) |

- 与 0909 相比,0913 全部路线**施肥次数 87-116 vs 61**:多出的全是**麦(d13-26, +22)与萝卜(d25-26, +7)施肥**(路线 105 近似位置模拟),莓施肥 61-62 次不变。⇒ 呼应我们 0913 订正「麦施肥 +2/天」与 0914「近同变体对手施肥多 10/天」。
- 其余维度 0913 与 0909 基本不变:买地时刻(150/265)全同;莓 33/瓜 12/麦 156-165/萝卜 28-38 格;雇工日历只在 d22-26 有 ±1 的差(0913 多数路线 d24-26 雇 11 人 vs 路线 0 的 10 人,毛线店系 d15-26 到 12 人)⇒ 又一条「计划维度跨对局几乎不变」的旁证。

**条件项目(外壳层, 反应式, 只在满足门槛时改路线)**:
| 项目 | 触发日 | 门槛(原文条件) | 动作 | 位置 |
|---|---|---|---|---|
| V231 羊改牛 | step 216-227(d9) | 已开店 ≥3 · 奶店(PIZZA/ICE/SMOOTHIE)≥2 · 无 YARN · 奶价 ≥ 毛价 · 已有牛 ≥4 羊 ≥2 · 当步恰有 1 张 BUY SHEEP 单(1-2 只)· 累计 ≤4 | 把该 BUY/PICKUP/PLACE SHEEP 改成 COW, 记 milk_credit 多卖奶 | L1599-1608 |
| V233 六羊 SE 块 | d12 h0-1 | 象限={NW,NE,SW} · YARN ≥2 · 毛 ≥220 · 麦 ≤45 · SE (5-7,5-6) LOCKED · 钱 ≥ 预算(7000+6 麦+雇工 fib)+3000 · 仓 +12 ≤100 | BUY_LAND + 6 羊 + 6 麦 + 2 雇工;2 名专职工每天再雇(建牧场/放羊/喂/照料/收/收肥);饿羊救济买麦 ≤6/日 | L1946-1999, L2001-2054 |
| V219 番茄块 | step 432(d18)h ≤3 | 象限={NW,NE,SW} · 钱 ≥12,000 · 番茄价 ≥70 · PIZZA+FARMERS ≥3 · SE 行 5-6 LOCKED · 无番茄 | BUY_LAND + 10 番茄种 + 每日加雇专职工(d18/d24 2 人, d19-23/25 1 人, d26-28 3 人施肥/2 人不施肥, L1308)种 (5-9,5-6);d24/27 施肥若「bonus×价 ≥ 2×(10 肥+雇工)+100」(L2501-2516);d29 不浇只收 | L1250-1339, L1501-1516 |
| R51 麦/萝卜施肥巡游 | d12-28 h1-3(d12/18 除外) | 用带子前瞻 4 天算每格「施肥后多出的产量」,8 宽束搜索路径 ≥3 格;价值 ≥1.5×成本+50;钱 ≥成本+3000;仓 ≤95 | 多雇 1-2 人 + 买肥 q,次步 PICKUP 后沿路 FERTILIZE | L2133-2262, L2407-2426 |

## A3. 执行层机制 —— 「smart harvest」到底是什么
**结论:脚本里没有任何叫 smart harvest 的规则;标题是包装。** 与「收割」相关的全部机制:
1. **Gluzdov E182 终局规划器(712-718)**(L1004-1105 + exec 模块 L1007):step 711 先用私有影子把路线 2 的 712-718 跑一遍(要求 712-717 市场单恰为 9 张 ≥100 的 SELL,L1047),再对每个单位提议「1-2 个资源束(有产量的 HARVEST 格 / 有肥的 COLLECT 格)+ 走回仓 + DROP」替换基线后缀,`max_simulations=64, proposals_per_actor=4`(L1096),只在**物理占优**(零溢出、每个基线单位的入仓前缀都保住、每步库存 ≥ 基线)且终局卖出件数严格增加时接受;任何一步观测与预期不符即放弃并回退到「带货回仓」恢复。[外部] 在 leoprovorov 的包里 `settings.json` 用 128/1/8。
2. **单位动作前瞻用的是引擎语义拷贝**(L1005 `unit_model`,标注来自 kaggle-environments 1.32.7,SHA bc8a5487…):[本机对照] 与 ENGINE_RULES.md 逐条一致——种植日 `consecutive_unwatered=1`、非持续作物浇水窗 `[(myd+1)//2, myd]` +1/施肥 +2、FERTILIZE 覆盖 day+2、DIG 不动畜、可走进 LOCKED、腐烂每 2 步 −1。**没有发现与我们不同的引擎事实**。
3. **草修补队列**(L514-559):PLANT/BUILD 目标是草 ⇒ 当步 DIG 并把原动作排队,只在该单位仍站原格且带子动作为 no-op 时回放;PLANT 若下一步是移动则放弃(浇不了水就保种子)。
4. **人手对齐**(L504-511)、**h23 仓满守卫**(aurax7 版 L1113-1135:仓+背包 >99 就按价格高到低加 SELL)、**h23 精确入仓预演**(L2286-2335:用 unit_model 模拟本步动作后算仓 −100,先卖非麦/肥品,再卖超出未来 PICKUP 储备的麦)。
5. **省饲 r85**(L2528-2551):对今日未喂且 consecutive_unfed==0 的畜,若 `bonus×(产品价+5)×1.25 < 麦价` 且明日带子仍会喂它(L2618-2646 逐小时模拟明日带子含 PICKUP WHEAT 数量)则把 FEED 改 PASS;bonus = 明日产出时才结算的 pending_care_bonus + 1 次可能的 CARE(若下次产出日 >29 则 0,L2656-2673)。
6. **肥超储即卖**(L2580-2592):d6-28 只有 SELL 单的步,肥 > max(14, 未来 PICKUP 肥 − 未来买肥 + 专职工需要)的部分卖掉。
7. **麦储备两道闸**:R95(L2683-2729)d10-11 把 BUY WHEAT 截到「未来 48 步 PICKUP+SELL 麦 +6(毛线店 ≥2 再 +6/日)」;R97(L2789-2859)step 144-695 保证下一步 PICKUP WHEAT 有货:先缩本步 SELL WHEAT,再加 BUY,预算用 `price(inv−2000)` 保守报价,不许引入新溢出。
8. 专职工的收割:番茄工 `yield_units>0 ⇒ HARVEST`,d29 不浇(L1374-1383);羊工 喂→照料→收→收肥 顺序(L2023-2027);终局距离到期即回仓 PLACE(L1386-1388, L2008-2009)。

## A4. 市场层
- **开局**(L967-970, EXP-173 「isolate opening market sequence」):所有路线 step 0 市场改成 `BUY 13 / BUY 30 / SELL 30`([本机对照] 原 0909 v3 = `BUY 13 / SELL 13 / BUY 13`;我们 vT7 底库已是 B13/B30/S30)。
- **底盘设置**(L948):只开 hand_align/weed_repair/sell_lead;budget_guard/room_guard/clamp_sells/dead_stock/terminal_liquidation/front_run 全关(被后面的外壳替代)。
- **卖单提前**:step <288 或 ≥696 用原 `_sell_lead`(L628-657:step%4≠0、不跨 72 步店块、只提前非麦/肥、次步扣减);**288-695 用 `_r36_reserve`(L1663-1707)**:同店块内预卖未来 `_R37_HORIZONS` 步的计划 SELL 并按到期步记债,遇同品 PICKUP/BUY 即停,**不避排水步**;视野:基线 2,镜像连续 6 步 ≥0.90 ⇒ 3,探针命中 ⇒ 4;但 **EXP179 把 288-695 一律钉成 4**(L1895)。
- **SELL 排 BUY 前**(L1481-1497,step ≥144/288 两处都挂了)。
- **同块报价重排**(L1784-1829):连续 SELL 块内按「对手砸 8-24 件时的价损 now−later」降序;批量 = min(24, max(8, 对手场上可见成熟件数))。价格函数逐字拷贝引擎(L1733-1765),[本机对照] 参数与 `intent/market_model.py` **完全相同**。
- **镜像探针 r44**(L1838-1860, 明写「inspired by leoprovorov, Two Coins Mirror Counter v1」):336-647 步只在全 SELL 步记 probe 价值;下一观测若双方现金增量之差 ≤ max(5, 5%·probe) 且相似度 ≥0.90 ⇒ 判对手也在抢跑。
- **终局**:step 718 全员仓边 DROP + 把投影仓按价值降序全卖(L985-999);712-717 由带子的 `SELL 1000` 哨兵清仓。
- **买麦买肥**:路线内买麦 128-190 件(泵路线 571-3,463)、买肥 16-101;外壳按上面的储备闸增减。番茄块施肥买量 = max(10, 10+次步 PICKUP 肥 − 仓存)(L2433-2451)。

## A5. 逆向工程/事实发现
本脚本不做逆向;它**内嵌**的事实:引擎语义拷贝(A3-2, 与我们一致)、市场参数(A4, 与我们一致)、「Agents act on steps 0..718」(L244)、雇工出生格取最空仓门格 NWSE 序(L2159-2160, L2401 与我们记的一致)。

## A6. 对我们最有用的 3 条
1. **【动作/材料】yhay81 0913 的 28 条非毛线店世界路线 + EXP241 规则「前两店无毛线店才用新带」**——不在我方任何路线库里;新带只差在畜群分支(6/6/5、8/4/5、7/6/4、9/5/3)与麦/萝卜施肥 +26~55 次,骨架其余全同。按 doctrine 二属「纯选择」可入 d6 候选库,**先过 h2h + 留出池(FIX_SHOPS)**;注意 lime 复制版天梯只 2598,作者版 2767——带子价值要单独量。
2. **【判断/条件规则】三个条件项目的精确门槛**(A2 表):d9 羊改牛(奶店 ≥2 且无毛线店且奶价 ≥ 毛价,≤4 只)、d12 六羊块(毛线店 ≥2、毛 ≥220、麦 ≤45)、d18 番茄块(钱 ≥12k、番茄 ≥70、披萨+农贸 ≥3)。正是我们 0915 天梯解剖里「畜群配比要跟店序走」缺的那一步;且每个项目都带**预算护栏(钱 ≥ 成本+3000)与仓容护栏**,不是裸开关。
3. **【动作】省饲 r85 的完整算式 + 明日带子核对**(A3-5):跳喂的条件不是「产品价低」而是「今天喂带来的 bonus 件数 × (价+5) × 1.25 < 麦价」并且明日仍会喂(不让畜逃)。我们记忆里只有一句「省饲」,这里是可直接移植的判据。
- 附:**A1 的天梯事实**——同一份代码复制者 2598 vs 作者 2767,再次说明「同代码不同版本/不同提交时刻」差 170 分;我方 vT7i 输它 41k 的那局是本血统 V4x 对我们的真实强度读数。

## A7. 覆盖率
- 读了 **2,896/2,896 行**(含 L194-219 许可证尾、L1139-1203 NOTICE);4 条超长行处理:L944(94,550 字符 base85 路线负载)**未逐字读、已解码做统计**(A2);L953(旧店表)全读;L1005/L1007 两个 `exec` 字符串**展开全读**(引擎语义 + 终局规划器)。
- 弃读线:L20-193 Apache 许可证正文(标准文本)。
- 未做:没有下载 ep 108976923 回放、没有在 kagsim 跑这 28 条新带(留给主循环决定)。

---

# B. leoprovorov — 🕷️Kaggricult-Man: Reverse-Engineering. Part 1(36 票, 最后运行 2026-09-14 17:01 UTC, notebook)

## B1. 是什么
- **agent 类型**:录带路由器 + 终局规划器 + 一个「有门槛的镜像抢跑」外壳。cell 5 原话:「The base is a frozen Seven-Turn Rescue agent」——即 Dmitrii Gluzdov 的 E182「Seven-Turn Rescue」包(`NOTICE.txt`:「active public parent is Yusuke Hayashi's yhay81/shop-router-0909 v3」),外加作者自己的 T4 层(`combined_runtime.py`)。
- **可运行提交**:是。cell 12(259 KB)把 12 个文件(main.py / combined_runtime.py / base_main.py / policy.py / router_parent.py / terminal_planner.py / unit_model.py / settings.json / actions.json 5.1 MB / LICENSE / NOTICE / BUILD_MANIFEST.json)从 b85+zlib 解出、校 sha256、打成 `submission.tar.gz`(整包 sha256 dce48b34…)。`main.py` 入口 `build_agent(sale_mode="adaptive_lead_two", crop_guard=True)`。
- **声称分数**:笔记本**不声称天梯分**。cell 7 截图数字:「REAL MATCHES LOADED 98 · 63W 27L 8T · LOCKS IN BY END 89/90 · MEDIAN LOCK-IN DAY 15.0」,以及左栏「43 real Kaggle replays of the public 95.5%-win-rate agent」(哪一个 95.5% agent 未说明);截图标注为 2026-09-10 研究服务器实拍(cell 6)。[本机对照] 天梯快照 09-15 03:49 UTC:`AlekseiProvorov` TeamId 16794207 **第 764 名 2512.6**(2 次提交, 最后 09-14 00:57 UTC)。
- **血统** [本机对照]:`actions.json` 13 条带 = 我方 vT7 底库 13 条**除 step 0 外逐步相同**(他的 step 0 = 原版 B13/S13/B13);`router_parent.py` 的 `SHOP_PLANS`(15 条)= 我们 `routes_tetsutani.json['table']` 逐项相同;`unit_model.py` 与 lime 的 exec 模块**逐字节相同**;`terminal_planner.py` 与 lime 的只差格式。⇒ **就是 yhay81 shop-router-0909 v3 + Gluzdov 终局包**,非 tetsutani/kaitofukami。
- 有 **Part 2「God's mode. Hacked stores」**(cell 1 链接 `leoprovorov/god-s-mode-hacked-stores`, scriptVersionId 349839124;kernels.db 记 2 票, 09-14 17:13)——**不在本次材料内,未读,需登记 SOURCES.md**。

## B2. 计划层
- 全部继承 yhay81 0909 v3:`router_parent.py:17-49`——`ROUTE_STEP=144` 读 `unlocked_shops[:2]` 有序对查 15 条表(值 3-12 与 1),其余 plan 0;`FINAL_PLAN_STEP=648` 切 plan 2;`LAST_STEP=718` 清算。13 条带的畜群/买地/雇工/作物与 A2「共同骨架」同(0/2/100 系 8/6/3,毛线店系 6/10-11 或 4/14)。
- **作者没有改任何计划层**(cell 5:「The parent remains frozen」)。
- 作物替换属外壳:`combined_runtime.py:53-57, 366-408`——step 264-575 内,莓价 ≤$8 连续 12 步且番茄价 ≥20 且 ≥ 莓价+15 时,把当步 `BUY_SEED STRAWBERRY` 中 1 粒换成番茄,并把下次 `PLANT STRAWBERRY` 改 `PLANT TOMATO`;整局最多 2 次(注释:番茄同为持续作物,父带后续 WATER/HARVEST 仍有意义;麦不换,因单收后格会空)。

## B3. 执行层
- 继承:草修补(`router_parent.py:84-100`,按单位排队、当日清空)、终局清算(`183-191`)、Gluzdov 712-718 物理闭合规划器(`policy.py` + `terminal_planner.py`,`settings.json` = enabled / max_simulations **128** / passes 1 / proposals_per_actor **8**;`policy.py:38-40` 只允许 64/1/4 或 128/1/8 两档)。`policy.py:66-109` 影子基线要求父带 712-717 恰为 9 张 ≥100 的 SELL、无草阻塞的排队动作、仓 ≤100、无活畜在库。
- 作者新增的执行层 = 0。

## B4. 市场层(作者的 T4 层, `combined_runtime.py`)
- **镜像门**:`public_similarity`(86-105)= 双方雇工数、象限数相同且**全 100 格**(kind,crop,animal)逐格相同比例;`_front_run`(254-314)要求 **step 336-646** 且相似度 ≥0.90 **连续 6 步**才开。[对照] ahmedberatozer 的 `_r37_similarity` 只算非空格且 ≥8 格——两家门不同。
- **提前卖**:找父带未来 1-3 步的 SELL(只 STRAWBERRY/MILK/WOOL/MELON/EGG/TOMATO;100/1000 视为清仓哨兵排除),按父带自身「提前一步」规则反推真实卖步,再提前 `extra_lead`(1;若已判对手抢跑则 2)步卖出 min(投影仓, 计划量),**≥4 件才动**;卖出量记为该原始步的 credit,到期步从父单里扣(240-252),保证不重复卖。
- **对手抢跑探测**(207-238):我方在某步只有 SELL 单时记 probe 价值;下一观测若 |我方现金增量 − 对手现金增量| ≤ max(5, 5%·probe)(前提是布局仍 ≥90% 相同, 非市场支出应相同)⇒ `opponent_preemptor=True`,此后 lead=2。
- **crop guard**(316-348):step 264-647 且仓 ≤80 时,把价 ≤1 的 STRAWBERRY/TOMATO/MELON SELL 单**扣下不卖**(注释:免付不可逆的 $1 清算税)。
- **作者自报效果**(cell 5):3 个固定世界 × 双席共 6 局,「lead-1 beat the untouched control in all six」,「Adaptive lead-2 then beat lead-1 in all six」;crop guard「+196 in one world and exactly 0 in two」,作者自评「weak and world-specific」。[本机对照] 与我们 0914 镜像实验「k+1 赢 k 80/80」同向;我们已推到 LEAD_N=8 + 跨排水,视野比他深。

## B5. 逆向工程发现(逐条;⚠ = 与我们的数字/结论不同)
1. **路由器结构是「读源码」不是统计重建**(cell 8 徽标「GROUND TRUTH — READ FROM SOURCE」):step 144 读有序店对,14 个命名对 → 10 条不同延续,其余 plan 0;step 648 全部进 plan 2。[本机对照] 与 vT7 表一致,无新信息。
2. **自家 98 局回放的路线统计**(cell 8):plan 0 74 局 **64.9%**(48W 22L 4T);plan 12 YARN→YARN 4 局 75%;plan 7 PIZZA→YARN 3/3;plan 5 4 局 50%;plan 8 SMOOTHIE→YARN 0W 1L 1T;plan 4 BRUNCH→YARN 从未出现;54/64 世界出现过、14/15 命名世界出现过。样本太小,作者自己也标「read them as anecdotes」。
3. **⚠ 店序抽签公式**(cell 9 原话):「random.Random((seed*1_000_003)^day) — independent of who's playing」。**我们的引擎直读相反**(ENGINE_RULES.md §5 L55、FOUNDATION L155):抽草与开店共用同一条每夜 rng,`spawn_weeds` 先消耗随机数 ⇒ 双方空格数改变后续店序;本机实测 seed 1000003 对 PASS 得 ICE/SMOOTHIE、对血统得 YARN/BAKERY。**他的「与谁打无关」是错的**(种子公式本身正确)。
4. **64 个有序店对全部出现**(cell 9,2,835 局公开 top-10 回放,09-01~09-05 五天):出现次数 48-58/对(近均匀, 期望 44.3);全部 tie rate 0%;平均 |差额| $6.5k-17.9k;**平均双方合计终钱:ICE_CREAM→ICE_CREAM $250,612 最高,PET→PET $122,130 最低但 |差额| $17,882 最高**;FARMERS→YARN $188,958、PIZZA→YARN $195,062、YARN→FARMERS $201,562。⇒ 奶店世界最肥、宠物店世界最穷且最悬殊。
5. **胜负锁定时刻**(cell 7):按「现金 + 每个可见未来收获 × 它落地日的真实市价」的投影终值,**89/90 局在终局前锁定,中位锁定日 d15**;趋势图只从 d9(step 216)起算,理由原话:「before that the gap is dominated by the fixed opener」。⚠ 注意该终值用的是回放里的**事后**价格,不是在线可算量。
6. **一局败局的账**(cell 7,对 edteoh,−62,628):营业额 $77,616 vs $145,787,而**支出几乎相同**($25,033 vs $26,189, 种子/雇工/地/畜/回购分类)⇒ 差在产出/卖出而非投资;闲手+空格「平均错过 $8,837 vs $2,402」;莓价从 d16 ~$190 被双方连续卖单砸到 d21 ~$70。
7. **每格每日价值曲线**(cell 7 「What's worth planting right now」,单局):瓜 ≈$125-150/天到 d10 后断崖;麦/萝卜 $50-100/天锯齿到 d27;番茄 ≈$25/天;莓 $10-15/天且 d20 后归零。⚠ 口径是「(平滑价×产量 − 种价)/到最后一次收获的天数」,与我们的「$/动作」不同,但方向一致(瓜早期最优)。
8. **评估机制解读**(cell 4):「continued agent matches and a final Bradley-Terry recomputation」,真正未知是终评时的对手人群——与 hidden-field 教义一致。
9. **数学模型**(cell 3 图):投影终值 V̂、优势 g、48 步两日趋势 D48、公开相似度 S、六观测镜像门 I、配对同世界效应 Δ(w) = ½Σ_seat(M_T − M_C)。
10. 作者呼吁(cell 4):公开强 notebook 会让「第一名与第一千名差距很小」——侧面印证人群主干同质化。

## B6. 对我们最有用的 3 条
1. **【判断】胜负在 d15 中位锁定、d9 前由开局带主导**(B5-5)——支持我们把判断资源集中在 d9/d12/d15 重选窗口;但他的锁定用事后价,我们若要复现须用 `intent/market_model.py` 前推价。
2. **【判断/数据】64 世界的合计终钱与悬殊度表**(B5-4):奶店世界总盘子 $250k、宠物店世界 $122k 且最悬殊——可作 d6 人群胜率表的先验权重与「哪些世界值得多备候选」。
3. **【条件规则】镜像抢跑门的另一种写法**(B4):全格相似 ≥0.90 连续 6 步 + 现金增量匹配探针 ⇒ lead 1→2;≥4 件才动、credit 记债防重复卖。我们的合壳更强,但他的「现金增量匹配」探针是我们没有的镜像判定,ahmedberatozer 血统已抄走(A4 r44)。
- ⚠ 反向价值:B5-3 的店序「与对手无关」结论**不要采信**。

## B7. 覆盖率
- **14/14 cell 全读**(12 md + 1 code + 1 md);附件图 4/5 看了(数学模型、Field Ledger 4 段、Field Skeleton 4 段、Field Worlds;**meme 图未看**);Field Ledger 截图在「What's counted, near day 29」处被原图截断。
- code cell 12:12 个嵌入文件解码到 scratchpad 全读 `main.py / base_main.py / combined_runtime.py / policy.py / router_parent.py / settings.json / NOTICE.txt / BUILD_MANIFEST.json`;`terminal_planner.py`/`unit_model.py` 以与 lime 版 diff 方式核过(同源);`actions.json`(5.1 MB)**未逐字读、做了与 vT7 底库的逐步对照**;`LICENSE.txt` 弃读(Apache 标准文本)。
- 未读:Part 2「God's mode. Hacked stores」(不在材料里)。
