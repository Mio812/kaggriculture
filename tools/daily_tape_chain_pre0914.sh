#!/bin/bash
# 录带线日更链(⛔ 本链不提交任何东西):日包 → 收带 → 两级排名 → 族内路由表 → 打包 → 官方精检 → 竞技场(锚点 = 天梯真分)→ 报候选。
# 前置:tools/daily_top.py(09:20 定时)已把当日日包解到 /mnt/d/kaggle/data/daily/。用法: bash tools/daily_tape_chain.sh [YYYY-MM-DD]
# 配方(0910 定):成员分 = 族矩阵(137 池 × 4 种子, 2b 增量), 取前 80 + 基带强制入表 = 配方 B;提交版 sub_vT4_feel80(56121978)是配方 A(两级排名混合分, 无 SCORES 即可复现 80/80)。
# 一级排名小池冻结在 index/ref_pool_small.json(池矩阵前 40), 一级成绩缓存 index/rank_cache_s1.json;池目录一旦重建, 2b 会拒绝增量 ⇒ 须整表重算 tape_matrix_fam32a8.json。
set -u
PY=/home/mio/lz/bin/python
ROOT=/mnt/d/kaggle/kaggriculture
IDX=/mnt/d/kaggle/data/index
AN=/mnt/d/kaggle/data/analysis
DAY=${1:-$(date -u +%F)}
LOG=$IDX/tape_chain_$DAY.log
cd $ROOT
{
echo "==== 录带线日更 $DAY  $(date -u '+%F %T UTC')"
echo "[1/7] 收带(增量, 双方 >=2700 的局, 两席)"
THRESH=2700 NPROC=8 $PY intent/tape_harvest.py 2>&1 | tail -2
echo "[2/7] 全量两级排名"
POOL_N=40 K1=2 K2=4 TOP1=200 $PY intent/tape_rank_all.py 2>&1 | grep -v "screen size" | tail -48 | head -30
BASE=$AN/tapes_all/106265997_s1.json
echo "[2b/7] 族矩阵增量(新成员 vs 全池 137 × 4 种子;池列一变即拒绝增量)"
K=4 $PY intent/fam_matrix_update.py $BASE $IDX/tape_matrix_fam32a8.json 2>&1 | grep -v "screen size" | tail -11
echo "[3/7] 族内路由表(基 = feel the agi 106265997_s1, 强制入表;分 = 族矩阵;换基须人工决定)"
SCORES=$IDX/tape_matrix_fam32a8.json $PY intent/build_router.py $BASE $IDX/router_daily_$DAY.json 80 2>&1 | head -2
echo "[4/7] 打包 + 官方精检"
KAG_ROOT=$ROOT $PY tools/pack_router.py $IDX/router_daily_$DAY.json $ROOT/sub_vT4_daily_$DAY.py vT4_daily_$DAY 2>&1 | tail -1
cp $ROOT/sub_vT4_daily_$DAY.py /home/mio/kaggriculture/dev/vT4_daily_$DAY.py
$PY tools/precheck.py vT4_daily_$DAY.py 2>&1 | grep -E "冒烟|异常|确定性|边界"
echo "[5/7] 候选 vs 录带池(4 种子)"
K=4 $PY intent/agent_vs_pool.py "/home/mio/kaggriculture/dev/vT4_daily_$DAY.py||" "/home/mio/kaggriculture/dev/vT4_feel80.py||" 2>&1 | tail -3
echo "[6/7] 竞技场(锚点 + 候选, 增量缓存)"
ARENA_K=8 $PY intent/arena.py vF1_r5.py tt_pub.py vN22c.py vN12q.py vN22a.py vN14a.py vN12t.py vN12o.py vN42a.py vNB7_sub.py vN12n.py vT4_feel80.py vT4_feelB80.py vT6_feelB_c120.py vT4_daily_$DAY.py vT1_prashant.py vT1_feelagi.py vT1_zhongyi.py 2>&1 | tail -25
echo "[7/7] 天梯读数(1 次 ListEpisodes)"
for S in 56221560 56214157; do $PY tools/ladder_readout.py $S 0 2>&1 | head -8; done
echo "[7b] 活对手池:我方天梯对局 ≤8 局/日 + 强提交 56122747(Prashant, 2000+ 段)的对局 ≤10 局/日(两席都抽带;回放日预算 ≤20)"
$PY tools/fetch_new_eps.py 56221560 6 2>&1 | grep -v "screen size" | tail -3
$PY tools/fetch_new_eps.py 56214157 2 2>&1 | grep -v "screen size" | tail -3
$PY tools/ladder_readout.py 56122747 0 2>&1 | grep -E "局数|1800-2400|2400-" | head -3
$PY tools/fetch_sub_eps.py 56122747 10 2>&1 | grep -v "screen size" | tail -2
echo "[7c] 同种子尺(mine + high 两池, 候选坐我方原席位, 原局种子 + 4 新种子)"
POOL_DIRS=ladder_opp_tapes_mine,ladder_opp_tapes_high NSEED=4 NPROC=8 $PY intent/ladder_ruler.py "/home/mio/kaggriculture/dev/vT4_feel80.py||" "/home/mio/kaggriculture/dev/vT4_feelB80.py||" "/home/mio/kaggriculture/dev/vT6_feelB_c120.py||" "/home/mio/kaggriculture/dev/vT4_daily_$DAY.py||" "/home/mio/kaggriculture/dev/vT1_prashant.py||" "/home/mio/kaggriculture/dev/tt_pub.py||" 2>&1 | grep -v "screen size" | head -18
echo "[8/8] 录带路线表日更(收候选 → 逐店序验证 → 新表 → 打包候选 + precheck + 池尺;⛔ 不提交)"
bash tools/daily_tape_table.sh $DAY 2>&1 | tail -12
echo "==== 完成 $(date -u '+%F %T UTC');⛔ 本链不提交(提交决定权在 USER)"
} > $LOG 2>&1
grep -v "screen size" $LOG | tail -60
