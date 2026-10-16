# 引擎 ↔ agent 机械审计表(`intent/source_diff.py`,可重跑)

⛔ **为什么要这张表**:USER 0909 连说三次「读了但是没记住」。前两次我的反应是再追一条细节 ——
那还是靠记忆。这张表**不靠记忆**:它是脚本从引擎源码和 agent 源码里直接 diff 出来的,随时可重跑。

## ① 动作词汇:**完整,无遗漏**

引擎识别 20 个动作(`BUILD_COOP BUILD_PASTURE BUY_ANIMAL BUY_LAND BUY_PRODUCT BUY_SEED CARE
COLLECT_FERTILIZER DIG DROP FEED FERTILIZE HARVEST HIRE PASS PICKUP PLACE PLANT SELL WATER`),
**vN22c 全部 20 个都会发**。✅ 无缺口。

## ② 市场参数:**9/9 逐字段一致**

agent 的 `_MKT` 表 vs 引擎 `MARKET_PARAMS`,六个字段(base/T/below_func/below_target/above_func/above_target)
逐项比对:**0/9 不一致**。✅

## ③ 观测字段:**3 个从来没读过** ⛔

| 字段 | agent 读了几处 | 后果 |
|---|---|---|
| `max_lifespan_step` | **0** | 不知道植株何时开始枯(引擎:过寿命后每 2 步 −1 直到变杂草)。只能靠 `planted_day` + 写死的时刻表推 |
| `pending_care_bonus` | **0** | 不知道照料银行余额。README L80:银行被 `max_held` 间接封顶 ⇒ 满了再 CARE 是白干 |
| `placed_day` | **0** | 不知道动物年龄 ⇒ 算不出它下一个产出日 |
| (`step`) | 0 | 用 `day*24+hour` 代替,等价,无害 |

**已量过后果**(`intent/care_eod.py`,8 录带日终口径,325.6 动物·日/局):

| | 次/局 | 占比 |
|---|---|---|
| ✅ 喂+照料 ⇒ 银行 +1 | 277.2 | 85.1% |
| 喂了没照料 ⇒ 少存一格 | 27.8 | 8.5% |
| ⛔ **照料了没喂 ⇒ CARE 白花** | **18.2** | **5.6%** |
| ⛔ 既没喂也没照料 | 2.4 | 0.7% |

另:`pending_care_bonus` 已封顶时仍 CARE = **8.0 次/局(2.5%)**。
⇒ 三个未读字段的**已量化损失合计 ≈ 26 个动作/局**(约 0.35% 的工时预算)。真实,但不是大头。

## ④ 引擎顶层常数:agent 全部自带副本(已验等值)

`ANIMALS CROPS FARMER_MOVES FARM_HAND_COST_MULT HINGE_GAIN LAND_ORDER LAND_PRICES MARKET_I0
MARKET_PARAMS MAX_SHOP_INSTANCES PRICE_FLOOR PRODUCTS SHOPS TOWN_CENTER_PRODUCTS`
—— agent 不 import 引擎(天梯上不可能 import),自己内嵌。`_MKT` 已验一致(见 ②);
其余为行为常数,由 `ENGINE_READ_0909.md` 逐行核对过。

## ⑤ 本次审计**没有覆盖**的部分(弃读线,必须写明)

- 7 份短官方文档(overview / FAQ / prizes / timeline / data-description / abstract / quick-start)**只提取过要点,未逐行**
- 项目自有的 30+ 份 `.md`(FOUNDATION / STRATEGY / PLANNER_LANE …)**本次完全未审**
- `kaggriculture-cppsim` 的实现细节:只跑了平价测试(`test_golden` 6/6、`test_l1` 6/6),未逐行读

## ⑥ 流程修法(比任何单条发现都重要)

`SOURCES.md` **9-05 就建好了,今天一次都没打开**。
根因不是漏读某一条,而是**用记忆代替清单**。修法:
1. 任何「读完了」的宣称必须写成 **X/Y + 弃读线**(doctrine 五之二 早有此条,今天没执行)
2. 凡机器能查的,**不许用记忆代替**:`intent/source_diff.py` 随时可重跑
3. 提取产物落成**带状态列的表**(`README_EXTRACT.md` / 本文件),不是散文摘要 —— 散文摘要之外的部分必然蒸发
