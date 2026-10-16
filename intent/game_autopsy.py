# -*- coding: utf-8 -*-
# 0928 USER「从细节分析输的对手的原因和就赢了一点的对手的情况」:逐局解剖真实天梯回放。
#   A 双方原动作重放(kagsim + 原局店序)→ 遥测:逐日钱、各品类卖出件数与近似收入(Δ件数 × 步前价)、产量、支出、雇工花费、被拒买单 / 雇工、仓满丢弃;核对终局钱 = 原局。
#   B 观测:开局签名、逐日畜群、动物消失事件、第 23 步现金。
#   C 我方包对冻结对手带重放(同 loss_regression)记内部决策:镜像锁日志、再选、影子失效、前瞻档、现金底线触发;核对差额 = 原局。
#   用法: PKG=<我方包> python intent/game_autopsy.py <sub>:<ep>[,<ep>] ...
import os, sys, json, collections, importlib.util, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
PKGS = {'56608433': '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h49_tet.py', '56624172': '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h50_tet.py',
        '56604068': '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h47_tet.py', '56597203': '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h41c_tet.py'}


def herd(ob, s):
    c = collections.Counter()
    for row in ob['farms'][s]['tiles']:
        for x in row:
            if isinstance(x, dict) and x.get('animal'):
                c[x['animal']] += 1
    return c


def autopsy(args):
    import kagsim
    sub, ep, pkg = args
    J = json.load(open('/mnt/d/kaggle/data/ladder_%s/%s.json' % (sub, ep)))
    ST = J['steps']
    r = {str(x['ep']): x for x in json.load(open('/mnt/d/kaggle/data/ladder_%s/rows.json' % sub))}[ep]
    rw = [ST[-1][s].get('reward') for s in (0, 1)]
    me = 0 if abs((rw[0] or 0) - r['my_reward']) < 1 else 1
    op = 1 - me
    seed = int(J['info'].get('seed') or (J.get('configuration') or {}).get('seed'))
    shops = ST[-1][0]['observation']['town']['unlocked_shops']
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    out = {'ep': ep, 'sub': sub, 'me': me, 'opp_team': r['opp_team'], 'opp_score': r['opp_score'], 'real': (rw[me], rw[op]), 'shops': shops[:3]}
    out['open_opp'] = json.dumps(acts[op][0].get('market'))[:80]
    # A 双方原动作重放 + 遥测
    kagsim.set_shop_schedule(shops)
    g = kagsim.Game(seed)
    money = {0: [], 1: []}
    rev_item = {0: collections.Counter(), 1: collections.Counter()}
    prev_sold = {s: dict(g.telemetry(s)['sold_by_item']) for s in (0, 1)}
    for t in range(719):
        o = g.observe(0)
        px = o['market']['prices']
        if t % 24 == 0:
            for s in (0, 1):
                money[s].append(o['farms'][s]['money'])
        g.step(acts[0][t], acts[1][t])
        for s in (0, 1):
            sb = g.telemetry(s)['sold_by_item']
            for it in ITEMS:
                d = sb.get(it, 0) - prev_sold[s].get(it, 0)
                if d > 0:
                    rev_item[s][it] += d * float(px.get(it, 0))
            prev_sold[s] = dict(sb)
    f = g.observe(0)['farms']
    out['replay_ok'] = abs(f[me]['money'] - rw[me]) < 1 and abs(f[op]['money'] - rw[op]) < 1
    for nm, s in (('me', me), ('op', op)):
        tel = g.telemetry(s)
        out[nm] = {'money_d': money[s], 'rev': round(tel['sell_revenue']), 'spend': round(tel['total_spend']), 'hire_paid': round(tel['hire_paid']),
                   'sold': {k: int(v) for k, v in tel['sold_by_item'].items() if v}, 'prod': {k: int(v) for k, v in tel['produced_by_item'].items() if v},
                   'rev_item': {k: round(v) for k, v in rev_item[s].items()}, 'discard': int(tel['shed_discarded_units']),
                   'refused': {k: tel[k] for k in ('refused_hire', 'refused_buy_seed', 'refused_buy_animal', 'refused_buy_product', 'refused_buy_land') if tel[k]},
                   'dead_sell': int(tel['sell_dead_units'])}
    kagsim.set_shop_schedule([])
    # B 观测:畜群 / 消失事件 / 现金
    prev = {me: herd(ST[0][0]['observation'], me), op: herd(ST[0][0]['observation'], op)}
    ev = {me: [], op: []}
    for t in range(1, len(ST)):
        for s in (me, op):
            cur = herd(ST[t][0]['observation'], s)
            for k in prev[s]:
                if cur[k] < prev[s][k]:
                    ev[s].append((t, k, cur[k] - prev[s][k]))
            prev[s] = cur
    out['herd'] = {nm: {d: dict(herd(ST[d * 24][0]['observation'], s)) for d in (6, 9, 15, 21, 27)} for nm, s in (('me', me), ('op', op))}
    out['flee'] = {'me': ev[me][:6], 'op': ev[op][:6]}
    out['cash23'] = (ST[23][0]['observation']['farms'][me]['money'], ST[23][0]['observation']['farms'][op]['money'])
    # C 我方包对冻结对手带重放
    if pkg:
        spec = importlib.util.spec_from_file_location('ours_%s' % ep, pkg)
        A = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(A)
        try:
            A._state.clear()
        except Exception:
            pass
        kagsim.set_shop_schedule(shops)
        g = kagsim.Game(seed)
        for t in range(719):
            o = g.observe(me)
            o['step'] = t
            try:
                a = A.agent(o, None)
            except Exception:
                a = dict(PASS)
            aa = {me: a, op: acts[op][t]}
            g.step(aa[0], aa[1])
        f = g.observe(0)['farms']
        kagsim.set_shop_schedule([])
        j1 = getattr(A, '_J1', {}) or {}
        out['ours'] = {'margin': f[me]['money'] - f[op]['money'],
                       'mlock': [(x.get('step'), x.get('act'), x.get('lead'), x.get('ndiff')) for x in (j1.get('mlock') or [])],
                       'repicks': [(x.get('step'), x.get('from'), x.get('to')) for x in (j1.get('repicks') or [])][:6],
                       'sh': {k: v for k, v in (getattr(A, '_SH', {}) or {}).items() if k in ('on', 'off_at')},
                       'sh2': {k: v for k, v in (getattr(A, '_SH2', {}) or {}).items() if k in ('on', 'off_at')},
                       'look': (getattr(A, '_ALK', {}) or {}).get('log'),
                       'cash_guard': (getattr(A, '_state', {}) or {}).get('cash_guard'),
                       'route': (getattr(A, '_state', {}) or {}).get('route')}
    return out


if __name__ == '__main__':
    pkg = os.environ.get('PKG', '')
    jobs = []
    for a in sys.argv[1:]:
        sub, eps = a.split(':')
        pk = pkg or PKGS.get(sub, '')
        jobs += [(sub, ep, pk) for ep in eps.split(',')]
    with mp.Pool(int(os.environ.get('NPROC', '5')), maxtasksperchild=1) as pool:
        R = pool.map(autopsy, jobs, chunksize=1)
    json.dump(R, open('/mnt/d/kaggle/data/analysis/_autopsy_%s.json' % os.environ.get('TAG', 'x'), 'w'), default=str)
    for o in R:
        m, p = o['me'], o['op']
        d = [a - b for a, b in zip(m['money_d'], p['money_d'])]
        first = next((i for i, x in enumerate(d) if abs(x) > 1000), None)
        print('==== 局 %s 对手 %s(%.0f)终局 我 %.0f 对手 %.0f 差 %+.0f | 重放吻合 %s | 对手开局 %s' % (
            o['ep'], o['opp_team'], o['opp_score'], o['real'][0], o['real'][1], o['real'][0] - o['real'][1], o['replay_ok'], o['open_opp']))
        print('   逐 3 日钱差:', [int(d[i]) for i in range(0, 30, 3)], '| 首次 |差|>1k 在 d%s' % first, '| 第 23 步现金 我/对手', o['cash23'])
        print('   收入 我 %d / 对手 %d | 支出 我 %d / 对手 %d | 雇工费 我 %d / 对手 %d | 丢弃 我 %d / 对手 %d | 被拒 我 %s 对手 %s' % (
            m['rev'], p['rev'], m['spend'], p['spend'], m['hire_paid'], p['hire_paid'], m['discard'], p['discard'], m['refused'], p['refused']))
        dif = {k: m['rev_item'].get(k, 0) - p['rev_item'].get(k, 0) for k in set(m['rev_item']) | set(p['rev_item'])}
        print('   分品收入差(我−对手):', dict(sorted(dif.items(), key=lambda kv: kv[1])), '| 卖出件 我', m['sold'], '对手', p['sold'])
        print('   畜群 d9/d15/d27 我', [o['herd']['me'][dd] for dd in (9, 15, 27)], '对手', [o['herd']['op'][dd] for dd in (9, 15, 27)], '| 消失 我', o['flee']['me'], '对手', o['flee']['op'])
        if o.get('ours'):
            u = o['ours']
            print('   我方决策(重放差 %+.0f):锁 %s | 再选 %s | 影子 %s 影子2 %s | 前瞻 %s | 现金底线 %s | 路线 %s' % (
                u['margin'], u['mlock'], u['repicks'], u['sh'], u['sh2'], u['look'], u['cash_guard'], u['route']))
