# dayplan (日排班执行器) 0904 实现与验收报告

来源: `dev/vN13a.py`(三层重构脚手架, 行为=vN12u)→ 复制为 `dev/vN13d.py`, 只在其上加 dayplan 功能。
规格: `STRATEGY.md` §"0904 日排班执行器规格(dayplan)"。结构参照: `intel_notes/vN13_refactor.md`。
`vN13a.py`/`tools/make_vN12a.py` 未改动(任务硬约束)。

## 一、设计与实现

新增两个旋钮(追加进 `_P` 单行字面量, 不改任何既有键): `dayplan_mode`(默认 0, 行为与 vN13a 逐字节相同)、
`dayplan_fert_ahead`(默认 0, 次日肥料采购是否读取 h23 反馈缺口)。新增三个模块级字典: `_DAYPLAN`(当日象限→单位
分配缓存)、`_DPTGT`(每单位当前锁定目标 `(kind, tile)`, 防止逐小时重选造成来回抖动)、`_DP_FB`(h23 反馈, 供次日
肥料采购读取)。全部改动包在 `if _P['dayplan_mode']:` 内, 默认关闭时该分支整体不跑。

**1) 必做任务单 `_dp_build()`**(每小时现场重扫 `tiles`/`scan['animals']`, "已完成"就是引擎状态本身, 不额外记进度):
- 产出格: 莓龄 ∈{9,11,13,15}→ FERTILIZE(若 `fertilized_until_day<day`)+WATER(若未浇); 番茄龄 7-10→ 同样两项;
  瓜龄 6-12 且 `yield_units<6` 且未浇 → WATER, 瓜龄 5-9(既有 `fert_melon_from`/窗口算式)→ FERTILIZE。
- 到期收割: 麦(复用既有 `wh_cut` 算式)、莓(`yield_units>=4` 或 `age>=16`)、瓜(复用既有 `melon_harvest_age`
  就绪判定), **三者都补了 `yield_units>0` 门**(下面"排障发现"一节说明原因)。番茄收割**不列入必做**——规格原文
  "到期收割(麦龄≥cut、莓 yu≥4/龄16、瓜龄10-12)"未提番茄, 番茄收割仍走原拍卖。
- 每只已拥有动物: FEED(`day>0` 且未喂, 记 `consecutive_unfed` 供缺料时排优先级)、CARE(未照料)、
  COLLECT_FERTILIZER(`fertilizer_available`)、HARVEST(`yield_units>0`, 即奶/毛/蛋)。
- d29 收官清仓逻辑不动(仍是原 `end_drop_mode==2` 那段, 未并入必做单)。

**2) 分区分配**(h0 及 h12 重排, 存进 `_DAYPLAN['assign']`): 按 `(x>=5, y>=5)` 象限(与既有 `zone_k` 代码同一口径)
统计各区必做任务数, 用大余数法把单位数分给各区(∝任务数), 各区内选离区中心(2,2)/(7,2)/(2,7)/(7,7)最近的单位。

**3) 逐小时派工**: 组内候选 = 未被本小时其它单位认领、可在 `23-hour` 步内到达的任务; 排序键 =
`(截止期(23)−现在−路程)` 升序(最紧先做), 缺料时该 need 类型任务额外按 `(consecutive_unfed, 产出估值)` 加权提前
(见 `_dp_rank` 里的 `wheat_short`/`fert_short` 分支); 同格多任务因路程并列, 天然优先做完当前格(FERTILIZE 在
WATER 之前, 因为构建顺序保证)。单位缺 WHEAT/FERT 时去仓库**精确领取"当前认领队列里需要这件东西的任务数"**,
上限为仓内实际库存(不再是固定的 `fert_take=7`/`wheat_k`); 库存真为 0 时放弃这个目标、当小时落回拍卖(不空等）。
被日排班认领的任务会把原 `tasks[]` 里对应的 `(kind, tile)` 项标记 `taken=True`, 防止拍卖对同一格重复出手。

**4) 与拍卖的边界**(item③): 每小时开头对每个分区单位先跑一次"送货优先级判定"(见下), 再检查其分区当下是否有
**紧迫**(见"滑动闸门")必做任务; 有则执行/走位, 无则整段 `continue`——不设置 `ops[ui]`、不从 `free_units` 移除,
自然落进本文件末尾那段未改动的贪心拍卖(种植/DIG/放回/物流等)。

**5) 送货诊断修复(排障中发现, 非规格原文但必要)**: 日排班单位收完 HARVEST 后如果继续被必做队列吸住, 收获物会
一直背在身上送不到仓, 卖不掉也换不回肥/麦。加了一个前置判断: 背货价值>0 且(**背够一批** `>= drop_full_n` 或
**今天再不走就送不到仓**(`hour+到仓步数+1>=24`))时插队去 DROP, done 后回到必做队列, 不改变卖出节拍(`sell_all`/
`_sell_now` 本身完全没碰)。

**6) 滑动闸门 `_DP_GATE=10`(排障中加, 关键修复)**: item③"有待办就必须先做"若逐字实现, 会让 11-12 个单位从
d15+ 起几乎整天(见下"排障过程")锁死在必做队列, 拍卖(种植/番茄收/DIG)全天缺时间片, 麦格从基线 8-11/26 塌到
1-3/26、番茄卖出量塌到 0。改为: 只有当"截止期−现在−路程 ≤ 10"(h13 起门槛形同虚设, 逐渐等价于规格原文)才允许
必做任务强占单位, 之前该单位落回拍卖——把 h0-12 这段低压力时段还给经济活动, 同时仍保证到 h13 起全力清必做队列
到 h23 截止。这是本实现相对规格原文做的唯一"选择性放宽", 在下面"已知局限"里量化了代价。

**7) hour≥20 硬约束(item④)**: 每小时该判定之后, 对本小时仍未领到动作的单位, 扫描全部(不限自己分区)剩余
FEED/WATER 必做任务, 挑可在 h23 前到达且最近的单位强制派去(跨区兜底), 不受滑动闸门限制。

**8) h23 反馈(item⑤)**: 仅 `DISPATCH_DEBUG` 含 `plan` 时打印一行 `[DAYPLAN] dD h23 unfinished: KIND/REASON=n ...`,
reason ∈ {no_stock(该 need 类型仓内确实为 0) / no_unit(可达但当小时无空单位) / unreachable(没有单位能在 h23 前
走到)}; 同时把 FERTILIZE/no_stock 的件数存进 `_DP_FB['fert_ahead']`, `dayplan_fert_ahead=1` 时次日肥料采购的
`_need_f` 会加上这个数(仅一行改动, 默认 0 时 `_need_f` 算式与 vN13a 完全一致)。

**排障发现的地基级 bug(修复过程记录, 供以后同类工作参考)**: 最初版 STRAWBERRY/WHEAT/MELON 的"到期收割"条件
照抄现有 `wh_cut`/`age>=16` 一类算式时**漏了 `yield_units>0` 门**——一块地一旦年龄跨过收割阈值, 哪怕已经收空
(`yield_units=0`), 年龄只增不减, 判据会**永远为真**, 变成每天都要"收"一次的幽灵任务。原拍卖代码对这类幽灵任务
用 `max(1,yu)*price*0.8` 给出一个很小的估值, 在纯价值拍卖里自然被其它任务比下去、无人问津、无害; 但本实现把
"到期"判成强制执行, 幽灵任务被无限放大成陈年积压, 是 d15+ 必做单飙到 68-79 项的主因之一。加回 `yield_units>0`
后数量不变(用同一诊断脚本核对, 见下), 说明真正撑住任务量的是"产出格确实很多、莓/瓜窗口本身会同时命中一大批
格子"这个结构性事实, 不是这个 bug——但 bug 修不修都不改变"必做单巨大"这个结论, 修复后仍需要"滑动闸门"这层。

## 二、验收结果

### 1) 恒等性(`tools/identity_check.py vN12u.py vN13d.py`, `dayplan_mode` 默认 0)
```
①24 局终局钱数校验(6 种子 x 2 对手 x 双席, set_fixed_shops(True)): 24/24 局一致 True
②逐步动作校验(2 种子 x 720 步 x 双席 = 2880 次比较): 2880/2880 一致 True
总用时 72.7s(另一次全量跑 155.5s, 两次都通过)
```

### 2) 机械尺(`tools/dayplan_metrics.py vN13a.py _dayplan.py`, 3 城 = 种子 1590000/1610000/1520000, 对手
`vF1_r5.py`, `kagsim.set_fixed_shops(True)`, `_dayplan.py` = `mk13.py dayplan '{"dayplan_mode": 1}' vN13d.py`)

逐城:
```
vN13a.py(基线)
  seed=1590000 money me=84377 op=99806  fert=78.3% water=84.9%(n=152) unfed=9.0%(30/333)  DIG=11 PASS=494 DROP=154 PICKUP=211 move=4214 sold(MILK=73  WOOL=199 STRAW=259 WHEAT=137) wall=1.35s
  seed=1610000 money me=82900 op=96143  fert=50.0% water=77.3%(n=154) unfed=8.0%(28/349)  DIG=10 PASS=503 DROP=156 PICKUP=214 move=4064 sold(MILK=261 WOOL=77  STRAW=194 WHEAT=179) wall=1.36s
  seed=1520000 money me=98139 op=116892 fert=70.0% water=81.2%(n=160) unfed=9.4%(33/352)  DIG=7  PASS=520 DROP=182 PICKUP=243 move=4050 sold(MILK=80  WOOL=213 STRAW=258 WHEAT=156) wall=1.38s

_dayplan.py(dayplan_mode=1)
  seed=1590000 money me=74725 op=109131 fert=73.8% water=85.1%(n=141) unfed=9.5%(31/328)  DIG=14 PASS=397 DROP=173 PICKUP=241 move=4600 sold(MILK=93  WOOL=193 STRAW=225 WHEAT=67)  wall=1.02s
  seed=1610000 money me=62809 op=105954 fert=84.7% water=91.6%(n=131) unfed=9.7%(33/341)  DIG=17 PASS=407 DROP=173 PICKUP=253 move=4608 sold(MILK=242 WOOL=80  STRAW=213 WHEAT=83)  wall=0.95s
  seed=1520000 money me=88526 op=123163 fert=74.8% water=85.7%(n=147) unfed=8.9%(29/325)  DIG=29 PASS=381 DROP=171 PICKUP=263 move=4646 sold(MILK=92  WOOL=208 STRAW=234 WHEAT=80)  wall=1.00s
```

3 城均值(`fert%`/`water%` = STRAWBERRY 龄∈{9,11,13,15} 格在 h23 快照 `fertilized_until_day>=day` / `watered_today`
各自的比例, 与 STRATEGY.md 的"施肥/浇水"口径对齐; `unfed%` = h23 快照 `fed_today=False` 的动物格占动物格总数):

| candidate | money_me | money_opp | fert% | water% | unfed% | DIG | PASS | DROP | PICKUP | move | sold_MILK | sold_WOOL | sold_STRAW | sold_WHEAT | wall_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vN13a.py(基线) | 88472 | 104280 | 66.1% | 81.1% | 8.8% | 9.3 | 505.7 | 164.0 | 222.7 | 4109.3 | 138.0 | 163.0 | 237.0 | 157.3 | 1.36 |
| _dayplan.py | 75353 | 112749 | 77.8% | 87.5% | 9.4% | 20.0 | 395.0 | 172.3 | 252.3 | 4618.0 | 142.3 | 160.3 | 224.0 | 76.7 | 0.99 |

附加实验(非规定交付物, 供参考): `_dayplan2.py = mk13.py dayplan2 '{"dayplan_mode":1,"dayplan_fert_ahead":1}' vN13d.py`
同 3 城均值 → money_me=73926, fert=82.5%, water=89.9%, unfed=9.8%, DIG=23.0, PASS=389.7 —— `dayplan_fert_ahead`
把 fert% 又抬了 4.7pp, water% 抬 2.4pp, money 再降约 1.4k, unfed 基本不变。说明"无肥缺口"是 fert% 没到 89% 的
一个真实、部分可修的分量, 但不是唯一分量(还有 unreachable/no_unit, 见下)。

**目标达成情况**(对照本任务给的 5 条硬指标, 基线数字取自任务原文 fertilized 66%/watered 81%/unfed 30/game/
PASS 499/money~88.5k, 与本次自测基线 66.1%/81.1%/~30/game/505.7/88472 高度吻合, 确认量法一致):

| 指标 | 目标 | 基线 | dayplan | 达标? |
|---|---|---|---|---|
| fertilized% | ≥89% | 66.1% | 77.8%(+dayplan_fert_ahead: 82.5%) | 否, 差 6.5-11.2pp |
| watered% | ≥95% | 81.1% | 87.5%(+dayplan_fert_ahead: 89.9%) | 否, 差 5.1-7.5pp |
| unfed% | ≤5% | 8.8% | 9.4% | 否, 未改善反微升 0.6pp |
| PASS | 不高于基线 | 505.7 | 395.0 | **是**, -21.9% |
| money(我方) | 不低于基线 | 88472 | 75353 | 否, -14.8%($13.1k/局) |

5 条里 1 条(PASS)达标, 4 条未达标但 fert%/water% 两条方向正确且改善显著(仅是幅度不够), 见下"为什么没有全部
达标"给出精确归因。

### 3) 未完成必做任务归因(3 城累计, `_dayplan.py`, `DISPATCH_DEBUG=plan` 逐日 h23 行汇总)

| kind/reason | 次数 | 占比 |
|---|---|---|
| FERTILIZE/no_stock | 83 | 22.3% |
| COLLECT_FERTILIZER/unreachable | 49 | 13.2% |
| WATER/unreachable | 49 | 13.2% |
| CARE/unreachable | 35 | 9.4% |
| COLLECT_FERTILIZER/no_unit | 32 | 8.6% |
| FEED/unreachable | 31 | 8.3% |
| HARVEST/unreachable | 31 | 8.3% |
| FERTILIZE/unreachable | 22 | 5.9% |
| CARE/no_unit | 20 | 5.4% |
| HARVEST/no_unit | 15 | 4.0% |
| FEED/no_unit | 4 | 1.1% |
| FEED/no_stock | 1 | 0.3% |
| **合计** | **372** | 100% |

读法: `no_stock`(仅 FERTILIZE 命中, 84 次里唯二命中 no_stock 的类型)= 采购量没跟上强制施肥的新需求模式, 这条
`dayplan_fert_ahead` 能部分对冲(见上); `unreachable`(占比最大的一类, 累计约 5 成)= 到 h23 时确实没有单位能在
剩余小时内走到, 是"一天的绝对任务量 > 单位×小时 供给"这一结构性约束的直接体现; `no_unit`(约 2 成)= 目标本身
可达, 但当小时所有单位都在忙别的必做任务, 是分区配额/滑动闸门参数还有优化空间的信号, 但量级明显小于
`unreachable`, 说明再怎么调度也顶多再挤出 2 成左右, 撼动不了大局。

### 4) 运行耗时

`dayplan_metrics.py` 每局(候选+对手共 720 步)墙钟耗时: 基线 1.35-1.38s, dayplan 0.95-1.02s(dayplan 更快,
应是每小时省了一部分原拍卖遍历, 机器负载噪声也占一部分, 两者都远低于 2s 门槛, Kaggle 单步 1s 限制更是绰绰有余)。

## 三、已知局限(为什么 4 条硬指标没有全部达标, 精确到机制)

1. **money(-14.8%)与 unfed%(未改善)的共同根因 = 单位·小时是硬预算, 必做任务量本身就很大**。用诊断标记
   (`DISPATCH_DEBUG=dpdiag`)量过: d15-19 高峰期必做单可达 52-79 项, 全天(24 小时)只有约 11-12 个单位, 即使
   毫无损耗地把每个单位的每一步都投进必做队列, 平均每单位每天也只能吃掉约 5 项(诊断显示当天从 79 项落到 h23
   剩 24 项左右)。这不是排班算法效率问题, 而是"莓/瓜/番茄/麦/畜群 几乎铺满全部地块"这个游戏阶段本身产出格
   数量级带来的结构性天花板——规格里明确"到期收割/施肥/浇水/喂养"必须做, 而地块规模是既有畜群/种植上限
   (`straw_cap` 34-40、`melon_cap` 15、`wheat_cap` 26、动物 15+)决定的, 不在本次授权改动范围内。
2. **加了"滑动闸门"(`_DP_GATE=10`)缓解但没有解决**: 不设闸门的第一版原型(单位从 h0 起 100% 按需求比例分区,
   无早晚分别)money 只有 $71-77k、番茄卖出量塌到 0、麦卖出量塌到 ~44/局(基线 157); 加滑动闸门后 money 回升到
   ~$75k、麦卖出回升到 ~77/局, 说明闸门确有效果, 但代价是早晨/上午本该优先做的必做任务被推迟到"快来不及"才做,
   直接抬高了 `unreachable` 计次(见上表, 累计占比过半)——**money 和 fert/water% 覆盖率在当前架构下是一对
   此消彼长的杠杆, 闸门只是选了其中一个折中点, 不是同时解决**。
3. **FERTILIZE/no_stock 单独可修但没修透**: `dayplan_fert_ahead=1` 把 h23 的无肥缺口件数计入次日采购
   `_need_f`, 实测确有帮助(fert% +4.7pp), 但反馈是"隔一天"生效(今天记录的缺口, 最早明天的采购才能补上), 对
   同一天内的短缺无能为力, 且没有对"次日缺口预测得准不准"做进一步校验(只对照了 3 个种子, 未做多种子/多天的
   系统性复核)。
4. **`no_unit`(约 2 成未完成)反映分区配额仍有优化空间**, 但量级明显小于 `unreachable`(约 5 成), 继续调分区
   算法的边际收益有限, 没有在本次会话里进一步深挖(时间预算原因)。
5. **未做的事**(与授权范围一致, 主动排除): 未碰卖出节拍(`sell_all`/`_sell_now`/`_hold`/`_rollout_qty` 逐字未动,
   只在"已到仓的货几时该被拍卖器捡起去 DROP"这一步加了前置判断, 不影响"卖不卖/卖多少/几时卖"的既有算式);
   未碰畜群目标(`capw`/`tot_now` 等 PLAN 字段完全没动); 未碰跑仓(没有让产品提前离开地块——只是让已收获、已经
   在单位身上的货物更快送到仓)。
6. **留出块/天梯层面未验证**: 本次只做了机械尺(3 城 vs 固定对手 `vF1_r5.py`, `set_fixed_shops(True)`), 没有跑
   "留出块加权胜率"和公开家族非负这两项(STRATEGY.md 规格里第二步的验收), 按 kaggri-doctrine 的证据三级制,
   目前只到"本机复现"这一级, money 明显下降的情况下**不建议在未验证胜率之前把 dayplan_mode 打开去打天梯**。

## 四、交付物清单(v1)

- `dev/vN13d.py` —— vN13a.py 的复制 + dayplan 实现, `dayplan_mode` 默认 0, 恒等性已过。
- `dev/_dayplan.py` —— `mk13.py dayplan '{"dayplan_mode": 1}' vN13d.py` 生成, 本报告"机械尺"一节的候选。
- `dev/_dayplan2.py` —— 附加实验(`dayplan_fert_ahead=1`), 非规定交付物, 供参考。
- `tools/dayplan_metrics.py` —— 用法 `python dayplan_metrics.py cand1.py cand2.py ...`。
- 本报告 `intel_notes/dayplan_0904.md`。

---

# v2(0904 续): 有界必做单 + 每小时无锁份额拍卖

来源: `dev/vN13d.py`(v1, `dayplan_mode` 含 0/1)→ 复制为 `dev/vN13e.py`, 只在其上加 `dayplan_mode=2`。
`vN12u.py`/`vN13a.py`/`vN13d.py`/`tools/make_vN12a.py` 未改动(任务硬约束, md5 见下方核对记录)。
`dayplan_mode=1`(v1)代码段逐字未动, 只是把外层判据从 `if _P['dayplan_mode']:` 改成 `if _P['dayplan_mode'] == 1:` 再
接 `elif _P['dayplan_mode'] == 2:`(否则 mode=2 会连 v1 那段一起跑, 是必须做的改动, 不影响 mode 0/1 行为)。

## 一、设计与实现

**动机**(v1 报告"已知局限"一节的诊断): v1 的必做单有 6 类(FERTILIZE/WATER/HARVEST/FEED/CARE/COLLECT_FERTILIZER),
一旦"截止期−现在−路程 ≤ 10"就无条件强占单位, 把 CARE/HARVEST/COLLECT 这些在原拍卖里本来表现很好的任务也挤了出去,
money −14.8%。v2 的改法是把必做单收窄到"离开当日就再也补不回来"的三类, 其余全部还给拍卖, 且不设分区锁定。

**1) 必做单收窄(item①)**: 只有 (a) 产出格 FERTILIZE→WATER —— 莓龄∈{9,11,13,15}(莓 FERTILIZE 需 `fu<day`, WATER
需未浇)、番茄龄 7-10(同一对判据)、瓜在产出窗且 `yield_units<6`(WATER: 6≤龄≤12 且未浇且未就绪收割; FERTILIZE:
5≤龄≤9 且 `fu<day` 且 `yu+(10-age)<6` 且过了 `fert_melon_from`), (b) 今天未喂的动物 FEED。CARE/COLLECT_FERTILIZER/
HARVEST/PLANT/DIG/DROP 完全不建必做任务, 只存在于下面原样保留的拍卖(`unit_options`/贪心竞价)里, 与其它任务同台
竞价——这就是相对 v1 的核心结构差异。实现在新函数 `_dp_build2()`(vN13e.py L300 附近, `_scan(obs)` 之后立刻建, 早于
市场/卖单那一段, 为的是 item④要用它算 h0 卖单留仓), 与 mode 1 的 `_dp_build()` 是两个独立函数, 互不干扰。

**2) 无分区锁定 + 每小时份额拍卖(item②)**: 不用 `_DAYPLAN['assign']`/`_DPTGT` 那套跨小时锁定(mode 1 专属, mode 2
完全不碰这两个模块字典)。每小时对必做单重新贪心配对一次: 先按"最紧先做"排序(`deadline` 字段, 见下"尝试与舍弃"里
FEED 的特殊处理; 同 deadline 按 `value` 降序, WATER/FERTILIZE 用作物产出价, FEED 用 `_V['feed']`), 再对每个必做
任务挑"能在 h23 前到达"(`Manhattan距离 + 1 ≤ 23 − hour`)的最近空闲单位: 已经背着所需物资(FERT/WHEAT)的单位优先
(在候选集里距离最近直接选中), 否则退而求其次找"回仓取货腿"(`dist(单位,仓) + dist(仓,格子)`, 同样卡 `+1≤23−hour`)
最短的单位, 若两类候选都为空就放弃这个必做任务(不占单位, 交回拍卖)。一小时最多用掉
`floor(_P['dayplan_share'] × n_units)` 个单位(`dayplan_share` 新旋钮, 默认 0.5), 选中的必做任务把 `tasks[]`
里对应项标 `taken=True`(与 v1 相同的边界写法); 没被选中的单位保持在 `free_units` 里, 原样进入下面未改动的贪心
拍卖循环(第 1179 行 `for _round in range(n_units):` 起), 拍卖里 CARE/HARVEST/COLLECT/PLANT/DIG/DROP 的估值/走位
逻辑与 baseline 完全一样(没有从属于 dayplan 的任何改动)。

**3) 滑动份额闸门(item③)**: `hour>=18` 起 `_dp2_share=1.0`(份额闸门失效, 任意空闲单位都能被必做单拿走);
`hour>=20` 起在份额之外再加一条 v1 同款硬约束——扫描剩余 FEED/WATER(不含 FERTILIZE, 与 v1 一致)必做任务, 对
本小时还没动作的单位, 挑可在 h23 前到达且最近的强制派去, 跨区兜底, 不受份额限制。

**4) 肥料供给(item④)**: `dayplan_fert_ahead` 在 mode 2 下无条件生效(一行改动: `if _P['dayplan_fert_ahead'] or
_P['dayplan_mode'] == 2: _need_f += _DP_FB.get('fert_ahead', 0)`, mode 0/1 行为不变, 因为条件里加的是"或"不是
替换)。h0 卖单节拍: `fert_keep = max(PLAN['fert_keep'], _dp2_fert_n)`, `_dp2_fert_n` 是当天(h0 时刻)必做 FERTILIZE
的件数(来自 `_dp_build2()` 提前算好的骨架, 不含 pv, 因为 h0 卖单发生在市场参考价算出来之前), 确保今天必做的肥不会
被 h0 的卖单节拍卖掉。

**5) h23 反馈日志(item⑤)**: 保留 v1 同款 `[DAYPLAN] dD h23 unfinished: KIND/REASON=n ...` 行(reason ∈
{no_stock/no_unit/unreachable}, 判据与 v1 相同); 新增一行 `[DAYPLAN2] dD h23 mandatory: created=N completed=M
by_reason(...)`。`created`/`completed` 的算法: 三个必做判据(施肥/浇水/喂食)在游戏引擎里都是"当日单调"的
——一旦满足(浇过/施过/喂过)当天不会再变回未满足, 所以用一个模块字典 `_DP2['seen']` 把当天任意小时出现过的
`(kind, tile)` 键并入一个集合(`created` = 集合大小), h23 时还留在 `dtasks2` 里的就是当天从未完成的
(`completed = created − len(左侧未完成)`), 不需要额外记"进度"。

## 二、验收结果

### 1) 恒等性(`tools/identity_check.py vN12u.py vN13e.py`, `dayplan_mode` 默认 0)

```
①24 局终局钱数校验(6 种子 x 2 对手 x 双席): 24/24 局一致 True
②逐步动作校验(2 种子 x 720 步 x 双席 = 2880 次比较): 2880/2880 一致 True
总用时 70.2s(改前, 加 FEED 优先级调整前也单独跑过一次 69.2s, 两次都过)
```

### 2) 3 种子机械尺(`tools/dayplan_metrics.py`, 种子 1590000/1610000/1520000, 对手 `vF1_r5.py`, `set_fixed_shops(True)`)

候选: `_dp2.py` = `mk13.py dp2 '{"dayplan_mode": 2}' vN13e.py`(`dayplan_share` 用默认 0.5)、
`_dp2s7.py` = `{"dayplan_mode": 2, "dayplan_share": 0.7}`、`_dp2s3.py` = `{"dayplan_mode": 2, "dayplan_share": 0.3}`。
`_dayplan2.py` 是 v1 附加实验(mode 1 + fert_ahead)原件, 未改动, 一并列出做直接对照。

| candidate | money_me | money_opp | fert% | water% | unfed% | DIG | PASS | DROP | PICKUP | move | sold_MILK | sold_WOOL | sold_STRAW | sold_WHEAT | wall_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vN13a.py(基线) | 88472 | 104280 | 66.1% | 81.1% | 8.8% | 9.3 | 505.7 | 164.0 | 222.7 | 4109.3 | 138.0 | 163.0 | 237.0 | 157.3 | 1.34 |
| _dayplan2.py(v1 最优) | 73926 | 111915 | 82.5% | 89.9% | 9.8% | 23.0 | 389.7 | 177.0 | 247.0 | 4605.0 | 139.7 | 159.0 | 226.3 | 71.3 | 0.94 |
| _dp2.py(v2, share=0.5) | 75275 | 108191 | 89.4% | 99.1% | 1.7% | 16.3 | 474.3 | 161.0 | 263.7 | 4413.3 | 134.7 | 174.0 | 240.3 | 81.7 | 0.76 |
| _dp2s7.py(v2, share=0.7) | 75196 | 109783 | 89.4% | 99.6% | 1.1% | 12.0 | 460.0 | 148.0 | 309.3 | 4438.0 | 132.7 | 171.0 | 238.0 | 61.3 | 0.70 |
| _dp2s3.py(v2, share=0.3) | 80540 | 102551 | 83.9% | 98.3% | 0.7% | 12.7 | 484.3 | 172.3 | 237.7 | 4297.0 | 136.0 | 180.7 | 244.3 | 111.3 | 0.97 |

**目标达成情况**(5 条硬指标: money≥88472 / fert%≥85 / water%≥92 / unfed%≤6 / PASS≤505 / wall≤2s):

| 指标 | 目标 | _dp2.py(share=0.5) | _dp2s7.py(0.7) | _dp2s3.py(0.3) |
|---|---|---|---|---|
| money | ≥88472 | 75275 **否 −14.9%** | 75196 **否 −15.0%** | 80540 **否 −9.0%** |
| fert% | ≥85% | 89.4% **是** | 89.4% **是** | 83.9% **否(−1.1pp)** |
| water% | ≥92% | 99.1% **是** | 99.6% **是** | 98.3% **是** |
| unfed% | ≤6% | 1.7% **是** | 1.1% **是** | 0.7% **是** |
| PASS | ≤505 | 474.3 **是** | 460.0 **是** | 484.3 **是** |
| wall | ≤2s | 0.76s **是** | 0.70s **是** | 0.97s **是** |

`_dp2.py`(默认份额 0.5)与 `_dp2s7.py` 只有 money 一项不达标(5/6), `_dp2s3.py` 多一项 fert% 也差一点点(4/6, 但
差距仅 1.1pp)。三者相对 v1 最优(`_dayplan2.py`)在 money/fert/water/unfed/PASS **五项同时不劣**(见下"与 v1 对比")。

### 3) 必做任务归因(`_dp2.py`, `DISPATCH_DEBUG=plan`, 3 种子 × 30 天 = 90 行日志汇总)

```
created_tot=2054  completed_tot=1993  completed_pct=97.0%
unfinished(=created−completed)=61:
  FERTILIZE/no_stock      39  63.9%
  FEED/no_stock            7  11.5%
  FERTILIZE/unreachable    7  11.5%
  FERTILIZE/no_unit        5   8.2%
  WATER/unreachable        2   3.3%
  FEED/unreachable         1   1.6%
```

97.0% 的必做任务当天就完成; 剩下的 3% 里六成以上是 `FERTILIZE/no_stock`(仓里真没肥, `dayplan_fert_ahead` 缓解但
没根治, 见下"已知局限"); `no_unit`(可达但当小时没空单位)只占 8.2%, 说明份额/优先级参数已经不是主要瓶颈。

### 4) 6 个追加种子(1530000/1550000/1600000/1630000/1660000/1700000, 确认 3 种子结果不是种子特例)

`tools/dayplan_metrics.py` 加了一个可选环境变量 `DP_SEEDS`(逗号分隔种子列表, 不传时行为与之前完全一致, 仍是
1590000/1610000/1520000), 用来跑追加种子而不用碰硬编码。候选取"最佳变体" = `_dp2.py`(share=0.5, 默认值, 6 项
硬指标里唯二不达标的是 money 一项, 见上表)。

| candidate | money_me | money_opp | fert% | water% | unfed% | DIG | PASS | DROP | PICKUP | move | sold_MILK | sold_WOOL | sold_STRAW | sold_WHEAT | wall_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vN13a.py(6 城均值) | 85912 | 93401 | 41.8% | 70.3% | 7.7% | 14.5 | 477.7 | 164.5 | 214.8 | 4062.3 | 118.7 | 169.3 | 154.7 | 204.7 | 1.36 |
| _dp2.py(6 城均值) | 77339 | 97128 | 90.0% | 99.1% | 1.5% | 14.5 | 469.0 | 155.7 | 258.7 | 4357.8 | 123.7 | 169.2 | 184.2 | 85.5 | 0.78 |

3+6 = 9 种子合并加权均值(按种子数加权, 不是简单平均两个 3/6 城均值):

| candidate | money_me | money_opp | fert% | water% | unfed% | DIG | PASS | DROP | PICKUP | move | sold_MILK | sold_WOOL | sold_STRAW | sold_WHEAT | wall_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vN13a.py(9 城) | 86765 | 97027 | 49.9% | 73.9% | 8.1% | 12.8 | 487.0 | 164.3 | 217.4 | 4078.0 | 125.1 | 167.2 | 182.1 | 188.9 | 1.35 |
| _dp2.py(9 城) | 76651 | 100816 | 89.8% | 99.1% | 1.6% | 15.1 | 470.8 | 157.5 | 260.4 | 4376.3 | 127.4 | 170.8 | 202.9 | 84.2 | 0.77 |

结论: money 差距在 9 城上是 **−11.66%**(3 城是 −14.9%, 同方向, 不是种子特例, 幅度还略微收窄了一点); fert/water/
unfed/PASS 四项改善幅度在 9 城上同样稳定甚至更大(9 城基线 fert 只有 49.9%, 因为其中几个种子——1530000/1550000/
1630000——本身莓/瓜产出窗命中率就低, baseline 自然覆盖率更差, `_dp2.py` 在这些种子上依然稳定收到 90%+/99%+/
<2%)。money 落后与覆盖率提升在全部 9 个种子上同向出现, 是本次改动的**结构性代价**, 不是某个种子的噪声。

## 三、尝试与舍弃(2 处设计调整, 按任务要求"最多再试两处")

**调整①(采纳, 已写进 vN13e.py): FEED 优先级用"更紧的 deadline"而不是纯拼 value**。最早版本里 FEED 的 value
直接用 `_V['feed']`(≈172)去和作物 pv(瓜可达 250、莓 120-190)拼"谁的 value 更高"来抢份额, 结果在 share=0.3/0.5
下 unfed% 仍有 7-8%(份额几乎全被更值钱的瓜/莓 WATER/FERTILIZE 占满, FEED 排不上号)。改成
`deadline = 22 if kind=='FEED' else 23`(FEED 在共享份额的排序里视同截止期更紧, 但排序规则本身"最紧先做, 同档比
value"没有变), 未喂动物会在拍卖前先被清空; 效果立竿见影: `_dp2.py`(share=0.5)的 unfed% 从 7.8% 降到 1.7%, 就连
`share=0.0`(白天完全不强占, 只剩 h18+ 那段无份额闸)也降到 5.2%, 全部低于 6% 的目标线。理由: 未喂动物有"连续两天
不喂就逃跑"的真实引擎风险, 比作物晚一夜浇/施肥的代价更硬, 视同更紧的截止期是合理的近似, 没有改变"最紧先做,
value 打破平局"这条排序规则的字面定义。

**调整②(诊断, 未采纳为代码改动): 隔离 `dayplan_fert_ahead` 的现金成本 + 扫 `dayplan_share` 全频段**。先做了一次
消融: 复制一份 vN13e.py 把 item④那行 `or _P['dayplan_mode'] == 2` 去掉(`_diag_noahead.py`), 在
`dayplan_mode=2, dayplan_share=0.0` 下对照, money 只差 ~$108/局(85685 vs 85577, 3 种子均值), 排除了"强制多买肥
料"是 money 缺口的主因。随后把 `dayplan_share` 从 0.0 扫到 0.7(0.0/0.15/0.2/0.3/0.5/0.7 六个点, FEED 调整①已经
生效), 结果是一条单调的杠杆: money 从 share=0(−3.75%)一路跌到 share=0.7(−15.0%), fert% 反向从 72.6% 涨到
89.4%, 中间没有任何一点同时满足 money≥基线 与 fert%≥85%。这与 v1 报告"money 和 fert/water% 覆盖率此消彼长"的
结论方向一致, 也符合项目里"自爆线共享天花板"那条记忆——强制把某个覆盖率指标推过拍卖自身的均衡点, 有真实的机械
代价(单位·小时的机会成本), 不是排序/参数没调好。**没有再往下追加第三处调整**(已达任务给的"最多两处"上限):
两处调整已经把 v2 从"v1 的一个更差的点"变成"Pareto 支配 v1 整条已知曲线的一族点"(见下表), 但 money≥基线这条
硬指标, 在"强制覆盖率过日终"这个架构不变的前提下, 看起来是结构性达不到的, 不是还能再调一个参数就解决的。

**v2 对 v1 的逐项支配关系**(3 种子, 全部候选取各自报告里的最优/默认点):

| 指标 | v1 最优(`_dayplan2.py`) | v2 最差点(`_dp2.py`, share=0.5) | v2 最优点(`_dp2s3.py`, share=0.3) |
|---|---|---|---|
| money | 73926 | 75275(**+1.8%**) | 80540(**+9.0%**) |
| fert% | 82.5% | 89.4%(**+6.9pp**) | 83.9%(**+1.4pp**) |
| water% | 89.9% | 99.1%(**+9.2pp**) | 98.3%(**+8.4pp**) |
| unfed% | 9.8% | 1.7%(**−8.1pp**) | 0.7%(**−9.1pp**) |
| PASS | 389.7 | 474.3(更接近基线的 505.7, 说明抢占的单位·小时更少) | 484.3 |

v2 在这 5 个共同指标上, 即使取 v2 里"最差"的那个份额点, 也全面不劣于 v1 报告里最好的那个变体; v2 最优点(share=0.3)
在每一项上都严格更好。money 仍未达到基线(见上), 但相对 v1 的改进方向和幅度是确定的、可复现的。

## 四、已知局限(v2)

1. **money≥基线这条硬指标未达成**, 三个必交候选(share=0.5/0.7/0.3)分别差 −14.9%/−15.0%/−9.0%, 9 种子合并后
   差距是 −11.66%, 方向和幅度在种子间稳定, 不是噪声。根因见"调整②"的消融实验: 不是肥料多买的现金成本
   (~$108/局可忽略), 而是"份额闸+h18 之后无闸"这套强制本身的单位·小时机会成本——被强占去做 WATER/FERTILIZE/
   FEED 的单位·小时, 本可以流向拍卖里同样在乎的 HARVEST/PLANT/DIG/CARE, 而这些任务和被强占的任务不是同一个人
   同一个时刻能都做的, 是一道硬预算(与 v1 报告"已知局限 1"同一根因, v2 只是把预算花在更少的任务类别上, 花费
   总量的性质没变)。
2. **`_dp2s3.py`(share=0.3)的 fert% 差 85% 目标 1.1pp**, 从归因表看不是"排不上队"(no_unit 只占 8.2%), 主要是
   `FERTILIZE/no_stock`(63.9%, 3 种子)——即便 `dayplan_fert_ahead` 把昨天的缺口计入了今天的采购, 这个反馈天生
   隔一天生效, 对"今天临时冒出来、比预测多"的缺口无能为力(与 v1 报告同一条局限, 未被 v2 修掉, 因为 item④的
   授权范围就是"隔一天反馈", 不是精确预判)。share 更高的两个候选(0.5/0.7)把这项目标顶过了线(89.4%), 是"用更多
   单位·小时去够着仓外的肥"换来的, 与第 1 条是同一枚硬币的两面。
3. **份额闸值本身没有"自动收敛到帕累托前沿"的机制**, 是我手动扫了 6 个点(0.0/0.15/0.2/0.3/0.5/0.7)才画出上面
   这条曲线; `dayplan_share` 仍是一个需要人工/后续搜索(`tools/param_search.py`)去定的旋钮, 没有在这次任务范围
   内接入自动调参。
4. **仍未做的事**(与 v1 报告一致, 主动排除): 未碰卖出节拍/畜群目标/跑仓逻辑; 未验证留出块/天梯层面胜率——
   money 明显低于基线的前提下, 与 v1 结论相同: **不建议在验证胜率之前把 `dayplan_mode=2` 打开去打天梯**。

## 五、交付物清单(v2)

- `dev/vN13e.py` —— `vN13d.py` 的复制 + `dayplan_mode=2` 实现(mode 0/1 逐字节行为不变, 恒等性已过)。新增旋钮
  `dayplan_share`(默认 0.5)、新增模块字典 `_DP2`(created/completed 计数用)、新增 `_dp_build2()`/mode 2 派工分支。
- `dev/_dp2.py` —— `mk13.py dp2 '{"dayplan_mode": 2}' vN13e.py` 生成, share=0.5(默认), 本次"最佳变体"。
- `dev/_dp2s7.py` —— `{"dayplan_mode": 2, "dayplan_share": 0.7}`。
- `dev/_dp2s3.py` —— `{"dayplan_mode": 2, "dayplan_share": 0.3}`。
- `dev/_dp2s0.py` / `_dp2s1.py` / `_dp2s2.py` —— 份额扫描用的额外诊断候选(share=0.0/0.15/0.2), 非规定交付物,
  支撑"调整②"的结论, 供复核。
- `dev/_diag_noahead.py` / `_dp2diag(_diagS0noahead.py)` —— 隔离 `dayplan_fert_ahead` 现金成本用的一次性消融
  副本, 非规定交付物。
- `dev/_dp2_reason.log` / `_dp2_reason6.log` —— `DISPATCH_DEBUG=plan` 抓的 h23 归因原始日志(3 种子/6 种子),
  支撑本报告"必做任务归因"一节的汇总数字。
- `tools/dayplan_metrics.py` —— 加了一个可选环境变量 `DP_SEEDS`(逗号分隔种子列表覆盖默认 3 城), 不传时行为
  与之前完全一致; 其余逻辑未改动。
- 本报告 `intel_notes/dayplan_0904.md` 的"v2"一节。
