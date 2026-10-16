# -*- coding: utf-8 -*-
# 0926 对手意图 · 影子副本第 1 步(保真度):天梯回放里存有对手每步的完整观测(含私有仓/背包)。
#   用我方包内嵌的底盘源码(_V43_SRC, 原生路由 = 裸 tetsutani)新开一份命名空间当「影子对手」, 逐步喂对手的真实观测,
#   比较影子给出的动作与对手真实动作(steps[t+1][opp].action):市场单 / 农夫+雇工 逐步是否完全一致。
#   全一致 ⇒ 这一层的同底盘对手 = 我方内嵌版本, 影子副本对它们是精确的(剩下的只是私有状态追踪)。
#   用法: python intent/shadow_fidelity.py [ladder 子目录...](默认 56554227 56546500)
import sys, os, json, glob, re, zlib, base64, multiprocessing as mp, collections
PKG = '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h28_tet.py'; MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
_SRC = None
def chassis_src():
    global _SRC
    if _SRC is None:
        s = open(PKG, encoding='utf-8').read(); mm = re.search(r"^_V43_SRC = '([^']*)'", s, re.M)
        _SRC = zlib.decompress(base64.b64decode(mm.group(1))).decode('utf-8')
    return _SRC
def new_shadow():
    ns = {'__name__': '_v43base'}; exec(compile(chassis_src(), '_v43base', 'exec'), ns)
    cs = [v for k, v in ns.items() if callable(v) and getattr(v, '__module__', None) == '_v43base']
    return cs[-1], ns
def norm(a):
    a = a or PASS
    mk = [list(o) for o in (a.get('market') or []) if o]
    return {'farmer': list(a.get('farmer') or ['PASS']), 'hands': [list(h) for h in (a.get('hands') or [])], 'market': mk}
def one(fp):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; mine = [s for s in (0, 1) if names[s] in MY]
    if len(mine) != 1: return None
    me = mine[0]; op = 1 - me; ST = J['steps']
    agent, ns = new_shadow()
    first_mk = first_unit = None; n_mk = n_unit = n = 0; mk_mis = []
    for t in range(719):
        o = json.loads(json.dumps(ST[t][op]['observation'])); o['step'] = t; o['player'] = op
        o.setdefault('day', t // 24); o.setdefault('hour', t % 24)
        try: pred = norm(agent(o, None))
        except Exception as e: pred = norm(None)
        act = norm(ST[t + 1][op].get('action') if t + 1 < len(ST) else None)
        okm = pred['market'] == act['market']; oku = pred['farmer'] == act['farmer'] and pred['hands'] == act['hands']
        if t >= 144:
            n += 1; n_mk += okm; n_unit += oku
        if not okm and first_mk is None: first_mk = t; mk_mis.append((t, pred['market'][:4], act['market'][:4]))
        if not oku and first_unit is None: first_unit = t
    fin = ST[-1][0]['observation']['farms']
    return {'ep': os.path.basename(fp)[:9], 'opp': names[op], 'won': fin[me]['money'] > fin[op]['money'], 'first_mk': first_mk, 'first_unit': first_unit,
            'mk_rate': n_mk / max(1, n), 'unit_rate': n_unit / max(1, n), 'mis': mk_mis[:1]}
if __name__ == '__main__':
    subs = sys.argv[1:] or ['56554227', '56546500']
    files = [f for s in subs for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % s))]
    with mp.Pool(4, maxtasksperchild=1) as pool: R = [r for r in pool.map(one, files, chunksize=1) if r]
    for r in R:
        print('%s %-24s %s 首个市场单不一致步 %-5s 首个单位动作不一致步 %-5s | 144 步起一致率 市场 %.0f%% 单位 %.0f%%' % (
            r['ep'], r['opp'][:24], 'W' if r['won'] else 'L', r['first_mk'], r['first_unit'], 100 * r['mk_rate'], 100 * r['unit_rate']))
    full = [r for r in R if r['mk_rate'] > 0.99 and r['unit_rate'] > 0.99]
    print('影子逐步复现(144 步起市场 + 单位动作 >99%%): %d/%d 局' % (len(full), len(R)))
    print('样例不一致:', [r['mis'] for r in R if r['mis']][:3])
    json.dump(R, open('/mnt/d/kaggle/data/analysis/_shadow_fidelity.json', 'w'), default=str)
