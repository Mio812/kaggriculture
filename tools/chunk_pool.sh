#!/bin/bash
# 分块活打(0920): 后台命令 10 min 上限 ⇒ 每次只跑 LIMIT 局(RESUME 续跑), 反复调用直到池满。用法: tools/chunk_pool.sh <我方包> <对手 tag> <LIMIT> [K=4] [NPROC=8]
PKG=$1; OPPTAG=$2; LIM=${3:-48}; K=${4:-4}; NP=${5:-8}
DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis
TAG=$(basename "$PKG" | sed 's/sub_vT7//; s/_tet.py//; s/.py//')
case $OPPTAG in
  thomas) OPPF=$DEV/ext_thomas2945.py;; thomas13) OPPF=$DEV/ext_thomas_v13.py;; v53) OPPF=$DEV/ext_ahmed53.py;; v54) OPPF=$DEV/ext_ahmed54.py;; v56) OPPF=$DEV/ext_ahmed56.py;; pipe16) OPPF=$DEV/ext_pipe16.py;; pipe18) OPPF=$DEV/ext_nathanjacob_kaggriculture_pipe18_six_layers.py;; pipe19) OPPF=$DEV/ext_nathanjacob_kaggriculture_pipe19_sale_advance_overflow.py;; v52) OPPF=$DEV/ext_ahmed52.py;; lynn2) OPPF=$DEV/ext_lynn2.py;; v50) OPPF=$DEV/ext_ahmed50.py;; v48) OPPF=$DEV/ext_ahmed48.py;; v49) OPPF=$DEV/ext_ahmed49.py;;
  v43) OPPF=$DEV/ext_ahmed43.py;; v45) OPPF=$DEV/ext_ahmed45.py;; v46) OPPF=$DEV/ext_ahmed46.py;; v47) OPPF=$DEV/ext_ahmed47.py;; pipe7) OPPF=$DEV/ext_pipe7.py;; pipe8) OPPF=$DEV/ext_pipe8.py;; pipe4) OPPF=$DEV/ext_pipe4_alperen.py;;
  k0006) OPPF=$DEV/ext_k0006_unin.py;; v44y4) OPPF=$DEV/ext_v44y4.py;; v44) OPPF=$DEV/ext_ahmed44.py;; hfx) OPPF=$DEV/ext_hfx_salem.py;; tetsu) OPPF=$DEV/ext_tetsu_h25.py;; adv6) OPPF=$DEV/ext_alperen_adv6.py;;
  *) OPPF=$DEV/sub_vT7${OPPTAG}_tet.py;;
esac
OUT=$AN/panel_${OPPTAG}_${TAG}
cd /mnt/d/kaggle/kaggriculture && OPP=$OPPF OUT=$OUT NAME=panel_${OPPTAG}_${TAG} K=$K NPROC=$NP LIMIT=$LIM RESUME=1 /home/mio/lz/bin/python intent/record_live_pool.py "$PKG" 2>&1 | tail -3
n=$(ls $OUT/*.json 2>/dev/null | wc -l); echo "池 $OUT 现有 $n 局"
