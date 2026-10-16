#!/bin/bash
# 停掉排队中的链式脚本(参数 = 链名, 如 chain_h37b);模式写在文件里, 不会匹配到调用者
pkill -f "tools/$1\.sh"
sleep 1
ps aux | grep "tools/$1" | grep -v grep | wc -l
