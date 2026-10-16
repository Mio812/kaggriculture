#!/bin/bash
# vT6 流水线(0910):状态索引 → 仿真补全 → 拼接带(T=144, 基 = feelB)→ 拼接闸(旧池 K=2 全量, 前 400 条 K=4)→ 路由表 N=80/200/400 → 打包精检 → 活尺/旧池。⛔ 不提交。
set -u
PY=/home/mio/lz/bin/python; ROOT=/mnt/d/kaggle/kaggriculture; IDX=/mnt/d/kaggle/data/index; AN=/mnt/d/kaggle/data/analysis
BASE=$AN/tapes_all/106301518_s0.json; TAG=${1:-feelB}
cd $ROOT
until grep -q "索引 .* 席位" $IDX/tape_states.log; do sleep 10; done
echo "[1] 状态索引就绪: $(tail -1 $IDX/tape_states.log | cut -c1-120)"
echo "[2] 仿真补全(回放已被滚动窗口剪掉的录带)"; NPROC=8 $PY intent/tape_states_sim.py 2>&1 | grep -v "screen size" | tail -2
echo "[3] 拼接带 T=144"; rm -rf $AN/splices_$TAG; T=144 $PY intent/make_splices.py $BASE $AN/splices_$TAG $AN/tapes_all $AN/ladder_opp_tapes_mine $AN/ladder_opp_tapes_high $AN/sub_56122747_tapes 2>&1 | tail -1
echo "[4] 拼接闸 K=2 全量"; OUT=$IDX/splice_${TAG}_k2.json K=2 $PY intent/tape_matrix.py $AN/splices_$TAG/*.json > $IDX/splice_${TAG}_k2.log 2>&1; grep -v "screen size" $IDX/splice_${TAG}_k2.log | sed -n "1p;3,8p" | cut -c1-100; tail -1 $IDX/splice_${TAG}_k2.log
$PY -c "
import json; M=json.load(open('$IDX/splice_${TAG}_k2.json')); top=[r['cand'] for r in M[:400]]; open('$IDX/splice_${TAG}_top400.txt','w').write(' '.join(top)); print('K2 rows', len(M), '-> top400 written')"
echo "[5] 拼接闸 K=4 前 400"; OUT=$IDX/splice_${TAG}_k4.json K=4 $PY intent/tape_matrix.py $(cat $IDX/splice_${TAG}_top400.txt) > $IDX/splice_${TAG}_k4.log 2>&1; grep -v "screen size" $IDX/splice_${TAG}_k4.log | sed -n "3,12p" | cut -c1-100
echo "[6] 路由表 + 打包 + 精检"
for N in 80 200 400; do
  SCORES=$IDX/splice_${TAG}_k4.json N=$N $PY intent/build_router6.py $BASE $IDX/router6_${TAG}$N.json $AN/splices_$TAG 2>&1 | tail -1
  KAG_ROOT=$ROOT SRC=dev_vT6.py $PY tools/pack_router.py $IDX/router6_${TAG}$N.json $ROOT/sub_vT6_${TAG}$N.py vT6_${TAG}$N 2>&1 | tail -1
  cp $ROOT/sub_vT6_${TAG}$N.py /home/mio/kaggriculture/dev/vT6_${TAG}$N.py
done
$PY tools/precheck.py vT6_${TAG}200.py 2>&1 | grep -E "冒烟|异常|确定性|边界"
echo "[7] 活尺 mine+high(原种子 + 4 新种子)"
POOL_DIRS=ladder_opp_tapes_mine,ladder_opp_tapes_high NSEED=4 NPROC=8 $PY intent/ladder_ruler.py "/home/mio/kaggriculture/dev/vT6_${TAG}80.py||" "/home/mio/kaggriculture/dev/vT6_${TAG}200.py||" "/home/mio/kaggriculture/dev/vT6_${TAG}400.py||" "/home/mio/kaggriculture/dev/vT4_feelB80.py||" "/home/mio/kaggriculture/dev/vT1_prashant.py||" 2>&1 | grep -v "screen size" | grep -v "同种子输给"
echo "[8] 旧池 137 × 4"
K=4 $PY intent/agent_vs_pool.py "/home/mio/kaggriculture/dev/vT6_${TAG}80.py||" "/home/mio/kaggriculture/dev/vT6_${TAG}200.py||" "/home/mio/kaggriculture/dev/vT6_${TAG}400.py||" 2>&1 | grep -v "screen size" | grep 池胜率
echo "==== vT6 流水线完成 $(date -u '+%F %T UTC')"
