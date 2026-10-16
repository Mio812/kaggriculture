#!/bin/bash
# 0926 h27 = h26 + 自镜像 book(对裸 tetsutani, 144 步, F=4 TOPN=6, BOOK_MIN=500, 只在 144 步逐格相同且钱差 0 的局查表;tools/patch_book.py)。
#   预注册: 主判据 = 对裸 tetsutani 两个全新网格(924 / 925, 与建表种子不相交)h27 vs h26 逐局配对合并 McNemar 双侧 p<0.05 且 h27 领先;
#           否决 = 金牌区 elite0924 / 低分段 mine 两池对 h26 配对 z > −1.96(V57 / v13 / h17 局 144 步钱差 ≠ 0 不查表, h27 ≡ h26, 不重测)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h27.log
BOOK=/mnt/d/kaggle/data/index/book_tet144_f4t6.json
until [ -f $BOOK ] && ! pgrep -f "[b]ook_build.py" >/dev/null; do sleep 30; done
echo "[$(date +%H:%M:%S)] book 就绪: $(tail -1 $A/_book_tet144.log | cut -c1-160)" >> $LOG
$PY tools/patch_book.py $D/sub_vT7h26_tet.py $V/sub_vT7h27_tet.py $BOOK 500 >> $LOG 2>&1
$PY -c "import ast; ast.parse(open('$V/sub_vT7h27_tet.py').read())" || { echo "h27 语法错, 停" >> $LOG; exit 1; }
md5sum $V/sub_vT7h27_tet.py | cut -c1-12 >> $LOG
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
for g in 924:4000001 925:5000001; do gs=${g%%:*}; s0=${g#*:}
  for arm in h26:$D/sub_vT7h26_tet.py h27:$V/sub_vT7h27_tet.py; do nm=${arm%%:*}; pk=${arm#*:}
    OPP=$TET OUT=$A/selfm_g${gs}_$nm NAME=selfm_g${gs}_$nm GRID_SEED=$gs SEED0=$s0 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $pk 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
  done
  $PY intent/pair_live.py $A/selfm_g${gs}_h26 $A/selfm_g${gs}_h27 2>&1 | head -1 >> $LOG
done
for pool in ladder_opp_tapes_elite0924:elite0924:2 ladder_opp_tapes_mine:mine:1; do pd=${pool%%:*}; rest=${pool#*:}; pn=${rest%%:*}; kk=${rest#*:}
  [ "$(ls $A/gate_${pn}_h27 2>/dev/null | grep -c json)" -ge 1 ] || FIX_SHOPS=1 K=$kk NPROC=8 POOL_DIRS=$pd OUT_DIR=$A/gate_${pn}_h27 $PY intent/agent_vs_pool.py "$V/sub_vT7h27_tet.py" 2>&1 | grep "池胜率" | cut -c1-120 >> $LOG
  $PY intent/pair_live.py $A/gate_${pn}_h26 $A/gate_${pn}_h27 2>&1 | head -1 >> $LOG
done
$PY - >> $LOG 2>&1 <<PYEOF
import json, glob, math
def load(d):
    out = {}
    for f in glob.glob(d + '/*.json'):
        r = json.load(open(f)); sh = '|'.join((x[1] if isinstance(x, (list, tuple)) else str(x)) for x in (r.get('shops') or []))
        out[(r['seed'], r['seat'], sh, r.get('pool_ep', ''))] = r
    return out
oa = ob = 0
for g in ('924', '925'):
    A, B = load('$A/selfm_g%s_h26' % g), load('$A/selfm_g%s_h27' % g)
    for k in set(A) & set(B):
        wa, wb = 1 - int(A[k]['won']), 1 - int(B[k]['won'])
        oa += wa and not wb; ob += wb and not wa
print('== 自镜像两网格合并: 只 h26 赢 %d / 只 h27 赢 %d ⇒ McNemar z %+.2f' % (oa, ob, (ob - oa) / math.sqrt(max(1, oa + ob))))
PYEOF
echo "[$(date +%H:%M:%S)] h27 闸门完成" >> $LOG
