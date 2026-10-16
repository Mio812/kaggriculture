# -*- coding: utf-8 -*-
# 前沿活体对手带库(0920):把 record_live_pool 录下的公开前沿 agent(thomas / V50 / V48 …)【对我方活打】时的真实动作带, 按 (血统, 前两店, 席位) 建索引,
#   并用 kglite 预算每条带在 144/216/288/360 步的净供给签名(带单独跑 − 无人跑 的市场库存差, 与 dev_vT7._opp_models 的 inferred 同口径),
#   供再选 rollout 当对手模型(值模型保真度 0920: 表模型 ρ 0.05 / top-1 胜 17% → 活体带池 ρ 0.28 / 35%, 神谕 0.27 / 48%)。
#   用法: POOLS="thomas:panel_thomas_h8,panel_thomas_h12,panel_thomas_h10;v50:panel_v50_h8,panel_v50_h10;v48:panel_v48_h8" CAP=3 OUT=index/live_opp_lib.json python intent/build_live_opp_lib.py
import os, sys, json, glob, zlib, base64, importlib.util
AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
POOLS = os.environ.get('POOLS', 'thomas:panel_thomas_h8,panel_thomas_h12,panel_thomas_h10;v50:panel_v50_h8,panel_v50_h10;v48:panel_v48_h8')
CAP = int(os.environ.get('CAP', '3')); OUT = os.environ.get('OUT', IDX + '/live_opp_lib.json'); STEPS = [int(x) for x in os.environ.get('STEPS', '144,216,288,360').split(',')]
FROM = int(os.environ.get('FROM', '0'))   # 0920 夜: 只存 FROM 步起的动作(rollout 只用 b[off:]), 前面加载时补 PASS ⇒ 体积 −30%
CAP3 = int(os.environ.get('CAP3', '2'))    # 按 (血统, 前三店, 席位) 的上限(有三店信息的池, 如 live_exec_*)
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
spec = importlib.util.spec_from_file_location('kglite', '/mnt/d/kaggle/kaggriculture/engine/kglite.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
lib, c = m.load(); assert lib is not None, 'kglite 不可用'


def inv_at(tape, shops, seat, step):
    """带单独跑到 step 步的市场库存(9 品)"""
    m.set_shop_schedule(shops); L = m.Lite(1)
    A = m.encode_tape(tape[:step], step, c); Z = m.encode_tape([PASS] * step, step, c)
    if seat == 0: L.rollout(A, Z, step)
    else: L.rollout(Z, A, step)
    S = L.observe_flat(); m.set_shop_schedule([])
    return [int(S[12 + i]) for i in range(9)]


tapes = []; index = {}; seen_sched = {}
for grp in POOLS.split(';'):
    lin, dirs = grp.split(':'); n0 = len(tapes)
    for d in dirs.split(','):
        for f in sorted(glob.glob('%s/%s/*.json' % (AN, d))):
            r = json.load(open(f)); seat = int(r['seat']); key = '%s|%s|%d' % (r['shops'][0], r['shops'][1], seat); key3 = '%s|%s|%s|%d' % (r['shops'][0], r['shops'][1], r['shops'][2], seat)
            if len(index.get(lin + '|' + key3, [])) >= CAP3: continue
            sched = tuple(r['shops']) + (seat,)
            if sched in seen_sched.get(lin, set()): continue            # 同血统同店序同席位只留一条(不同池重复的局)
            seen_sched.setdefault(lin, set()).add(sched)
            tape = r['tape']; sig = {}
            for st in STEPS:
                a = inv_at(tape, r['shops'], seat, st); z = inv_at([PASS] * st, r['shops'], seat, st)
                sig[str(st)] = [x - y for x, y in zip(a, z)]
            tapes.append({'lin': lin, 'shops': r['shops'], 'seat': seat, 'seed': r['seed'], 'src': os.path.basename(f), 'won': r['won'], 'bank': r['bank'], 'sig': sig,
                          'z': base64.b64encode(zlib.compress(json.dumps(tape[FROM:], separators=(',', ':')).encode('utf-8'), 9)).decode('ascii')})
            i_ = len(tapes) - 1
            for kk in (lin + '|' + key, key, lin + '|' + key3, key3): index.setdefault(kk, []).append(i_)
    print('%s: %d 条' % (lin, len(tapes) - n0), flush=True)
json.dump({'steps': STEPS, 'cap': CAP, 'cap3': CAP3, 'from': FROM, 'pools': POOLS, 'tapes': tapes, 'index': index}, open(OUT, 'w'), separators=(',', ':'))
print('共 %d 条 → %s (%.1f MB);前两店×席位键 %d 个, 前三店×席位键 %d 个' % (len(tapes), OUT, os.path.getsize(OUT) / 1e6, sum(1 for k in index if k.count('|') == 2), sum(1 for k in index if k.count('|') == 3)))
