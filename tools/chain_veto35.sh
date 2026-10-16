#!/bin/bash
# 0926: h35 否决项(对打 h26 + 真实局回归)→ 续跑 h36 闸门(RESUME);chain_h37 等「h36 完成」自动接上
cd /mnt/d/kaggle/kaggriculture
bash tools/veto_h2h.sh h35
bash tools/gate_h36.sh
