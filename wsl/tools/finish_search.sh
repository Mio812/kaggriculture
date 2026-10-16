#!/bin/bash
# 搜索收尾流水线: 决赛重评+留出块验证(含我方一侧+镜像) → 物化 → precheck → 判决块竞技场(1500000/1600000/1700000, 与训练/验证块分离)
#                 → 未见对手角斗 → 官方引擎同盘对打(vs 现任)
# 用法: bash finish_search.sh cem_0903 vN10c vN10a
set -e
TAG=${1:-cem_0903}; OUT=${2:-vN10c}; INC=${3:-vN10a}
PY=/home/mio/lz/bin/python
cd /home/mio/kaggriculture/tools
echo "== 1) 决赛重评 + 留出块验证 =="
$PY param_search.py 0 24 6 $TAG --validate 2>&1 | grep -v Warning
echo "== 2) 物化 =="
$PY materialize_params.py /mnt/d/kaggle/data/search/${TAG}_best.json /home/mio/kaggriculture/dev/${OUT}.py 2>&1 | grep -v Warning | cut -c1-200
echo "== 3) precheck =="
timeout 900 $PY precheck.py ${OUT}.py 2>&1 | grep -v Warning | tail -4
echo "== 4) 判决块竞技场(只计权反应式对手) =="
for s in 1500000 1600000 1700000; do for a in $INC $OUT; do echo "## $a $s"; $PY grand_arena.py $a.py 3 $s 2>&1 | grep -v Warning | grep '配对钱差\|镜像\|加权\|T[01] 合计'; done; done
echo "== 5) 未见对手角斗(块 1700000) =="
$PY unseen_gauntlet.py $INC.py $OUT.py 1700000 2 2>&1 | grep -v Warning | tail -4
cp /home/mio/kaggriculture/dev/${OUT}.py /mnt/d/kaggle/kaggriculture/dev/
md5sum /home/mio/kaggriculture/dev/${OUT}.py
