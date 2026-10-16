# 天梯 19 局(vN12k)自审 vs 对手: 未喂畜日 / 莓产出夜施肥覆盖 / 种子买入 vs 种下 / 动作构成 / 死株
import json, glob, collections
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_55963377/1*.json')):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24); farms = steps[t][0]['observation']['farms']
        for s, seat in (('me', me), ('op', 1 - me)):
            f_ = farms[seat]; tiles = f_['tiles']; A = steps[t + 1][seat].get('action') or {}
            acts = [A.get('farmer')] + list(A.get('hands') or [])
            for ac in acts:
                if not ac: continue
                k = ac[0]; C[s]['acts'] += 1
                if k in ('NORTH', 'SOUTH', 'EAST', 'WEST'): C[s]['move'] += 1
                elif k == 'PASS': C[s]['pass'] += 1
                elif k == 'PLANT': C[s]['plant_' + str(ac[1])] += 1
                else: C[s]['work'] += 1
            for mo in (A.get('market') or []):
                if mo and mo[0] == 'BUY_SEED':
                    try: C[s]['seed_' + str(mo[1])] += int(mo[2])
                    except Exception: pass
            if h == 22:   # 夜前状态: 未喂 / 莓产出夜的施肥 / 未浇 / 死株
                for row in tiles:
                    for tt in row:
                        if not isinstance(tt, dict): continue
                        if tt.get('animal'):
                            C[s]['animal_days'] += 1
                            if not tt.get('fed_today'): C[s]['unfed'] += 1
                            if not tt.get('cared_today'): C[s]['uncared'] += 1
                        elif tt.get('kind') == 'PLANT':
                            C[s]['plant_days'] += 1
                            if not tt.get('watered_today'): C[s]['unwatered'] += 1
                            if tt.get('crop') == 'STRAWBERRY':
                                age = d - tt.get('planted_day', d)
                                if age in (9, 11, 13, 15):
                                    C[s]['berry_prod_nights'] += 1
                                    if tt.get('fertilized_until_day', -1) >= d: C[s]['berry_prod_fert'] += 1
                                    if tt.get('watered_today'): C[s]['berry_prod_water'] += 1
                        elif tt.get('kind') == 'WEED': C[s]['weed_days'] += 1
print('天梯 %d 局 每局均值 (我 | 对):' % n)
def r(k): return (C['me'][k] / n, C['op'][k] / n)
for k in ('acts', 'move', 'pass', 'work', 'animal_days', 'unfed', 'uncared', 'plant_days', 'unwatered', 'weed_days', 'berry_prod_nights', 'berry_prod_fert', 'berry_prod_water'):
    a, b = r(k); print('  %-18s %8.1f | %8.1f' % (k, a, b))
for crop in ('STRAWBERRY', 'MELON', 'WHEAT'):
    sa, sb = r('seed_' + crop); pa, pb = r('plant_' + crop)
    print('  %-10s 买种 %6.1f|%6.1f  种下 %6.1f|%6.1f  废种 %5.1f|%5.1f' % (crop[:5], sa, sb, pa, pb, sa - pa, sb - pb))
a, b = r('move'); ta, tb = r('acts'); wa, wb = r('work')
print('  走步/工作动作: %.2f | %.2f   空转占比 %.1f%% | %.1f%%' % (a / max(1, wa), b / max(1, wb), 100 * r('pass')[0] / ta, 100 * r('pass')[1] / tb))
print('  未喂率 %.1f%% | %.1f%%   莓产出夜施肥率 %.1f%% | %.1f%%   浇水率(产出夜) %.1f%% | %.1f%%' % (100 * r('unfed')[0] / max(1, r('animal_days')[0]), 100 * r('unfed')[1] / max(1, r('animal_days')[1]), 100 * r('berry_prod_fert')[0] / max(1, r('berry_prod_nights')[0]), 100 * r('berry_prod_fert')[1] / max(1, r('berry_prod_nights')[1]), 100 * r('berry_prod_water')[0] / max(1, r('berry_prod_nights')[0]), 100 * r('berry_prod_water')[1] / max(1, r('berry_prod_nights')[1])))
