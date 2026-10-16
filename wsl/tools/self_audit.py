# 自审尺子: python self_audit.py replay.json [replay2.json ...]  —— 只看我方席位(MioValentine), 从回放观测直接数「浪费事件」并折钱
# 类别: 夜丢(按当日价) · 市场单 >10 被截 · 雇工非 h0 到位的单位小时 · 现金闲置(日均余额) · 瓜收割欠产 · 麦收割欠产 · 种子买了没种 ·
#       空转/走到天黑 · 未喂/未照料/顶格 · 莓产出夜未覆盖 · 卖单死单 · 拒买
import sys, os, json, collections
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
MAXH = {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}; INT = {'COW': 2, 'SHEEP': 3, 'GOOSE': 1}; FIRST = {'COW': 8, 'SHEEP': 6, 'GOOSE': 4}
PROD = {'COW': 'MILK', 'SHEEP': 'WOOL', 'GOOSE': 'EGG'}
def audit(path):
    rep = json.load(open(path, encoding='utf-8')); steps = rep['steps']
    names = rep['info'].get('TeamNames'); names = eval(names) if isinstance(names, str) else names
    me = names.index('MioValentine') if 'MioValentine' in names else 0
    R = collections.Counter(); D = collections.Counter()   # counts, dollars
    hire_hours = collections.Counter(); cash_daily = []
    prev_seeds = None; seeds_bought = collections.Counter(); planted = collections.Counter()
    for si in range(len(steps) - 1):
        o = steps[si][0]['observation']; f = o['farms'][me]; priv = steps[si][me]['observation']['private']
        a = steps[si + 1][me].get('action') or {}
        d, h = si // 24, si % 24
        px = o['market']['prices']
        mk = a.get('market') or []
        if len(mk) > 10: R['市场单被截(条)'] += len(mk) - 10; D['市场单被截(条)'] += 0
        for m in mk[:10]:
            if m and m[0] == 'HIRE': hire_hours[h] += 1
            if m and m[0] == 'BUY_SEED' and len(m) > 2: seeds_bought[m[1]] += int(m[2])
        units = [tuple(f['farmer'])] + [tuple(x) for x in f['hands']]
        acts = [a.get('farmer')] + list(a.get('hands') or [])
        for pos, ac in zip(units, acts):
            k = ac[0] if ac else 'PASS'
            if k == 'PASS': R['空转(单位小时)'] += 1
            if k == 'PLANT' and len(ac) > 1: planted[ac[1]] += 1
            if k == 'HARVEST':
                t = f['tiles'][pos[1]][pos[0]]
                if isinstance(t, dict) and t.get('kind') == 'PLANT':
                    yu = t.get('yield_units', 0)
                    if t.get('crop') == 'MELON' and yu < 6: R['瓜欠产(件)'] += 6 - yu; D['瓜欠产(件)'] += (6 - yu) * float(px.get('MELON', 200))
                    if t.get('crop') == 'WHEAT' and yu < 3: R['麦欠产(件)'] += 3 - yu; D['麦欠产(件)'] += (3 - yu) * float(px.get('WHEAT', 25))
        if h == 23:
            cash_daily.append(f['money'])
            # 动物欠账
            for row in f['tiles']:
                for t in row:
                    if isinstance(t, dict) and t.get('animal'):
                        sp = t['animal']; age = d + 1 - t.get('placed_day', d) - FIRST[sp]; pp = float(px.get(PROD[sp], 50))
                        if not t.get('fed_today'): R['未喂(动物日)'] += 1; D['未喂(动物日)'] += pp
                        if not t.get('cared_today') and t.get('fed_today'): R['未照料(动物日)'] += 1; D['未照料(动物日)'] += pp
                        if age >= 0 and age % INT[sp] == 0 and t.get('yield_units', 0) >= MAXH[sp]: R['顶格丢产(件)'] += 1; D['顶格丢产(件)'] += pp
                    if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY':
                        age = d - t['planted_day']
                        if age >= 9 and (age - 9) % 2 == 0 and (age - 9) // 2 < 4:
                            fu = t.get('fertilized_until_day', -1); w = t.get('watered_today', False)
                            if not (fu >= d and w): R['莓产出夜未覆盖(件)'] += 1; D['莓产出夜未覆盖(件)'] += float(px.get('STRAWBERRY', 150))
            # 夜丢: 仓+背 − 次日 h0 仓
            load = collections.Counter(priv['shed'])
            for iv in priv['inventories']: load.update(iv)
            nxt = steps[si + 1][me]['observation']['private']['shed'] if si + 1 < len(steps) else {}
            for k, v in load.items():
                lost = v - nxt.get(k, 0)
                if lost > 0 and k not in ('COW', 'SHEEP', 'GOOSE'): R['夜丢(件)'] += lost; D['夜丢(件)'] += lost * float(px.get(k, 20))
        # 走到天黑: 该单位当天最后一个非 PASS 动作是 MOVE 且之后无动作 —— 近似: h>=20 的 MOVE
        if h >= 20:
            for ac in acts:
                if ac and ac[0] in MOVES: R['h20+走步(单位小时)'] += 1
    hired_late = sum(v * h for h, v in hire_hours.items())
    R['雇工非h0(单位小时)'] = hired_late
    unplanted = sum(seeds_bought.values()) - sum(planted.values())
    R['种子买了没种(袋)'] = max(0, unplanted)
    fin = steps[-1][0]['observation']['farms'][me]['money']
    idle_cash = sum(cash_daily[10:26]) / max(1, len(cash_daily[10:26]))
    return os.path.basename(path).split('.')[0], fin, R, D, idle_cash, dict(hire_hours)
def main():
    tot = collections.Counter(); totD = collections.Counter(); n = 0
    for p in sys.argv[1:]:
        try: ep, fin, R, D, idle, hh = audit(p)
        except Exception as e: print('ERR', p, str(e)[:80]); continue
        n += 1; tot.update(R); totD.update(D)
        print('== %s 终钱 %.0f | d10-25 日终现金均 %.0f | 雇工小时分布 %s' % (ep, fin, idle, dict(sorted(hh.items()))))
        print('   ' + '  '.join('%s %d($%.0f)' % (k, R[k], D.get(k, 0)) for k in sorted(R, key=lambda k: -D.get(k, 0))))
    if n:
        print('\n== 合计 %d 局 均值/局(件数 · $) ==' % n)
        for k in sorted(tot, key=lambda k: -totD.get(k, 0)):
            print('   %-22s %7.1f   $%6.0f' % (k, tot[k] / n, totD.get(k, 0) / n))
if __name__ == '__main__':
    main()
