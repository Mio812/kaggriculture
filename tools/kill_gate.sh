#!/bin/bash
# 停掉在跑的闸门(参数 = 闸门脚本名片段, 如 h34);避免 pkill 模式匹配到调用者自己的命令行
pat="$1"
pkill -f "tools/gate_${pat}\.sh"
pkill -f "intent/record_live_pool\.py"
sleep 2
ps aux | grep -c "[r]ecord_live_pool"
