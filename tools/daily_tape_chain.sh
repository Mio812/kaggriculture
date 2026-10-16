#!/bin/bash
# 录带线日更链(⛔ 本链不提交任何东西):日包 → 收带 → 两级排名 → 族内路由表 → 打包 → 官方精检 → 竞技场(锚点 = 天梯真分)→ 报候选。
# 前置:tools/daily_top.py(09:20 定时)已把当日日包解到 /mnt/d/kaggle/data/daily/。用法: bash tools/daily_tape_chain.sh [YYYY-MM-DD]
# 配方(0910 定):成员分 = 族矩阵(137 池 × 4 种子, 2b 增量), 取前 80 + 基带强制入表 = 配方 B;提交版 sub_vT4_feel80(56121978)是配方 A(两级排名混合分, 无 SCORES 即可复现 80/80)。
# 一级排名小池冻结在 index/ref_pool_small.json(池矩阵前 40), 一级成绩缓存 index/rank_cache_s1.json;池目录一旦重建, 2b 会拒绝增量 ⇒ 须整表重算 tape_matrix_fam32a8.json。
set -u
export FIX_SHOPS=1   # 0914: 录带尺强制原局店序
PY=/home/mio/lz/bin/python
ROOT=/mnt/d/kaggle/kaggriculture
IDX=/mnt/d/kaggle/data/index
AN=/mnt/d/kaggle/data/analysis
DAY=${1:-$(date -u +%F)}
LOG=$IDX/tape_chain_$DAY.log
cd $ROOT
{
echo "==== 录带线日更 $DAY  $(date -u '+%F %T UTC')(0914 精简:vT4 路由器线已废, 只留 收带 / 天梯读数 / 活对手池 / 同种子尺 / 录带路线表)"
echo "[1/5] 收带(增量, 双方 >=2700 的局, 两席)"
THRESH=2700 NPROC=8 $PY intent/tape_harvest.py 2>&1 | tail -2
echo "[1b] 公开 kernel 换代监视(3 次 list;血统作者更新则自动拉取 ≤2 并与底座 diff, ⛔ 不提交)"
AUTO_PULL=1 PULL_CAP=2 timeout 600 $PY tools/kernel_watch.py 2>&1 | grep -v "screen size" | head -20
echo "[2/5] 天梯读数(1 次 ListEpisodes/提交)"
for S in 56344967 56323957; do $PY tools/ladder_readout.py $S 0 2>&1 | head -8; done
echo "[3/5] 活对手池:我方天梯对局的负局优先 ≤8 局/日(回放日预算 ≤20)"
$PY tools/fetch_lost_eps.py 56294472 4 2>&1 | grep -v "screen size" | tail -2
$PY tools/fetch_lost_eps.py 56292293 2 2>&1 | grep -v "screen size" | tail -2
$PY tools/fetch_new_eps.py 56294472 2 2>&1 | grep -v "screen size" | tail -3
echo "[4/5] 同种子尺(mine + high 两池, 现役两包坐我方原席位, 原局种子 + 4 新种子)"
POOL_DIRS=ladder_opp_tapes_mine,ladder_opp_tapes_high NSEED=4 NPROC=8 MAXTASKS=8 $PY intent/ladder_ruler.py /home/mio/kaggriculture/dev/sub_vT7h8_tet.py /home/mio/kaggriculture/dev/sub_vT7h7_tet.py 2>&1 | grep -v "screen size" | head -8
echo "[7c] 拉当日负局回放(0919, USER「这几天输的对局都应该进行补漏」; ≤10 局/提交, 计入 20/日预算)"
for S in 56344967 56323957; do $PY tools/fetch_lost_eps.py $S 6 2>&1 | tail -n 1; $PY tools/fetch_won_eps.py $S 4 2>&1 | tail -n 1; done   # 负 6 + 胜 4 / 票, 合计 20/日
echo "[7d] 真负局回归集(0919): 现役两包 flipped"
PKGS=/home/mio/kaggriculture/dev/sub_vT7h8_tet.py,/home/mio/kaggriculture/dev/sub_vT7h7_tet.py NPROC=8 $PY intent/loss_regression.py 2>&1 | grep -v probe | cut -c1-300
echo "[7e] 综合判据 v5(0919): 现役两包同局配对"
CAND=h8 BASE=h7 $PY intent/verdict.py 2>&1 | tail -n 14
echo "[5/5] 录带路线表日更(收候选 → 逐店序验证 → 新表 → 打包候选 + precheck + 池尺;⛔ 不提交)"
bash tools/daily_tape_table.sh $DAY 2>&1 | tail -14
echo "==== 完成 $(date -u '+%F %T UTC');⛔ 本链不提交(提交决定权在 USER)"
} > $LOG 2>&1
grep -v "screen size" $LOG | tail -60
