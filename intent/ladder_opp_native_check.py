# -*- coding: utf-8 -*-
# 0926: h26 天梯 2200+ 真实局里, 对手在 216/288 的农场键是否等于其前两店对应的 tetsutani 原生路线记录键(= 裸克隆一直跑原生路线)。
import sys, os, json, glob, importlib.util, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
spec = importlib.util.spec_from_file_location('m', '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h28_tet.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m._hybrid_load(); ns = m._HY['ns']; keys = m._R.get('state_keys') or {}; idmap = m._R.get('v43_idmap') or {}
MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def native_oid(shops):
    s2 = tuple(shops[:2]); use_new = s2.count('YARN_STORE') <= 0
    vid = ns['_R108_SHOP_ROUTES'].get(s2, 100) if use_new else ns['_R110_OLD_SHOPS'].get(s2, 0)
    vid = ns['_V92_TABLE'].get(s2, vid)
    return vid if vid < 13 else int(idmap.get(str(vid), -1))
for sub in sys.argv[1:] or ['56554227']:
    for fp in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % sub)):
        J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; mine = [s for s in (0, 1) if names[s] in MY]
        if len(mine) != 1: continue
        me = mine[0]; op = 1 - me; ST = J['steps']; seed = J['info'].get('seed') or (J.get('configuration') or {}).get('seed')
        shops = ST[-1][0]['observation']['town']['unlocked_shops']
        acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
        oid = native_oid(shops); kagsim.set_shop_schedule(shops); g = kagsim.Game(int(seed)); out = []
        for t in range(361):
            if t in (144, 216, 288, 360):
                o = g.observe(op); o['player'] = op; om = g.observe(me); om['player'] = me
                k = m._j1_key(o); nd, lead = 0, 0
                a = [[m._j1_cell(x) for x in row] for row in o['farms'][op]['tiles']]; b = [[m._j1_cell(x) for x in row] for row in o['farms'][me]['tiles']]
                nd = sum(1 for y in range(10) for x in range(10) if a[y][x] != b[y][x]); lead = o['farms'][me]['money'] - o['farms'][op]['money']
                out.append('%d:%s/nd%d' % (t, 'N' if (keys.get(str(oid)) or {}).get(str(t)) == k else '-', nd))
            if t < 360: g.step(acts[0][t], acts[1][t])
        kagsim.set_shop_schedule([])
        fin = ST[-1][0]['observation']['farms']
        print('%s %-22s %s 终局差 %+7.0f | %s' % (os.path.basename(fp)[:9], names[op][:22], 'W' if fin[me]['money'] > fin[op]['money'] else 'L', fin[me]['money'] - fin[op]['money'], ' '.join(out)))
