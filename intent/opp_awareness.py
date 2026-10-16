# -*- coding: utf-8 -*-
# 问题: 「是不是局面规划没做好」?
# 拆成两个可测的子问: ①agent 到底读了多少对手信息、用在哪 ②胜负到底由我方钱还是对手钱决定
import re, io, os, sys, json, glob, collections
S = io.open('/home/mio/kaggriculture/dev/vN22c.py', encoding='utf-8').read()
L = S.split('\n')
print('=' * 92)
print('一、代码审计: agent 读对手棋盘的地方')
print('=' * 92)
hits = [(i + 1, l.strip()[:110]) for i, l in enumerate(L)
        if re.search(r"farms'?\]\[1\s*-\s*p\]|farms'?\]\[1-p\]|opp_|_SO\b|mirror_", l)]
for i, l in hits:
    print('  L%-5d %s' % (i, l))
print()
P = json.load(open('/mnt/d/kaggle/data/intent/cand_turnover_0909.json'))['p'] if os.path.exists(
    '/mnt/d/kaggle/data/intent/cand_turnover_0909.json') else {}
import importlib.util as ilu
sp = ilu.spec_from_file_location('c', '/home/mio/kaggriculture/dev/vN22c.py')
m = ilu.module_from_spec(sp); sp.loader.exec_module(m)
print('  对手相关旋钮的实际开关状态:')
for k in sorted(m._P):
    if 'opp' in k or 'mirror' in k:
        v = m._P[k]
        print('    %-22s = %-8s %s' % (k, v, '⛔ 关' if (v == 0 or v == 0.0) else '开'))
print('    %-22s = %-8s %s' % ('straw_demand_mode', m._P['straw_demand_mode'],
                               '⛔ 关(straw_demand_oppk=%s 因此吃不到)' % m._P['straw_demand_oppk']))
