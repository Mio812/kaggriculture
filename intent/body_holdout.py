# -*- coding: utf-8 -*-
# 本体留出验收(0915):对手池录带(原局种子/席位/店序)× 我方候选包:包先打到 T0 步, 快照双方状态(kagsim observe 双方私有全知),
#   A = 包自己打完(线上行为, 含 d9/12/15 再选);B = 本体 v3 从快照按「包此刻所在路线的计划」闭环打完(对手 = 同一录带)。
#   逐局比 A/B 差额 ⇒ 本体接管在真局口径下与线上包的距离(不依赖回放下载, 池可任意大)。
#   用法: POOL_DIRS=ladder_opp_tapes_mine PKG=/home/mio/kaggriculture/dev/sub_vT7t5cw_tet.py T0=216 NPROC=8 [WATER_ALL=0 LIVE_PRICE=1 ...] python intent/body_holdout.py
import os, sys, json, glob, time, array
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'; ENG = '/mnt/d/kaggle/kaggriculture/engine'
AN = '/mnt/d/kaggle/data/analysis'
PKG = os.environ.get('PKG', '/home/mio/kaggriculture/dev/sub_vT7t5cw_tet.py'); T0 = int(os.environ.get('T0', '216'))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
BODY_ENV = {k: os.environ.get(k) for k in ('WATER_ALL', 'LIVE_PRICE', 'FERT_GRAIN', 'PLANDAY_W', 'PK_WEIGHT', 'MIN_RATE', 'DROP_ITEMS', 'CASH_DROP', 'WATER_EVENTS', 'PUMP', 'PUMP_CASH', 'SLACK', 'FEED_PRICE', 'ENDGAME_DROP', 'SELL_HOURLY', 'OVERFLOW_DROP', 'STEP_GUARD') if os.environ.get(k) is not None}


def make_body(plan, kglite, C):
    sys.path.insert(0, ENG); import compiler4
    e = BODY_ENV
    c4 = compiler4.Compiler4(plan, kglite, C, min_rate=float(e.get('MIN_RATE', '6')), cash_drop=float(e.get('CASH_DROP', '300')), water_all=bool(int(e.get('WATER_ALL', '0'))),
                             drop_items=int(e.get('DROP_ITEMS', '8')), pk_weight=float(e.get('PK_WEIGHT', '3')), slack=int(e.get('SLACK', '0')))
    c4.planday_w = float(e.get('PLANDAY_W', '0.5')); c4.live_price = bool(int(e.get('LIVE_PRICE', '1'))); c4.fert_grain = bool(int(e.get('FERT_GRAIN', '0'))); c4.water_events = bool(int(e.get('WATER_EVENTS', '1'))); c4.pump = bool(int(e.get('PUMP', '0'))); c4.pump_cash = float(e.get('PUMP_CASH', '5000')); c4.feed_price = bool(int(e.get('FEED_PRICE', '1'))); c4.endgame_drop = bool(int(e.get('ENDGAME_DROP', '1'))); c4.sell_hourly = bool(int(e.get('SELL_HOURLY', '0'))); c4.overflow_drop = int(e.get('OVERFLOW_DROP', '0')); c4.step_guard = bool(int(e.get('STEP_GUARD', '1')))
    return c4


def _one(pool):
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS); sys.path.insert(0, ENG)
    os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so')
    import kagsim, grand_arena as GA, kglite, compiler
    lib, C = kglite.load()
    Pj = json.load(open(pool)); Pt = Pj['tape']; sp = int(Pj.get('seat', 0)); my = 1 - sp; seed = int(Pj['seed'])
    sh = Pj.get('shops') or []
    names = [(x[1] if isinstance(x, (list, tuple)) else x) for x in sh]
    if len(names) < 8: return (os.path.basename(pool), None, 'no-shops')
    kagsim.set_shop_schedule(names)
    a = GA.load_agent(PKG, 'bh_%d' % (abs(hash(pool)) % 10 ** 8))
    g = kagsim.Game(seed)
    def opp(i): return Pt[i] if i < len(Pt) else PASS
    for i in range(T0):
        o = g.observe(my)
        try: A = a.agent(o)
        except Exception: A = dict(PASS)
        g.step(*((A, opp(i)) if my == 0 else (opp(i), A)))
    obs_my = g.observe(my); obs_op = g.observe(sp)
    rid = int(getattr(a, '_state', {}).get('route', 0))
    actsA = []
    for i in range(T0, 719):
        o = g.observe(my)
        try: A = a.agent(o)
        except Exception: A = dict(PASS)
        actsA.append(A)
        g.step(*((A, opp(i)) if my == 0 else (opp(i), A)))
    f = g.observe(0)['farms']; mA = float(f[my]['money']) - float(f[sp]['money'])
    kagsim.set_shop_schedule([])
    pp = '/mnt/d/kaggle/data/index/plan_route%d.json' % rid
    if rid >= 10000 or not os.path.exists(pp): return (os.path.basename(pool), (mA, None, rid), 'no-plan')
    plan = json.load(open(pp))
    S = kglite.encode_state(obs_my, my, C, obs_op.get('private'))
    if my == 1:
        FB, FL = C['FBASE'], C['FLEN']; S2 = array.array('d', S); S2[FB:FB + FL] = S[FB + FL:FB + 2 * FL]; S2[FB + FL:FB + 2 * FL] = S[FB:FB + FL]; S = S2
    OPP_REC = kglite.encode_tape([opp(i) for i in range(719)], 719, C)
    comp = make_body(plan, kglite, C)
    acts, m0, m1, tel = comp.run(seed, opp_tape_rec=OPP_REC, shops=names, start_step=T0, start_state=S, prefix_acts=[PASS] * T0)
    telA = None
    if os.environ.get('TEL'):                                                  # A 的遥测: 用同一快照在 kglite 里重放包的动作(店序固定)
        kglite.set_shop_schedule(names); L = kglite.Lite(seed); L.set_flat(S); RA = kglite.encode_tape([PASS] * T0 + actsA, 719, C); REC = C['REC']
        for t in range(T0, 719): L.step_rec(array.array('i', RA[t * REC:(t + 1) * REC]), array.array('i', OPP_REC[t * REC:(t + 1) * REC]))
        telA = {'my': L.money(0), 'op': L.money(1), 'produced': {k: int(v) for k, v in L.telemetry(0)['produced'].items()}, 'sold': {k: int(v) for k, v in L.telemetry(0)['sold'].items()}, 'rev': L.telemetry(0)['sell_revenue'], 'spend': L.telemetry(0)['total_spend'], 'disc': {k: int(v) for k, v in L.telemetry(0)['discarded'].items()}, 'op_sold': {k: int(v) for k, v in L.telemetry(1)['sold'].items()}, 'op_rev': L.telemetry(1)['sell_revenue']}
        kglite.set_shop_schedule([])
        telB = {'my': m0, 'op': m1, 'produced': {k: int(v) for k, v in tel['produced'].items()}, 'sold': {k: int(v) for k, v in tel['sold'].items()}, 'rev': tel['sell_revenue'], 'spend': tel['total_spend'], 'disc': {k: int(v) for k, v in tel['discarded'].items()}}
        return (os.path.basename(pool), (mA, m0 - m1, rid, telA, telB), 'ok')
    return (os.path.basename(pool), (mA, m0 - m1, rid), 'ok')


if __name__ == '__main__':
    from multiprocessing import Pool
    POOL = sorted(f for d in os.environ.get('POOL_DIRS', 'ladder_opp_tapes_mine').split(',') for f in glob.glob(AN + '/' + d + '/*.json'))
    if os.environ.get('LIMIT'): POOL = POOL[:int(os.environ['LIMIT'])]
    t0 = time.time(); P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=8)
    res = P.map(_one, POOL, chunksize=1); P.close(); P.join()
    ok = [(n, r) for n, r, st in res if st == 'ok']
    print('留出验收 池 %s 局 %d(可比 %d) T0=%d 包 %s 本体配置 %s [%.0fs]' % (os.environ.get('POOL_DIRS', 'ladder_opp_tapes_mine'), len(POOL), len(ok), T0, os.path.basename(PKG), BODY_ENV or '默认', time.time() - t0))
    if ok:
        A = [r[0] for _, r in ok]; B = [r[1] for _, r in ok]
        print('  A 包自己打完: 胜 %d/%d 均差 %+.0f | B 本体接管: 胜 %d/%d 均差 %+.0f | B−A 均 %+.0f, B 更好的局 %d' % (sum(1 for x in A if x > 0), len(A), sum(A) / len(A), sum(1 for x in B if x > 0), len(B), sum(B) / len(B), (sum(B) - sum(A)) / len(A), sum(1 for x, y in zip(A, B) if y > x)))
        for n, r in ok: print('    %-22s 路线 %2d  A %+7.0f  B %+7.0f  Δ %+7.0f' % (n[:22], r[2], r[0], r[1], r[1] - r[0]))
    if ok and len(ok[0][1]) > 3:
        items = ('WHEAT', 'CARROT', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER'); n = len(ok)
        av = lambda idx, sub, it: sum(((rr[idx][sub] or {}).get(it, 0) if it else rr[idx][sub]) for _, rr in ok) / n
        print('  快照后(T0→终局)均值  A=包 B=本体:  钱 我 A %.0f B %.0f | 对 A %.0f B %.0f | 收入 A %.0f B %.0f | 支出 A %.0f B %.0f' % (av(3, 'my', None), av(4, 'my', None), av(3, 'op', None), av(4, 'op', None), av(3, 'rev', None), av(4, 'rev', None), av(3, 'spend', None), av(4, 'spend', None)))
        print('  产量 A/B: ' + '  '.join('%s %.0f/%.0f' % (it[:4], av(3, 'produced', it), av(4, 'produced', it)) for it in items))
        print('  卖出 A/B: ' + '  '.join('%s %.0f/%.0f' % (it[:4], av(3, 'sold', it), av(4, 'sold', it)) for it in items))
        print('  丢弃 A/B: ' + '  '.join('%s %.0f/%.0f' % (it[:4], av(3, 'disc', it), av(4, 'disc', it)) for it in items))
    bad = [(n, st) for n, r, st in res if st != 'ok']
    if bad: print('  跳过: %s' % ' '.join('%s(%s)' % (n[:12], st) for n, st in bad))
