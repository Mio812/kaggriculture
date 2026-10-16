# -*- coding: utf-8 -*-
# 终局解剖:从天梯回放取双方逐步动作(steps[t+1].action 对齐)与钱, 按天列 d20-d29 的动作构成(HARVEST/PLANT/WATER/FEED/COLLECT/DROP/移动)、卖单件数(按品, SELL 1000 视为 dump)、买麦、钱差变化。
#   用法: python intent/endgame_diff.py <replay.json> [my_seat]
import sys, json, collections
rp = sys.argv[1]; j = json.load(open(rp)); st = j['steps']
my = int(sys.argv[2]) if len(sys.argv) > 2 else None
if my is None:
    import glob, os
    pf = glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_mine/%s_s*.json' % os.path.basename(rp)[:-5])
    my = 1 - int(json.load(open(pf[0]))['seat']) if pf else 0
KIND = {'HARVEST': 'harv', 'PLANT': 'plant', 'WATER': 'water', 'FEED': 'feed', 'CARE': 'care', 'COLLECT': 'coll', 'COLLECT_FERTILIZER': 'cfert', 'FERTILIZE': 'fert', 'DROP': 'drop', 'PICKUP': 'pick', 'PLACE': 'place', 'BUILD_PASTURE': 'build', 'DIG': 'dig', 'PASS': 'pass'}
def day_stats(seat, d):
    acts = collections.Counter(); sells = collections.Counter(); buyw = 0; dumps = 0
    for t in range(d * 24, min(719, d * 24 + 24)):
        a = (st[t + 1][seat].get('action') if t + 1 < len(st) else None) or {}
        for u in [a.get('farmer') or ['PASS']] + list(a.get('hands') or []):
            k = KIND.get(str(u[0]) if u else 'PASS', 'move'); acts[k] += 1
        for m in (a.get('market') or []):
            if m and len(m) > 2 and m[0] == 'SELL':
                if int(m[2]) >= 500: dumps += 1
                else: sells[m[1]] += int(m[2])
            if m and len(m) > 2 and m[0] == 'BUY_PRODUCT' and m[1] == 'WHEAT': buyw += int(m[2])
    return acts, sells, buyw, dumps
def money(seat, t): return st[min(t, len(st) - 1)][seat]['observation']['farms'][seat]['money'] if st[min(t, len(st) - 1)][seat].get('observation') else None
print('席 我=%d 对手=%d;终局 我 %.0f 对手 %.0f' % (my, 1 - my, st[-1][my]['reward'], st[-1][1 - my]['reward']))
for d in range(18, 30):
    out = []
    for lab, seat in (('我', my), ('对', 1 - my)):
        acts, sells, buyw, dumps = day_stats(seat, d)
        m0 = money(seat, d * 24); m1 = money(seat, min(719, d * 24 + 24))
        out.append('%s Δ钱 %+6.0f 收%2d 种%2d 浇%2d 喂%2d 照%2d 采%2d 施%2d 走%2d | 卖 %s dump%d 买麦%d' % (lab, (m1 or 0) - (m0 or 0), acts['harv'], acts['plant'], acts['water'], acts['feed'], acts['care'], acts['coll'], acts['fert'], acts['move'],
                   ' '.join('%s%d' % (k[:2], v) for k, v in sorted(sells.items())), dumps, buyw))
    print('d%2d ' % d + ' || '.join(out))
