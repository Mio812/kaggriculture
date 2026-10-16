# Kaggriculture(Kaggle 2026)— 队伍 Z-A 的 agent 开发全记录

Kaggle 模拟赛 [Kaggriculture](https://www.kaggle.com/competitions/kaggriculture):两名玩家在共享市场里经营农场,720 步(30 天)后比现金。
本仓库是 2026-08 底到 09-30 截止期间的代码、实验台账和知识文档快照。数据和回放不在库内,见文末。

## 先读这几份
| 文件 | 内容 |
|---|---|
| `ENGINE_RULES.md` | 引擎规则全表(逐行整理自 bit-exact C++ 引擎;作物 / 畜 / 市场 / 夜间结算 / RNG) |
| `FOUNDATION.md` | 机制知识库(每条带证据级别:纸面 → 本机复现 → 落地) |
| `TOP_RULES_0929.md` | 高分选手「局面 → 决策」规则 v1:产出跟需求走、现金不闲置、工时饱和、施肥;我方底盘与顶端的差距量化 |
| `RUNS.md` | 实验台账(约 1 MB,按日期):每个版本的改动、预注册判据、本地 / 天梯读数、判决 |
| `SOURCES.md` | 信息源分母表(公开笔记本 / 讨论区 / 日包的读取与弃读记录) |
| `STRATEGY.md` · `ARCH_0914.md` · `SYNTHESIS_0917.md` | 策略与架构演进 |

## 目录
| 路径 | 内容 |
|---|---|
| `dev_variants/` | 最终提交包:`sub_vT7h50_tet.py`(md5 962936a1,在役)、`sub_vT7h49_tet.py`(b203f5b2)、`sub_vT7h47_tet.py`。其余约 50 个变体不收,由 `tools/patch_*.py` 逐层生成 |
| `tools/` | 打包补丁(`patch_*.py`)、提交前四层自检(`precheck.py`)、每日链(`daily_chain_0921.sh`)、kernel 监视与安全提取(`kernel_watch.py`、`extract_nb_safe.py`、`html_to_ipynb.py`)、天梯读数 |
| `intent/` | 分析仪器:真负局回归(`loss_regression.py`)、录带池对打(`record_live_pool.py`)、对局解剖(`game_autopsy.py`)、规则提炼(`rule_extract.py`、`rule_tables.py`、`demand_follow.py`)、布局与工时(`layout_labor.py`)等 |
| `*_lab/` · `plansearch/` · `vlab/` | 各条实验车道(规划器、MPC、吞吐、开局、价值模型等)的代码和小体积结果 |
| `intel_notes/` | 公开笔记本与讨论区的提取笔记 |
| `wsl/` | WSL 侧(`/home/mio/kaggriculture`)的代码快照:`tools/`、`intel/`、`dev/`(我方手写 agent 与脚本,≤ 300 KB)、`dev/ext/`(88 个公开笔记本 agent 的本地提取件)、`kaggriculture-cppsim/`(本地改动补丁) |

## 模拟器
本地评测用 [destbreso/kaggriculture-cppsim](https://github.com/destbreso/kaggriculture-cppsim)(bit-exact 复刻官方引擎 1.32.7)。
我方在其 `d9f5cad` 之上加了 `set_shop_schedule`(固定店序)与按方遥测接口,补丁在 `wsl/kaggriculture-cppsim/local_changes.patch`。

## 不在库内
- 数据:天梯回放、官方日包(每天约 20 GB)、parquet 归档、录带池、语料库、book 表(原在 `D:\kaggle\data`)。
- 模型与二进制:`*.pkl`、`*.pt`、`*.so`、编译产物;参数搜索自动生成的候选(`_es*`、`dyn_dyn*`)。
- 1 MB 以上的数据件、5 MB 以上的生成件(清单在 `.gitignore` 末尾)。
- 密钥:API 令牌一律从 `~/.kaggle/access_token` 读取,库内不含令牌。

## 第三方代码
`wsl/dev/ext/` 是从 Kaggle 公开笔记本提取的 agent(多为 Apache-2.0,原许可声明保留在各文件头部),仅用于本地对打评测。
我方底盘基于公开的 tetsutani Step1009(Apache-2.0)。
