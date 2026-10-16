# -*- coding: utf-8 -*-
# 对手识别②(0915, 离线验证):对一局回放, 在 216/288/360 步用「单侧模拟」推断对手累计净供给(观测库存 − 只有我方动作的模拟库存), 与真值(对手真实卖单)比;
#   再在签名库(路线 64 + 语料 862, 自 216 起的增量)里找最近邻, 看真对手的续带家族是否被认出(用真对手 216 起的实际增量签名当作它自己的键)。
#   用法: python intent/opp_identify.py <replay.json> [my_seat]
import os, sys, json, array
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
SIG = json.load(open('/mnt/d/kaggle/data/index/opp_sig_0915.json')); CK = [216, 288, 360]
rp = sys.argv[1]; J = json.load(open(rp)); ST = J['steps']; seed = int(J['info']['seed']); names = J['info'].get('TeamNames') or ['?', '?']
my = int(sys.argv[2]) if len(sys.argv) > 2 else (1 if 'Mio' in str(names[1]) else 0); op = 1 - my
def acts_of(s): return [((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
MYA, OPA = acts_of(my), acts_of(op)
# 观测库存(真局, 我方席观测)与店序
obs_inv = {}; g = kagsim.Game(seed)
for t in range(719):
    if t in CK: obs_inv[t] = dict(g.observe(my)['market']['inventory'])
    g.step(*((MYA[t], OPA[t]) if my == 0 else (OPA[t], MYA[t])))
shops = list(g.observe(0)['town']['unlocked_shops'])
# 单侧模拟(我方动作 + 对手 PASS, 店序固定)→ 无对手库存
kglite.set_shop_schedule(shops); L = kglite.Lite(seed); R = kglite.encode_tape(MYA, 719, C); PR = kglite.encode_tape([PASS], 1, C); RECN = C['REC']; solo_inv = {}
def inv_of(L):
    S = L.observe_flat(); return {nm: int(S[12 + i]) for i, nm in enumerate(ITEMS)}   # kglite.encode_state: S[12+i] = market inventory
for t in range(719):
    if t in CK: solo_inv[t] = inv_of(L)
    a = array.array('i', R[t * RECN:(t + 1) * RECN])
    L.step_rec(a, PR) if my == 0 else L.step_rec(PR, a)
kglite.set_shop_schedule([])
# 真值: 对手卖单累计(SELL − BUY_PRODUCT)
def truth(t_stop):
    cum = [0] * 9
    for t in range(t_stop):
        for m in (OPA[t].get('market') or []):
            if m and len(m) >= 3 and m[1] in ITEMS:
                try: n = int(m[2])
                except Exception: continue
                i = ITEMS.index(m[1]); cum[i] += n if m[0] == 'SELL' else (-n if m[0] == 'BUY_PRODUCT' else 0)
    return cum
print('%s vs %s(席%d) seed %d 店序 %s' % (names[my], names[op], op, seed, [s[:5] for s in shops]))
for t in CK:
    inferred = [obs_inv[t][nm] - solo_inv[t][nm] for nm in ITEMS]; tr = truth(t)
    err = sum(abs(a - b) for a, b in zip(inferred, tr)); tot = sum(abs(x) for x in tr)
    # 最近邻(增量自 216): 库签名 sig[t] − sig[216]; 推断增量 = inferred(t) − inferred(216)
    base = [obs_inv[216][nm] - solo_inv[216][nm] for nm in ITEMS]; inc = [a - b for a, b in zip(inferred, base)]
    def d_of(sig): s = sig.get(str(t)); s0 = sig.get('216'); return sum(abs((a - b) - c) for a, b, c in zip(s, s0, inc)) if s and s0 else 10 ** 9
    cands = [('r%s' % k, d_of(v)) for k, v in SIG['routes'].items()] + [('c%s' % k, d_of(v)) for k, v in SIG['corpus'].items()]
    cands.sort(key=lambda kv: kv[1]); tr_inc = [a - b for a, b in zip(tr, truth(216))]
    print('  t=%d 推断净供给 %s | 真值 %s | 误差 %d/%d | 增量最近邻 %s' % (t, inferred, tr, err, tot, [(n, d) for n, d in cands[:5]]))
