#!/bin/bash
# 0926 h30a / h30b = h28 只改 J1C_STEPS:a = [144, 216](去掉 288/360 再选)· b = [144](只在 d6 再选)。
#   动机: 同底盘镜像解剖里 288 步换带的局胜率 51%(24/47)vs 不换 67%(46/69), 可能是后期换带加剧执行错位(或只是局面差时才换 = 选择效应)⇒ 对照实验定因果。
#   预注册: 对裸 tetsutani 两网格(924/925)各变体 vs h28 逐局配对, 合并 z ≥ +1.96 = 改进;报胜/平/负。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h30.log
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
for arm in h30a h30b; do
  for g in 924:4000001 925:5000001; do gs=${g%%:*}; s0=${g#*:}
    OPP=$TET OUT=$A/selfm_g${gs}_$arm NAME=selfm_g${gs}_$arm GRID_SEED=$gs SEED0=$s0 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7${arm}_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
  done
  $PY - >> $LOG 2>&1 <<PYEOF
import json, glob, math
def load(d):
    out = {}
    for f in glob.glob(d + '/*.json'):
        r = json.load(open(f)); out[(r['seed'], r['seat'], '|'.join(r['shops']))] = r
    return out
res = lambda r: 1.0 if r['opp_bank'] < r['bank'] * 0 + r['opp_bank'] and False else None
oa = ob = 0; wa_t = wb_t = n = 0
for g in ('924', '925'):
    A, B = load('$A/selfm_g%s_h28' % g), load('$A/selfm_g%s_$arm' % g)
    for k in set(A) & set(B):
        wa, wb = 1 - int(A[k]['won']), 1 - int(B[k]['won']); n += 1; wa_t += wa; wb_t += wb
        oa += wa and not wb; ob += wb and not wa
print('== $arm vs h28 两网格 %d 局: h28 胜 %d · $arm 胜 %d | 只 h28 %d / 只 $arm %d ⇒ z %+.2f' % (n, wa_t, wb_t, oa, ob, (ob - oa) / math.sqrt(max(1, oa + ob))))
PYEOF
done
echo "[$(date +%H:%M:%S)] h30 完成" >> $LOG
