#!/bin/bash
# 0926 h34 = h28 + 终局路线与底盘一致(tools/patch_route2_endgame.py)。缺陷: 我方 648 步后留在语料续带上 ⇒ 底盘终局规划器 32/32 局拒绝启动(对手 29/32 接管)、~20 处前瞻层按 2 号路线算。
#   h34a = 648 起所有路线切 2 号 + rollout 拼 2 号收官;h34b = 只在 711 起切 2 号(只让终局规划器启动)。
#   预注册(看数据前写死): 对裸 tetsutani 两网格(924/925)vs h28 逐局配对, 合并 z ≥ +1.96 = 改进;≤ −1.96 = 有害;其余 = 中性。另报配对钱差。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h34.log
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
for v in h34b; do
  for g in 924:4000001 925:5000001; do gs=${g%%:*}; s0=${g#*:}
    OPP=$TET OUT=$A/selfm_g${gs}_$v NAME=selfm_g${gs}_$v GRID_SEED=$gs SEED0=$s0 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7${v}_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
    $PY intent/pair_live.py $A/selfm_g${gs}_h28 $A/selfm_g${gs}_$v 2>&1 | head -1 >> $LOG
  done
  $PY - >> $LOG 2>&1 <<PYEOF
import json, glob, math, statistics as st
def load(d):
    out = {}
    for f in glob.glob(d + '/*.json'):
        r = json.load(open(f)); out[(r['seed'], r['seat'], '|'.join(r['shops']))] = r
    return out
oa = ob = wa_t = wb_t = n = 0; dm = []
for g in ('924', '925'):
    A, B = load('$A/selfm_g%s_h28' % g), load('$A/selfm_g%s_$v' % g)
    for k in set(A) & set(B):
        wa, wb = 1 - int(A[k]['won']), 1 - int(B[k]['won']); n += 1; wa_t += wa; wb_t += wb; oa += wa and not wb; ob += wb and not wa
        dm.append((B[k]['opp_bank'] - B[k]['bank']) - (A[k]['opp_bank'] - A[k]['bank']))
se = st.pstdev(dm) / math.sqrt(len(dm)) if len(dm) > 1 else 0
print('== $v vs h28 两网格 %d 局: h28 胜 %d · $v 胜 %d | 只 h28 %d / 只 $v %d ⇒ z %+.2f | 配对钱差 %+.0f ± %.0f' % (n, wa_t, wb_t, oa, ob, (ob - oa) / math.sqrt(max(1, oa + ob)), st.mean(dm), se))
PYEOF
  echo "[$(date +%H:%M:%S)] $v 完成" >> $LOG
done
