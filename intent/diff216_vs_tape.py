# -*- coding: utf-8 -*-
# 0925: 对 record_live_pool 目录(对手视角记录, tape = 对手逐步动作)里 h23 在 144 步上锁的局, 用裸底盘(= 锁定期我方行为)对对手录带重放到 T 步,
#   数双方农场不同的格数(全字段 / 只看种类+作物), 用来给「216 步解锁」定容差门槛。
#   用法: python intent/diff216_vs_tape.py <live_dir> <bare_chassis_pkg> [T=216]
import sys, os, json, glob, importlib.util, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
D, PKG = sys.argv[1], sys.argv[2]; T = int(sys.argv[3]) if len(sys.argv) > 3 else 216
def cellj(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'),
            x.get('fertilized_until_day'), x.get('consecutive_unwatered'), x.get('max_lifespan_step'), x.get('consecutive_unfed'), x.get('pending_care_bonus'))
def coarse(x):
    if not isinstance(x, dict): return None if x is None else str(x)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '')
out = collections.defaultdict(list)
for f in sorted(glob.glob(D.rstrip('/') + '/*.json')):
    r = json.load(open(f)); ml = r.get('our_mlock') or []
    if not any(x['act'] == 'lock' for x in ml): continue
    act = 'unlock' if any(x['act'] == 'unlock' for x in ml) else 'keep'
    spec = importlib.util.spec_from_file_location('bare', PKG); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
    opp = r['seat']; me = 1 - opp; tape = r['tape']; shops = r.get('shops') or []
    PD = os.environ.get('POOL_DIR')                                      # agent_vs_pool 记录只存 tape[:24] ⇒ 从原池文件取整带与店序(同 agent_vs_pool FIX_SHOPS 逻辑)
    if PD and r.get('pool_ep'):
        Pj = json.load(open(os.path.join(PD, r['pool_ep'] + '.json'))); tape = Pj['tape']; sh = Pj.get('shops')
        if not sh:
            global _SIDX
            if '_SIDX' not in globals(): _SIDX = json.load(open('/mnt/d/kaggle/data/index/shops_by_ep_seat.json'))
            sh = _SIDX.get(r['pool_ep'])
        shops = sh or []
    names = [(x[1] if isinstance(x, (list, tuple)) else x) for x in shops]
    kagsim.set_shop_schedule(names if len(names) >= 8 else []); g = kagsim.Game(r['seed'])
    for t in range(T):
        o = g.observe(me); o['step'] = t; a = M.agent(o, None)
        g.step(*((a, tape[t]) if me == 0 else (tape[t], a)))
    fm = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    full = sum(1 for y in range(10) for x in range(10) if cellj(fm[me]['tiles'][y][x]) != cellj(fm[opp]['tiles'][y][x]))
    crs = sum(1 for y in range(10) for x in range(10) if coarse(fm[me]['tiles'][y][x]) != coarse(fm[opp]['tiles'][y][x]))
    out[act].append((full, crs, 1 - int(r['won'])))
for act, L in out.items():
    print('%s %s %d 局 | %d 步 全字段不同格数: %s | 种类/作物不同格数: %s | 胜 %d' % (D.rstrip('/').split('/')[-1], act, len(L), T, sorted(x[0] for x in L), sorted(x[1] for x in L), sum(x[2] for x in L)))
