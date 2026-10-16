# -*- coding: utf-8 -*-
# RL 数据收集器(0922 夜, USER「做 RL agent」):策略迭代的 on-policy 分支采样。
#   每个任务 = (种子, 店序, 席位, 陪练) + 一个决策步 s*(从 STEPS 里按任务轮转):
#     ① 用【当前策略包】打到终局, 记录 s* 的候选打分表(vals)与 216/288/360 层观测;
#     ② 取 s* 的 top-N 候选 + R 个随机候选(探索), 每个强制切过去重打整局 ⇒ (状态, 动作, 真实终局差额) 一组;
#   组内中心化后就是优势 A(s,a) —— 拟合 Q/优势 = 策略迭代的评估步, argmax 即改进步。
#   ⛔ 收集用种子段 3100001+(与评估池 3000001+ 不重叠, 防泄漏)。
#   用法: BODY=<包> OPPS=v56,v54 ITER=1 N=240 TOPN=3 RAND=1 STEPS=144,216,288,360 NPROC=8 python rl/collect.py
import os, sys, json, glob, random, itertools, hashlib, multiprocessing as mp, time
os.environ.setdefault('BASE', ''); os.environ.setdefault('MODE', 'trace'); os.environ.setdefault('DIR', '/tmp')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
DEV = '/home/mio/kaggriculture/dev'; AN = '/mnt/d/kaggle/data/analysis'
BODY = os.environ.get('BODY', DEV + '/sub_vT7h17_tet.py'); ITER = int(os.environ.get('ITER', '1'))
OPPS = [o for o in os.environ.get('OPPS', 'v56,v54').split(',') if o]
OPPF = {'v56': DEV + '/ext_ahmed56.py', 'v54': DEV + '/ext_ahmed54.py', 'v13': DEV + '/ext_thomas_v13.py', 'v53': DEV + '/ext_ahmed53.py', 'thomas': DEV + '/ext_thomas2945.py', 'v50': DEV + '/ext_ahmed50.py', 'pipe18': DEV + '/ext_nathanjacob_kaggriculture_pipe18_six_layers.py'}
STEPS = [int(x) for x in os.environ.get('STEPS', '144,216,288,360').split(',') if x]
BUDGET = os.environ.get('BUDGET', ''); N = int(os.environ.get('N', '240')); TOPN = int(os.environ.get('TOPN', '3')); RAND = int(os.environ.get('RAND', '1')); NPROC = int(os.environ.get('NPROC', '8')); SEED0 = int(os.environ.get('SEED0', '3100001'))
OUT = '%s/rl/select_iter%d' % (AN, ITER); os.makedirs(OUT, exist_ok=True)
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']


def jobs():
    rng = random.Random(922); out = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        sh = [a, b] + [rng.choice(SHOPS) for _ in range(6)]
        for seat in (0, 1):
            opp = OPPS[idx % len(OPPS)]; step = STEPS[idx % len(STEPS)]
            out.append({'idx': idx, 'seed': SEED0 + idx, 'shops': sh, 'seat': seat, 'opp': opp, 'step': step}); idx += 1
    rng.shuffle(out); return out[:N]


def one(j):
    f = '%s/%03d_%s_s%d.json' % (OUT, j['idx'], j['opp'], j['step'])
    if os.path.exists(f): return f
    os.environ['PKG'] = BODY; os.environ['OPP'] = OPPF[j['opp']]; os.environ['STEP'] = str(j['step'])
    if BUDGET: os.environ['VT7_J1C_BUDGET'] = BUDGET   # 收集提速: 分支局的决策点是强制的, 后续步用短预算(默认沿用包内 8 s)
    import importlib, h2h_oracle as H; importlib.reload(H)
    base = H.play(j['seed'], j['shops'], 1 - j['seat'])
    vals = (base.get('vals') or {}); vals = vals.get(j['step'], vals.get(str(j['step']), {}))
    chosen = next((x['to'] for x in base['repicks'] if x['step'] == j['step']), None)
    order = [int(k) for k, v in sorted(vals.items(), key=lambda kv: -kv[1])]
    pool = [r for r in order if r != chosen]
    picks = pool[:TOPN]
    rest = [r for r in pool if r not in picks]
    rng = random.Random(j['seed']); rng.shuffle(rest); picks += rest[:RAND]
    branches = []
    for rid in picks:
        r = H.play(j['seed'], j['shops'], 1 - j['seat'], force={j['step']: rid})
        branches.append({'rid': int(rid), 'margin': r['margin'], 'won': r['won'], 'repicks': [(x['step'], x['from'], x['to']) for x in r['repicks']]})
    rec = {'iter': ITER, 'body': os.path.basename(BODY), 'opp': j['opp'], 'seed': j['seed'], 'shops': j['shops'], 'seat': j['seat'], 'step': j['step'],
           'obs_at': base.get('obs_at'), 'key': base.get('key_at'), 'chosen': chosen, 'base_margin': base['margin'], 'base_won': base['won'],
           'vals': {str(k): v for k, v in vals.items()}, 'branches': branches, 'repicks': [(x['step'], x['from'], x['to']) for x in base['repicks']]}
    json.dump(rec, open(f, 'w')); return f


if __name__ == '__main__':
    js = [j for j in jobs() if not os.path.exists('%s/%03d_%s_s%d.json' % (OUT, j['idx'], j['opp'], j['step']))]
    print('RL 收集 iter%d: body=%s opps=%s steps=%s 任务 %d(每个 1 基线 + %d 分支)' % (ITER, os.path.basename(BODY), OPPS, STEPS, len(js), TOPN + RAND), flush=True)
    t0 = time.time()
    with mp.Pool(NPROC, maxtasksperchild=4) as pool:
        for i, _ in enumerate(pool.imap_unordered(one, js, chunksize=1)):
            if (i + 1) % 20 == 0: print('  %d/%d [%.0fs]' % (i + 1, len(js), time.time() - t0), flush=True)
    fs = glob.glob(OUT + '/*.json'); nb = sum(len(json.load(open(f))['branches']) for f in fs)
    print('完成: %d 组 / %d 分支 → %s [%.0fs]' % (len(fs), nb, OUT, time.time() - t0))
