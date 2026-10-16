#!/bin/bash
# 每日「按店序选最强血统变体」流水线(0914 起, ⛔ 不提交):
#   日包(tools/daily_top.py 09:20 已跑)+ 活对手池 → 血统整局录带候选 → 引擎镜像逐店序验证 → 新表 routes_tetsutani_v<DAY>.json → 打包候选 + precheck + 池尺
#   用法: bash tools/daily_tape_table.sh [YYYY-MM-DD]
set -u
export FIX_SHOPS=1   # 0914: 录带尺强制原局店序
PY=/home/mio/lz/bin/python
ROOT=/mnt/d/kaggle/kaggriculture
IDX=/mnt/d/kaggle/data/index
DAY=${1:-$(date -u +%F)}
LOG=$IDX/tape_table_$DAY.log
cd $ROOT
{
echo "==== 录带路线表日更 $DAY  $(date -u '+%F %T UTC')"
echo "[1/4] 收候选(活对手池 + 精英池, 血统前缀 ≥140/143, 店序缺则从日包回放取)"
$PY intent/build_tape_routes.py 2>&1 | head -3
echo "[2/4] 逐店序镜像验证(vs 现役表 vT7d 配置, 6 种子 × 两席, 胜 ≥9/12 且均差 >0 才改选)"
K=6 NPROC=8 $PY intent/validate_tape_routes.py 2>&1 | grep -E "候选|改选|\*" | tail -45
cp $IDX/routes_tetsutani_v2.json $IDX/routes_tetsutani_v$DAY.json
echo "[3/4] 打包候选 + precheck(不提交)"
$PY intent/route_state_keys.py $IDX/routes_tetsutani_v$DAY.json $IDX/routes_tetsutani_v$DAY.json 2>&1 | tail -1
$PY tools/pack_vt7.py $IDX/routes_tetsutani_v$DAY.json $ROOT/sub_vT7_daily_$DAY.py SELL_LEAD=1 SELL_FIRST=1 LEAD_N=8 LEAD_XDRAIN=1 TOM_MIN_PF=3 DEAD_STOCK=1 TOMBLOCK=1 TB_MIN_PF=2 TB_MIN_DEF=0 SAT=1 SAT_CROPS=TOMATO OPEN=${VT7_OPEN:-shiji} CASH_GUARD=1 ENGINE=1 J1=1 J1_K=3 J1_S=3 J1C=1 2>&1 | tail -1
cp $ROOT/sub_vT7_daily_$DAY.py /home/mio/kaggriculture/dev/sub_vT7_daily_$DAY.py
$PY tools/precheck.py /home/mio/kaggriculture/dev/sub_vT7_daily_$DAY.py 2>&1 | grep -E "冒烟|异常|确定性|边界"
echo "[4/4] 池尺(mine + high, 4 新种子):日更候选 vs 现役 vT7i"
POOL_DIRS=ladder_opp_tapes_mine,ladder_opp_tapes_high NSEED=4 NPROC=8 $PY intent/ladder_ruler.py /home/mio/kaggriculture/dev/sub_vT7_daily_$DAY.py /home/mio/kaggriculture/dev/sub_vT7i_tet.py 2>&1 | grep -v "screen size" | head -6
echo "==== 完成 $(date -u '+%F %T UTC');⛔ 本链不提交(提交决定权在 USER)"
} > $LOG 2>&1
grep -v "screen size" $LOG | tail -40
