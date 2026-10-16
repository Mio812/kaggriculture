#!/bin/bash
# h14 多方验证批(0920 晚, USER「再多方验证一下」): 宽面板(K=2, 与 h7/h6c 同局配对) → 真录带留出池(top100 / elite_hold / mine+high, h14 与 h8 都跑, 逐局缓存) → h12 vs V50(归因) → 然后接夜链
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8; PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis
NP=${NP:-6}; LOG=$AN/_validate_h14.log; echo "== start $(date) NP=$NP" >> $LOG
echo "== [1] wide panel K=2 $(date)" >> $LOG
for O in v48 v43 pipe7 v45 v46 v47 v49 pipe8 pipe4 k0006 v44y4 adv6 tetsu hfx h7 h6c t6b j1cp; do
  tools/chunk_pool.sh $DEV/sub_vT7h14_tet.py $O 128 2 $NP 2>&1 | tail -1 >> $LOG
done
echo "== [2] real-tape holdout rulers $(date)" >> $LOG
for T in h14 h8; do
  FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_top100 NSEED=1 NPROC=$NP MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7${T}_tet.py 2>&1 | grep "sub_vT7" | cut -c1-200 >> $LOG
  FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_elite POOL_FILTER=_s1 NSEED=1 NPROC=$NP MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7${T}_tet.py 2>&1 | grep "sub_vT7" | cut -c1-200 >> $LOG
done
FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_mine,ladder_opp_tapes_high NSEED=1 NPROC=$NP MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7h14_tet.py 2>&1 | grep "sub_vT7" | cut -c1-200 >> $LOG
echo "== [3] h12 vs v50 256 $(date)" >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h12_tet.py v50 256 4 $NP 2>&1 | tail -1 >> $LOG
echo "== done $(date)" >> $LOG
exec tools/night_chain_0920.sh
