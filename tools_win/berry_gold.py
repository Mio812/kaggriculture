# 金牌席位(gold_filtered 评分最高 N 席)的莓: 件/株, 第一/第二施肥窗覆盖, 产出夜浇+肥
import csv, json, collections, sys
N = int(sys.argv[1]) if len(sys.argv) > 1 else 30
rows = list(csv.DictReader(open('/mnt/d/kaggle/data/gold_pool/gold_filtered.csv')))
rows.sort(key=lambda r: -float(r['rating']))
C = collections.Counter(); n = 0
for r in rows[:N]:
    try:
        rep = json.load(open(r['file']))
    except Exception:
        continue
    seat = int(r['seat']); steps = rep['steps']; n += 1; plants = {}
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24); f = steps[t][0]['observation']['farms'][seat]; A = steps[t + 1][seat].get('action') or {}
        units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]
        for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
            if ac and ac[0] == 'HARVEST' and ui < len(units):
                ux, uy = units[ui]; tt = f['tiles'][uy][ux] if 0 <= uy < 10 and 0 <= ux < 10 else None
                if isinstance(tt, dict) and tt.get('crop') == 'STRAWBERRY':
                    st = plants.setdefault((ux, uy, tt.get('planted_day')), {}); st['units'] = st.get('units', 0) + tt.get('yield_units', 0)
        if h == 22:
            for y, row in enumerate(f['tiles']):
                for x, tt in enumerate(row):
                    if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY':
                        st = plants.setdefault((x, y, tt.get('planted_day')), {}); age = d - tt.get('planted_day', d); fu = tt.get('fertilized_until_day', -1) >= d
                        if age in (9, 10) and fu: st['w1'] = True
                        if age in (13, 14) and fu: st['w2'] = True
                        if age in (9, 11, 13, 15):
                            st['pn'] = st.get('pn', 0) + 1; st['wf'] = st.get('wf', 0) + int(fu and tt.get('watered_today', False))
                        st['maxage'] = age
    for key, st in plants.items():
        if st.get('maxage', 0) < 15: continue
        C['plants'] += 1; C['units'] += st.get('units', 0); C['w1'] += int(st.get('w1', False)); C['w2'] += int(st.get('w2', False)); C['pn'] += st.get('pn', 0); C['wf'] += st.get('wf', 0)
p = max(1, C['plants'])
print('金牌 top%d 席(%d 席可读): 走完 15 龄的莓株 %.1f/席, 件/株 %.2f, 第一窗施肥 %.0f%%, 第二窗 %.0f%%, 产出夜浇+肥 %.0f%%' % (N, n, C['plants'] / max(1, n), C['units'] / p, 100 * C['w1'] / p, 100 * C['w2'] / p, 100 * C['wf'] / max(1, C['pn'])))
