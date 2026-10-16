# -*- coding: utf-8 -*-
# 0926 对手意图 · 影子副本第 2 步(私有仓存追踪):线上看不到对手的仓/种子/背包, 要用内嵌引擎逐步推。
#   离线验证:天梯回放里, 从第 T0 步对手真实私有状态出发, 每步用 kglite(set_state = 我方观测 + 追踪中的对手私有)按双方真实动作单步推演,
#   取推演后的对手私有状态继续往下(纯追踪, 不再看真值), 与回放里对手真实私有状态逐步比对;并比对推演的对手钱 vs 真实。
#   用法: python intent/shadow_track.py [T0=144] [ladder 子目录...]
import sys, os, json, glob
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite as K
T0 = int(sys.argv[1]) if len(sys.argv) > 1 else 144
SUBS = sys.argv[2:] or ['56554227']
MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
lib, C = K.load(); assert lib is not None, K._LOAD_LOG
def decode_private(S, p):
    FLEN, FBASE, MAXU, NT, INVP, NI, NC = C['FLEN'], C['FBASE'], C['MAXU'], C['NT'], C['INVP'], C['N_ITEMS'], C['N_CROPS']
    d = FBASE + p * FLEN; tl = d + 4 + 2 * MAXU; pv = tl + 100 * NT; iv = pv + 1 + NI + NC; nu = int(S[d + 3])
    shed = {nm: int(S[pv + 1 + i]) for i, nm in enumerate(K.ITEM_NAMES[:NI]) if int(S[pv + 1 + i]) > 0}
    seeds = {nm: int(S[pv + 1 + NI + i]) for i, nm in enumerate(K.ITEM_NAMES[:NC]) if int(S[pv + 1 + NI + i]) > 0}
    invs = []
    for u in range(nu):
        inv = {}
        for kk in range(INVP):
            it = int(S[iv + (u * INVP + kk) * 2]); q = int(S[iv + (u * INVP + kk) * 2 + 1])
            if it >= 0 and q > 0: inv[K.ITEM_NAMES[it]] = inv.get(K.ITEM_NAMES[it], 0) + q
        invs.append(inv)
    return {'shed': shed, 'seeds': seeds, 'inventories': invs}
def canon(priv):
    priv = priv or {}
    shed = {k: int(v) for k, v in (priv.get('shed') or {}).items() if int(v or 0) > 0}
    seeds = {k: int(v) for k, v in (priv.get('seeds') or {}).items() if int(v or 0) > 0}
    invs = [{k: int(v) for k, v in (inv or {}).items() if int(v or 0) > 0} for inv in (priv.get('inventories') or [])]
    while invs and not invs[-1]: invs.pop()
    return shed, seeds, invs
L = K.Lite(1)
for sub in SUBS:
    for fp in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % sub)):
        J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; mine = [s for s in (0, 1) if names[s] in MY]
        if len(mine) != 1: continue
        me = mine[0]; op = 1 - me; ST = J['steps']; shops = ST[-1][0]['observation']['town']['unlocked_shops']
        K.set_shop_schedule(shops)
        priv = ST[T0][op]['observation']['private']; first_bad = None; first_money = None; n = ok = 0; bad_ex = None
        for t in range(T0, 718):
            o = json.loads(json.dumps(ST[t][me]['observation'])); o['step'] = t; o['player'] = me
            S = K.encode_state(o, me, C, opp_private=priv); L.set_flat(S, 12345 + t)
            acts = [ST[t + 1][s].get('action') or PASS for s in (0, 1)]
            L.step_rec(K.encode_tape([acts[0]], 1, C), K.encode_tape([acts[1]], 1, C))
            S2 = L.observe_flat(); sim = decode_private(S2, op)
            true = ST[t + 1][op]['observation']['private']
            n += 1; same = canon(sim) == canon(true); ok += same
            if not same and first_bad is None: first_bad = t; bad_ex = (canon(sim), canon(true))
            m_sim = L.money(op); m_true = ST[t + 1][0]['observation']['farms'][op]['money']
            if abs(m_sim - m_true) > 0.5 and first_money is None: first_money = (t, round(m_sim, 1), m_true)
            priv = sim
        K.set_shop_schedule([])
        print('%s %-22s 追踪一致 %d/%d 步 | 首个私有不一致步 %s | 首个钱不一致 %s' % (os.path.basename(fp)[:9], names[op][:22], ok, n, first_bad, first_money))
        if bad_ex and first_bad is not None and first_bad < 700: print('    例:', str(bad_ex)[:300])
