# 情报笔记:E776 系列(latent-pasture-activation)—— 公开 Kaggriculture agent 解剖

- 阅读对象:`\\wsl.localhost\Ubuntu\home\mio\kaggriculture\dev\ik\`(main.py + e776_pkg/entry.py + agents/ 七个文件 + artifacts/ 两条磁带头尾 + configs/server_environment_20260807.json)+ 队友笔记本 `indarkarhana/shape-the-shop-work-the-pasture-top-10`(仅 markdown cell)。
- 证据级别:本笔记全部内容 = **[外部,纸面]**,任何数字/机制未经我方 harness 复现前不得写入 FOUNDATION 或改变决策(kaggri-doctrine §零)。
- 结论先说:这是一个**"磁带回放 + 视觉状态守卫补丁"架构**,与我方"每小时全局估值拍卖调度器"架构完全不同族;可取的是**具体工程子模式**(补丁写法、价格曲线、护栏顺序),不可取的是**整体架构与被克隆的磁带本身**(嫁接定律明令只可选择不可修改)。

---

## 1. 架构总览

### 1.1 调用链(main.py → entry.py → agents/*)

```
main.py: kaggriculture_e776_agent(obs, cfg)
  └─ e776_pkg/entry.py: policy() 动态 exec_module 加载
       agents/e776a_engine_exact_latent_pasture.py :: agent()   ← 冻结提交,唯一入口
            └─ e775a_latent_pasture_activation.py :: agent()   (PARENT)
                 └─ e774a_terminal_animal_frontier.py :: agent()
                      └─ e773a_demand_aligned_pasture_network.py :: agent()
                           └─ e766a_universal_kenjo_medoid.py :: agent()  (换磁带源)
                                └─ e750a_place_funding_repair.py :: agent()  (BASE)
                                     └─ e749a_niklita_consensus_network.py :: agent()  (最底层,含全部护栏)
                                          └─ SOURCE.TRACE_ACTIONS[step]  ← 磁带(他人真实对局回放动作)
```

七层是**严格的洋葱包裹**:每一层都在 import 时把上一层整个模块当 `PARENT`/`BASE`/`ENGINE` 引用,自己的 `agent()` 内部先调用 `PARENT.agent(obs, cfg)` 拿到完整动作,再在极少数预注册的时机上做**局部覆写**。除 e749a(护栏本体)与 e773a(重排 SELL 目标)外,其余每层新增的"决策内容"都不超过几十行。

### 1.2 底座:磁带(SOURCE.TRACE_ACTIONS)

`e749a` 在模块加载期用 `importlib` 动态执行 `artifacts/e706_top10_tapes/episode_101408728_seat1.py`(e749a.py L22-29),该文件本身是:

```
_PAYLOAD = "<base85 编码字符串>"
TRACE_ACTIONS = json.loads(zlib.decompress(base64.b85decode(_PAYLOAD)).decode("utf-8"))
def agent(obs): return copy.deepcopy(TRACE_ACTIONS[step])
```

即**别的队伍某一局真实回放里,每个 step 的服务器动作**,原样冻结成一张长度 720 的动作表(文件头 docstring:"The action at runtime step t is the server action stored in replay step t+1"),来源为 NIklitaCheporev 队 episode 101408728 座位1(PROVENANCE 里带 recorded_seed、module_version=1.32.7、replay sha256)。只读了两条磁带文件的头尾(payload 本体未解码,按任务要求不解压)。

`e749a.PROVENANCE`(L74-81)声明这条磁带被选中的理由:该队**六局**(跨两次提交)回放里,"719/719 物理动作 + 719/719 非-SELL 市场指令"逐点完全相同 —— 也就是说这支队伍的走位/建造/购买(SELL 数量除外)在六局不同对局里是**确定性脚本、与对手/随机数无关**,只有卖出数量会变。"consensus network" 之名即来自这个"六局一致"的经验共识:把这份被验证为对手无关的固定程序当作"程序先验",本文件其余 400 多行全部是围绕它、只依赖**当前可见观测**的运行期修补("guards")。

### 1.3 每层含义(逐层拆解 + 逐层唯一新增内容)

| 层 | 文件 | 名字含义 | 该层唯一新增内容 |
|---|---|---|---|
| L0 | e749a | "consensus network"——六局一致磁带 + 完整护栏网 | 见 1.4,六个护栏函数 |
| L1 | e750a | "place funding repair"——补上同回合 PLACE 对仓储的影响 | 猴子补丁替换 `_project_shed`,见 2.4 |
| L2 | e766a | "kenjo medoid"——换磁带源为 Kenjo1209 队(当前 top10 的"中位数"局) | 只换 `_source_action`,并在加载期用三种口径(全量/仅物理/非SELL)断言与旧磁带的首次分叉点必须是 step 72/86,否则直接 `raise` |
| L3 | e773a | "demand-aligned pasture"——牛/羊按可见需求信号重贴标签 | 5 个预注册"牛羊 bundle"可换动物种类 + SELL 目标产品重分配,见 2.5 |
| L4 | e774a | "terminal animal frontier"——终局清仓仓内奶/毛 | step 718 追加剩余 MILK/WOOL 的 SELL 单,见 2.6 |
| L5 | e775a | "latent pasture activation"——激活一块闲置牧场 | step 313 一次性加买1只动物+多雇1人,并手动编排 step314-317 的搬运脚本(**后被证实没打中,见下**) |
| L6 | e776a | "engine-exact ...activation"——修正 e775 的搬运脚本 | 把 4 步搬运(314-317)改成 3 步(314-316),出生格从 (5,5) 改判为 (5,4);**是唯一真正被引擎执行的版本** |

### 1.4 e749a 的六个护栏函数(每回合固定执行顺序,agent() L472-500)

1. `_source_action(step)`(L166-169):取磁带该 step 的原始动作(深拷贝)。
2. `_weed_repair`(L189-236):若这一步农夫/帮工要在**杂草格**上 BUILD_PASTURE/BUILD_COOP/PLANT,先插入 `DIG`,把原意图缓存,之后最多等 `WEED_REPLAY_STEPS=8` 步、按"上一步磁带同位置指令"回放补上(不是丢弃,是延后执行)。
3. `_cap_sales`(L273-333) + `_project_shed`:按当前可见 `private.shed` + 本回合 PICKUP/DROP 指令,逐单位投影出"这回合实际能卖多少",把 SELL 请求量截到可用量。仓储/搬运只在棋盘正中 4 格生效(见 2.2)。
4. `_assign_sell_slots`(L336-362):若本回合 ≥2 条 SELL 单,按"竞争价值"(见 2.3 `_contested_value`)降序重排,而非按磁带原顺序。
5. `_fund_market`(L372-459):对**本方可见的**现金/雇工数/已解锁地块/仓储占用做**顺序化记账模拟**,把买不起/放不下的订单逐条截断或部分成交(单笔逐件判定,允许部分成交,唯 HIRE/BUY_LAND 是整单判定)。
6. `_align_hands`(L171-178):把 hands 指令数补齐/裁剪到当前实际存活的帮工数(用 PASS 填充)。

另有 `_shop_signal`(L462-469,每 4 步刷新一次,对齐引擎 `townShopSellInterval=4`)——在 e749a 本层只写入诊断字典,尚未参与决策,是 e773a 需求信号的前身。

`_phase(day)`(L96-107,opening≤2/formation≤8/productive_scale≤18/demand_conversion≤25/harvest≤28/liquidation>28)只用于诊断标签(`STEP_NETWORK`,L481/491-492),**不参与任何分支判断**——与我方按阶段派工的做法不同,这套系统几乎不按"天数阶段"分支,分支全部由**当前可见状态是否匹配预注册条件**决定。

### 1.5 读取了哪些可见状态 / 只修改什么

只读(`_get` 统一取值器,L135-141,对 dict/对象都兼容):
- `obs.player` → 座位号(L144-145)
- `obs.farms[seat]`:`.farmer`/`.hands` 坐标、`.tiles`(棋盘,查 WEED/PASTURE 等 tile kind)、`.money`、`.hires_today`、`.unlocked_quadrants`
- `obs.private`:`.shed`(仓储字典)、`.inventories`(每个单位随身物品)
- `obs.market`:`.inventory`(各商品市场存量,喂给价格函数)、`.prices`(e773a 直接用于压力信号)
- `obs.town`:`.unlocked_shops`
- `obs.step`

明确声明**从不读**:对手身份、对手私有仓储、回放/种子 ID、终局结果、未来商店/动作、网络数据、加速器推理(e775a PROVENANCE L37-39 "runtime_prohibitions" 显式列出)。

只改:与磁带同结构的 `action = {farmer, hands, market}` 字典——每层都是"先拿上一层的完整动作,再在极窄的预注册条件下覆写其中 1-2 个字段",从不重新生成动作。

---

## 2. 具体规则与数字(带行号)

### 2.1 全局常量(e749a.py L31-72)
- `MAX_STEPS=720`(=30天×24小时,与 config `turnsPerDay:24` 吻合)、`MAX_MARKET_ORDERS=10`、`SHED_CAPACITY=100`、`WEED_REPLAY_STEPS=8`、`I0=10000`(价格函数的参考库存基准)。
- `SEED_COST`(L36):WHEAT10/CARROT20/TOMATO50/STRAWBERRY100/MELON80。
- `ANIMAL_COST`(L37):GOOSE300/COW400/SHEEP500。
- `LAND_COST`(L38):`(1000, 2000, 4000)`——三级地块解锁阶梯价。
- `SHOP_PRODUCTS`(L50-59):8 家商店 → 各自关联商品集合(如 YARN_STORE→WOOL;PIZZA_SHOP→MILK/TOMATO/WHEAT)。
- `PARAMS`(L62-72,注释写"engine 1.32.7"):每商品的价格曲线 `(base, scale, below_fn, below_target, above_fn, above_target)`,如 WHEAT `(25,400,sqrt,0.80,log,0.20)`、MELON `(250,300,log,0.20,sq,3.60)`、MILK `(160,122,sqrt,0.60,linear,1.60)`。`_price()`(L255-263)按库存高于/低于 `I0=10000` 走不同形状函数(linear/sq/sqrt/log/hinge,`_shape` L239-252)算出整数价格。**这是他们对引擎价格响应函数的逆向重建,未经我方复现验证,按 doctrine 只能当参考起点。**

### 2.2 仓储/搬运只在棋盘正中 4 格生效
`_project_shed`(e749a L273-309):`board_size` 取 `len(tiles)` 兜底10,`half=board_size//2`,`cross={(half-1,half-1),(half,half-1),(half-1,half),(half,half)}` → 10×10 棋盘下是 `(4,4),(5,4),(4,5),(5,5)`。**只有农夫/帮工站在这4格时,PICKUP/DROP才计入仓储投影**——即他们的仓库/搬运枢纽被建在棋盘几何正中。

### 2.3 SELL 排序的"竞争价值"
`_contested_value(item, inventory, quantity)`(L266-270):`quantity` clip 到 `[1,60]`,`first`=按当前库存连续卖 quantity 件的总收入,`second`=库存再往上 quantity 件的总收入,返回 `first-second`——即"现在卖 vs 推迟到下一批卖"的边际价值差,用它降序重排一回合内多条 SELL 单的顺序(L348-352),使 10 单上限截断时优先保留边际价值最高的单子。

### 2.4 e750a 修的两个 bug(相对 e749a 原版)
- e749a 原版 `_project_shed` 的 DROP 分支(L306-308)**不检查仓储上限**,直接 `shed[item] += quantity`。
- e750a 的替换版(L82-90)对 DROP **和**新增的 PLACE 都做 `room = max(0, SHED_CAPACITY - sum(shed.values()))` 封顶,且新增了原版完全没追踪的 **PLACE**(把随身物品放到牧场/建筑上,同样占/离开仓储)分支(L86-90)。用 `contextmanager _installed_projection`(L94-101)猴子替换 `PARENT._project_shed`,所有下游层继承此修复。

### 2.5 e766a 的磁带切换与断言
- 新磁带来源:`artifacts/e751_current_top10_tapes/episode_102192548_seat1.py`,Kenjo1209 队,座位1(L19-25)。PROVENANCE(L97)称其为"reward-free six-route full-action Hamming medoid from E754"——即从某 6 条当前 top10 磁带中,**不看胜负、只看动作序列间汉明距离**,挑总距离最小的"中位数"局(该 E754 选择过程本身不在本次阅读范围内)。
- 加载期用三种口径逐 step 比较新旧磁带(L53-67):`FULL_DIFFERENCE_STEPS`(整个 action)、`PHYSICAL_DIFFERENCE_STEPS`(仅 farmer+hands)、`NON_SELL_DIFFERENCE_STEPS`(market 里排除 SELL)。**硬断言**(L68-73)第一个分叉点必须是:全量/非SELL = step 72,纯物理 = step 86,否则直接 `raise RuntimeError`。即两支**不同队伍**的磁带在 step 72(=day3 hour0)前的建造/购买/搬运**完全一致**,到 step 86(=day3 hour14)前连 SELL 也完全一致——暗示存在一段接近"canonical"的开局(这是有价值的元情报,但仍是 [外部] 级观察,未在我方引擎复现)。

### 2.6 e773a:牛/羊需求对齐(仅这 5 笔可换标签)
`BUNDLES`(L37-67),每个 bundle = 购买 step + 后续搬运/卖出涉及的 step 集合:
| bundle | purchase_step | 涉及 steps | 原动物 | 数量 |
|---|---|---|---|---|
| cow88 | 88 | 88,92,95 | COW | 1 |
| cow150 | 150 | 150,152,153,156 | COW | 2 |
| cow169 | 169 | 169,175,177 | COW | 1 |
| cow176 | 176 | 176,180,183 | COW | 1 |
| sheep313 | 313 | 313,329,333 | SHEEP | 1 |

需求压力信号 `_pressure`(L109-132):
```
wool  = 2 * count(YARN_STORE已解锁) + wool_price / 200
dairy = count(PIZZA_SHOP) + count(ICE_CREAM_SHOP) + count(SMOOTHIE_SHOP) + milk_price / 160
gap   = wool - dairy
```
若 bundle 原为 COW 且 `gap >= 1.0` 且累计换羊数 `+quantity <= MAX_COW_TO_SHEEP=3` → 换成 SHEEP;若原为 SHEEP 且 `gap <= -1.0` 且累计换牛数 `+quantity <= MAX_SHEEP_TO_COW=1` → 换回 COW(L145-158)。只替换 PICKUP/PLACE/BUY_ANIMAL 里的动物 token(`_replace_bundle` L172-198),**不改路线、数量、时机**。同时 `_reallocate_animal_sales`(L205-243)把对应的 MILK/WOOL SELL 单按"实际库存能卖多少 + 边际收入 + 需求分数"重新在两个产品间分配,保证卖单跟真实产出的动物一致。

### 2.7 e774a:终局清仓(step 718,不是 719)
`FINAL_EXECUTABLE_STEP=718`(L19,MAX_STEPS-1=719 是硬上限,但清仓选在倒数第二步执行——推测最后一步 SELL 单未必被引擎处理,是一个值得我方引擎核实的边界细节)。`_terminal_orders`(L38-58):用 e750a 修正版的 `_project_shed` 投影出扣除本回合已有 SELL 单后的剩余 MILK/WOOL,按 `_revenue`(边际收入)降序追加 SELL 单,追加数量受剩余订单槽位(`MAX_MARKET_ORDERS - 已有单数`)限制(L71-73)。

### 2.8 e775a:单点"激活闲置牧场"(step 313,4步搬运,后被证明未命中)
- `ACTIVATION_STEP=313`,`TARGET_TILE=(5,3)`,`DELIVERY_STEPS=(314,315,316,317)`(L20-22)。
- 触发条件 `_activation_candidate`(L93-123)**全部**满足才动手:
  1. `(5,3)` 是空牧场(`kind=="PASTURE"` 且无 `animal` 键);
  2. `_spawn_geometry_matches`(L80-90):农夫+帮工总数恰好 8 个位置,且 `(4,4)/(5,4)/(4,5)/(5,5)` 四格各恰好 2 人站着,且 `hires_today==7`;
  3. 本回合动作里恰好 1 条 `BUY_ANIMAL` 数量=1 的单子;
  4. 恰好 3 条 `["HIRE"]` 单子;
  5. `money >= ANIMAL_COST[animal] + EXTRA_HIRE_COST(89) + 1000`(缓冲金)。
- 命中则:把那条 BUY_ANIMAL 的数量 1→2,追加一条 `["HIRE"]`(L133-139)。`EXTRA_HIRE_COST=89` 注释写"the registered fourth hire when hires_today==7"——按 `_fib` 序列(1,1,2,3,5,8,13,21,34,55,**89**)反推,89=fib(10),对应"本回合已排 3 条 HIRE(把 hires 从 7 顺序推到 10)之后,第 4 条追加 HIRE 恰好落在 hires=10 那一档"——这是**针对这一条磁带这一步的精确重算**,不是通用公式。
- 搬运脚本(L166-171):`314: (5,5)+空手→PICKUP`,`315: (5,5)+持有→NORTH`,`316: (5,4)+持有→NORTH`,`317: (5,3)+持有→PLACE`。任一步实际观测的位置/随身物品对不上,或帮工数量不是 11、或目标格已不空,立刻 `_cancel()`,状态置为已取消,之后的 DELIVERY_STEPS 直接放行父动作不再插手(L142-182,fail-closed)。

### 2.9 e776a:修正搬运几何(唯一被真正执行的版本)
`DELIVERY_STEPS=(314,315,316)`(比 e775a 少一步),期望表(L88-92):`314: (5,4)+空手→PICKUP`,`315: (5,4)+持有→NORTH`,`316: (5,3)+持有→PLACE`——即**新雇帮工的出生格被重新判定为 (5,4) 而非 (5,5)**,少了一次多余的 NORTH。模块 docstring 直接写"engine-exact delivery repair for E775's unexecuted pasture bundle"——**明确承认 e775a 那版搬运脚本从未真正执行成功**,e776a 只负责修这最后 3 步几何,买动物+多雇人的决策仍然完全继承自 e775a 的 `_activate`(e776a 自己在 ACTIVATION_STEP 只是读取父层诊断字典里的 `active`/`animal` 状态镜像到本层状态,L113-118,没有重新做判断)。

### 2.10 笔记本(队友)自报的校验数字([外部,纸面],未复现)
- 最近三次门槛:24-6、27-3、27-3 seed blocks 全过 Wilson + 符号检验。
- 九族绝对/总体审计:全过,最弱 seed 得分 .817,最差 10% CVaR = -$8,854,无灾难性失败。
- 冻结后对当前 top10(10 支队伍身份)配对诊断:136-14,两个座位都 .907,p10 为正,零引擎错误。
- 平均单次调用 0.492ms;继承的合约测试套件 63 项全过。
- config `server_environment_20260807.json`:`boardSize:10, startingMoney:3000, maxMarketOrdersPerTurn:10, turnsPerDay:24, shedCapacity:100, weedSpawnChance:0.005, townShopUnlockInterval:3, townShopSellInterval:4, townCenterSellInterval:24, farmHandCostMult:1`,`module_version:1.32.6`(evidence 部分,dataset `kaggle/kaggriculture-episodes-2026-08-07`,12 episodes checked,exact_replay_checks 用 2 局做过精确回放核验)。

---

## 3. 取长(可移植到我方非磁带 agent 的点)

对照我方已测弱点逐条给"可用素材 + 是否可迁移":

1. **莓类浇水/施肥覆盖 66% vs 95%**(production-night 覆盖率不足)→ 可借 `_weed_repair`(e749a L189-236)的模式:**执行前先核对目标格真实状态是否仍支持计划动作;若不支持,插入纠正动作,并把原计划动作缓存、限窗口(8步)重放,而不是直接丢弃**。这和我们当前"日计划一次性排定浇水/施肥目标"不同——可以在浇水/施肥派工前加一次"目标格活体校验",没对上就本小时改派 + 排队重试。**架构无关,可直接迁移。**

2. **走路 1.44 vs 0.98 moves/工作动作** → `cross` 仓储枢纽固定在棋盘正中 4 格(2.2)+ e775a/e776a 新帮工出生格与目标牧场仅隔 1-2 格(2.8/2.9)是**两条不同磁带都表现出的紧凑布局证据**,直接印证我方"对手牧场紧凑成块"的诊断。可行动项:检查我方牧场放置启发式是否优先选"仓储枢纽相邻格",把新动物的搬运距离压到 1-3 格量级。**布局原则可迁移,不需要复用他们的代码或棋盘坐标。**

3. **牛/奶偏少 + 产品结构与对手撞车(互相砸价)** → `_pressure` 需求信号(2.6)是本次阅读里**最值得迁移的独立机制**:用"已解锁商店类型计数 + 当前市场价格相对基准价的比值"合成一个实时压力分数,决定新一批动物买 COW 还是 SHEEP,而不是用静态的按店铺 cap 表。可类比扩展到我们的莓/瓜/麦品类:把"店铺计数 + 实时价格比值"做成一个通用压力项,喂进现有估值拍卖的 `$value` 项里(不需要新增 if 分支,符合我方 doctrine 10b "派工层只准以估值参数进入")。

4. **d21-29 后期资金差 10-30k** → 两处思路:
   - `e774a` 终局清仓(2.7):终局前按"净现有 SELL 单后的剩余库存 × 边际收入降序"补齐卖单,直到订单槽位用完——检查我方终局清算层是否也做了"扣除已排单"的净额计算,避免遗留库存变成死值。
   - `e775a/e776a` 的"闲置牧场再激活"思路(不是代码,是**思想**):游戏中段扫描"已建但空着的牧场位",若现金余量(含缓冲)允许,追加一次动物+雇工投入。可重新推导成一条通用规则(不绑定 step313 这个具体日子),定期(比如每天一次)扫描空牧场位并按现金余量决定是否填充。

5. **产品结构撞车** → 除第3点的压力信号外,`_contested_value` 边际价值排序(2.3)提供了另一个小工具:同一小时要卖的多种商品若受订单槽位数限制,按"现在卖 vs 推迟卖"的边际差值降序取舍,而不是固定顺序或按商品字母序,可作为我方"hourly sell-all"层槽位吃紧时的排序细节升级(先确认我们的卖单是否真的会撞到槽位上限,若从不撞、此项收益为零)。

6. **无在线前瞻** → 这整个系列**完全不做前瞻/树搜索/对手建模**,连"读对手身份/回放/种子"都被显式禁止(e775a L37-39)。它的强度完全来自"一份被验证过对手无关的固定高质量脚本 + 只对可行性做修补"。这提示:**对手的强度未必来自搜索**,我方"无在线前瞻"这条弱点在这个对手身上可能不构成相对劣势——但这不解决我们自己"要不要加前瞻"的问题,只是提醒"加前瞻"不是唯一能打过这类对手的路。

---

## 4. 不学(磁带特定/克隆特定,或与我方已证实优势冲突)

- **整体架构本身**:base85+zlib 编码的他人真实回放动作表,按 step 原样回放 + 仅对"引擎会拒绝/浪费"的地方打补丁——这正是我方 doctrine 明令的"嫁接"(他人磁带只可选择、永不修改,已有六次失败先例)。这套系统的"决策智能"绝大部分来自被克隆的磁带本身而非代码里的规则,**不应该照搬这种"读别人回放 + 猴子补丁"的整体做法**,只能理解后用我们自己的观测/规则重新实现其中的子机制(doctrine 允许的例外)。
- **e775a/e776a 的激活几何**(2.8/2.9):`ACTIVATION_STEP=313` 这个具体日子、`hires_today==7`、8 个单位精确站在 4×2 格上——这是**这一条磁带这一次运行轨迹的一次性巧合快照**,不是通用规则。我方雇工节奏/牧场数不同,这组精确坐标和整数条件永远不会命中;唯一可迁移的是"扫描闲置资产再投入"的**思想**(已写进第3.4条),代码本身不可移植,且 e775a 自己这版甚至从未真正执行过(被 e776a 承认"unexecuted"),说明连原作者都没能让这类"精确坐标脚本"稳定命中——反面教材,提醒不要在我方规则里硬编码具体 step/具体坐标的一次性条件。
- **PARAMS 价格曲线表**(2.1):标注"engine 1.32.7"当作真值引用,但这是对方逆向重建的结果,并非官方文档;按 doctrine 证据三级制,复制这张表之前必须先在我方 harness 上独立复现价格曲线,不能直接当真值嫁接进我方定价逻辑。
- **72/86 分叉点断言**(2.5):两条不同队伍磁带在开局高度一致,是有意思的元情报,但**不要直接照抄这段开局动作序列**——那仍然是克隆行为;如果想用这个信号,应该是"去分析为什么会收敛到这个开局分配顺序",自己重新推导。
- **笔记本自报的胜率/校验数字**(2.10):24-6/27-3/136-14/.907 等全部是对方自证,按 doctrine 属于 [外部,纸面] 级,只能当"这是个现役强对手,值得放进对手池"的信号,不能当作我方候选好坏的判据,也不能直接写入我方 FOUNDATION。
- 与我方已证实优势(更高成交价、瓜类二波、鹅蛋收入、前11天现金领先)没有直接冲突点——这套系统没有做主动价格博弈/时序错峰(它只按磁带原有节奏走,唯一的"动态"决策是牛羊标签和终局清仓),所以我方这几项优势的机制假设不受这份代码挑战,不需要因此修改。

---

## 5. 可测假设(≤6)

1. **H1 动物需求压力信号**:仿 `_pressure` 公式(店铺解锁计数 + 实时价格/基准价),为新一批动物(以及可扩展到莓/瓜/麦品类)购买决策加一个"需求压力"估值项,替代/叠加当前纯店铺感知 herd cap。预期方向:配对钱差转正、双方均钱同步抬升(减少互相砸价)、牛/奶产出上升。测法:配对种子竞技场,特征开/关两版对同一对手池(现任冠军+磁带池)跑 ≥3 seed blocks,报配对钱差/局 + 双方均钱(doctrine §11a/11b 口径)。

2. **H2 牧场紧邻仓储枢纽放置**:把动物放置启发式改为优先选择"仓储/搬运枢纽相邻格"(不必是棋盘正中,是我方仓储实际所在格的相邻圈),而非当前的分散放置。预期方向:每工作动作移动步数从 1.44 降低,production-night 覆盖率间接提升(单位空出的时间用于浇水施肥)。测法:unit_trace 逐日移动步数统计,配对种子 ≥3 blocks,开/关对照。

3. **H3 浇水/施肥"核对-重排"守卫**:仿 `_weed_repair`,在浇水/施肥派工前对目标格做一次活体状态核对,不匹配则本小时改派并把原任务放入限窗口(如8小时)重试队列,而非静默跳过。预期方向:production-night 覆盖率从 66% 向 95% 靠拢。测法:crop_trace 覆盖率百分比,配对种子 ≥3 blocks,开/关对照。

4. **H4 终局清仓净额化**:终局前对所有可售商品(不止当前已覆盖的)做"扣除本回合已排 SELL 单后的剩余库存 × 边际收入降序"补单,直到订单槽位用尽。预期方向:终局剩余仓储价值趋近于0,d21-29 资金差缩小。测法:终局仓储残值 + 最终资金差,配对种子 ≥3 blocks,开/关对照。

5. **H5 SELL 槽位边际价值排序**(条件性,先做前置诊断):先检查我方 hourly sell-all 层是否曾经真的撞到订单槽位上限;若撞过,再引入"现在卖 vs 推迟卖"边际差值排序决定槽位分配优先级。预期方向:仅在槽位吃紧的小时里有增量收益,否则本假设作废。测法:先用诊断仪器统计槽位占用峰值分布(无需对照实验),命中率>0再进入配对种子 A/B。

6. **H6(存疑,需重新推导而非移植)闲置牧场periodic扫描**:每天固定时点扫描"已建但空着的牧场位",现金余量(含安全缓冲)允许时派工填充(动物+雇工),不绑定任何具体 step/具体坐标,规则完全用我方自己的状态量重新推导实现。预期方向:牛/奶数量、后期资金差同时改善。测法:配对种子 ≥3 blocks,开/关对照,报双方均钱 + 胜率;因为这一条最接近"移植对方行为模式",测试前需在 review 里明确写"独立重新实现,未参考对方代码字面逻辑",避免落入嫁接定律的灰色地带。

---

## 6. 覆盖率

| 文件 | 行数 | 已读 | 备注 |
|---|---|---|---|
| dev/ik/main.py | 10 | 10/10 (100%) | 全读 |
| dev/ik/e776_pkg/entry.py | 18 | 18/18 (100%) | 全读 |
| dev/ik/agents/e749a_niklita_consensus_network.py | 503 | 503/503 (100%) | 全读 |
| dev/ik/agents/e750a_place_funding_repair.py | 123 | 123/123 (100%) | 全读 |
| dev/ik/agents/e766a_universal_kenjo_medoid.py | 120 | 120/120 (100%) | 全读 |
| dev/ik/agents/e773a_demand_aligned_pasture_network.py | 287 | 287/287 (100%) | 全读 |
| dev/ik/agents/e774a_terminal_animal_frontier.py | 101 | 101/101 (100%) | 全读 |
| dev/ik/agents/e775a_latent_pasture_activation.py | 210 | 210/210 (100%) | 全读 |
| dev/ik/agents/e776a_engine_exact_latent_pasture.py | 135 | 135/135 (100%) | 全读 |
| dev/ik/artifacts/e706_top10_tapes/episode_101408728_seat1.py | 19 | 头尾结构(docstring/PROVENANCE/decode逻辑/agent()),payload字符串未解码 | **弃读线:任务明确指示"skim,不解码 blob"**,已确认其结构 = base85 decode → zlib decompress → json.loads → `TRACE_ACTIONS`,不逐字节读取压缩前内容 |
| dev/ik/artifacts/e751_current_top10_tapes/episode_102192548_seat1.py | 19 | 同上 | 同上,弃读线相同 |
| dev/ik/configs/server_environment_20260807.json | 21 | 21/21 (100%) | 全读 |
| 队友笔记本 ipynb | 4 cells(2 md + 2 code) | md cell 0-1 全读(100%的要求范围) | **弃读线:任务明确指示"仅 markdown cell",2 个 code cell(压缩包 blob + 解码器)按指示不读**,已通过 PowerShell `ConvertFrom-Json` 确认全笔记本只有 4 个 cell、其中 2 个是 markdown,没有遗漏未识别的 markdown cell |

无静默弃读项:两处磁带 payload 与两处笔记本 code cell 的跳过均为任务书明确指示的范围外内容,已在上表逐一列出,不存在未声明的跳过。
