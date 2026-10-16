# ANALYSIS_PIPELINE.md — 实际对局分析流水线(0903 立,USER:「创造一个完整的分析流程机制」)

> 目的:把「根据实际对局找错误、找突破点」变成固定机制,不靠人读、不靠印象归因(PTCG 教训:读不全找不到真突破点)。
> 铁律:① 仪器读全,覆盖率必须写 X/Y;② 差距与原因分开——汇总只写差距+出处,原因进假设登记簿;③ 假设必须在固定店配对尺子上复现出金额才升级为「突破点」;④ 提交由 USER 定。

## 一、数据链(每日自动,不提交)
| 步 | 工具 | 输入 | 输出 | 预算 |
|---|---|---|---|---|
| 1 采集 | `tools/ladder_readout.py SUB MAXDL` | 提交 id | `data/ladder_SUB/rows.json`(ep/时间/双方钱与分/对手 sub)+ 回放 json + `reports/ladder_SUB_MMDD.md` | ListEpisodes 1 次/提交,回放 ≤15/日 |
| 2 重放 | `tools/replay_exact.py 回放 --json data/analysis/SUB` | 回放 json | 逐位重放(偏移 +1,4/4 一致)→ telemetry(卖件/收入/支出/夜丢/死单/拒买)· 差分成交按品与按 4 天段 · 动作/走步/空转 · 麦收割均件 · 动物未喂/未照料/顶格 · 逐日钱 | 本地 |
| 3 逐日 | `tools/ladder_autopsy.py 回放` | 回放 json | 逐日双席表:钱/工/牛羊鹅/莓麦瓜/地/卖单(上界)/浇照收 | 本地 |
| 4 磁带 | `tools/ladder_to_tapes.py SUB` | 回放 + rows | 输局或对手 ≥1000 分的对手动作流 → `dev/oppLAD_*.py`,`opp_live/pool_ladder.json`(供配对尺子 PG_OPPS) | 本地 |
| 5 汇总 | `tools/ladder_aggregate.py SUB` | 2 的 json + rows | `data/analysis/SUB/aggregate_YYYYMMDD.md/.json`:覆盖率、按对手分段 W-L/钱、「对−我」按品类/4 天段/动作/动物/夜丢/走步(均值·超阈值局数·出处)、输局子集、≥1000 分子集、**重复差距 Top 8** | 本地 |
| 6 登记 | `tools/verify_hypothesis.py --add NAME '{knob:v}' "出处"` | Top 8 | `data/analysis/hypotheses.json`(untested) | — |
| 7 验证 | `tools/verify_hypothesis.py NAME '{knob:v}' [--base prior_X.json]` | 假设 | 固定店配对尺子(PG_FIXED=1,48 种子 × 强磁带 × 双席)→ accepted / rejected / null 写回登记簿 | 本地 ~1 分钟/条 |
| 8 决策 | 人 | accepted 集合 | 合成新 prior(`data/census/prior_vN12x.json`)→ 再验合成 → precheck → 候选进 `submit/`;RUNS.md 记账 | USER 决定提交 |
一键:`bash tools/ladder_pipeline.sh SUB [MAXDL]`(步 1-6)。定时任务 kaggri-ladder-readout-vn10c 09:00 跑它。

## 二、尺子(判定只认这两把)
- **固定店配对尺子** `paired_gauntlet.py`(PG_FIXED=1):kagsim `set_fixed_shops(True)` 让同 seed 的店与动作无关;SE 按种子(0.15-0.5k);<2 SE 写「无差异」。对手集 = 强磁带(kenjo/iulian)+ `pool_ladder.json`(实际输给的人)。
- **耦合店配对尺子**(PG_FIXED 不设):只用于确认不倒退,分辨不出 <5k(坑 62)。
- 天梯读数 = 终局法官;本地数字只能预测方向。

## 三、洞的分类(汇总里差距落到哪一类,决定假设怎么写)
1. **计划层**(买什么/多少/何时):畜种与数量、莓瓜麦规模与起止日、地、雇工;旋钮在 `_P`。
2. **卖出层**:节拍(已证 hourly 最优)、储备、夜间清仓。
3. **派工估值层**(`_V` 与派工规则):浇/喂/照/收/收获/施肥/取放的估值与拍卖形式(每步价值)。
4. **结构层**(单旋钮够不到):格·天链(莓早种→早到期→转麦)、肥用量、日产超仓容、走步;需要新机制 + 新旋钮。
5. **市场互动**(对手行为依赖):倾销时机、价格恢复;要用实际对手磁带测。

## 四、汇报格式(每次)
- 覆盖率 X/Y;W-L 与钱按对手分段;Top 8 差距(差距·局数·出处);假设登记簿状态表(untested/tested/accepted/rejected/null);候选与 md5;⛔不写没有尺子数字的结论。

## 五、已知假设(0903 登记)
见 `data/analysis/hypotheses.json`(`verify_hypothesis.py --list`)。
