#!/bin/bash
# 本体验收(0915):真局接管 11 局(j1cp 负局, d9)均差 + 单机 13 路线均值。用法: ENV="WATER_ALL=0 LIVE_PRICE=1" tools/body_eval.sh
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python
EPS="108897962 108904288 108907441 108929375 108932506 108942978 108943999 109059478 109023200 109055172 108958056"
tot=0; n=0; wins=0; line=""
for e in $EPS; do
  v=$(env $ENV VARIANTS=base T0=216 timeout 900 $PY intent/body_hindsight.py /mnt/d/kaggle/data/ladder_56229425/$e.json 2>&1 | grep -o "base [+-][0-9]*" | head -n1 | awk '{print $2}')
  [ -z "$v" ] && v=0
  line="$line $v"; tot=$((tot + v)); n=$((n + 1)); [ "$v" -gt 0 ] && wins=$((wins + 1))
done
echo "真局 [$ENV] 均差 $((tot / n)) 胜 $wins/$n :$line"
st=0
for r in 0 1 2 3 4 5 6 7 8 9 10 11 12; do
  v=$(env $ENV RID=$r DAYPLAN=1 $PY intent/compiler_bench.py 2>&1 | sed -n 1p | grep -o "= [0-9.]*%" | tr -d "= %"); st=$(echo "$st + $v" | bc)
done
echo "单机 [$ENV] 13 路线均 $(echo "scale=2; $st / 13" | bc)"
