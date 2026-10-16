#!/bin/bash
# 0926 新领先组面板(USER「V57 已经是很老的版本了」):2300 层领先组对手无公开版本精确复现, 取与其卖单最吻合且会反应的较新公开版本:
#   haideptry 2965 hybrid(只因队 97%)· nihilistic clone_race_horizon(Munal / E-Max 90-97%)· nathanjacob pipe19(すずき 91%)。
#   每家网格 924 前 64 局;h39(基线, 在役)/ h39c(领先组改判断层 + 原生模型)/ h40(容错影子)逐局配对(得分口径)。
#   预注册:候选相对 h39 三家合并得分配对 z ≥ +1.96 = 改进;任一家 z ≤ −1.96 = 伤。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_newlead.log
OPPS="hyb:$D/ext_haideptry_the_2965_master_hybrid_engine.py nrace:$D/ext_nihilisticneuralnet_kaggriculture_clone_race_horizon.py p19:$D/ext_nathanjacob_kaggriculture_pipe19_sale_advance_overflow.py ms:$D/ext_leo_marketshock_wr1.py"
for v in h39 h39c h40; do
  for o in $OPPS; do on=${o%%:*}; of=${o#*:}
    OPP=$of OUT=$A/nl_${on}_g924_$v NAME=nl_${on}_g924_$v GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $V/sub_vT7${v}_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
  done
done
for v in h39c h40; do for o in $OPPS; do on=${o%%:*}; $PY intent/pair_live.py $A/nl_${on}_g924_h39 $A/nl_${on}_g924_$v 2>&1 | head -2 >> $LOG; done; done
$PY - >> $LOG 2>&1 <<PYEOF
import json, glob, math, statistics as st
def load(d):
    return {(r['seed'], r['seat']): r for r in (json.load(open(f)) for f in glob.glob(d + '/*.json'))}
sc = lambda r: 1.0 if r['opp_bank'] - r['bank'] > 0.5 else (0.5 if abs(r['opp_bank'] - r['bank']) <= 0.5 else 0.0)
for v in ('h39c', 'h40'):
    d = []
    for on in ('hyb', 'nrace', 'p19', 'ms'):
        A_, B_ = load('$A/nl_%s_g924_h39' % on), load('$A/nl_%s_g924_%s' % (on, v))
        d += [sc(B_[k]) - sc(A_[k]) for k in set(A_) & set(B_)]
    se = st.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0
    print('== 新领先组面板 %s vs h39: %d 局 配对得分差 %+.3f ± %.3f /局, z %+.2f' % (v, len(d), st.mean(d), se, st.mean(d) / se if se else 0))
PYEOF
echo "[$(date +%H:%M:%S)] 新领先组面板完成" >> $LOG
