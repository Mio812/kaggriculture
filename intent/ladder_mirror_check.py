# -*- coding: utf-8 -*-
# 0926: 天梯回放逐局: d6(144 步)双方农场是否逐格相同 + 我方钱领先;对手在 216/288/360 的状态键是否等于某条原生路线的状态键(= 一直跟原生)。
#   与 dev_vT7 的 _j1_cell / _j1_key 同口径。用法: python intent/ladder_mirror_check.py <ladder_dir> [MY_NAMES]
import sys, json, glob, hashlib, os
D = sys.argv[1]; MY = set((sys.argv[2] if len(sys.argv) > 2 else 'Z-A,MioValentine').split(','))
R = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v7.json')); SK = R['state_keys']
nat = {st: {v[st] for v in SK.values() if st in v} for st in ('216', '288', '360')}
def cell(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'),
            x.get('fertilized_until_day'), x.get('consecutive_unwatered'), x.get('max_lifespan_step'), x.get('consecutive_unfed'), x.get('pending_care_bonus'))
h = lambda x: hashlib.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]
def key(f): return h([[cell(x) for x in row] for row in f['tiles']]) + '|' + h(f['farmer'])
for fp in sorted(glob.glob(os.path.join(D, '1*.json'))):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []
    mine = [n for n in names if n in MY]
    if not mine: continue
    me = names.index(mine[0]); op = 1 - me; ST = J['steps']
    fin = ST[-1][0]['observation']['farms']; mg = fin[me]['money'] - fin[op]['money']
    o = ST[144][0]['observation']['farms']
    a = [[cell(x) for x in row] for row in o[me]['tiles']]; b = [[cell(x) for x in row] for row in o[op]['tiles']]
    nd = sum(1 for y in range(10) for x in range(10) if a[y][x] != b[y][x]); lead = o[me]['money'] - o[op]['money']
    natv = []
    for st in (216, 288, 360):
        natv.append('Y' if key(ST[st][0]['observation']['farms'][op]) in nat[str(st)] else '-')
    print('%s 对手 %-22s 终局差 %+7.0f | d6 不同格 %3d 钱差 %+6.0f %s | 对手跟原生 d9/d12/d15: %s' % (
        os.path.basename(fp)[:-5], names[op][:22], mg, nd, lead, '→会上锁' if (nd == 0 and lead >= 1) else '', ''.join(natv)))
