# -*- coding: utf-8 -*-
# 从 gap_decomp.json 读:我方每品【单机件数/收入】vs【活体件数/收入】(按对手), 拆「产出塌缩」与「价格损耗」。
import json, sys, collections, numpy as np
J = json.load(open('/mnt/d/kaggle/data/index/cem_vr2/gap_decomp.json'))
solo = {r['seed']: r for r in J['solo']}
ITEMS = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'FERTILIZER')
print('%-11s %7s %7s | %s' % ('品类', '单机件', '单机$', '  '.join('%-9s 件/$' % o.replace('.py', '')[:9] for o in J['live'])))
for it in ITEMS:
    su = np.mean([r['units'][0].get(it, 0) for r in J['solo']]); sr = np.mean([r['rev'][0].get(it, 0) for r in J['solo']])
    cells = []
    for o, R in J['live'].items():
        lu = np.mean([r['units'][0].get(it, 0) for r in R]); lr = np.mean([r['rev'][0].get(it, 0) for r in R])
        cells.append('%4.0f/%6.0f' % (lu, lr))
    print('%-11s %7.0f %7.0f | %s' % (it, su, sr, '   '.join(cells)))
sm = np.mean([r['money'][0] for r in J['solo']])
print('我方终局钱 单机 %.0f | %s' % (sm, '  '.join('%s %.0f' % (o.replace('.py', ''), np.mean([r['money'][0] for r in R])) for o, R in J['live'].items())))
print('我方总收入 单机 %.0f | %s' % (np.mean([sum(r['rev'][0].values()) for r in J['solo']]), '  '.join('%s %.0f' % (o.replace('.py', ''), np.mean([sum(r['rev'][0].values()) for r in R])) for o, R in J['live'].items())))
print('我方总支出 单机 %.0f | %s' % (np.mean([sum(r['spend'][0].values()) for r in J['solo']]), '  '.join('%s %.0f' % (o.replace('.py', ''), np.mean([sum(r['spend'][0].values()) for r in R])) for o, R in J['live'].items())))
