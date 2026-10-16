# -*- coding: utf-8 -*-
# 草莓结算夜审计(0915):重放动作, 在 9/11/13/15 龄的夜里看每格 (当日浇过?, 施肥中?) 组合 ⇒ +2 还是 +1。用法: RID=0 ACTS=... python intent/straw_events.py
import os, sys, json, array, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite, compiler
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
RID = int(os.environ.get('RID', '0')); plan = json.load(open('/mnt/d/kaggle/data/index/plan_route%d.json' % RID)); SHOPS = plan['shops']
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2))
TAPE = ROUTES[RID] if (RID in NOSW or RID >= 13) else ROUTES[RID][:ES] + ROUTES[ER][ES:]
OURS = json.load(open(os.environ.get('ACTS', '/mnt/d/kaggle/data/index/compiled_route%d.json' % RID)))
PASS = compiler.PASS; REC = C['REC']
def run(acts, name):
    kglite.set_shop_schedule(SHOPS); L = kglite.Lite(1000003); R = kglite.encode_tape(acts, 719, C); Z = kglite.encode_tape([PASS], 1, C)
    combo = collections.Counter(); fert_age = collections.Counter()
    for t in range(719):
        if t % 24 == 23:
            st = compiler.State(L.observe_flat(), C, 0); day = t // 24
            for y in range(10):
                for x in range(10):
                    tt = st.tile(x, y)
                    if tt['kind'] == compiler.T_PLANT and compiler.CROP_NAME[tt['what']] == 'WHEAT' and os.environ.get('WHEAT'):
                        age = day - tt['planted']
                        if age in (0, 1, 2, 3, 4): combo[('W', age, 'W' if tt['watered'] else 'w', 'F' if tt['fert_until'] >= day else 'f', 'y%d' % tt['yield'])] += 1
                    if tt['kind'] == compiler.T_PLANT and compiler.CROP_NAME[tt['what']] == 'STRAWBERRY':
                        age = day - tt['planted']
                        if age in (9, 11, 13, 15):
                            combo[(age, 'W' if tt['watered'] else 'w', 'F' if tt['fert_until'] >= day else 'f')] += 1
                            if not tt['watered'] and os.environ.get('MISS'): print('   miss d%d %s age %d fert_until %d yield %d' % (day, (x, y), age, tt['fert_until'], tt['yield']))
        L.step_rec(array.array('i', R[t * REC:(t + 1) * REC]), Z)
    kglite.set_shop_schedule([])
    print('%s 结算夜 (龄, 浇, 肥): %s' % (name, dict(sorted(combo.items(), key=lambda kv: str(kv[0])))))
run(TAPE, '路线'); run(OURS, '本体')
