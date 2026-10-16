"""训练 V(s) -> (y_me, y_opp) 并与手写代理 tv1 在同一批留出状态上对比。

切分: 按**城(seed)** 留出(比按 (城,对手) 更严 —— 留出城的任何对手的任何行都不进训练)。
另跑一次**跨对手族**留出(训 4 族 → 测第 5 族)作泛化上界检查。
"""
import os, sys, json, time, argparse, pickle
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import features as F
from sklearn.ensemble import HistGradientBoostingRegressor

DATA = '/mnt/d/kaggle/data/vlab'
OPP_CLASSES = ['r5', 'tape', 'v48', 'ik', 'pk58']
BUCKETS = ((3, 9), (10, 17), (18, 27))


def load(names):
    ds = [np.load(os.path.join(DATA, 'vdata_%s.npz' % n)) for n in names]
    keys = list(ds[0].keys())
    return {k: np.concatenate([d[k] for d in ds]) for k in keys}


def metrics(y, p):
    e = p - y
    return dict(n=int(len(y)), mae=float(np.abs(e).mean()), rmse=float(np.sqrt((e ** 2).mean())), bias=float(e.mean()))


def table(tag, y, p, day, extra=''):
    out = ['%-22s %7s %9s %9s %9s' % (tag + extra, 'n', 'MAE', 'RMSE', 'bias')]
    m = metrics(y, p)
    out.append('  %-20s %7d %9.0f %9.0f %+9.0f' % ('ALL', m['n'], m['mae'], m['rmse'], m['bias']))
    for lo, hi in BUCKETS:
        k = (day >= lo) & (day <= hi)
        if k.sum():
            m = metrics(y[k], p[k])
            out.append('  %-20s %7d %9.0f %9.0f %+9.0f' % ('d%d-%d' % (lo, hi), m['n'], m['mae'], m['rmse'], m['bias']))
    return '\n'.join(out)


_BINS = [255]


def fit(X, y, iters, leaves, lr, seed=0):
    m = HistGradientBoostingRegressor(max_iter=iters, max_leaf_nodes=leaves, learning_rate=lr,
                                      min_samples_leaf=40, l2_regularization=1.0, early_stopping=False,
                                      max_bins=_BINS[0], random_state=seed)
    m.fit(X, y)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='v1')
    ap.add_argument('--iters', type=int, default=400)
    ap.add_argument('--leaves', type=int, default=31)
    ap.add_argument('--lr', type=float, default=0.06)
    ap.add_argument('--bins', type=int, default=255)
    ap.add_argument('--holdout-frac', type=float, default=0.25)
    ap.add_argument('--out', default='vmodel_v1.pkl')
    ap.add_argument('--xfam', action='store_true', help='额外跑跨对手族留出')
    args = ap.parse_args()
    _BINS[0] = args.bins

    d = load(args.data.split(','))
    X, ym, yo = d['X'], d['y_me'], d['y_opp']
    day, opp, seed, var, age = d['day'], d['opp'], d['seed'], d['variant'], d['age']
    tv1 = X[:, F.IDX['tv1_total']]
    print('rows %d  feats %d  towns %d  variants %d' % (len(ym), X.shape[1], len(np.unique(seed)), len(np.unique(var))))
    print('组成: ' + '  '.join('%s=%d' % (OPP_CLASSES[k], v) for k, v in zip(*np.unique(opp, return_counts=True))))

    # ---- 按城留出
    towns = np.unique(seed)
    rs = np.random.RandomState(7)
    perm = rs.permutation(len(towns))
    n_ho = max(1, int(round(len(towns) * args.holdout_frac)))
    ho_towns = set(towns[perm[:n_ho]].tolist())
    va = np.array([s in ho_towns for s in seed])
    tr = ~va
    print('留出城 %d/%d  训练行 %d  留出行 %d' % (n_ho, len(towns), tr.sum(), va.sum()))

    t0 = time.time()
    Mme = fit(X[tr], ym[tr], args.iters, args.leaves, args.lr)
    Mopp = fit(X[tr], yo[tr], args.iters, args.leaves, args.lr)
    Mdiff = fit(X[tr], (ym - yo)[tr], args.iters, args.leaves, args.lr)
    print('训练用时 %.0fs' % (time.time() - t0))

    p_me, p_opp, p_diff = Mme.predict(X[va]), Mopp.predict(X[va]), Mdiff.predict(X[va])
    print()
    print(table('V  y_me', ym[va], p_me, day[va]))
    print(table('tv1  y_me (raw)', ym[va], tv1[va], day[va]))
    # 公平对照: tv1 加一个在训练集上按日拟合的仿射校准 (a_d * tv1 + b_d)
    cal = {}
    for dd in range(3, 28):
        k = tr & (day == dd)
        if k.sum() > 30:
            A = np.stack([tv1[k], np.ones(k.sum())], 1)
            cal[dd] = np.linalg.lstsq(A, ym[k], rcond=None)[0]
    p_tvcal = np.array([cal.get(int(dd), (0.0, np.mean(ym[tr])))[0] * t + cal.get(int(dd), (0.0, np.mean(ym[tr])))[1]
                        for t, dd in zip(tv1[va], day[va])])
    print(table('tv1+按日仿射校准', ym[va], p_tvcal, day[va]))
    # 机械地板: 只用「日」预测(训练集分日均值) —— 任何 "V 更好" 都必须先跨过它
    dmean = {int(dd): float(ym[tr & (day == dd)].mean()) for dd in range(3, 28) if (tr & (day == dd)).sum() > 0}
    p_floor = np.array([dmean.get(int(dd), float(ym[tr].mean())) for dd in day[va]])
    print(table('地板: 分日均值(只知道 day)', ym[va], p_floor, day[va]))
    print()
    print(table('V  y_opp', yo[va], p_opp, day[va]))
    print(table('V  y_diff (直学)', (ym - yo)[va], p_diff, day[va]))
    print(table('V  y_diff (me-opp)', (ym - yo)[va], p_me - p_opp, day[va]))
    print()

    # ---- 分日校准
    print('%-5s %7s %11s %11s %11s | %11s %11s' % ('day', 'n', 'y_me真', 'V预测', 'tv1(raw)', 'y_opp真', 'Vopp预测'))
    for dd in range(3, 28):
        k = day[va] == dd
        if k.sum() == 0:
            continue
        print('%-5d %7d %11.0f %11.0f %11.0f | %11.0f %11.0f' % (
            dd, k.sum(), ym[va][k].mean(), p_me[k].mean(), tv1[va][k].mean(), yo[va][k].mean(), p_opp[k].mean()))
    print()

    # ---- 分对手族 / 分变体 / 分「离分支多远」的 MAE(分布漂移诊断)
    print('%-14s %8s %9s %9s   |  %-12s %8s %9s' % ('留出对手族', 'n', 'V MAE', 'tv1 MAE', '变体', 'n', 'V MAE'))
    rows = []
    for c in range(len(OPP_CLASSES)):
        k = opp[va] == c
        if k.sum():
            rows.append((OPP_CLASSES[c], int(k.sum()), np.abs(p_me[k] - ym[va][k]).mean(), np.abs(tv1[va][k] - ym[va][k]).mean()))
    base_k = var[va] == 0
    vrows = [('base', int(base_k.sum()), np.abs(p_me[base_k] - ym[va][base_k]).mean() if base_k.sum() else 0)]
    w1 = (var[va] >= 1) & (var[va] <= 16)
    vrows.append(('W1 x16', int(w1.sum()), np.abs(p_me[w1] - ym[va][w1]).mean() if w1.sum() else 0))
    kn = var[va] >= 17
    vrows.append(('knob cands', int(kn.sum()), np.abs(p_me[kn] - ym[va][kn]).mean() if kn.sum() else 0))
    for i in range(max(len(rows), len(vrows))):
        l = '%-14s %8d %9.0f %9.0f' % rows[i] if i < len(rows) else ' ' * 42
        r = '  |  %-12s %8d %9.0f' % vrows[i] if i < len(vrows) else ''
        print(l + r)
    print()
    print('%-22s %8s %9s' % ('离分支步数(状态新鲜度)', 'n', 'V MAE'))
    for lo, hi in ((0, 0), (1, 48), (49, 168), (169, 336), (337, 800)):
        k = (age[va] >= lo) & (age[va] <= hi)
        if k.sum():
            print('%-22s %8d %9.0f' % ('%d-%d' % (lo, hi), k.sum(), np.abs(p_me[k] - ym[va][k]).mean()))

    # ---- 排序判据(规划器真正用的东西): 同(城, 对手, 日)内两两比较
    #      pred_final = money + V  对 true_final 的排序一致率, 与 money + tv1 对比。
    print()
    import collections as _c
    grp = _c.defaultdict(list)
    for i, (s, o, dd) in enumerate(zip(seed[va], opp[va], day[va])):
        grp[(int(s), int(o), int(dd))].append(i)
    mm_va = d['money_me'][va].astype(np.float64); fin_va = d['final_me'][va].astype(np.float64)
    tv_va = tv1[va].astype(np.float64)
    accV = accT = accM = tot = 0
    rs2 = np.random.RandomState(11)
    for g_, idx in grp.items():
        if len(idx) < 2:
            continue
        idx = np.array(idx)
        if len(idx) > 12:
            idx = rs2.choice(idx, 12, replace=False)
        pv = mm_va[idx] + p_me[idx]; pt = mm_va[idx] + tv_va[idx]; pm0 = mm_va[idx]; ft = fin_va[idx]
        for a_ in range(len(idx)):
            for b_ in range(a_ + 1, len(idx)):
                dt = ft[a_] - ft[b_]
                if abs(dt) < 1e-6:
                    continue
                tot += 1
                accV += (np.sign(pv[a_] - pv[b_]) == np.sign(dt))
                accT += (np.sign(pt[a_] - pt[b_]) == np.sign(dt))
                accM += (np.sign(pm0[a_] - pm0[b_]) == np.sign(dt))
    if tot:
        print('同(城,对手,日)内两两排序一致率 (n=%d 对):  money+V %.3f   money+tv1 %.3f   money only %.3f'
              % (tot, accV / tot, accT / tot, accM / tot))

    # ---- 分块置换重要性(分布漂移暴露面): 规划器 rollout 里对手农场是**冻结**的(FAT + PASS),
    #      所以 V 越依赖 opp_farm 块, 接入后越容易被 rollout 的假对手状态带偏。
    blocks = {
        'opp_farm(rollout 会冻结)': [i for i, n in enumerate(F.NAMES) if n.startswith('opp_') or n.startswith('otv_')],
        'opp_money': [F.IDX['money_opp'], F.IDX['money_diff']],
        'market(价/量/供给代理)': [i for i, n in enumerate(F.NAMES) if n.split('_')[0] in ('px', 'inv', 'pxrel', 'osup', 'demand')],
        'time': [F.IDX[k] for k in ('day', 'hour', 'step', 'days_left', 'steps_left', 'day_frac')],
        'tv1 三段': [F.IDX[k] for k in ('tv1_total', 'tv1_shed', 'tv1_animals', 'tv1_crops')],
        'shops': [i for i, n in enumerate(F.NAMES) if n.startswith('shop_') or n == 'n_shops'],
    }
    print()
    print('%-26s %10s %10s' % ('置换该块后 MAE 增加', 'y_me', 'y_opp'))
    rs3 = np.random.RandomState(3)
    Xv = X[va]
    base_me = np.abs(p_me - ym[va]).mean(); base_op = np.abs(p_opp - yo[va]).mean()
    for bn, cols in blocks.items():
        Z = Xv.copy()
        pm = rs3.permutation(len(Z))
        Z[:, cols] = Z[pm][:, cols]
        print('%-26s %+10.0f %+10.0f' % (bn, np.abs(Mme.predict(Z) - ym[va]).mean() - base_me,
                                         np.abs(Mopp.predict(Z) - yo[va]).mean() - base_op))

    # ---- 跨族留出
    if args.xfam:
        print()
        print('=== 跨对手族留出(训 4 族 → 测第 5 族), y_me ===')
        print('%-8s %8s %9s %9s %9s' % ('测试族', 'n', 'V MAE', 'tv1 MAE', 'V bias'))
        for c in range(len(OPP_CLASSES)):
            k_tr = opp != c
            k_va = opp == c
            if k_va.sum() < 200:
                continue
            mm = fit(X[k_tr], ym[k_tr], args.iters // 2, args.leaves, args.lr)
            pp = mm.predict(X[k_va])
            print('%-8s %8d %9.0f %9.0f %+9.0f' % (OPP_CLASSES[c], k_va.sum(), np.abs(pp - ym[k_va]).mean(),
                                                   np.abs(tv1[k_va] - ym[k_va]).mean(), (pp - ym[k_va]).mean()))

    # ---- 用全量重训后落盘(部署用)
    print()
    Fme = fit(X, ym, args.iters, args.leaves, args.lr)
    Fopp = fit(X, yo, args.iters, args.leaves, args.lr)
    blob = dict(me=Fme, opp=Fopp, names=F.NAMES, nf=F.NF, version='v1',
                meta=dict(rows=int(len(ym)), towns=int(len(towns)), iters=args.iters, leaves=args.leaves, lr=args.lr))
    path = os.path.join(HERE, args.out)
    with open(path, 'wb') as f:
        pickle.dump(blob, f, protocol=4)
    print('模型 -> %s  %.2f MB' % (path, os.path.getsize(path) / 1e6))
    # 也存一份「只用留出前的训练集」的版本供复算
    with open(os.path.join(HERE, 'vmodel_v1_trainonly.pkl'), 'wb') as f:
        pickle.dump(dict(me=Mme, opp=Mopp, diff=Mdiff, names=F.NAMES, nf=F.NF, version='v1-trainonly'), f, protocol=4)
    json.dump({'holdout_towns': sorted(int(x) for x in ho_towns)}, open(os.path.join(HERE, 'split_v1.json'), 'w'))


if __name__ == '__main__':
    main()
