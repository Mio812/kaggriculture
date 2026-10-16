# -*- coding: utf-8 -*-
# 卫星农场调试:同 seed 下 有/无 VT7_SAT 各跑一局(对手 = 镜像 vT7d 或 PASS), 打印决策候选、承诺(作物/开块日/净收益投影)、逐日块格状态与钱差。
import os, sys, json, traceback
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
seed = int(os.environ.get('SEED', '1000003')); mirror = os.environ.get('MIRROR', '1') == '1'
base = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1', 'VT7_DEAD_STOCK': '1'}
extra = dict(kv.split('=', 1) for kv in os.environ.get('SAT_ENV', 'VT7_SAT=1').split(',') if '=' in kv)
def load(tag, ex):
    for k in list(os.environ):
        if k.startswith('VT7_'): os.environ.pop(k)
    os.environ.update(base); os.environ.update(ex)
    return GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', tag)
B = load('sat', extra); A = load('nosat', {}); O = load('opp', {}) if mirror else None
_orig = B._satellite
def wrapped(obs, step, T, a, mkt):
    try: return _orig(obs, step, T, a, mkt)
    except Exception:
        traceback.print_exc(); raise
B._satellite = wrapped
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def run(agent, label):
    g = kagsim.Game(seed); sold = 0; md = {}
    for t in range(719):
        o = g.observe(0); act = agent.agent(o); ob = g.observe(1); oact = O.agent(ob) if O else PASS
        sat = agent._state.get('sat') if label == 'sat' else None
        if sat and t % 24 == 0 and t // 24 >= sat['start']:
            crop = sat['crop']
            for m in (act.get('market') or []):
                pass
        g.step(act, oact)
        o2 = g.observe(0)
        if t % 24 == 23 or t == 718: md[t // 24] = o2['farms'][0]['money']
        if label == 'sat' and t % 24 == 23 and 14 <= t // 24 <= 29:
            f = o2['farms'][0]; sat = agent._state.get('sat')
            if sat:
                crop = sat['crop']; row = []
                for (x, y) in [(5, 5), (7, 5), (9, 5), (5, 6), (7, 6), (9, 6)]:
                    tt = f['tiles'][y][x]
                    row.append(('%s%d%s' % (crop[:1], int(tt.get('yield_units', 0)), 'w' if tt.get('watered_today') else '')) if isinstance(tt, dict) and tt.get('crop') == crop else (tt.get('kind', '?')[:2] if isinstance(tt, dict) else str(tt)[:2]))
                print('  d%2d %s@%d kind=%-10s idx=%s 钱 %7.0f 仓%s %2d 种子 %s | %s' % (t // 24, crop[:3], sat['start'], sat['days'].get(t // 24), sat.get('idx'), f['money'], crop[:3], (o2['private']['shed'] or {}).get(crop, 0), o2['private']['seeds'].get(crop), ' '.join(row)))
    return g.observe(0)['farms'][0]['money'], g.observe(0)['farms'][1]['money'], md
mb, ob_, db = run(B, 'sat')
st = B._state
print('决策候选(承诺时):', [(round(n), c, round(r), round(k), rate) for n, c, r, k, rate in (st.get('sat_log') or [])][:4], '| 承诺:', (st.get('sat') or {}).get('crop') if st.get('sat') else st.get('sat'))
ma, oa, da = run(A, 'nosat')
print('seed %d: 有卫星 终局 %.0f(对手 %.0f) vs 无 %.0f(对手 %.0f)  差 %+.0f | 逐日差 %s' % (seed, mb, ob_, ma, oa, mb - ma, ' '.join('d%d:%+.0f' % (d, db[d] - da[d]) for d in (14, 16, 18, 20, 22, 24, 26, 28, 29))))
