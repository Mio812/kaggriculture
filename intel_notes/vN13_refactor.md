# vN13a: vN12u 的三层重构(judge / plan / 执行器) —— 行为不动的脚手架

日期: 2026-09-04。来源: `dev/vN12u.py`(862 行, `agent(obs)` 单函数)→ `dev/vN13a.py`(1014 行)。
`dev/vN12u.py` 与 `tools/make_vN12a.py` 均未改动(任务硬约束)。

## 一、结论先行

- **24 局终局钱数 24/24 逐位一致**(6 种子 x 2 对手 x 双席位, `kagsim.set_fixed_shops(True)`)。
- **逐步动作校验 2 种子 x 720 步 x 双席 = 2880 次比较, 2880/2880 全一致**(工具输出按"每步双席"计, 每种子 1440 次)。
- 验收工具: `tools/identity_check.py`, 用法 `python identity_check.py vN12u.py vN13a.py`, 总用时约 158s。
- 新增的 `DISPATCH_DEBUG=plan` 调试日志经验证**不改变任何返回动作**(同一局分别在开/关日志下跑, 动作序列逐字节相等)。

```
①终局钱数 24/24 一致: True
②逐步动作全程一致: True
```

## 二、三层怎么切的

### 1. 扫描层 `_scan(obs)`(新增, 非任务硬性要求, 为组织代码而加)
把原 81-146 行(对手畜群计数)+ 308-312 行(对手莓田计数)逐字搬入, 外加两个新增的只读字段
`opp_hands`(`len(obs['farms'][1-p]['hands'])`)、`opp_money`(`obs['farms'][1-p]['money']`)——
这两个字段在原代码里完全没被使用, 纯粹为满足 CTX 里"对手画像(cow/sheep/goose/hands/money)"这条
要求而加, 加了之后不影响任何决策(没有任何公式读它们, 只有新日志行读)。

### 2. 判断层 `judge(obs, scan) -> CTX`
只装公开事实, 不装我方私有仓/种子/钱:
- `day`/`hour`/`phase`(phase 是新加的纯展示字段, 无任何决策读它)
- `shop_counts`: milk/yarn/egg/tomato/berry 五族已开店数(与题目给的分组完全一致), 用同一份 `unlocked_shops`
  只扫一次, 替掉了原代码里在 5 个不同地方各自重新 `list(...)` + `sum(...)` 的重复扫店(_capw 处、直营 straw 处
  两次 `_Dst_hi`/`_Dst`、tomato 开火处)——这些重复扫描在原代码里逐字等价(同一张店表、同一组 family), 合一
  只是消掉了几次多余的列表构造, **不改变任何数值**。
- `opp`: cow/sheep/goose/straw(莓田计数)/hands/money
- `market`: inventory/prices(与 `mkinv`/`mkpx` 内容一致, 但是从 `obs` 独立重新取的, 不是同一个变量别名)

### 3. 策略层 `plan(ctx, state, _P, _V) -> PLAN`
`state` = 执行器在计算到 `unfed_now` 那一行时的即时快照(`tiles`/`money`/`unfed_now`/`n_owned`/
`crops_fert_n`/`uq`), 全部只读、全程不再被 agent() 后续的赋值语句改写(逐一验证见下表"快照安全性")。

`PLAN` 字段与原代码位置对照表:

| PLAN 字段 | 原代码行号 | 原变量名 | 备注 |
|---|---|---|---|
| `capw` | 275-292 | `_capw` | 店感知 + 需求式 + 对手扣减, 三段 if 逐字保留 |
| `tot_now` | 293 | `tot_now` | 畜群总数时刻表 |
| `hands_top` | 261 | `top` | 只搬了 `top`(顶格), `need`/`want`/d0h0覆盖仍留执行器(见下"未搬的原因") |
| `wheat_cap` | 354 | `_wcap` | |
| `straw_cap` | 313,317,318-322 | `_straw_cap_eff` | 含 straw_demand_mode 分支 |
| `melon_cap` | 348,350,351(直读 `_P['melon_cap']`) | — | 纯透传, 原代码没有独立算式, 只是把 3 处散落的 `_P['melon_cap']` 直读统一成读 PLAN |
| `cut_straw` | 316 | `_pls_eff` | plant_last_straw 的"高需求提档"有效值 |
| `cut_melon` | 527 | `max(_P['plant_last_melon'], _P['melon_wave3_day']+2)` | pools 字典里内联的种子池截止日 |
| `cut_wheat` | 527 | `_P['plant_last_wheat']` | 同上 |
| `cut_tomato` | 527 | `int(_P['tomato_last'])` | 同上 |
| `tomato_active` | 337,340 | (内联 if) | `tomato_mode and day==tomato_day and shop_counts.tomato>=tomato_shops_min` |
| `tomato_n` | 341 | (内联) | `int(_P['tomato_n'])` |
| `fert_keep` | 188-190 | `fert_keep` | 与 `feed_keep` 共用同一个 `night_clear` 覆盖门, 两个一起搬, 没拆开 |
| `tmrw_fert` | 188 | `_tmrw_fert` | 明日到施肥窗的莓数(fert_lookahead 开关), fert_keep 和执行器里的肥料采购量 `_need_f` 都要用同一个值 |
| `feed_keep` | 183-185,190 | `feed_keep` | 富时囤口粮的 `_bufk` 逻辑一起搬入 |
| `sell_now` | 195 | `_sell_now` | 只搬了赋值本体; 使用点(`if _sell_now:` 等)留在原 else 分支里不动 |
| `land_target`/`land_cost` | 267-269 | (内联 Q.append) | 三选一(NE/SW/SE/都不买), 执行器只剩一行 `if PLAN['land_target']: Q.append(...)` |
| `day29` | 191,605,608,611,724 | `day >= 29`(5 处硬编码同一个字面量) | "收官清仓/收网标志"; `day>=28` 那两处(197,210, 卖出滞回阈值)判定为不同语义, **保留原样未动** |

### 4. 执行器: 其余全部不动
Q 的现金贪心排队、卖单构造(`sell_all`/`_hold`/`_rollout_qty`)、每小时任务估值(`tasks`/`T()`)、
单位派工(`unit_options`/拍卖循环/`routine_mode`/`fert_chain`/`zone_mode`/`route_mode`/`berry_keeper`
等一整段, 900 行只字未动, 只是在原来"就地算"的那几行, 改成读 `PLAN['xxx']`(见上表), 其余引用点(比如
`_capw`/`tot_now`/`_wcap`/`_straw_cap_eff`/`_pls_eff`/`fert_keep`/`feed_keep`/`_sell_now` 在下游的
所有使用处)因为在赋值处做了同名局部变量别名(如 `_capw = PLAN['capw']`), 完全没有改动。

## 三、快照安全性(为什么 `state` 在 plan() 调用点取值等于原代码在对应行取值)

`plan()` 是在原 `unfed_now` 那一行(第 182 行)算完之后立即调用的。以下变量在原代码里, 从它们第一次被赋值
到 `agent()` 结束, 有没有被"后续再赋值/mutate"过, 逐一查过:

- `tiles`/`money`/`uq`: 全程只读(从未被重新赋值)。
- `unfed_now`: 只读, 后续只被读取(`feed_today`、`feed_tmrw`)。
- `crops_fert`(列表): 只读, 从未被 append/pop。
- `n_owned`: **会被 mutate** —— d0h0 开局买牛羊那一段(245-250 行原代码)会
  `n_owned += _P['d0_cows'] + _P['d0_sheep']`。这次 mutate 发生在 `plan()` 调用点**之后**, 而原代码里
  `feed_keep`/`fert_keep` 的计算(用到 `n_owned`)发生在这次 mutate **之前**——即原代码本来就是用
  "d0 买牛羊之前"的 `n_owned` 算 feed_keep/fert_keep 的。`state['n_owned']` 取的正是 `plan()` 调用点当时
  的值(mutate 之前), 与原代码语义完全对齐。`n_owned` 之后的 mutate 只影响 agent() 里继续沿用的那个同名
  局部变量(用于 `need`/`slots` 等计算), 不会影响已经返回的 `PLAN` 字典(Python 字典是值拷贝, 不会被后续
  赋值语句"追改")。

## 四、有意没搬进 PLAN 的东西(以及为什么)

1. **`need`/`want`(雇工目标数)**: 题目原话只点名 "hands target(the `top`)"。`want` 是
   `min(top, need)` 再夹到 `[hands_min_early/late, top]`, 而 `need` 依赖 `n_owned`(d0 买牲畜后的值)和
   `n_plots_m`(执行器扫描量), 且 d0h0 还有一个"覆盖为 hands_early"的特判。这些都混进了"当下执行器状态"
   而不是纯策略常数, 判定为执行器/采购队列的事(题目条目 3 明确说采购队列留在执行器), 只把 `top` 搬进 PLAN。
2. **`_tgt3_m`/`_R_m`/`room`(空地预算)与 `_tgt3`/`R`/`crop_free`(种植任务用的空地预算)**: 这两处公式
   本身**不完全相同**(第一处多了 `+ _P['herd_shift']`, 第二处没有)——**这是原代码里已经存在的不一致/冗余,
   本次重构原样保留、未做统一**(统一=改行为, 不在授权范围内)。这两处都不在题目点名的 PLAN 字段列表里,
   保持原地不动。
3. **`melon_wave2`/`melon_wave3` 的一次性加量、`straw_daily` 坡度目标 `tgt`、`wheat_seed_ahead` 的
   `_ahead`**: 这些是"这一天该往 Q 里塞多少件"的**采购数量**, 依赖 `room`(空地预算, 见上条)与当前已有量
   (`mel_have`/`straw_have`/`n_wheat`), 混合了目标上限(已搬入 PLAN 的 cap)和执行器实时状态, 判定为
   执行器（Q 构造）逻辑, 未搬。
4. **`_P['endgame_day'] = 24`**: 全文件 grep 只在 `_P` 字典字面量里出现过一次, **代码里没有任何地方按名字
   读取这个键**——真正生效的"收官"阈值是硬编码的字面量 `29`(以及卖出滞回用的 `28`)。这是一个**死配置项**
   (候选 bug, 未动, 因为动它=改行为)。
5. **`day >= 28`(197、210 行, 卖出持有/滚动卖出函数里的"接近尾声就不再惜售"阈值)**: 语义上和 `day>=29`
   的"收官清仓"不是同一件事(28 只是关掉"惜售", 29 才是"全卖"), 没有归进 `PLAN['day29']`, 保留原样。

## 五、注意到但没有改的东西(候选 bug / 隐藏耦合 / 顺序依赖)

- **`_P['endgame_day']` 是死配置**(见上), 与真正生效的字面量 `29` 脱节, 疑似历史遗留(改过阈值但漏了接线),
  但不在本任务授权范围内, 未修。
- **`_tgt3_m` 与 `_tgt3` 两条几乎相同的"棚位预留"公式并存**(275 行区块用带 `herd_shift` 的版本给采购队列用,
  448 行区块用不带 `herd_shift` 的版本给任务估值/空地分配用), 当 `_P['herd_shift']`(默认 0)非零时两者会
  给出不同的"预留格数", 目前默认参数下数值恰好相等, 是潜伏的分歧点, 未做任何改动。
- **`_Dst_hi`(313行区块) 与 `_Dst`(straw_demand_mode 分支)是完全相同的算式被算了两次**(同一张店表、同一个
  family 集合), 在 `plan()` 里已经自然合一成一次(见"判断层"一节), 这个合一是**证明等价后的合并**, 不算
  行为改动(identity_check 24/24 + 逐步 2880/2880 已覆盖 `straw_demand_mode` 开关任一状态下的这条路径,
  但默认参数 `straw_demand_mode=0`, 该分支实际未被验收局触发过——见下"覆盖率声明")。
- **`opp_hands`/`opp_money`/`ctx['phase']` 是本次新增的纯展示字段**, 原代码从未计算过对手雇工数与对手现金
  (虽然 `obs['farms'][1-p]` 里其实一直能看到), 现在只有新增的 `DISPATCH_DEBUG=plan` 日志行读它们, 任何
  决策路径都不读, 经 identity_check 证实不改变行为。
- **`n_owned` 的"先算 feed_keep/fert_keep 再被 d0 买牲畜 mutate"这个时序**是原代码里一个不太直观的隐藏
  耦合(见"快照安全性"一节), 本次重构因为要显式做 `state` 快照, 把这个耦合从"读同一个可变变量, 靠代码顺序
  保证读到旧值"变成了"显式冻结成一个字典字段", 这本身让这处耦合从隐性变成显性(副作用是好的), 但没有改变
  数值。

## 六、覆盖率声明(哪些代码路径被 24+2880 次比较实际跑到过, 哪些没有)

- 6 个种子 x 2 对手 x 双席 覆盖了 `_P` 默认参数下的完整 30 天时间线(720 步), 包括 d0 开局、d29/30 收官
  清仓、`tomato_mode=1` 的番茄开火(d17)、`fert_buy_mode=1` 的肥料采购、`herd_shop_mode=2` 的需求式畜群
  上限、`end_drop_mode=2` 的收官强制回仓。这些路径都被同时跑过, 且 24/24 局终局钱数与 2880/2880 步动作
  全部一致。
- **默认参数下为 0/off 的分支未被本次验收实际触发, 只做了静态审查**(读代码确认搬运正确, 没有构造非默认
  `_P` 覆盖去跑): `sell_hold_mode`、`sell_roll_mode`、`routine_mode`、`chain_first`、`berry_keeper`、
  `zone_mode`、`route_mode`、`px_forecast`、`straw_demand_mode`、`wheat_bulk_days`、`hire_first_h0`、
  `bo_mode`、`melon_wave3`、`wheat_seed_ahead`、`drop_eve_mode`、`fert_chain`、`fert_lookahead`
  (`tmrw_fert` 恒为 0 的路径被跑到, 非零路径没跑到)。这些分支**代码本身完全未被本次重构触碰**(要么是纯
  执行器代码原样保留, 要么是搬进 `plan()` 时逐字复制了 if/else 两支), 静态比对与逐字搬运核对已做, 但没有
  拿非默认 `_P` 跑 identity_check 做动态验证。如果要对这些开关做参数搜索/开启使用, 建议先针对性跑一版
  identity_check(临时改 `_P` 覆盖后再跑)。
- 两个对手(`vT_kenjo158.py`/`vF1_r5.py`)+ 6 个种子只是覆盖了"公开可观测对手状态"的若干组合, 不构成对
  `opp_cnt`/`opp_straw` 数值本身正确性的独立证明(那部分是纯搬运, 逐字对照过, 风险很低)。

## 七、其他

- `_P`/`_V` 两个模块级字典字面量保持单行、键值原样未动(外部工具按 `^_P = `/`^_V = ` 正则注入的兼容性不受
  影响)。
- `agent(obs)` 入口签名、返回值结构(`{'farmer':..., 'hands':..., 'market':...}`)、异常兜底行为(本文件
  与 vN12u 一样, `agent()` 内部没有整体 try/except, 顶层调用方的兜底不受影响)均未变。
- 新增日志: `DISPATCH_DEBUG` 含 `plan` 时, 每天 h0 打一行 CTX+PLAN 摘要, h23 打一行"未达标对照"(目标畜群
  vs 已养、目标雇工(用 `want`, 比 `hands_top` 更准的当日实际目标)vs 已雇、莓/麦/瓜/番茄地块数 vs 对应上限、
  仓内肥料 vs `fert_keep`), 全部走 `print(..., file=sys.stderr)`, 已用"开/关日志动作序列逐字节相同"验证
  不影响行为。
