# 0904 主张台账(每条:我说过什么 → 现在的状态 → 证据文件 → 你怎么自己验)

> USER:「做了不一定正确,你会虚报结果」。此表把今天我报过的每个结论按「证实 / 推翻 / 缩水 / 待判」如实登记,错的不删。以后每天一份。

| # | 我报过的主张 | 状态 | 证据 | 自验命令 |
|---|---|---|---|---|
| 1 | 番茄线三尺全正(+3.1pp/+1.7k★) | **缩水但成立**:留出块 u−t +1.2pp/+1.2k;q→u 累计 +5.0pp/+3.3k | reports/ruler_v2_chain0904.log(holdout 段) | `ruler_v2.py vN12t.py vN12u.py --block holdout --seeds 48 --pool full` |
| 2 | 「对强公开对手 +10/+12 胜」 | **口径错**(店抽签耦合),已撤回;固定店留出块上 u 对 r5 仍 0/96 | RUNS 0904 04:00 条 | 同上,看 r5 行 |
| 3 | 接受链 r(羊上限 12)有效 | **推翻**:留出块 +0.1pp/+358(训练块伪象) | ruler_v2_chain0904.log | 同上 |
| 4 | 「让奶市是错,应多养牛」 | **推翻**:训练块 −3.4~−9.8pp,留出块 null/拒 | ruler_v2_herd0904.log | `ruler_v2.py vN12u.py _ohf6.py --block holdout --seeds 24 --pool public` |
| 5 | 「顶尖靠夜里成批卖」 | **推翻**:顶尖 h23 只占 4.1%;我们 sell6 −13pp、sell24 −25pp | top_schedule_0904.md;ruler_v2_econ0904.log | 看 econ 日志 |
| 6 | 「少跑仓省劬力」对我们成立 | **推翻**:DROP 164→109 变成 PASS +204,−3.3k | RUNS「剩料不还仓」条 | 3 城脚本(RUNS 内) |
| 7 | 莓提前一天施肥能提覆盖 | **推翻**(我设计错:盖不住 11/15 夜) | RUNS「第二刀」条 | 同上 |
| 8 | DIG 估值 150:DIG 8→36、草 27→3、+2.2k | **机械指标证实,钱差待尺子** | RUNS「第一刀」条;ruler_v2_dig0904(跑中) | 等 dig 日志 |
| 9 | 截止期加成:施肥 66→80%、+2.4k | **机械指标证实,钱差待尺子**;副作用未喂夜 30→39 已如实记 | RUNS「第三刀」条;exec0904(跑中) | 等 exec 日志 |
| 10 | 喂料加成:未喂 30→21,相对 r5 +2.2k | **机械指标证实;我方钱 −0.3k 如实记**;待尺子 | RUNS「第五刀」条;feed0904(排队) | 等 feed 日志 |
| 11 | 麦单产差(浇水少) | **推翻**:我 3.24 件/株 = 顶尖 3.2;差在株数/周转 | RUNS「麦的差是株数」条 | 3 城脚本 |
| 12 | 麦周转探针能补 | **推翻**:抢莓,−2.0~−2.5k | RUNS「麦周转探针」条 | 同上 |
| 13 | 顶尖磁带原城复盘我方 +26k/+60k | **不可当强度证据**(磁带换对手即崩),已声明 | RUNS「顶尖磁带原城复盘」条 | town replay 脚本 |
| 14 | 第 719 步动作作废 | **证实**(回放 reward = 第 719 步观测钱;kagsim 等价) | RUNS 条 + 回放 105080659 | Python 三行(RUNS 内) |
| 15 | 引擎版本无漂移 | **证实**(PyPI latest 1.32.7 = 本机) | FOUNDATION 0904 | `pip index versions kaggle-environments` |
| 16 | vN13a 等价重构 | **证实**(24/24 钱相等,2880/2880 动作相等;每次改后重跑) | tools/identity_check.py 输出 | `python identity_check.py vN12u.py vN13a.py` |

**规矩(防虚报)**:①每个数字带文件路径与复现命令;②只在留出块上写「接受」;③双侧同报(对手钱);④小于检出限写「< MDE」不写「零」;⑤推翻的主张留在表里;⑥机械指标 ≠ 钱差 ≠ 胜率,三级分开写。
| 5b | 经济包判决(训练块) | **留出块同向证实**:sell6 −9.8、sell24 −17.1、pkgF1 −12.7;goose0 +1.8(null) | ruler_v2_econ0904.log holdout 段 | `ruler_v2.py vN12u.py _sell6.py --block holdout --seeds 24 --pool public` |
| 17 | 「顶尖每局卖麦 847、肥 516」(top_schedule) | **口径存疑**:按挂单量计,F1 家族每小时重复挂单,可能虚高数倍(动物最多产肥 420/局);改用结算口径重算前不引用 | RUNS「自家提交实盘细审」条 | 见 our_games_audit 与本条重算 |
| 18 | 「差距在 d9-12 牛引擎开动」(同城对照 vs r5) | **在实盘上不成立**:q 的 4 场输局 d21 前持平或领先,d21-29 输 18-23k;差在晚期(莓过期成草、无第二波莓、麦不补) | RUNS「自家提交实盘细审」「d21 逐小时」条 | `python tools_win\our_games_audit.py D:\kaggle\data\ladder_55977538` |
| 19 | 「晚期册 = 第二波莓 + 换麦 + DIG,量级 15-20k」 | **快筛推翻**:late2 +0.0pp/−1.35k;合执行层包 +2.5pp/−741;都 < +5pp 门槛 | ruler_v2_screen1_0904.log | `ruler_v2.py vN13a.py _late2.py --block holdout --seeds 24 --pool public` |
| 20 | 「日排班可补 12-18k」 | **v1 推翻**:−13.1k(全部必做 + 强制分区挤掉种植);覆盖只到 78/87 | intel_notes/dayplan_0904.md;RUNS 条 | `python tools/dayplan_metrics.py vN13a.py _dayplan.py` |
| 21 | 「榜顶 765581 家族是公开磁带」 | **证实并定名**:= yhay81 r5(动作哈希在真城逐位相同);该血统现役 2880-2918 | RUNS 条;top_family_20260903.json | 见 RUNS 内 100 步哈希脚本 |
| 22 | 「日排班 v2 能达标且不亏钱」 | **半推翻**:覆盖三项全达标,钱 −12~−15%(麦塌、莓收割截断) | intel_notes/dayplan_0904.md v2 节 | `python tools/dayplan_metrics.py vN13a.py _dp2.py` |
| 23 | 「截止期加成(水肥/喂料)有效」 | **撤回**:full6 +2.1pp < dig150 单独 +3.7pp;full7 +0.8pp;3 城的 +2.4k 是小样本假象 | ruler_v2_screen6_0904.log | `ruler_v2.py vN13a.py _full7.py --block holdout --seeds 24 --pool public` |
| 24 | 「DIG 估值 150」 | **留出块成立**:+3.7pp,五家族非负,五城型 +3.4~4.1(钱差 ≈0) | ruler_v2_screen3_0904.log | `ruler_v2.py vN13a.py _dig150.py --block holdout --seeds 24 --pool public` |
| 25 | 「走路惩罚 wc3 +3.5k」 | **快筛推翻**:留出块 −0.4pp/−1.5k(3 城再次假阳) | ruler_v2_screen8_0904.log | `ruler_v2.py vN13a.py _cand_c.py --block holdout --seeds 24 --pool public` |

## 0905 追加
- ⛔**撤回**「小麦上限 26 是闸门」——同一轮实验里 cap 40 与 52 逐字节相同,上限从不绑定(复现 RUNS 609/564/565/327)。真闸门是种子存量。
- ⛔**撤回**「链锁把段长推向 r5」——开工次数同步下跌,按预注册判据仍在权衡曲线上。
- ⛔**撤回** POSTMORTEM 第四节「名次不依赖自研」——副线 X3/X4 把均衡点收窄到 2779,95%CI [2684, 2884] **覆盖金牌线 2825**,87 局分辨不了。
- ⛔**撤回**「四变体的钱说明方向对幅度不够」——全距 1,031 < 逐城波动 ±5,000(副线 X6),该列无分辨力。
- ✅**立**:A1 的「省下的走路变成空转」被单位小时全账推翻——我方空转比 r5 **少** 75,时间进了移动与搬运。
- ✅**立**:晚期常驻草地 12.2 vs 0.1 的差在**清理端**(挖草 19 vs 37),不在产生端(过期数 62 vs 46 同级)。
