# -*- coding: utf-8 -*-
# 真负局尸检(0919, USER「本地再修一下我们遗漏的对手」):用候选包重放历史真负局(原种子/店序/对手真实带), 逐日记钱差、双方畜群/番茄/萝卜格、
#   卖单件数(按品), 终局 per-item 成交差(kagsim 遥测), 我方再选决策;把每局归到失败机制(竞速差 / 灌奶 / 灌毛 / 麦循环 / 番茄产能 / 其他)。
#   用法: PKG=<包> EPS=<ep1,ep2,...> [SUBS=...] python intent/replay_autopsy.py
import os, sys, json, glob, importlib.util, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
PKG = os.environ['PKG']; EPS = [e for e in os.environ.get('EPS', '').split(',') if e]
ME = 'MioValentine'; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
spec = importlib.util.spec_from_file_location('cand', PKG); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)


def find(ep):
    for f in glob.glob('/mnt/d/kaggle/data/ladder_*/%s.json' % ep): return f


def animals(f):
    c = collections.Counter()
    for row in f['tiles']:
        for x in row:
            if isinstance(x, dict):
                if x.get('animal'): c[x['animal']] += 1
                if x.get('crop'): c[x['crop']] += 1
    return c


for ep in EPS:
    f = find(ep); J = json.load(open(f)); ST = J['steps']; names = J['info'].get('TeamNames') or []; me = names.index(ME); opp = 1 - me
    seed = J['info'].get('seed') or (J.get('configuration') or {}).get('seed'); shops = ST[-1][0]['observation']['town']['unlocked_shops']
    tape = [((ST[t + 1][opp].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
    try: A._state.clear()
    except Exception: pass
    A._J1.pop('repicks', None)
    kagsim.set_shop_schedule(shops); g = kagsim.Game(int(seed)); diff = {}; herd = {}; sells = {me: collections.Counter(), opp: collections.Counter()}; churn = 0
    for t in range(719):
        o = g.observe(me); o['step'] = t
        try: a = A.agent(o, None)
        except Exception: a = dict(PASS)
        acts = {me: a, opp: tape[t]}
        for s in (me, opp):
            for m in (acts[s].get('market') or []):
                if m and m[0] == 'SELL' and len(m) > 2: sells[s][(t // 24 // 6 * 6, m[1][:3])] += int(m[2])
                if s == opp and m and m[0] == 'BUY_PRODUCT' and m[1] == 'WHEAT' and int(m[2]) >= 20: churn += int(m[2])
        g.step(acts[0], acts[1])
        if t % 24 == 23 and (t // 24) in (5, 8, 11, 14, 17, 20, 23, 26, 28):
            ob = g.observe(0); d = t // 24 + 1; diff[d] = round(ob['farms'][me]['money'] - ob['farms'][opp]['money'])
            if d in (12, 18, 24): herd[d] = (dict(animals(ob['farms'][me])), dict(animals(ob['farms'][opp])))
    fm = g.observe(0)['farms']; tel_me = g.telemetry(me); tel_op = g.telemetry(opp); kagsim.set_shop_schedule([])
    sold = {k[:4]: int(tel_me['sold_by_item'].get(k, 0) - tel_op['sold_by_item'].get(k, 0)) for k in ITEMS}
    prices = {k[:4]: round(g.observe(0)['market']['prices'].get(k, 0)) for k in ITEMS}
    print('== %s vs %s | shops %s | 终差 %+.0f | 钱差 by day %s' % (ep, names[opp][:14], [s[:5] for s in shops[:4]], fm[me]['money'] - fm[opp]['money'], diff))
    print('   畜群/作物格 d12 我 %s 对 %s | d24 我 %s 对 %s' % (herd.get(12, ({}, {}))[0], herd.get(12, ({}, {}))[1], herd.get(24, ({}, {}))[0], herd.get(24, ({}, {}))[1]))
    print('   成交差(我−对) %s | 终价 %s | 对手麦循环买入 %d | 收入差 %+.0f 支出差 %+.0f | 再选 %s' % (sold, prices, churn, tel_me['revenue'] - tel_op['revenue'] if 'revenue' in tel_me else float('nan'), tel_me['total_spend'] - tel_op['total_spend'], [(x['step'], x['from'], x['to']) for x in A._J1.get('repicks', [])]))
