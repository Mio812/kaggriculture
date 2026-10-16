#!/bin/bash
# 0928 午 USER「看有没有新的更强的, 然后做本地对打」:上次快照后新出 / 更新的公开 agent(代码有变化的 4 个), h49 与 h50 各打(同网格配对)。
#   flexc95 = flexonafft v103 打包的「Findings from Zero to Top Meta」C95 顶端回放(作者自报 2837);guru53e = guru 新笔记本(V39 系 + R97 供给护栏, 最佳 2581);
#   hd16 = haideptry 2965 v16(Step1009 系, _CA_MARGIN −22 → −15);hl84 = harvest-ledger v84(= 0928 版 + 异常兜底)。song v22 / leo pi v16 与已测版本代码相同, 不重测。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_new0928b.log
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
ob = [r['bank'] for r in R]; mb = [r['opp_bank'] for r in R]
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f | 我方均钱 %.0f 对手均钱 %.0f' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0, st.mean(mb) if mb else 0, st.mean(ob) if ob else 0))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=$5 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -1 | sed "s/^/   /" >> $LOG; }
echo "[$(date -u +%H:%M:%S) UTC] 开始" >> $LOG
for o in flexc95:ext_flex_c95_0928.py:64 guru53e:ext_guru_v53e_0928.py:32 hd16:ext_hd2965_v16_0928.py:32 hl84:ext_harvest_ledger_v84_0928.py:32; do
  on=${o%%:*}; rest=${o#*:}; of=$D/${rest%%:*}; n=${rest#*:}
  run h50 $V/sub_vT7h50_tet.py $on $of $n; run h49 $V/sub_vT7h49_tet.py $on $of $n; pair $A/h49_$on $A/h50_$on
  echo "[$(date -u +%H:%M:%S) UTC] $on 完成" >> $LOG
done
echo "[$(date -u +%H:%M:%S) UTC] new0928b 完成" >> $LOG
