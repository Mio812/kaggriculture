import json, glob, os, statistics as st, collections
n = 0; T = collections.defaultdict(lambda: collections.Counter())
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_55963377/1*.json')):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for d in range(16, 30):
        for h in range(24):
            t = d * 24 + h
            if t + 1 >= len(steps): continue
            obs = steps[t][0]['observation']; farms = obs['farms']
            for s, seat in (('me', me), ('op', 1 - me)):
                A = steps[t + 1][seat].get('action') or {}
                for ac in [A.get('farmer')] + list(A.get('hands') or []):
                    if not ac or not isinstance(ac, list): continue
                    if ac[0] == 'PLANT': T[(d, s)]['P_' + ac[1][:2]] += 1
                    elif ac[0] == 'WATER': T[(d, s)]['W'] += 1
                    elif ac[0] == 'FERTILIZE': T[(d, s)]['F'] += 1
                for mo in (A.get('market') or []):
                    if mo and mo[0] == 'BUY' and str(mo[1]).upper().startswith('WHEAT'): T[(d, s)]['buyW'] += int(mo[2]) if str(mo[2]).lstrip('-').isdigit() else 0
                if h == 12:
                    T[(d, s)]['hands'] += len(farms[seat].get('hands') or [])
                    empt = 0; wf = 0
                    for row in farms[seat]['tiles']:
                        for tt in row:
                            if tt is None: empt += 1
                            elif isinstance(tt, dict):
                                if tt.get('kind') == 'PLANT': T[(d, s)]['T_' + str(tt.get('crop'))[:2]] += 1; wf += int(tt.get('crop') == 'WHEAT' and tt.get('fertilized_until_day', -1) >= d)
                    T[(d, s)]['empty'] += empt; T[(d, s)]['wheat_fert'] += wf
                    priv = steps[t][seat]['observation'].get('private') or {}
                    T[(d, s)]['seedW'] += (priv.get('seeds') or {}).get('WHEAT', 0); T[(d, s)]['shedW'] += (priv.get('shed') or {}).get('WHEAT', 0)
                m0 = farms[seat]['money']; m1 = steps[t + 1][0]['observation']['farms'][seat]['money']; T[(d, s)]['dm'] += m1 - m0
print('天梯 %d 局 d16-29 每日均值: 空格 | 麦格(施肥) 莓格 | 种麦 种莓 | 浇 施 | 麦种子 仓麦 | 雇工(h12) | 日钱增' % n)
for d in range(16, 30):
    line = []
    for s in ('me', 'op'):
        c = T[(d, s)]
        line.append('%s: 空%4.1f 麦%4.1f(%3.1f) 莓%4.1f 种麦%4.1f 种莓%4.1f 浇%4.1f 施%3.1f 种子%4.1f 仓麦%4.1f 工%4.1f 钱%+6.0f' % (s, c['empty'] / n, c['T_WH'] / n, c['wheat_fert'] / n, c['T_ST'] / n, c['P_WH'] / n, c['P_ST'] / n, c['W'] / n, c['F'] / n, c['seedW'] / n, c['shedW'] / n, c['hands'] / n, c['dm'] / n))
    print('d%02d  %s || %s' % (d, line[0], line[1]))
