# -*- coding: utf-8 -*-
# 本体 E3 第一步(0915):中途接管保真度。路线 RID 的录带先由引擎跑到第 T 步, 本体从该状态接管到终局(用同一计划), 与纯录带比单机钱(店序固定为原局)。
#   这是「计划编辑候选」的地基: 只有接管损失 < 编辑收益(+8~17k)时, 由本体执行的编辑计划才可能在 rollout 里赢过纯续带。
#   可选编辑(环境变量): ADD_COWS=n / ADD_SHEEP=n / ADD_GEESE=n(接管日买 n 头并在空格建栏放入), EDIT_DAY 默认接管日。
#   用法: RID=0 T=216 [ADD_COWS=2] python intent/body_from_tape.py
import os, sys, json, time, array, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite, compiler
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
RID = int(os.environ.get('RID', '0')); T = int(os.environ.get('T', '216')); plan = json.load(open('/mnt/d/kaggle/data/index/plan_route%d.json' % RID))
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2))
TAPE = ROUTES[RID] if (RID in NOSW or RID >= 13) else ROUTES[RID][:ES] + ROUTES[ER][ES:]
SHOPS = plan['shops']; PASS = compiler.PASS; SEED = 1000003
REC = kglite.encode_tape(TAPE, len(TAPE), C); PASS_REC = kglite.encode_tape([PASS], 1, C)


def tape_state_at(t_stop):
    kglite.set_shop_schedule(SHOPS); L = kglite.Lite(SEED)
    for t in range(t_stop): L.step_rec(array.array('i', REC[t * C['REC']:(t + 1) * C['REC']]), PASS_REC)
    S = array.array('d', L.observe_flat()); kglite.set_shop_schedule([]); return S


def tape_money():
    kglite.set_shop_schedule(SHOPS); L = kglite.Lite(SEED)
    for t in range(719): L.step_rec(array.array('i', REC[t * C['REC']:(t + 1) * C['REC']]), PASS_REC)
    m = L.money(0); tel = L.telemetry(0); kglite.set_shop_schedule([]); return m, tel


def edited_plan(plan, day, st):
    """计划编辑: 接管日买畜并在空格建栏放入(选离仓格最近的空格)"""
    p = json.loads(json.dumps(plan)); adds = [('COW', int(os.environ.get('ADD_COWS', '0'))), ('SHEEP', int(os.environ.get('ADD_SHEEP', '0'))), ('GOOSE', int(os.environ.get('ADD_GEESE', '0')))]
    if not any(n for _, n in adds): return p, []
    used = set(tuple(xy) for _, _, xy, _ in p['place']) | set(tuple(map(int, k.split(','))) for k in p['plant'])
    free = [(x, y) for y in range(10) for x in range(10) if st.tile(x, y)['kind'] in (0, 2) and (x, y) not in used]
    free.sort(key=lambda xy: min(abs(xy[0] - c[0]) + abs(xy[1] - c[1]) for c in compiler.CORE)); log = []
    for an, n in adds:
        for _ in range(n):
            if not free: break
            xy = free.pop(0); p['place'].append([day, 1, list(xy), an]); p['build'].append([day, 1, list(xy), 'BUILD_COOP' if an == 'GOOSE' else 'BUILD_PASTURE'])
            p['buys'].setdefault(str(day), []).append([1, 'BUY_ANIMAL', an, 1]); log.append('%s@%s' % (an, xy))
    return p, log


tm, ttel = tape_money(); S = tape_state_at(T); st = compiler.State(S, C, 0); day = T // 24
p2, edits = edited_plan(plan, day, st)
t0 = time.time()
if int(os.environ.get('DAYPLAN', '0')):
    import compiler4; e = os.environ
    comp = compiler4.Compiler4(p2, kglite, C, min_rate=float(e.get('MIN_RATE', '6')), cash_drop=float(e.get('CASH_DROP', '300')), water_all=bool(int(e.get('WATER_ALL', '0'))), drop_items=int(e.get('DROP_ITEMS', '8')), pk_weight=float(e.get('PK_WEIGHT', '3')), slack=int(e.get('SLACK', '0')))
    comp.live_price = bool(int(e.get('LIVE_PRICE', '1'))); comp.feed_price = bool(int(e.get('FEED_PRICE', '1'))); comp.planday_w = float(e.get('PLANDAY_W', '0.5')); comp.endgame_drop = bool(int(e.get('ENDGAME_DROP', '1')))
else: comp = compiler.Compiler(p2, kglite, C)
log = []
acts, m0, m1, tel = comp.run(SEED, shops=SHOPS, log=log, start_step=T, start_state=S, prefix_acts=TAPE[:T])
print('路线 %d 纯录带 %.0f | 本体从第 %d 步(d%d h%d)接管 %.0f = %.1f%%  [%.1fs] 编辑 %s' % (RID, tm, T, day, T % 24, m0, 100.0 * m0 / tm, time.time() - t0, edits or '无'))
prod = tel['produced']; ref = ttel['produced']
print('产量 本体/录带: ' + '  '.join('%s %d/%d' % (k[:4], prod.get(k, 0), ref.get(k, 0)) for k in ('WHEAT', 'CARROT', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER', 'TOMATO')))
print('拒 雇%d 种%d 畜%d 产品%d 地%d 丢弃 %s' % (tel['refused_hire'], tel['refused_seed'], tel['refused_animal'], tel['refused_product'], tel['refused_land'], {k[:4]: int(v) for k, v in tel['discarded'].items() if v}))
json.dump(acts, open('/mnt/d/kaggle/data/index/takeover_route%d_t%d%s.json' % (RID, T, '_' + '_'.join(e.split('@')[0][:3] for e in edits) if edits else ''), 'w'))
