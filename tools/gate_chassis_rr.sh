#!/bin/bash
# 0926 底座循环赛(USER「更换更强的底座吧」):本地可用的 7 个裸底座两两对打, 每对网格 924 前 64 局(席位交替), 得分口径(胜 1 / 平 0.5)。
#   tet = tetsutani v3(现用底盘)· g4 = guru v4 · hyb = haideptry 2965 hybrid · npop = nihilistic population robust · ms = leoprovorov MarketShock-WR1
#   p19 = nathanjacob pipe19 · ars = arsgorynich herd-safe-v3(forecast4)。汇总:每个底座对其余 6 家的总得分 + 对阵矩阵。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_chassis_rr.log
declare -A F=( [tet]=$D/ext_tetsutani_dpts_0925old.py [g4]=$D/ext_guru_v4_0926.py [hyb]=$D/ext_haideptry_the_2965_master_hybrid_engine.py
  [npop]=$D/ext_nihilisticneuralnet_kaggriculture_population_robust_economy.py [ms]=$D/ext_leo_marketshock_wr1.py
  [p19]=$D/ext_nathanjacob_kaggriculture_pipe19_sale_advance_overflow.py [ars]=$D/ext_arsgorynich_herdsafe_v3_0925.py )
N=(tet g4 hyb npop ms p19 ars)
for ((i=0; i<${#N[@]}; i++)); do for ((j=i+1; j<${#N[@]}; j++)); do a=${N[$i]}; b=${N[$j]}
  OPP=${F[$b]} OUT=$A/rr_${a}_${b} NAME=rr_${a}_${b} GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py ${F[$a]} 2>&1 | grep "对手胜" | cut -c1-100 >> $LOG
done; done
$PY - >> $LOG 2>&1 <<PYEOF
import json, glob, collections
N = ['tet', 'g4', 'hyb', 'npop', 'ms', 'p19', 'ars']
sc = collections.defaultdict(float); n = collections.defaultdict(int); M = {}
for i, a in enumerate(N):
    for b in N[i + 1:]:
        R = [json.load(open(f)) for f in glob.glob('$A/rr_%s_%s/*.json' % (a, b))]
        s = sum(1.0 if r['opp_bank'] - r['bank'] > 0.5 else (0.5 if abs(r['opp_bank'] - r['bank']) <= 0.5 else 0.0) for r in R)   # a 的得分(记录是对手 b 视角)
        M[(a, b)] = (s, len(R)); M[(b, a)] = (len(R) - s, len(R)); sc[a] += s; sc[b] += len(R) - s; n[a] += len(R); n[b] += len(R)
print('== 底座循环赛(每对 64 局, 得分口径)总分:', '  '.join('%s %.1f%%' % (k, 100 * sc[k] / max(1, n[k])) for k in sorted(N, key=lambda k: -sc[k] / max(1, n[k]))))
print('   对阵矩阵(行对列的得分率):')
print('   %6s ' % '' + ' '.join('%6s' % b for b in N))
for a in N: print('   %6s ' % a + ' '.join('%6s' % ('-' if a == b else '%.0f%%' % (100 * M[(a, b)][0] / max(1, M[(a, b)][1]))) for b in N))
PYEOF
echo "[$(date +%H:%M:%S)] 底座循环赛完成" >> $LOG
