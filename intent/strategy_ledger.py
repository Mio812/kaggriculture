# -*- coding: utf-8 -*-
# 策略台账(USER 0910:「不应该仅学操作, 应该学到策略, 由策略驱动操作」):
#   对每份回放的两席, 逐日(h0 观测)提取策略变量:各作物格数 / 各畜种数 / 已解锁象限 / 现金;当日动作里的 雇工数 / 买种 / 买畜 / 买肥 / 买麦 / 各品卖量 / 首次卖瓜的小时;
#   外加 216 步分支簇(与状态索引一致)、终局钱、胜负、对手簇。输出 index/strategy_ledger.json(每席一行)。
import os, sys, json, glob, time, collections, hashlib
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import tape_states as TS
IDX = '/mnt/d/kaggle/data/index'
CROPS = ('WHEAT', 'STRAWBERRY', 'MELON', 'CARROT', 'TOMATO')
ANIMALS = ('COW', 'SHEEP', 'GOOSE')
PRODUCTS = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')


def day_state(obs, seat):
    f = obs['farms'][seat]
    c = collections.Counter()
    for row in f['tiles']:
        for x in row:
            if isinstance(x, dict):
                k = x.get('kind')
                if k == 'PLANT':
                    c['crop:' + str(x.get('crop'))] += 1
                elif k in ('PASTURE', 'COOP'):
                    c['animal:' + str(x.get('animal'))] += 1
                elif k == 'WEED':
                    c['weed'] += 1
    return {'money': f['money'], 'quads': len(f.get('unlocked_quadrants') or []), 'crops': [c['crop:' + k] for k in CROPS], 'animals': [c['animal:' + k] for k in ANIMALS], 'weeds': c['weed']}


def one(path):
    try:
        j = json.load(open(path)); st = j['steps']
        if len(st) < 720:
            return []
        info = j.get('info') or {}; ep = str(info.get('EpisodeId') or os.path.basename(path).split('.')[0])
        names = info.get('TeamNames') or [None, None]; rew = j.get('rewards') or [None, None]
        seed = info.get('seed')
        rows = []
        for seat in (0, 1):
            days = []
            for d in range(30):
                t = d * 24
                o = st[t][seat].get('observation')
                ds = day_state(o, seat) if o else None
                sells = collections.Counter(); buys = collections.Counter(); hires = 0; first_melon_h = None; sell_rev = collections.Counter()
                for h in range(24):
                    i = t + h
                    if i + 1 >= len(st):
                        break
                    a = st[i + 1][seat].get('action') or {}
                    price = (st[i][0].get('observation') or {}).get('market', {}).get('prices', {})
                    pv = (st[i][seat].get('observation') or {}).get('private') or {}
                    shed = dict(pv.get('shed') or {})
                    for inv in (pv.get('inventories') or []):            # 单位随身库存:路线常在同一步 DROP 进仓再 SELL, 仓存单独看会严重低估成交量
                        for k, v in (inv or {}).items():
                            shed[k] = shed.get(k, 0) + (v or 0)
                    for m in (a.get('market') or []):
                        if not m:
                            continue
                        op = m[0]; item = m[1] if len(m) > 1 else ''; q = int(m[2]) if len(m) > 2 and str(m[2]).lstrip('-').isdigit() else 1
                        if op.startswith('SELL'):
                            q = max(0, min(q, int(shed.get(item, 0) or 0)))      # 「卖 999/2000000」= 清仓单, 按当时持有量封顶(近似成交量)
                            shed[item] = int(shed.get(item, 0) or 0) - q         # 同一步多张同品卖单只能卖一次持有量, 防重复计数
                            sells[item] += q; sell_rev[item] += q * float(price.get(item, 0))
                            if item == 'MELON' and first_melon_h is None:
                                first_melon_h = d * 24 + h
                        elif op == 'HIRE':
                            hires += q
                        else:
                            buys[op + ':' + item] += q
                days.append({'s': ds, 'sell': [sells[p] for p in PRODUCTS], 'rev': [round(sell_rev[p]) for p in PRODUCTS], 'hires': hires,
                             'buy_seed': [buys['BUY_SEED:' + k] for k in CROPS], 'buy_animal': [buys['BUY_ANIMAL:' + k] for k in ANIMALS],
                             'buy_feed': buys['BUY_PRODUCT:WHEAT'], 'buy_fert': buys['BUY_PRODUCT:FERTILIZER'], 'melon_h': first_melon_h})
            b216 = TS.farm_state(st[216][seat]['observation'], seat) if st[216][seat].get('observation') else None
            o216 = TS.farm_state(st[216][1 - seat]['observation'], 1 - seat) if st[216][1 - seat].get('observation') else None
            k144 = TS.farm_state(st[144][seat]['observation'], seat) if st[144][seat].get('observation') else None
            rows.append({'key': '%s_s%d' % (ep, seat), 'name': names[seat], 'seat': seat, 'seed': seed, 'bank': rew[seat], 'opp_bank': rew[1 - seat],
                         'won': 1 if (rew[seat] or 0) > (rew[1 - seat] or 0) else 0, 'c144': (k144['tiles_nw'] + '/' + k144['farmer']) if k144 else None,
                         'c216': b216['tiles_nw'] if b216 else None, 'opp216': o216['tiles_nw'] if o216 else None, 'days': days})
        return rows
    except Exception as e:
        return []


if __name__ == '__main__':
    from multiprocessing import Pool
    t0 = time.time()
    files = sorted(glob.glob('/mnt/d/kaggle/data/daily/*.json')) + sorted(glob.glob('/mnt/d/kaggle/data/ladder_*/1*.json'))
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=20)
    out = []; n = 0
    for r in P.imap_unordered(one, files, chunksize=4):
        out += r; n += 1
        if n % 500 == 0:
            print('  %d/%d [%.0fs]' % (n, len(files), time.time() - t0), flush=True)
    P.close(); P.join()
    json.dump(out, open(IDX + '/strategy_ledger.json', 'w'))
    print('策略台账 %d 席位 [%.0fs] → %s/strategy_ledger.json' % (len(out), time.time() - t0, IDX))
