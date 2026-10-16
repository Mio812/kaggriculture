#!/bin/bash
# 0920 夜链(v2): 等 V50 验证 book 建完 → lynn2 256 局(h12 / h14) → thomas 全表 F=2(1,024 条目)→ 验证条目 F=4 补两条未来(赢家诅咒对照)→ d6 表(128 条目, 本体 h14 带 d9 表)
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8; PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis; IDX=/mnt/d/kaggle/data/index
LOG=$AN/_night_chain_0920.log; echo "== start $(date)" >> $LOG
while pgrep -f "[b]ook_build.py" >/dev/null || pgrep -f "[e]val_chain_h14" >/dev/null; do sleep 60; done
echo "== [0] h14n = h14 without d6 layer (J1C_STEPS=216,288,360) $(date)" >> $LOG
$PY tools/pack_vt7.py $IDX/routes_tetsutani_v7.json $DEV/sub_vT7h14n_tet.py HYBRID=1 HYBRID_SRC=$DEV/ext_thomas2945.py ENGINE=1 J1=0 J1C=1 OBJ=win J1C_S=16 J1C_BUDGET=8 HY_FRONTRUN=1 CORPUS_LIB=$IDX/corpus_lib_0920_d6m.json J1C_COWCAP=12 J1C_STEPS=216,288,360 BOOK=$IDX/book_thomas.json J1C_BOOK=1 2>&1 | tail -1 >> $LOG
PKG=$DEV/sub_vT7h14n_tet.py OPP=$DEV/ext_thomas2945.py BASE=$AN/panel_thomas_h12 WHICH=all MODE=trace STEP=216 LIMIT=16 NPROC=8 $PY intent/h2h_oracle.py 2>&1 | tail -1 >> $LOG
$PY - <<'PY' >> $LOG
import json, glob
fs = glob.glob('/mnt/d/kaggle/data/analysis/h2h_h14n_thomas2945/*_t216.json'); hit = sum(1 for f in fs if any(x.get('book') for x in json.load(open(f))['repicks'] if x['step'] == 216))
print('h14n book 命中 %d/%d' % (hit, len(fs)))
PY
tools/chunk_pool.sh $DEV/sub_vT7h14n_tet.py thomas 256 4 8 2>&1 | tail -1 >> $LOG
PKGS=$DEV/sub_vT7h14n_tet.py NPROC=8 $PY intent/loss_regression.py 2>&1 | grep "sub_vT7" | cut -c1-120 >> $LOG
echo "== [1] lynn2 256 $(date)" >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h12_tet.py lynn2 256 4 8 2>&1 | tail -1 >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h14_tet.py lynn2 256 4 8 2>&1 | tail -1 >> $LOG
echo "== [2] thomas full book F=2 $(date)" >> $LOG
cp $IDX/book_thomas.json $IDX/book_thomas_val243_f2.json
PRIOR=$IDX/tape_prior_thomas.json PRIOR_K=2 PKG=$DEV/sub_vT7h12_tet.py OPP=$DEV/ext_thomas2945.py ENTRIES=all F=2 TOPN=4 STEP=216 NPROC=8 LIMIT=1100 $PY intent/book_build.py >> $AN/_book_thomas_full.log 2>&1
tail -1 $AN/_book_thomas_full.log >> $LOG
echo "== [3] thomas validation entries F=4 top-up $(date)" >> $LOG
PKG=$DEV/sub_vT7h12_tet.py OPP=$DEV/ext_thomas2945.py ENTRIES=pool:$AN/panel_thomas_h12 F=4 TOPN=4 STEP=216 NPROC=8 LIMIT=400 OUT=$IDX/book_thomas_f4.json $PY intent/book_build.py >> $AN/_book_thomas_f4.log 2>&1
tail -1 $AN/_book_thomas_f4.log >> $LOG
echo "== [4] d6 book (step 144, body h14) $(date)" >> $LOG
PKG=$DEV/sub_vT7h14_tet.py OPP=$DEV/ext_thomas2945.py ENTRIES=all F=2 TOPN=4 STEP=144 NPROC=8 LIMIT=200 $PY intent/book_build.py >> $AN/_book_thomas_s144.log 2>&1
tail -1 $AN/_book_thomas_s144.log >> $LOG
echo "== done $(date)" >> $LOG
echo "== [5] validation batch (wide panel + holdout rulers + h12 vs v50) $(date)" >> $LOG
NP=8 tools/validate_h14b.sh
echo "== all done $(date)" >> $LOG
