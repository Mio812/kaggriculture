# -*- coding: utf-8 -*-
# 顶尖数据挖掘(0914):精英池录带按开局(1-143 步农场动作)聚成家族, 每条在 kagsim 里回放(对手 PASS, 原 seed)取 telemetry 精确产量/销量/支出,
#   加上动作统计(买地日/雇工/买畜/种植/收割/施肥/卖单), 按家族汇总均值, 与我们的路线 0 对照。输出 reports/family_fingerprint.md。
import os, sys, json, glob, hashlib, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
def farm(a): return json.dumps({'f': a.get('farmer') or ['PASS'], 'h': [list(h) for h in (a.get('hands') or [])]}, sort_keys=True)


def fingerprint(T, seed):
    g = kagsim.Game(int(seed))
    land = []; hires = collections.Counter(); animals = collections.Counter(); plants = collections.Counter(); harv = 0; fert = 0; water = 0; care = 0; feed = 0; moves = 0; passes = 0
    sells = collections.Counter(); buy_wheat = 0; buy_fert = 0; money_d = {}
    for t in range(719):
        a = T[t] if t < len(T) else PASS
        for m in (a.get('market') or []):
            if not m: continue
            if m[0] == 'BUY_LAND': land.append(t // 24)
            elif m[0] == 'HIRE': hires[t // 24] += 1
            elif m[0] == 'BUY_ANIMAL' and len(m) > 2: animals[m[1]] += int(m[2])
            elif m[0] == 'BUY_PRODUCT' and len(m) > 2:
                if m[1] == 'WHEAT': buy_wheat += int(m[2])
                if m[1] == 'FERTILIZER': buy_fert += int(m[2])
            elif m[0] == 'SELL' and len(m) > 2 and int(m[2]) < 500: sells[m[1]] += int(m[2])
        for u in [a.get('farmer') or ['PASS']] + list(a.get('hands') or []):
            if not u: continue
            op = u[0]
            if op == 'PLANT' and len(u) > 1: plants[u[1]] += 1
            elif op == 'HARVEST': harv += 1
            elif op == 'FERTILIZE': fert += 1
            elif op == 'WATER': water += 1
            elif op == 'CARE': care += 1
            elif op == 'FEED': feed += 1
            elif op in ('NORTH', 'SOUTH', 'EAST', 'WEST'): moves += 1
            elif op == 'PASS': passes += 1
        g.step(a, PASS)
        if t % 24 == 23: money_d[t // 24] = g.observe(0)['farms'][0]['money']
    tel = g.telemetry(0); f = g.observe(0)['farms'][0]
    n_anim = collections.Counter()
    for y in range(10):
        for x in range(10):
            tt = f['tiles'][y][x]
            if isinstance(tt, dict) and tt.get('animal'): n_anim[tt['animal']] += 1
    return {'land': land, 'hires_day': sum(hires.values()) / 30.0, 'peak_crew': max(hires.values()) if hires else 0, 'animals_bought': dict(animals), 'animals_end': dict(n_anim),
            'plants': dict(plants), 'harv': harv, 'fert': fert, 'water': water, 'care': care, 'feed': feed, 'moves': moves, 'passes': passes,
            'produced': tel['produced_by_item'], 'sold': tel['sold_by_item'], 'discarded': tel.get('shed_discarded_units', 0), 'revenue': tel['sell_revenue'], 'spend': tel['total_spend'],
            'buy_wheat': buy_wheat, 'buy_fert': buy_fert, 'money': f['money'], 'money_d10': money_d.get(10, 0), 'money_d20': money_d.get(20, 0), 'quads': len(f.get('unlocked_quadrants') or [])}


if __name__ == '__main__':
    R = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani.json')); R0 = R['routes']['0']
    pre0 = hashlib.md5('|'.join(farm(R0[t]) for t in range(1, 144)).encode()).hexdigest()[:8]
    fams = collections.defaultdict(list)
    for f in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_elite/*.json')):
        P = json.load(open(f)); T = P.get('tape') or []
        if len(T) < 719: continue
        h = hashlib.md5('|'.join(farm(T[t]) for t in range(1, 144)).encode()).hexdigest()[:8]
        fams[h].append((P, T))
    rows = []
    def agg(key, members):
        fps = [fingerprint(T, P['seed']) for P, T in members]
        names = collections.Counter(P.get('name') for P, T in members).most_common(2)
        n = len(fps)
        mean = lambda k: sum(fp[k] for fp in fps) / n
        prod = {it: sum(fp['produced'].get(it, 0) for fp in fps) / n for it in ITEMS}
        sold = {it: sum(fp['sold'].get(it, 0) for fp in fps) / n for it in ITEMS}
        plants = collections.Counter()
        for fp in fps:
            for k, v in fp['plants'].items(): plants[k] += v / n
        an = collections.Counter()
        for fp in fps:
            for k, v in fp['animals_end'].items(): an[k] += v / n
        land = collections.Counter(d for fp in fps for d in fp['land'])
        return {'key': key, 'n': n, 'names': names, 'score': (min(round(P.get('min_score') or 0) for P, T in members), max(round(P.get('min_score') or 0) for P, T in members)),
                'money': mean('money'), 'm10': mean('money_d10'), 'm20': mean('money_d20'), 'revenue': mean('revenue'), 'spend': mean('spend'), 'hires_day': mean('hires_day'), 'peak': mean('peak_crew'),
                'land': {d: round(c / n, 1) for d, c in sorted(land.items())}, 'animals': dict(an), 'plants': dict(plants), 'produced': prod, 'sold': sold, 'harv': mean('harv'), 'fert': mean('fert'), 'water': mean('water'), 'care': mean('care'), 'feed': mean('feed'), 'moves': mean('moves'), 'passes': mean('passes'), 'buy_wheat': mean('buy_wheat'), 'buy_fert': mean('buy_fert'), 'discarded': mean('discarded'), 'quads': mean('quads')}
    out = [agg('OUR route0', [({'seed': 1000003, 'name': 'route0', 'min_score': 0}, R0)])]
    for h, members in sorted(fams.items(), key=lambda kv: -len(kv[1])):
        if len(members) >= 2: out.append(agg(h + (' (=血统)' if h == pre0 else ''), members))
    lines = ['# 顶尖家族指纹(精英池, kagsim 对 PASS 回放, telemetry 精确产量; 0914)', '']
    hdr = '| 家族 | n | 队 | 分 | 终局钱(对PASS) | d10/d20 钱 | 收入/支出 | 雇/日·峰 | 买地日 | 畜(终) | 种植(次) | 产量 麦/萝/番/莓/瓜/蛋/奶/毛/肥 | 收/施/浇/喂/照/走/PASS | 买麦/买肥/丢弃 |'
    lines += [hdr, '|' + '---|' * 14]
    for r in out:
        pr = r['produced']; pl = r['plants']
        lines.append('| %s | %d | %s | %s | %.0f | %.0f/%.0f | %.0f/%.0f | %.1f·%.0f | %s | %s | %s | %s | %.0f/%.0f/%.0f/%.0f/%.0f/%.0f/%.0f | %.0f/%.0f/%.0f |' % (
            r['key'], r['n'], ','.join('%s×%d' % (str(k)[:10], v) for k, v in r['names']), '%d-%d' % r['score'], r['money'], r['m10'], r['m20'], r['revenue'], r['spend'], r['hires_day'], r['peak'],
            ' '.join('d%d×%.1f' % (d, c) for d, c in r['land'].items()), ' '.join('%s%.0f' % (k[:2], v) for k, v in r['animals'].items()),
            ' '.join('%s%.0f' % (k[:2], v) for k, v in sorted(pl.items())), '/'.join('%.0f' % pr[it] for it in ITEMS),
            r['harv'], r['fert'], r['water'], r['feed'], r['care'], r['moves'], r['passes'], r['buy_wheat'], r['buy_fert'], r['discarded']))
    open('/mnt/d/kaggle/data/reports/family_fingerprint.md', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
