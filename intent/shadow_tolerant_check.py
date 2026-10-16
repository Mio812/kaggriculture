# -*- coding: utf-8 -*-
# 0926 容错影子 · 离线验证:只用我方可见信息(我方观测 + 公开市场库存), 第 0 步起跑 tetsutani 影子预测对手动作并追踪其私有状态;
#   每步 kglite 单步推演(我方真实动作 + 影子预测)后, 用「库存残差」校正对手仓存:
#     对手多卖出的净件数 d_i = (观测库存_i − 模拟库存_i) + (我方观测仓存_i − 我方模拟仓存_i);对手仓存_i −= d_i(商店抽货确定, 与模拟相同)。
#   逐步对比追踪值与回放里对手真实私有状态;统计影子预测(市场单 / 单位动作)在首个不一致之前 / 之后的准确率, 与位置偏离步。
#   用法: python intent/shadow_tolerant_check.py [ladder 子目录...](默认 56554227)
import sys, os, json, glob, re, zlib, base64, multiprocessing as mp
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine')
PKG = '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h28_tet.py'; MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def chassis_src():
    s = open(PKG, encoding='utf-8').read(); mm = re.search(r"^_V43_SRC = '([^']*)'", s, re.M)
    return zlib.decompress(base64.b64decode(mm.group(1))).decode('utf-8')
def norm(a):
    a = a or PASS
    return ([str(x) for x in (a.get('farmer') or ['PASS'])], [[str(y) for y in h] for h in (a.get('hands') or [])], [[str(y) for y in o] for o in (a.get('market') or []) if o])
def one(fp):
    import kglite as K
    lib, C = K.load(); L = K.Lite(1)
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; mine = [s for s in (0, 1) if names[s] in MY]
    if len(mine) != 1: return None
    me = mine[0]; op = 1 - me; ST = J['steps']; shops = ST[-1][0]['observation']['town']['unlocked_shops']
    ns = {'__name__': '_v43shadow'}; exec(compile(chassis_src(), '_v43shadow', 'exec'), ns)
    cs = [v for k, v in ns.items() if callable(v) and getattr(v, '__module__', None) == '_v43shadow']; agent = cs[-1]
    FLEN, FBASE, MAXU, NT, INVP, NI, NC = C['FLEN'], C['FBASE'], C['MAXU'], C['NT'], C['INVP'], C['N_ITEMS'], C['N_CROPS']
    def dec(S, p):
        d = FBASE + p * FLEN; tl = d + 4 + 2 * MAXU; pv = tl + 100 * NT; iv = pv + 1 + NI + NC; nu = int(S[d + 3])
        shed = {K.ITEM_NAMES[i]: int(S[pv + 1 + i]) for i in range(NI) if int(S[pv + 1 + i]) > 0}
        seeds = {K.ITEM_NAMES[i]: int(S[pv + 1 + NI + i]) for i in range(NC) if int(S[pv + 1 + NI + i]) > 0}
        invs = []
        for u in range(nu):
            inv = {}
            for kk in range(INVP):
                it = int(S[iv + (u * INVP + kk) * 2]); q = int(S[iv + (u * INVP + kk) * 2 + 1])
                if it >= 0 and q > 0: inv[K.ITEM_NAMES[it]] = inv.get(K.ITEM_NAMES[it], 0) + q
            invs.append(inv)
        pos = [[int(S[d + 4 + u]), int(S[d + 4 + MAXU + u])] for u in range(nu)]
        return {'shed': shed, 'seeds': seeds, 'inventories': invs}, pos
    canon = lambda sh: {k: int(v) for k, v in (sh or {}).items() if int(v or 0) > 0}
    K.set_shop_schedule(shops)
    priv = json.loads(json.dumps(ST[0][me]['observation']['private']))
    first_mk = first_pos = first_shed = None; pre = [0, 0, 0]; post = [0, 0, 0]; shed_ok = 0; n = 0
    for t in range(718):
        ob = json.loads(json.dumps(ST[t][me]['observation'])); ob['step'] = t; ob['player'] = me
        o2 = json.loads(json.dumps(ob)); o2['player'] = op; o2['private'] = json.loads(json.dumps(priv))
        try: pred = agent(o2, None)
        except Exception: pred = PASS
        pred = json.loads(json.dumps(pred)) if isinstance(pred, dict) else PASS
        a_me = ST[t + 1][me].get('action') or PASS; a_op = ST[t + 1][op].get('action') or PASS
        pn, an = norm(pred), norm(a_op); em = pn[2] == an[2]; eu = pn[0] == an[0] and pn[1] == an[1]
        if not em and first_mk is None: first_mk = t
        bucket = pre if first_mk is None or t < first_mk else post
        bucket[0] += 1; bucket[1] += em; bucket[2] += eu
        S = K.encode_state(ob, me, C, opp_private=priv); L.set_flat(S, 7919 + t)
        r = [None, None]; r[me] = K.encode_tape([a_me], 1, C); r[op] = K.encode_tape([pred], 1, C)
        L.step_rec(r[0], r[1]); S2 = L.observe_flat()
        nxt = ST[t + 1][me]['observation']; inv_obs = nxt['market']['inventory']
        my_sim, _ = dec(S2, me); op_sim, op_pos = dec(S2, op)
        shed = dict(op_sim['shed'])
        for i, nm in enumerate(K.ITEM_NAMES[:9]):
            d_i = (int(inv_obs.get(nm, 0)) - int(S2[12 + i])) + ((int((nxt['private']['shed'] or {}).get(nm, 0)) - int(my_sim['shed'].get(nm, 0))) if os.environ.get('CORR', 'inv') == 'inv+our' else 0)
            if d_i: shed[nm] = max(0, int(shed.get(nm, 0)) - d_i)
        if os.environ.get('DOLLAR1', '1') == '1':                        # $1 卖出不加库存(sim.hpp:622)⇒ 对手钱的正残差归到唯一的 $1 品类
            px = ob['market']['prices']; m_res = int(round(float(nxt['farms'][op]['money']) - L.money(op)))
            ones = [nm for nm in K.ITEM_NAMES[:9] if int(px.get(nm, 99)) <= 1 and int(shed.get(nm, 0)) > 0]
            if m_res > 0 and len(ones) == 1 and int(shed.get(ones[0], 0)) >= m_res: shed[ones[0]] = int(shed[ones[0]]) - m_res
        priv = {'shed': canon(shed), 'seeds': op_sim['seeds'], 'inventories': op_sim['inventories']}
        fr = nxt['farms'][op]; pos_real = ([list(fr.get('farmer') or [4, 4])] + [list(h) for h in (fr.get('hands') or [])])[:MAXU]
        if op_pos != pos_real and first_pos is None: first_pos = t
        true_shed = canon((ST[t + 1][op]['observation']['private'] or {}).get('shed'))
        n += 1; ok = canon(priv['shed']) == true_shed; shed_ok += ok
        if not ok and first_shed is None: first_shed = (t, {k: (priv['shed'].get(k, 0), true_shed.get(k, 0)) for k in set(priv['shed']) | set(true_shed) if priv['shed'].get(k, 0) != true_shed.get(k, 0)})
    K.set_shop_schedule([])
    fin = ST[-1][0]['observation']['farms']
    return {'ep': os.path.basename(fp)[:9], 'opp': names[op], 'won': fin[me]['money'] > fin[op]['money'], 'first_mk': first_mk, 'first_pos': first_pos,
            'shed_ok': shed_ok, 'n': n, 'first_shed': first_shed, 'pre': pre, 'post': post}
if __name__ == '__main__':
    subs = sys.argv[1:] or ['56554227']
    files = [f for s in subs for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % s))]
    with mp.Pool(8, maxtasksperchild=1) as pool: R = [r for r in pool.map(one, files, chunksize=1) if r]
    json.dump(R, open('/mnt/d/kaggle/data/analysis/_shadow_tolerant_check.json', 'w'), default=str)
    for r in R:
        pr, po = r['pre'], r['post']
        print('%s %-18s %s 首个卖单不符 %-5s 首个位置不符 %-5s | 仓存追踪一致 %3d/%d 首错 %s | 预测一致率 前: 市场 %s 单位 %s · 后(%d 步): 市场 %s 单位 %s' % (
            r['ep'], r['opp'][:18], 'W' if r['won'] else 'L', r['first_mk'], r['first_pos'], r['shed_ok'], r['n'], str(r['first_shed'])[:60],
            '%.0f%%' % (100 * pr[1] / pr[0]) if pr[0] else '-', '%.0f%%' % (100 * pr[2] / pr[0]) if pr[0] else '-', po[0],
            '%.0f%%' % (100 * po[1] / po[0]) if po[0] else '-', '%.0f%%' % (100 * po[2] / po[0]) if po[0] else '-'))
