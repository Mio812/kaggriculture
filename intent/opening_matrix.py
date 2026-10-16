# -*- coding: utf-8 -*-
# 0914 开局矩阵:我方开局候选 × 对手 d0-d1 真实录带(天梯回放对手 + v3 精英路线各开局变体), kagsim 跑 48 步,
#   记我方 d0h23 钱 / d1h0 雇工是否成功(单位数) / d1h23 钱, 与对手同项。目的:找一个对任何开局都不掉到 $4 以下的开局, 并看能否把标准泵开局的对手推下刀锋。
import sys, json, glob, copy, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
R0 = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani.json'))['routes']['0']
V3 = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v3.json'))['routes']
N = 48


def clip(T): return [{'farmer': list(a.get('farmer') or ['PASS']), 'hands': [list(h) for h in (a.get('hands') or [])], 'market': [list(m) for m in (a.get('market') or [])]} for a in T[:N]]


# 对手集合
opps = []
for fn in sorted(glob.glob('/mnt/d/kaggle/data/ladder_562*/1*.json')) + ['/mnt/d/download/108793594.json']:
    j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    T = [((st[t + 1][op].get('action')) or PASS) for t in range(N)]
    opps.append(('L:' + str(names[op])[:14], clip(T), int(j['info']['seed'])))
seen = set(o[1][0]['market'].__repr__() + o[1][1]['market'].__repr__() for o in opps)
for k, T in V3.items():
    key = repr([list(m) for m in T[0].get('market', [])]) + repr([list(m) for m in T[1].get('market', [])])
    if key in seen: continue
    seen.add(key); opps.append(('v3:' + k, clip(T), 1000003))
print('对手 d0-d1 录带 %d 条' % len(opps))
for nm, T, _ in opps: print('  %-18s step0 %s | step1 %s' % (nm, T[0]['market'], [m for m in T[1]["market"] if m and m[0] not in ("HIRE",)][:4]))

# 我方候选:基于路线 0 的 d0-d1, 只改 step0/1 的小麦单
base = clip(R0)
hire_anim = [m for m in base[1]['market'] if m[0] in ('HIRE', 'BUY_ANIMAL')]
C = collections.OrderedDict()
C['C0 标准泵 13/30/卖30;卖13/买5'] = (base[0]['market'], base[1]['market'])
C['C1 买5@0'] = ([['BUY_PRODUCT', 'WHEAT', 5]], hire_anim)
C['C2 买5@1'] = ([], [['BUY_PRODUCT', 'WHEAT', 5]] + hire_anim)
C['C3 买13@0(不卖)'] = ([['BUY_PRODUCT', 'WHEAT', 13]], hire_anim)
C['C5 Shiji 13/10/卖30;卖13/买5'] = ([['BUY_PRODUCT', 'WHEAT', 13], ['BUY_PRODUCT', 'WHEAT', 10], ['SELL', 'WHEAT', 30]], base[1]['market'])
C['C6 13/10/卖18;买5'] = ([['BUY_PRODUCT', 'WHEAT', 13], ['BUY_PRODUCT', 'WHEAT', 10], ['SELL', 'WHEAT', 18]], [['BUY_PRODUCT', 'WHEAT', 0]] + hire_anim)
C['C7 13/卖13/13'] = ([['BUY_PRODUCT', 'WHEAT', 13], ['SELL', 'WHEAT', 13], ['BUY_PRODUCT', 'WHEAT', 13]], hire_anim)
C['C8 5/10/卖15'] = ([['BUY_PRODUCT', 'WHEAT', 5], ['BUY_PRODUCT', 'WHEAT', 10], ['SELL', 'WHEAT', 15]], [['BUY_PRODUCT', 'WHEAT', 5]] + hire_anim)
C['C9 13/30/卖30;卖13/买5 + 0占位'] = ([['BUY_PRODUCT', 'WHEAT', 0], ['BUY_PRODUCT', 'WHEAT', 13], ['BUY_PRODUCT', 'WHEAT', 30], ['SELL', 'WHEAT', 30]], base[1]['market'])
if len(sys.argv) > 1:
    C = collections.OrderedDict((k, v) for k, v in C.items() if k.split()[0] in sys.argv[1:])


def run(mine, opp, seed, my_seat):
    g = kagsim.Game(seed); rec = {}
    for t in range(N):
        a, b = (mine[t], opp[t]) if my_seat == 0 else (opp[t], mine[t])
        g.step(a, b)
        if t in (23, 24, 47):
            for s, tag in ((my_seat, 'me'), (1 - my_seat, 'op')):
                o = g.observe(s); rec[(tag, t)] = (o['farms'][s]['money'], len(o['private']['inventories']), g.telemetry(s)['refused_hire'])
    return rec


print()
print('候选 | 席 | 对手 | 我 d0h23钱 d1雇(单位/拒) d1h23钱 | 对手 同')
summary = {}
for cname, (m0, m1) in C.items():
    mine = copy.deepcopy(base); mine[0]['market'] = [list(m) for m in m0]; mine[1]['market'] = [list(m) for m in m1]
    rows = []
    for nm, opp, seed in opps:
        for my_seat in (0, 1):
            r = run(mine, opp, seed, my_seat)
            rows.append((nm, my_seat, r))
    me23 = [r[('me', 23)][0] for _, _, r in rows]; me_ref = sum(1 for _, _, r in rows if r[('me', 24)][2] > 0); op_ref = sum(1 for _, _, r in rows if r[('op', 24)][2] > 0)
    me47 = [r[('me', 47)][0] for _, _, r in rows]
    summary[cname] = (min(me23), sum(me23) / len(me23), me_ref, op_ref, sum(me47) / len(me47), len(rows))
    for nm, my_seat, r in rows:
        if r[('me', 24)][2] > 0 or r[('op', 24)][2] > 0 or r[('me', 23)][0] < 15 or len(sys.argv) > 1:
            print('%-28s | %d | %-18s | 我 %5.0f u%d/拒%d %5.0f | 对 %5.0f u%d/拒%d %5.0f' % (cname, my_seat, nm, r[('me', 23)][0], r[('me', 24)][1], r[('me', 24)][2], r[('me', 47)][0], r[('op', 23)][0], r[('op', 24)][1], r[('op', 24)][2], r[('op', 47)][0]))
print()
print('%-30s | d0h23钱 min / 均 | 我方 d1 拒雇局数 | 对手 d1 拒雇局数 | 我 d1h23 钱均 | n' % '候选')
for k, v in summary.items(): print('%-30s | %5.0f / %5.0f | %2d | %2d | %6.0f | %d' % (k, v[0], v[1], v[2], v[3], v[4], v[5]))
