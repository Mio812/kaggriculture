# -*- coding: utf-8 -*-
# 执行器缺口账(策略驱动操作·第 2 步的仪器):同一局(同种子、同对手带)里, 让候选 agent 与参照路线各打一遍, 逐日对比策略变量
#   (作物格数 / 畜群 / 现金 / 当日雇工 / 当日各品卖量), 定位执行器相对路线的产出缺口在哪一天、哪一类。
# 用法: python intent/exec_gap.py <agent.py> <ref_agent.py> <opp tape json> [seed]
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA, strategy_ledger as SL
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
P = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')


def play(agent_path, opp, seed):
    a = GA.load_agent(agent_path, 'eg_%d' % (abs(hash(agent_path)) % 10 ** 8))
    sp = int(opp.get('seat', 0)); me = 1 - sp
    g = kagsim.Game(int(seed))
    days = []; cur = None
    for i in range(719):
        o = g.observe(me)
        if i % 24 == 0:
            cur = {'s': SL.day_state(o, me), 'hires': 0, 'sell': collections.Counter(), 'buy_feed': 0}
            days.append(cur)
        try:
            A = a.agent(o)
        except Exception:
            A = dict(PASS)
        pv = o.get('private') or {}
        hold = dict(pv.get('shed') or {})
        for inv in (pv.get('inventories') or []):
            for k, v in (inv or {}).items():
                hold[k] = hold.get(k, 0) + (v or 0)
        for m in (A.get('market') or []):
            if not m:
                continue
            op = m[0]; item = m[1] if len(m) > 1 else ''; q = int(m[2]) if len(m) > 2 and str(m[2]).lstrip('-').isdigit() else 1
            if op.startswith('SELL'):
                q = max(0, min(q, int(hold.get(item, 0) or 0))); hold[item] = int(hold.get(item, 0) or 0) - q     # 按持有量封顶 = 近似成交量
                cur['sell'][item] += q
            elif op == 'HIRE':
                cur['hires'] += q
            elif op == 'BUY_PRODUCT' and item == 'WHEAT':
                cur['buy_feed'] += q
        b = opp['tape'][i] if i < len(opp['tape']) else PASS
        if sp == 0:
            g.step(b, A)
        else:
            g.step(A, b)
    f = g.observe(0)['farms']
    return days, float(f[me]['money']), float(f[sp]['money'])


if __name__ == '__main__':
    ag, ref, oppf = sys.argv[1], sys.argv[2], sys.argv[3]
    opp = json.load(open(oppf)); seed = int(sys.argv[4]) if len(sys.argv) > 4 else int(opp.get('seed') or 1000003)
    D1, m1, o1 = play(ag, opp, seed); D2, m2, o2 = play(ref, opp, seed)
    print('对手 %s(席 %d) 种子 %d | 候选 %s 终局 %.0f(对手 %.0f) | 参照 %s 终局 %.0f(对手 %.0f)' % ((opp.get('name') or '')[:12], opp.get('seat', 0), seed, os.path.basename(ag), m1, o1, os.path.basename(ref), m2, o2))
    print('%3s | %7s %7s | %5s %5s | %5s %5s | %5s %5s | %5s %5s | %4s %4s | %s' % ('day', '候选$', '参照$', '莓', '莓', '麦', '麦', '瓜', '瓜', '畜', '畜', '雇', '雇', '当日卖(候选 / 参照, 品:件)'))
    for d in range(30):
        a, b = D1[d], D2[d]
        sa = ' '.join('%s%d' % (k[:2], v) for k, v in sorted(a['sell'].items()) if v); sb = ' '.join('%s%d' % (k[:2], v) for k, v in sorted(b['sell'].items()) if v)
        print('%3d | %7.0f %7.0f | %5d %5d | %5d %5d | %5d %5d | %5d %5d | %4d %4d | %s / %s' % (d, a['s']['money'], b['s']['money'], a['s']['crops'][1], b['s']['crops'][1], a['s']['crops'][0], b['s']['crops'][0], a['s']['crops'][2], b['s']['crops'][2], sum(a['s']['animals']), sum(b['s']['animals']), a['hires'], b['hires'], sa[:34], sb[:34]))
    for k in ('hires', 'buy_feed'):
        print('合计 %s:候选 %d / 参照 %d' % (k, sum(x[k] for x in D1), sum(x[k] for x in D2)))
    t1 = collections.Counter(); t2 = collections.Counter()
    for x in D1: t1.update(x['sell'])
    for x in D2: t2.update(x['sell'])
    print('全局卖量 候选 / 参照:', ' '.join('%s %d/%d' % (p[:4], t1[p], t2[p]) for p in P))
