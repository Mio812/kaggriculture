
### 0914 引擎三阶机制补证(sim.hpp 直读 + kagsim 逐美元验收;[引擎] 级除非另注)
- **市场结算顺序(每步)**:apply_unit_actions(两席)→ process_market → town_consume(step)→ decay → 日末 end_of_day。**排水在当步市场结算之后**:`step%4==0` 每家已开店按 SHOP_MASK 拉 mult 件(PET_CAFE/YARN_STORE mult 2, 其余 1), `step%24==0` 中心对除肥外每品拉 1。⇒ 想在排水后卖 = 在 step%4==1 那步卖。
- **逐单位锁步(process_market)**:按订单序号 i 逐号处理;HIRE/BUY_LAND 原子单按席位序;其余单逐单位循环:**两席同序号的下一单位都按同一 pre-commit 库存报价**(SELL 报 price(inv), BUY_PRODUCT 报 price(inv−1)), 再按席位序提交;**价 >1 的成交才加库存**($1 单不加)。⇒ 同步同序号同品 = 精确平分;序号靠前的整单先于对方同品成交(拿高价);同步买麦席 0 略便宜。`intent/market_exact.py` 对 kagsim 5/5 逐美元一致。**每步最多 10 张市场单(cfg.max_orders), 超出静默丢弃**。
- **开店抽签与除草共用 end_of_day 的 rng**(`PyRandom(seed*1000003 ^ day)`, spawn_weeds 先消耗随机数, 再 `choice_index(N_SHOPS)`)⇒ **同一 seed 换对手, d3/d6 起的店序就不同**(双方农田空格数影响随机数消耗;实测 seed 1000003:对 PASS 是 ICE/SMOOTHIE, 对血统是 YARN/BAKERY)。店序 = 观测里 town.unlocked_shops, d3 起每 3 天一家, 最多 8。
- **土地**:NE($1000)→ SW($2000)→ SE($4000);血统 13 条基路线只在 step 150/265 买前两块, **SE 象限整局空着**(可作卫星块)。LOCKED 格可走不可作;买下即 EMPTY。
- **日终 drop_inventories**:对全部单位、**不论位置**, 背包按插入顺序倒进仓, `room = 100 − shed_total` 之外的销毁(`discarded`);随后 n_units=1、雇工消失、农夫回 (4,4)。DROP/PICKUP/PLACE(非畜)需 `is_shed_adjacent` = 站在四个仓核心格 (4,4)(5,4)(4,5)(5,5)。
- **作物表 CROPS{种价, first_yield_day, max_yield_day, interval, max_yield, ongoing}**:WHEAT{10,2,4,-,6} CARROT{20,2,3,-,4} TOMATO{50,8,1,4,ongoing} STRAWBERRY{100,10,2,4,ongoing} MELON{80,10,12,-,6}。
  - ongoing 结果在日末:`since = next_day − planted − fyd ≥ 0` 且 `since % interval == 0` ⇒ 第 count 次(≤ max_yield);**当日浇过且 fertilized_until_day ≥ day 则 +2 否则 +1;yield_units 累计上限 max_yield ⇒ 每次结果后收割才能拿满(番茄 4 次 × 2 = 8/格, 不收只有 4)**;第 max_yield 次后设 lifespan 到期。番茄 d18 种 ⇒ d25-28 夜结果、d26-29 收;草莓 d18 种只剩 1 次可收(d28), d14 种 3 次。
  - 非 ongoing:种下 `consecutive_dry = 1`, **当天不浇当夜就成草**;窗 `[(myd+1)//2, myd]` 内每次浇水 +1(施肥 +2), 上限 max_yield;`FERTILIZE` 需单位背包有肥, 置 `fertilized_until_day = max(旧, day+2)`(盖 3 夜)。
  - HARVEST 需 `day − planted ≥ fyd` 且 yield_units>0;非 ongoing 收后格清空, ongoing 保留。
- **动物表 ANIMALS{价, 结构, fyd, interval, max_held, 产品}**:GOOSE{300, coop, 4, 1, 4, EGG} COW{400, pasture, 8, 2, 6, MILK} SHEEP{500, pasture, 6, 3, 6, WOOL}。日末:`consecutive_dry`(未喂夜数)≥2 逃;产出日 `fed_today` 才 +1+pending_care_bonus;`cared&&fed` 当日 bonus+1;**fertilizer_available 每夜必置 true 与喂无关**;FEED 消耗单位背包 1 麦。⇒ 省饲只损失产品/奖励, 不损失肥;但改路线的喂/施动作实测全负(见铁律)。
- **雇佣**:`cost = fib(hires_today)`(1,1,2,3,5,8,13,21,34,55,89,144,233…), 出生格 = 最空的仓核心格(NWSE 序)⇒ **任何加雇必须排在路线当步雇佣单之后**, 否则路线后雇者出生格变、整天脚本错位(实测 −20k);h1 单常满 10 张, 放不下推到 h2。
- **观测格式**:空地 = `None`;锁地 = 字符串 `'LOCKED'`;作物格 dict{kind:'PLANT', crop, planted_day, watered_today, consecutive_unwatered, yield_units, max_lifespan_step, fertilized_until_day};畜格 dict{kind:'COOP'/'PASTURE', animal, placed_day, yield_units, consecutive_unfed, fed_today, cared_today, fertilizer_available, pending_care_bonus};`private.inventories` 列表下标 0 = 农夫;`market.inventory` 可见(默认 10000 起)。
- **kagsim.telemetry(seat)** 给 produced_by_item / sold_by_item / discarded_by_item / sell_revenue / total_spend / refused_* ⇒ 产量与损耗账不必从动作反推。

### 0914 块工程铁律(实测垫底)
- **只可在借来的路线上加「自包含块」与市场单壳**;改路线自身的喂/施/种动作全负(施肥推 −0.3~−3.8k, 省饲省肥 −1.7k, 晚期补种 −3~−18k), 字面移植补丁只对自包含块成立且必须带上补丁自身的采购单(地/种/雇/肥)。
- 卫星块成本硬:地 4000 + 每块日加雇 2 人 fib 费 $230-380 + 种 + 肥 ≈ $8-10k;番茄需前两店 ≥2 披萨/农贸(缺口 ~150+)才回本;草莓被路线自身 190 件淹没;萝卜基价 35 撑不起 ⇒ 只番茄, 投影(精确价格模型 + 已知店排水 + 未来店期望 + 路线×2 卖量)已校准(投影 +2.7k/+4.2k → 实际 +2.4k/+4.8k)。
- 卖单时序层上界 < $1k/局(DP 神谕);镜像局(同族 58%)胜负在卖单序号/提前步 + 终局项目, 不在路线。
