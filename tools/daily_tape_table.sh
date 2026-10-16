#!/bin/bash
# 每日「d6 人群胜率表 + 语料续带库」候选流水线(0915 起, ⛔ 不提交):
#   日包(tools/daily_top.py 09:20 已跑)+ 收带 → 语料表刷新 → 64 路线对 ≥2600 人群整带的整局胜率表(前两家店分组)→ routes_tetsutani_v<DAY>.json
#   → 打包(v表 + 语料续带库 CORPUS_LIB_FILE, 默认 0915 质量筛版)+ precheck + 同种子池尺(对照 = 现役 t5c 配置)。
#   用法: bash tools/daily_tape_table.sh [YYYY-MM-DD]
set -u
export FIX_SHOPS=1   # 0914: 录带尺强制原局店序
PY=/home/mio/lz/bin/python
ROOT=/mnt/d/kaggle/kaggriculture
IDX=/mnt/d/kaggle/data/index
DAY=${1:-$(date -u +%F)}
LOG=$IDX/tape_table_$DAY.log
CORPUS_LIB_FILE=${CORPUS_LIB_FILE:-/mnt/d/kaggle/data/index/corpus_lib_0915b.json}   # 与 t5c 一致(质量筛版 0915q 中性)
REF=${REF_PKG:-/home/mio/kaggriculture/dev/sub_vT7t5c_tet.py}
cd $ROOT
{
echo "==== 人群表日更 $DAY  $(date -u '+%F %T UTC')"
echo "[1/4] 语料表刷新(全部整带: 席位/种子/店序/产量)"
$PY intent/corpus_table.py 2>&1 | tail -1
echo "[2/4] d6 人群胜率表(64 路线 × 人群整带各自原局语境, 前两家店分组, 目标 = 胜率)"
ROUTES_FILE=$IDX/routes_tetsutani_v4b.json NPROC=8 POPCAND=0 $PY intent/d6_table.py 2>&1 | tail -3   # POPCAND=0: 只用 64 路线(人群带当候选 v2/v3 在尺子上无增益或为负, RUNS 0915)
$PY - <<PYEOF
import json
V = json.load(open('$IDX/routes_tetsutani_v4b.json')); D = json.load(open('$IDX/d6_table_0915.json'))
V['table_v4'] = dict(V.get('table_v4') or V.get('table') or {}); V['table'] = {k: v[0] for k, v in D['best'].items()}; V['table_top5'] = D['best']
V['table_src'] = 'd6_table $DAY: 92 routes (64 + 28 V43/yhay81-0913) x population tapes (>=2600, own seed/shops/seat), win-rate'
json.dump(V, open('$IDX/routes_tetsutani_v$DAY.json', 'w')); print('routes_tetsutani_v$DAY.json: table', len(V['table']))
PYEOF
echo "[3/4] 打包候选 + precheck(不提交)"
$PY tools/pack_vt7.py $IDX/routes_tetsutani_v$DAY.json $ROOT/sub_vT7_daily_$DAY.py SELL_LEAD=1 SELL_FIRST=1 LEAD_N=8 LEAD_XDRAIN=1 TOM_MIN_PF=3 DEAD_STOCK=1 TOMBLOCK=1 TB_MIN_PF=2 TB_MIN_DEF=0 SAT=1 SAT_CROPS=TOMATO OPEN=${VT7_OPEN:-shiji} CASH_GUARD=1 ENGINE=1 J1=0 J1C=1 CORPUS_LIB=$CORPUS_LIB_FILE 2>&1 | tail -1
cp $ROOT/sub_vT7_daily_$DAY.py /home/mio/kaggriculture/dev/sub_vT7_daily_$DAY.py
$PY tools/precheck.py /home/mio/kaggriculture/dev/sub_vT7_daily_$DAY.py 2>&1 | grep -E "冒烟|异常|确定性|边界"
echo "[4/4] 池尺(mine + high, 4 新种子):日更候选 vs 参照 $REF"
POOL_DIRS=ladder_opp_tapes_mine,ladder_opp_tapes_high NSEED=4 NPROC=8 $PY intent/ladder_ruler.py /home/mio/kaggriculture/dev/sub_vT7_daily_$DAY.py $REF 2>&1 | grep -v "screen size" | head -6
echo "==== 完成 $(date -u '+%F %T UTC');⛔ 本链不提交(提交决定权在 USER)"
} > $LOG 2>&1
grep -v "screen size" $LOG | tail -40
