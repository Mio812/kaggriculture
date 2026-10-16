# -*- coding: utf-8 -*-
import os, sys, json, array
exec(open('/mnt/d/kaggle/kaggriculture/intent/body_hindsight.py').read().split('res = {}')[0])
# actual game in kglite: daily money + telemetry (my seat)
kglite.set_shop_schedule(shops); L = kglite.Lite(seed); RA = kglite.encode_tape(MYA, 719, C)
mon_act = {}; tel_t0 = None
for t in range(719):
    if t % 24 == 0: mon_act[t // 24] = round(L.money(my))
    if t == T0: tel_t0 = {k: ({kk: int(vv) for kk, vv in v.items()} if isinstance(v, dict) else v) for k, v in L.telemetry(my).items()}
    a = array.array('i', RA[t * REC:(t + 1) * REC]); b = array.array('i', OPP_REC[t * REC:(t + 1) * REC])
    L.step_rec(a, b) if my == 0 else L.step_rec(b, a)
tel_a = L.telemetry(my); fin_a = (L.money(0), L.money(1)); kglite.set_shop_schedule([])
comp = compiler4.Compiler4(plan, kglite, C, min_rate=float(os.environ.get('MIN_RATE', '6')), cash_drop=float(os.environ.get('CASH_DROP', '300')), water_all=bool(int(os.environ.get('WATER_ALL', '0'))), drop_items=int(os.environ.get('DROP_ITEMS', '8')), pk_weight=float(os.environ.get('PK_WEIGHT', '3'))); comp.live_price = bool(int(os.environ.get('LIVE_PRICE', '1'))); comp.feed_price = bool(int(os.environ.get('FEED_PRICE', '1'))); comp.planday_w = float(os.environ.get('PLANDAY_W', '0.5')); comp.overflow_drop = int(os.environ.get('OVERFLOW_DROP', '0')); log = []
acts, m0, m1, tel = comp.run(seed, opp_tape_rec=OPP_REC, shops=shops, start_step=T0, start_state=S, prefix_acts=MYA[:T0], log=log, trace_day=int(os.environ.get('TRACE_DAY', '-1')))
mon_b = {r['day']: r['money'] for r in log}
print('日终审计(h23): 日:没喂/没照料/没收肥/栏里没收件/增产窗没浇/空闲格(有任务+无任务)/PASS')
print('  ' + ' '.join('%d:%d/%d/%d/%d/%d/%d+%d' % (r['day'], r['audit']['unfed'], r['audit']['uncared'], r['audit']['uncoll'], r['audit']['unharv'], r['audit']['win_dry'], r['audit']['idle_task'], r['audit']['idle'] - r['audit']['idle_task']) for r in log if 'audit' in r))
import collections as _c
cnt = _c.Counter()
for t in range(T0, 719):
    for u in [acts[t]['farmer']] + list(acts[t]['hands']): cnt[u[0]] += 1
print('body acts d9+:', {k: v for k, v in cnt.most_common(16)})
print('day  actual  body   (opp real tape)')
for d in range(9, 30): print('d%02d %7d %7d' % (d, mon_act.get(d, 0), mon_b.get(d, 0)))
print('final actual my %.0f opp %.0f | body my %.0f opp %.0f' % (fin_a[my], fin_a[op], m0, m1))
items = ('WHEAT', 'CARROT', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
print('produced actual:', {k[:4]: int(tel_a['produced'].get(k, 0)) for k in items}, '| T0 后:', {k[:4]: int(tel_a['produced'].get(k, 0)) - int((tel_t0 or {}).get('produced', {}).get(k, 0)) for k in items})
print('produced body  :', {k[:4]: int(tel['produced'].get(k, 0)) for k in items})
print('sold actual:', {k[:4]: int(tel_a['sold'].get(k, 0)) for k in items}, 'rev %.0f spend %.0f' % (tel_a['sell_revenue'], tel_a['total_spend']), '| T0 后:', {k[:4]: int(tel_a['sold'].get(k, 0)) - int((tel_t0 or {}).get('sold', {}).get(k, 0)) for k in items}, 'rev %.0f spend %.0f disc %s' % (tel_a['sell_revenue'] - (tel_t0 or {}).get('sell_revenue', 0), tel_a['total_spend'] - (tel_t0 or {}).get('total_spend', 0), {k[:4]: int(v) - int((tel_t0 or {}).get('discarded', {}).get(k, 0)) for k, v in tel_a['discarded'].items() if int(v) - int((tel_t0 or {}).get('discarded', {}).get(k, 0))}))
print('sold body  :', {k[:4]: int(tel['sold'].get(k, 0)) for k in items}, 'rev %.0f spend %.0f disc %s' % (tel['sell_revenue'], tel['total_spend'], {k[:4]: int(v) for k, v in tel['discarded'].items() if v}))
import collections
cnt = collections.Counter(); cnt_a = collections.Counter()
for t in range(T0, 719):
    for u in [acts[t]['farmer']] + list(acts[t]['hands']): cnt[u[0]] += 1
    for u in [MYA[t]['farmer']] + list(MYA[t].get('hands') or []): cnt_a[u[0]] += 1
print('acts actual d9+:', dict(cnt_a.most_common(14)))
print('acts body   d9+:', dict(cnt.most_common(14)))

def harv_dist(acts_seq, label):
    kglite.set_shop_schedule(shops); L2 = kglite.Lite(seed); R2 = kglite.encode_tape(acts_seq, 719, C); hd = collections.Counter(); fert = collections.Counter()
    for t in range(719):
        if t >= T0:
            st2 = compiler.State(L2.observe_flat(), C, my if label == 'actual' else 0)
            a = acts_seq[t]; ops = [a['farmer']] + list(a.get('hands') or [])
            for u in range(min(len(ops), st2.nu)):
                if ops[u] and ops[u][0] == 'HARVEST':
                    tt = st2.tile(*st2.pos[u])
                    if tt['kind'] == compiler.T_PLANT: hd[(compiler.CROP_NAME[tt['what']][:4], t // 24 - tt['planted'], tt['yield'])] += 1
                if ops[u] and ops[u][0] == 'FERTILIZE':
                    tt = st2.tile(*st2.pos[u])
                    if tt['kind'] == compiler.T_PLANT: fert[compiler.CROP_NAME[tt['what']][:4]] += 1
        a2 = array.array('i', R2[t * REC:(t + 1) * REC]); b2 = array.array('i', OPP_REC[t * REC:(t + 1) * REC])
        if label == 'actual': (L2.step_rec(a2, b2) if my == 0 else L2.step_rec(b2, a2))
        else: L2.step_rec(a2, b2)
    kglite.set_shop_schedule([])
    for crop in ('WHEA', 'CARR', 'STRA', 'MELO'):
        d = {(ag, y): n for (c, ag, y), n in hd.items() if c == crop}
        if d: print('  %s %s 收割(龄,件):%s 均件 %.2f' % (label, crop, dict(sorted(d.items())), sum(y * n for (ag, y), n in d.items()) / sum(d.values())))
    print('  %s 施肥按作物 %s' % (label, dict(fert)))
harv_dist(MYA, 'actual')
if my == 1:
    pass
harv_dist(acts, 'body') if my == 0 else print('  (席1 本体动作在对调农场里, 略)')

def carried_at_night(acts_seq, label):
    kglite.set_shop_schedule(shops); L2 = kglite.Lite(seed); R2 = kglite.encode_tape(acts_seq, 719, C); out = {}
    for t in range(719):
        if t % 24 == 23 and t >= T0:
            st2 = compiler.State(L2.observe_flat(), C, my if label == 'actual' else 0)
            out[t // 24] = (sum(sum(st2.products(u).values()) for u in range(st2.nu)), st2.shed_total())
        a2 = array.array('i', R2[t * REC:(t + 1) * REC]); b2 = array.array('i', OPP_REC[t * REC:(t + 1) * REC])
        if label == 'actual': (L2.step_rec(a2, b2) if my == 0 else L2.step_rec(b2, a2))
        else: L2.step_rec(a2, b2)
    kglite.set_shop_schedule([])
    print('  %s h23 背包合计/仓存 按日: %s' % (label, ' '.join('d%d:%d/%d' % (d, c, s) for d, (c, s) in sorted(out.items()))))
carried_at_night(MYA, 'actual')
if my == 0: carried_at_night(acts, 'body')
