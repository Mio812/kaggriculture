# 我方动作构成逐日对照(与普查 F1 的 op_* 中位同尺): python op_trace.py A.py B.py seed [days]
# 每天: 各动作计数(farmer+hands) | h23 欠账: 未喂/未照料/未收肥 动物数, 未浇 莓/麦/瓜 数 | 单位数
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA, kagsim
A, B, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
DAYS = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else [4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28]
a = GA.load_agent(os.path.join(GA.DEV, A), 'a'); b = GA.load_agent(os.path.join(GA.DEV, B), 'b')
g = kagsim.Game(seed)
KEYS = ['WATER', 'PLANT', 'HARVEST', 'FEED', 'CARE', 'FERTILIZE', 'COLLECT_FERTILIZER', 'DROP', 'PICKUP', 'PLACE', 'BUILD', 'MOVE', 'PASS']
def op_name(act):
    if not act: return 'PASS'
    k = act[0] if isinstance(act, (list, tuple)) else act
    if k.startswith('MOVE'): return 'MOVE'
    if k.startswith('BUILD'): return 'BUILD'
    if k.startswith('PLACE'): return 'PLACE'
    if k.startswith('PICKUP') or k.startswith('TAKE'): return 'PICKUP'
    return k if k in KEYS else k
cnt = collections.Counter(); cntB = collections.Counter(); other = set()
def debt(o, seat):
    f = o['farms'][seat]; unfed = uncared = unfert = 0; unw = collections.Counter()
    for row in f['tiles']:
        for t in row:
            if not isinstance(t, dict): continue
            if t.get('kind') in ('PASTURE', 'COOP') and t.get('animal'):
                unfed += not t.get('fed_today', False); uncared += not t.get('cared_today', False); unfert += bool(t.get('fertilizer_available', False))
            elif t.get('kind') == 'PLANT' and not t.get('watered_today', False):
                unw[t.get('crop', '?')[:2]] += 1
    return unfed, uncared, unfert, dict(unw)
hdr = ' '.join('%5s' % k.replace('COLLECT_FERTILIZER', 'COLL').replace('FERTILIZE', 'FERT').replace('HARVEST', 'HARV')[:5] for k in KEYS)
print('day units | %s | 欠: 未喂 未照 未收肥 未浇{莓 麦 瓜} | $' % hdr)
for si in range(720):
    o0, o1 = g.observe(0), g.observe(1)
    A0 = a.agent(o0); B1 = b.agent(o1)
    for act in [A0.get('farmer')] + list(A0.get('hands', [])):
        n = op_name(act); cnt[n] += 1
        if n not in KEYS: other.add(n)
    for act in [B1.get('farmer')] + list(B1.get('hands', [])):
        n = op_name(act); cntB[n] += 1
        if n not in KEYS: other.add(n)
    if si % 24 == 23:
        d = si // 24
        if d in DAYS:
            unfed, uncared, unfert, unw = debt(o0, 0)
            n_units = 1 + len(o0['farms'][0]['hands'])
            print('%3d  %2d   | %s | %2d %2d %2d  %s | %d' % (d, n_units, ' '.join('%5d' % cnt.get(k, 0) for k in KEYS), unfed, uncared, unfert, unw, o0['farms'][0]['money']))
            unfedB, uncaredB, unfertB, unwB = debt(o1, 1); nB = 1 + len(o1['farms'][1]['hands'])
            print('  B  %2d   | %s | %2d %2d %2d  %s | %d' % (nB, ' '.join('%5d' % cntB.get(k, 0) for k in KEYS), unfedB, uncaredB, unfertB, unwB, o1['farms'][1]['money']))
        cnt = collections.Counter(); cntB = collections.Counter()
    g.step(A0, B1)

print('非标准动作名:', sorted(other))
