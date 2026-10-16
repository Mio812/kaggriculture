# -*- coding: utf-8 -*-
# 0926 我方代码缺陷修复: front_run 钩子 _hy_opp_plan 给底盘的「对手原生路线」漏了底盘原生路由的最后一步 _V92_TABLE 覆盖
#   (tetsutani 底盘 _router: route = _R108/_R110 查表后再 route = _V92_TABLE.get(shops, route), 毛线店对 → 9 号路线)。
#   ⇒ 前两店含毛线店(15/64 店对)时, 同底盘对手的预测路线错了, 抢先卖针对的是对手不会走的日程。修法: 查完两表后若底盘有 _V92_TABLE 再覆盖一次。
#   用法: python tools/patch_opp92.py <in.py> <out.py>(dev_vT7.py 与已打包文件同一行文本)
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
a = "            vid = ns['_R108_SHOP_ROUTES'].get(shops, 100) if use_new else ns['_R110_OLD_SHOPS'].get(shops, 0)\n"
b = a + "            if '_V92_TABLE' in ns: vid = ns['_V92_TABLE'].get(shops, vid)       # 0926: 与底盘原生路由一致(毛线店对 → 9 号路线)\n"
n = s.count(a)
assert n == 1, ('匹配数', n)
s = s.replace(a, b)
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
