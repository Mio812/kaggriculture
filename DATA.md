# DATA.md — 数据资产注册表(单一事实源;USER 0909:「整理data,确保无遗漏和错误知识注入」)
> 注入闸:任何数据进入训练/FOUNDATION/大竞技场之前,必须在本表有登记行(来源+日期闸+验证态)。
> 账实核对与席位抽查随每日链跑;引擎变更(P1 警报)时全表回放类资产标「待重验」。

## 一、回放/对局数据
| 资产 | 位置 | 规模 | 来源/闸 | 验证态(0909) |
|---|---|---|---|---|
| 金池 | D:\kaggle\data\gold_pool | 739 局 22G + manifest | daily_pool 五闸(≥8/28,双方r≥1600,席r≥2000标带,无坠机,720步) | **账实 739/739 全对,0 补丁前混入** |
| ep0830 存档 | D:\kaggle\data\ep0830(WSL 软链) | 664 局 21G + manifest(min_score) | 0830 抓取,补丁后 | 金区筛选用 min_score;已产 rian/kenjo 带 |
| 活体对手池 | D:\kaggle\data\opp_live + dev/oppLIVE_* | 17 回放 / 16 带 | 我方天梯对局对面席位,每日刷新 | 账实符;**弱化副本警示**(反应式对手录像) |
| 实时金区 | D:\kaggle\data\live_gold | 11 回放 297M | live_gold.py(榜前8队现役) | ocean s2628 席位 50/50 验真 |
| 八月 parquet | WSL ep0901/replays_2026-08.parquet | 67,194 局 8.7G | georgymamarin 数据集(采样,id≤104.4M) | 水位勘误已记(不按id排序) |
| 索引 | ep0901/episodes.csv + teams.csv | 74,699 行 | 同上,**与我方 ep0830 不相交**(别家采样) | 已知口径 |

## 二、磁带/agent 资产(dev/ 已隔离:现役 68,attic 112)
| 类 | 成员 | 验证态 |
|---|---|---|
| 大竞技场 roster(21) | v48/pub_v20/21/27/2900 + 巅峰带8 + oppLIVE6 + 地板2 | **三主力带席位标注抽查全真**(iulian/kenjo 20/20,ocean 真源 ep103770375 50/50);⚠️建带的 rewards 匹配在平局会错标(现无平局源;新建必查) |
| 底座线 | vN1/vN6/vN7/vP0 | vP0 零旋钮=vN7 复刻已验 |
| 加冕链参照 | v13a/v15/v19/v20/v25a/v28 | RUNS.md 台账在案 |
| attic(112) | 全部被否决/中间实验(vT*/vN2-5/vR1/vIM2-5/vLIVE/vP_/make_*...) | ⛔不得入 roster/训练;判决见 memory 否决档 |

## 三、知识资产(注入闸=证据三级制)
| 资产 | 守门 |
|---|---|
| FOUNDATION.md | 每条带 [引擎L/实测/回放/外部] 标签;**7 探针行为背书**(mechanics_probe 每日跑);外部战报数字=[外部]级仅排队 |
| ARCHITECTURE.md / RUNS.md / kaggri-doctrine skill | 宪法/台账/规程;修宪需实测证据+USER 批 |
| clone_stream.json | 克隆 bot 市场流(kenjo 带提取);对手模型输入 |
| mechanics_baseline.json | 引擎指纹基线(1.32.7 / c10720bcc8fe);**变更=最高警报,全回放资产标待重验** |
| intel0902(15 notebooks) | 原始情报;结论经子代理深读+守门定级后才入 FOUNDATION |

## 四、已知污染风险与对策(0909 勘定)
1. 反应式对手录像=弱化副本 ⇒ 池内 T1 用活体公开件,录像仅 T2/T3,评估以天梯为终审
2. 磁带新鲜度半衰期 ~2 天 ⇒ 每日链刷新,候选按日期优先
3. rewards 平局错标席位 ⇒ 建带脚本遇 |r0-r1|<1 必须人工核
4. 引擎平衡补丁 ⇒ P1 指纹警报;kagsim/价格表/FOUNDATION 联动重验
5. episodes.csv 采样偏差(别家池) ⇒ 只作源内排序,不当全量普查

## 五之二、金池筛选资产(0904)
- `gold_pool/gold_filtered.csv`:tools_win/gold_filter.py 八闸产物(G1 日期≥08-28 · G2 双方≥1600 · G3 本席≥2200 · G4 对手 bank≥30k · G5 本席≤200k · G6 DONE · G7 非平局 · G8 引擎指纹=现行 601fe85a);632 席。
- `gold_pool/gold_library_candidates.csv`:按(shop1|shop2)前缀,稳定席(队≥5 席或≥2300)中(赢,钱)最优 3 席;64 前缀 191 席;条件路线库的源。
- 刷新:live_gold.py 拉最新局 → 重跑 gold_filter.py;引擎指纹变化 = 全部资产标待重验。
