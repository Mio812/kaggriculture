# -*- coding: utf-8 -*-
import os, sys, json, array
exec(open('/mnt/d/kaggle/kaggriculture/intent/body_hindsight.py').read().split('res = {}')[0])
f = obs_my['farms'][my]
print('obs: money', f.get('money'), 'hands', len(f.get('hands') or []), 'quads', f.get('unlocked_quadrants'), 'shed', obs_my['private'].get('shed'), 'seeds', obs_my['private'].get('seeds'))
L = kglite.Lite(seed); kglite.set_shop_schedule(shops); L.set_flat(S)
st2 = compiler.State(L.observe_flat(), C, 0)
print('flat after set: money', st2.money, 'nu', st2.nu, 'quads', st2.quads, 'shed', {it: st2.shed(it) for it in compiler.ITEMS if st2.shed(it)}, 'seeds', {c: st2.seeds(c) for c in compiler.CROP_ID if st2.seeds(c)}, 'census', st2.census(), 'step', L.observe_flat()[0])
kglite.set_shop_schedule([])
p2 = edited(plan, 'cow2'); print('edited buys d9', p2['buys'].get('9'), 'place tail', p2['place'][-2:])
comp = compiler4.Compiler4(plan, kglite, C); log = []
acts, m0, m1, tel = comp.run(seed, opp_tape_rec=OPP_REC, shops=shops, start_step=T0, start_state=S, prefix_acts=MYA[:T0], log=log, trace_day=9)
for r in log[:4]: print({k: r[k] for k in ('day', 'money', 'quads', 'crops', 'animals', 'shed', 'rev', 'spend')})
print('final', m0, m1, 'refused', {k: tel[k] for k in ('refused_hire', 'refused_seed', 'refused_animal', 'refused_product', 'refused_land')})
