# ENGINE_READ_0909 — `kaggriculture.py` 全文通读台账(1,086 行 / 58 个顶层定义)

> USER 0909:「把核心的引擎仔细地研读,不要有任何遗漏」「从本身的源码慢慢研究,不要被其他对象影响」
> 每条带行号出处。⭐ = 此前未知或未利用;⛔ = 暴露出我们工具/agent 的缺口。
> 已与官方 `README.md` 交叉核对(价格表 9/9 逐项吻合)。

## 一、回合处理顺序(`interpreter` L894-967)—— 一切的骨架

```
1. 逐玩家: 原子 PLANT 校验 -> _apply_unit_action(farmer) -> 各 hand
2. _process_market(state, env)        # 市场撮合
3. _town_consume(env, state, step)    # 商店/城中心排水
4. _decay_plants(farm, step)          # 每步都跑
5. if (step+1) % 24 == 0: _end_of_day(...)
6. step+1 -> day/hour;player>0 的 obs 共享同一批 farms/market/town 对象
7. step >= episodeSteps-2 -> DONE, reward = 自己的 money
```

⭐ **市场结算在城镇排水【之前】**(L942-943)⇒ 同一步内我方卖出会先推高库存,商店再吃。
⭐ **`_decay_plants` 每步跑**(不是每天),过寿命后每 2 步 `yield_units -= 1`,归零变 WEED(L752-767)。
⭐ **reward = 自己的钱**,不是钱差(L964-966)。胜负由钱多者定(README L260)。

## 二、⭐ 原子 PLANT 校验(L915-930)

> 某作物本步的 PLANT 请求数 > 手上种子数 ⇒ 该作物的**全部**请求被替换成 PASS。

⇒ 超发一次,整批单位当步白干。**实测 vN22a 触发 0 次/局**(超发 0,平均每步只发 1.3 个)⇒ **伤不到我们**,存档免查。

## 三、单位动作完整语义(`_apply_unit_action` L312-532)

| 动作 | 前置 | 效果 | 备注 |
|---|---|---|---|
| NORTH/S/E/W | 不越界 | 移动 1 格 | **LOCKED 可通行**(L322-330);越界 = no-op |
| PASS | — | — | |
| **DROP** | 仓邻接 | **倾倒全部背包**(不可选量),超 100 丢弃 | **先于 LOCKED 检查**(L334-352) |
| **PICKUP** `it [n]` | 仓邻接 | 从仓取 `min(n, 仓存)` | 任何仓内物;**种子不经背包** |
| **PLACE** `it [n]` | ①站在匹配空结构 ②或仓邻接 | ①放 1 只动物 ②入仓 `n` 件 | 动物分支 `n` 被忽略 |
| PLANT `crop` | 格为 `None` + 有种子 | 建新植株 | LOCKED 之后 |
| **WATER** | 格是 PLANT 且当日未浇 | `watered_today=True`;**仅非 ongoing** 在窗口 `[ceil(myd/2), myd]` 内 `yield += 1`(施肥 `+2`),封顶 `max_yield` | ⭐**ongoing 浇水不加产量** |
| HARVEST | `yield_units>0` 且龄 ≥ `first_yield_day` | 全部产出进背包;**非 ongoing 收完格变 `None`** | ongoing 未熟收会打 WARNING |
| FERTILIZE | 格是 PLANT + 背包有 1 肥 | `fertilized_until_day = day+2`(共 3 天) | |
| **DIG** | 格非 `None` 且**不含动物** | 格变 `None` | ⭐**引擎允许挖活作物**;挡的只是有动物的结构 |
| BUILD_COOP / PASTURE | 格为 `None` | 建结构 | **免费即时** |
| FEED | 格有动物 + 当日未喂 + **背包有 1 麦** | `fed_today=True` | 吃背包不吃仓 |
| COLLECT_FERTILIZER | 格有动物 + `fertilizer_available` | 背包 +1 肥 | |
| CARE | 格有动物 + 当日未照料 | `cared_today=True` | 零消耗 |

## 四、市场(`_process_market` L544-630 / `_parse_order` L631-651 / `_commit_unit` L652-689)

- 每方每步 ≤ **10 单**(`maxMarketOrdersPerTurn`),超出**静默丢弃**
- **按槽逐个处理**:slot i 双方一起,**跑完才轮到 slot i+1**
- **HIRE / BUY_LAND 原子且先处理,按玩家顺序**(玩家 0 先)L575-583
- SELL/BUY 走**逐单位锁步**:每轮双方在**同一个 pre-commit 库存**报价,然后同时成交(L586-628)
  ⇒ ⭐**同槽内双方同价轮流,谁也压不了谁;跨槽才有先后优势**
- 每个 slot 结束调 `_refresh_prices`(L630)
- 报价口径:**SELL 按 pre-sell 库存;BUY_PRODUCT 按 `inventory − 1`(post-buy)** L597-601
  ⇒ 买卖不对称,买价高卖价一步曲线
- `_commit_unit`:
  - SELL 需**仓内有货**;⭐**$1 地板成交不增加市场库存**(L657-660)
  - ⭐⭐ **BUY_PRODUCT / BUY_ANIMAL 在 `sum(shed) >= 100` 时直接失败**(L666-667, L681-682)
    ⇒ **仓满会堵死买饲料与买牲畜**
  - **BUY_SEED 不受仓容限制**(种子在 `private["seeds"]`)
  - 任一单位买不起 ⇒ 该订单整体中止(`order_states=None`)

## 五、城镇排水(`_town_consume` L728-749)

- 商店:`step % 4 == 0` 时,**每个实例**对其**每种产品**吃 `2 if 单品类 else 1` 件 ⇒ 6 次/天
- 城中心:`step % 24 == 0` 吃每种产品 1 件,**化肥除外**
- 开店:`next_day % 3 == 0` 抽 1 家,**有放回**,`MAX_SHOP_INSTANCES=8`(L886-891)
- ⭐ **实测全季排水 CV 40-50%**(零输入基线 8 种子);**瓜 30±0(仅城中心)、肥 0±0**

## 六、日终(`_end_of_day` L860-891)

顺序:`_daily_refresh_plants` → `_daily_refresh_animals` → `_spawn_weeds` → **`_drop_inventories_to_shed`** → 农夫重生 `(4,4)`、`hands=[]`、`hires_today=0`、`inventories=[{}]`

- 植株:未浇 `cu+=1`,**`cu>=2` 变 WEED**;ongoing 在 `first_yield_day` 后每 `interval` 天产 1(浇+肥则 2),
  ⭐**第 `max_yield` 次产出后设 `max_lifespan_step` = 主动判死**(L801-802)
- 动物:未喂 `cuf+=1`,**`>=2` 逃跑(结构留下)**;产出日若已喂则 `+1+banked bonus`;
  **`fed且cared` 当晚 `pending_care_bonus += 1`**;`fertilizer_available = True`(每晚,不累积)
- **杂草只生在 `None` 空格**(L836-841),概率 0.005/格/天 ⇒ **杀不了植株**
- **自动入库**:全部背包倒进仓,超 100 **丢弃**

## 七、雇工 / 买地(L690-727)

- `_hire_cost = FARM_HAND_COST_MULT × fib(n_already_today)`,fib = 1,1,2,3,5,8,13,21,34,55,89,144…
- **钱不够 ⇒ 静默 no-op**(浪费一个订单槽);雇工在**仓邻接格**按「占用最少 + NWSE」出生(`_spawn_hand` L533-542)
- ⭐ **`LAND_ORDER = ["NE","SW","SE"]` 顺序写死,不能选**;价 `[1000, 2000, 4000]`
  ⇒ 第一块必是 **NE**,而 NE 含 `(5,4)` —— 每天第一个雇工的出生格

## 八、初始化常量(L142-214, L244-277)

`startingMoney = 3000` · `tiles`:NW 为 `None`,其余 `"LOCKED"` · 农夫初始 `(4,4)` ·
`shed` 全 0(含 3 种动物键)· `seeds` 全 0 · `inventories = [{}]` ·
**市场 `inventory = I0 = 10,000` 全品类,`prices = base`** · `town.unlocked_shops = []`

## 九、⛔ 这次通读暴露的我方缺口

1. **价格取整**:引擎 `market_price` 末尾 `max(PRICE_FLOOR, int(round(price)))`;
   而 `feat/engine_feat.py` 与 **vN22a 自己的 `_price`** 都只有 `max(1.0, p)` —— **没取整**。
   单件误差 ≤$0.5,渗进今天所有 LP/边际计算与 agent 内部估值。
   **已修 `engine_feat`(与引擎 9 品类 × 9 点全同);vN22a 侧未动**(改它会破坏恒等基线)。
2. **仓满堵采购**这条从未被我方逻辑考虑过(只处理过「仓满丢件」)。
3. **市场槽序**是零工时成本的轴,我方默认 `sells + feed + hire + rest`,从未做过 A/B。

## 十、官方 README 交叉核对的两条新线索

1. ⭐ **瓜应在龄 10 收,不是 12**:README L27「base 1 + 每浇一天 1 件,龄 10 达到上限 6,龄 11-12 毫无贡献;施肥则龄 8 达标」。
   我的微实验用满窗到龄 12 ⇒ 多花 2 个动作。**改在龄 10 收:10 个动作出 6 件($142/动作,原 $118),且早 2 天空出格子。**
2. ⭐ **胡萝卜是被忽略的高价值填缝作物**:`hinge` 在稀缺侧、`below_target=1.00`、`T=450`;
   **PET_CAFE 是单品类店(吃 2×)**,加 FARMERS_MARKET ⇒ 实测全季排水 **577 ± 292**,
   而顶尖只卖 25、我方卖 **0**。库存 I0−256 时价 $54.9、I0−450 时 $70、I0−577 时 **$102**。
   按实测周期成本:**胡萝卜 $13.3/工时 vs 小麦 $8.7/工时(1.5×)**,且 P(I0+450)=$10 ⇒ **不会崩**。
   ⚠️ 未上尺子,仅为线索。
