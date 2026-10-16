# -*- coding: utf-8 -*-
# 0927 USER「先研究 16688159 强在哪里」:逐日拆两局 ①双方动物数(牧场/鸡舍上的动物)②动物消失(出逃/死亡)③逐日钱 ④卖出件数(私有仓差分推断)
import json, sys, collections
sub = '56597203'
for ep in sys.argv[1:]:
    J = json.load(open('/mnt/d/kaggle/data/ladder_%s/%s.json' % (sub, ep))); ST = J['steps']
    r = {str(x['ep']): x for x in json.load(open('/mnt/d/kaggle/data/ladder_%s/rows.json' % sub))}[ep]
    rw = [ST[-1][s].get('reward') for s in (0, 1)]; me = 0 if abs((rw[0] or 0) - r['my_reward']) < 1 else 1; op = 1 - me
    def animals(t, s):
        f = ST[t][0]['observation']['farms'][s]; c = collections.Counter()
        for row in f['tiles']:
            for x in row:
                if isinstance(x, dict) and x.get('animal'): c[x['animal']] += 1
        return c
    print('==== 局 %s(我方 h41c 席 %d)终局 我 %.0f / 对手 %.0f' % (ep, me, rw[me], rw[op]))
    prev = {me: animals(0, me), op: animals(0, op)}; lost = {me: collections.Counter(), op: collections.Counter()}; gained = {me: collections.Counter(), op: collections.Counter()}
    events = {me: [], op: []}
    for t in range(1, len(ST)):
        for s in (me, op):
            cur = animals(t, s)
            for k in set(cur) | set(prev[s]):
                d = cur[k] - prev[s][k]
                if d < 0: lost[s][k] += -d; events[s].append((t, k, d))
                elif d > 0: gained[s][k] += d
            prev[s] = cur
    for nm, s in (('我方', me), ('对手', op)):
        print('  %s 动物 增 %s 减 %s | 减少事件(步, 种, 数) 前 12: %s' % (nm, dict(gained[s]), dict(lost[s]), events[s][:12]))
    print('  逐 3 日 动物(我 / 对手):', ' '.join('d%d %s/%s' % (d, dict(animals(d * 24, me)), dict(animals(d * 24, op))) for d in range(6, 30, 3)))
    # 私有仓(本席观测)逐日产品存量
    def shed(t, s):
        o = ST[t][s]['observation']; p = o.get('private') or {}
        return p.get('shed') or {}
    print('  d15 仓 我 %s | 对手 %s' % (shed(360, me), shed(360, op)))
