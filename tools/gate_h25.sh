#!/bin/bash
# 0925 h25 = h20 + 按步再选预算(144:20 / 216:12 / 288:8 / 360:8 s)+ 溢出池封顶(剩余 − 6 − 4×之后再选步数)。tools/patch_budget.py literal。
#   证据: 线上 step144 顶满 8 s(3/3 局), Kaggle ≈ 本机 3× 慢;B3 对 B8 四池 z −2.34 ⇒ 线上评估不足伤胜率。线上 20 s ≈ 本地 ~7 s。
#   预注册(本地只能验「不伤」): 四池对 h20 合并 z > −1.96 且无一池 z < −1.96;线上收益按 B3→B8 推断, 不在本地宣称。
set -u
cd /mnt/d/kaggle/kaggriculture
until ! pgrep -f "[g]ate_h23c.sh" >/dev/null; do sleep 20; done
CAND=../../../../mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h25_tet.py TAG=h25 bash tools/gate_vs_h20.sh
echo "h25 全部完成" >> /mnt/d/kaggle/data/analysis/_gate_h25_vs_h20.log
