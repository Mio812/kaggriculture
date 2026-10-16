# -*- coding: utf-8 -*-
# 真负局回归集(0919, USER「输的对局有我们已知的知识, 但我们并没有避开, 本地的测评读数偏高」):
#   把我方所有已下载的天梯回放(每局: 原局种子 + 原局店序 + 对手真实动作带 + 我方原席位)当固定回归集, 逐局用候选包重放(kagsim 逐美元复现),
#   报 ①原负局翻胜数(L→W)②原胜局翻负数(W→L)③差额变化中位;与 thomas 的「games flipped +a/−b」同口径。冻结对手不会反应 ⇒ 翻胜是必要条件不是充分条件。
#   用法: PKGS=/home/mio/kaggriculture/dev/sub_vT7h8_tet.py,/home/mio/kaggriculture/dev/sub_vT7h8c_tet.py [SUBS=56294472,56323957,56344967,56292293] [NPROC=8] python intent/loss_regression.py
import os, sys, json, glob, importlib.util, multiprocessing as mp, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKGS = [p for p in os.environ.get('PKGS', '').split(',') if p]; NPROC = int(os.environ.get('NPROC', '8'))
SUBS = [s for s in os.environ.get('SUBS', '56294472,56323957,56344967,56292293,56279580,56271267,56266728,56254179').split(',') if s]
ME = 'MioValentine'; MY_NAMES = set(os.environ.get('MY_NAMES', 'Z-A,MioValentine').split(',')); PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def one(args):
    import kagsim
    pkg, f = args
    J = json.load(open(f)); ST = J['steps']; names = J['info'].get('TeamNames') or []
    mine = [n for n in names if n in MY_NAMES]                           # 0926: 合队后队名 = Z-A(旧名 MioValentine 保留)
    if not mine: return None
    me = names.index(mine[0]); opp = 1 - me
    seed = J['info'].get('seed') or (J.get('configuration') or {}).get('seed'); shops = ST[-1][0]['observation']['town']['unlocked_shops']
    tape = [((ST[t + 1][opp].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
    orig_me = ST[-1][me]['observation']['farms'][me]['money'] if 'farms' in ST[-1][me]['observation'] else ST[-1][0]['observation']['farms'][me]['money']
    orig_opp = ST[-1][0]['observation']['farms'][opp]['money']
    A = load(pkg, 'cand_' + os.path.basename(pkg)[:-3])
    try: A._state.clear()
    except Exception: pass
    kagsim.set_shop_schedule(shops); g = kagsim.Game(int(seed))
    for t in range(719):
        o = g.observe(me); o['step'] = t
        try: a = A.agent(o, None)
        except Exception: a = dict(PASS)
        acts = {me: a, opp: tape[t]}; g.step(acts[0], acts[1])
    fm = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    return {'ep': os.path.basename(f)[:-5], 'orig': orig_me - orig_opp, 'new': fm[me]['money'] - fm[opp]['money'], 'opp': names[opp]}


if __name__ == '__main__':
    files = [f for s in SUBS for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/*.json' % s)) if not f.endswith('rows.json')]
    print('回归集: %d 局回放(提交 %s)' % (len(files), ','.join(SUBS)))
    for pkg in PKGS:
        with mp.Pool(NPROC, maxtasksperchild=8) as pool: res = [r for r in pool.map(one, [(pkg, f) for f in files], chunksize=1) if r]
        L = [r for r in res if r['orig'] < 0]; W = [r for r in res if r['orig'] >= 0]
        flipW = [r for r in L if r['new'] > 0]; flipL = [r for r in W if r['new'] <= 0]
        print('%s: 原负 %d → 翻胜 %d (%s); 原胜 %d → 翻负 %d (%s); 负局差额中位 原 %+.0f → 新 %+.0f; 全部差额变化中位 %+.0f' % (
            os.path.basename(pkg), len(L), len(flipW), ','.join(r['ep'] + ':' + r['opp'][:10] for r in flipW), len(W), len(flipL), ','.join(r['ep'] for r in flipL),
            st.median(r['orig'] for r in L) if L else 0, st.median(r['new'] for r in L) if L else 0, st.median(r['new'] - r['orig'] for r in res) if res else 0))
        json.dump(res, open('/mnt/d/kaggle/data/analysis/lossreg_%s.json' % os.path.basename(pkg)[:-3], 'w'))
