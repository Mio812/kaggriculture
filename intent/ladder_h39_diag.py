# -*- coding: utf-8 -*-
# 0927 h39 天梯诊断:对在役 h39 的真实回放(原种子 / 原店序 / 对手冻结真带 / 我方原席位)用候选包重放, 记:
#   重放终局钱差 vs 原局、我方镜像锁动作(_J1['mlock'])、影子状态(_SH on / off_at / n)、d6 双方格差与钱差、逐 3 天钱差轨迹。
#   用法: PKG=<包> python intent/ladder_h39_diag.py <ladder 子目录>(默认 56582819)
import os, sys, json, glob, importlib.util, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKG = os.environ.get('PKG', '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h39_tet.py'); MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def one(fp):
    import kagsim
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; mine = [s for s in (0, 1) if names[s] in MY]
    if len(mine) != 1: return None
    me = mine[0]; op = 1 - me; ST = J['steps']
    seed = J['info'].get('seed') or (J.get('configuration') or {}).get('seed'); shops = ST[-1][0]['observation']['town']['unlocked_shops']
    tape = [((ST[t + 1][op].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
    spec = importlib.util.spec_from_file_location('cand', PKG); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
    kagsim.set_shop_schedule(shops); g = kagsim.Game(int(seed)); traj = {}; d6 = None
    for t in range(719):
        o = g.observe(me); o['step'] = t
        if t == 144:
            f = o['farms']; d6 = (sum(1 for y in range(10) for x in range(10) if A._j1_cell(f[me]['tiles'][y][x]) != A._j1_cell(f[op]['tiles'][y][x])), f[me]['money'] - f[op]['money'])
        if t % 72 == 0: traj[t // 24] = o['farms'][me]['money'] - o['farms'][op]['money']
        try: a = A.agent(o, None)
        except Exception: a = PASS
        acts = {me: a, op: tape[t]}; g.step(acts[0], acts[1])
    fin = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    orig = ST[-1][0]['observation']['farms']
    return {'ep': os.path.basename(fp)[:9], 'opp': names[op], 'orig': orig[me]['money'] - orig[op]['money'], 'new': fin[me]['money'] - fin[op]['money'], 'd6': d6,
            'mlock': [(e.get('step'), e.get('act')) for e in (getattr(A, '_J1', {}) or {}).get('mlock', [])],
            'shadow': {k: v for k, v in (getattr(A, '_SH', {}) or {}).items() if k in ('on', 'off_at', 'n')}, 'traj': traj,
            'repicks': [(r.get('step'), r.get('to')) for r in (getattr(A, '_J1', {}) or {}).get('repicks', [])]}
if __name__ == '__main__':
    sub = sys.argv[1] if len(sys.argv) > 1 else '56582819'
    files = sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % sub))
    with mp.Pool(8, maxtasksperchild=1) as pool: R = [r for r in pool.map(one, files, chunksize=1) if r]
    for r in R:
        print('%s %-16s 原 %+7.0f 重放 %+7.0f | d6 格差 %s 钱差 %+.0f | 锁 %s | 影子 %s | 再选 %s' % (r['ep'], r['opp'][:16], r['orig'], r['new'], r['d6'][0], r['d6'][1], r['mlock'], r['shadow'], r['repicks']))
        print('      钱差轨迹(日): ' + ' '.join('d%d %+.0f' % (d, v) for d, v in sorted(r['traj'].items())))
