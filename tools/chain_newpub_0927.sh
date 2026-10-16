#!/bin/bash
# 0926 夜:等到 09-27 UTC(kernels 日额度重置)→ 拉 4 个新公开 agent → 自动提取(kernel_watch / extract_nb_build)→ 提取成功的与 tetsutani v3 各打 64 局(得分口径)。
#   ⛔ 不提交任何东西;提取失败只记日志, 留给会话手工处理。
cd /mnt/d/kaggle/kaggriculture; PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis; LOG=$A/_chain_newpub_0927.log
until [ "$(date -u +%F)" \> "2026-09-26" ]; do sleep 60; done
sleep 120
export KAGGLE_API_TOKEN=$(cat ~/.kaggle/access_token)
echo "[$(date -u +%T) UTC] 拉取开始" >> $LOG
$PY tools/pull_kernels.py flexonafft/kaggriculture-multi-route-farming-agent abhinav0370/cha22-agent haodou092/kaggriculture-harvest-ledger evgendvorkin/kaggriculture >> $LOG 2>&1
for slug in flexonafft_kaggriculture-multi-route-farming-agent abhinav0370_cha22-agent haodou092_kaggriculture-harvest-ledger evgendvorkin_kaggriculture; do
  out=$D/ext_$(echo $slug | tr '-' '_' | cut -c1-60).py
  if [ ! -s "$out" ] || [ "$(find $out -mmin -30 2>/dev/null)" = "" ]; then timeout 600 $PY tools/extract_nb_build.py $slug >> $LOG 2>&1; fi
done
T=$D/ext_tetsutani_dpts_0925old.py
for f in $D/ext_flexonafft_kaggriculture_multi_route_farming_agent.py $D/ext_abhinav0370_cha22_agent.py $D/ext_haodou092_kaggriculture_harvest_ledger.py $D/ext_evgendvorkin_kaggriculture.py; do
  [ -s "$f" ] && [ -n "$(find $f -mmin -60 2>/dev/null)" ] || { echo "缺(未提取或未更新): $f" >> $LOG; continue; }
  n=$(basename $f .py | cut -c5-24)
  OPP=$T OUT=$A/rr_new_${n}_tet NAME=rr_new_${n}_tet GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $f 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
done
echo "[$(date -u +%T) UTC] 新公开 agent 对 tetsutani 完成(对手胜 = tetsutani 胜)" >> $LOG
