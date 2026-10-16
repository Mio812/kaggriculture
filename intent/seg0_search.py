# -*- coding: utf-8 -*-
# MVS:只搜 Segment 0(d0-6,前 144 步开局段),第 7 天起交回 vN22c。
#
# 为什么是这个切法(0911 实测,两个方向的证据):
#   ⛔ 整局冻结路线已证伪:vN22c 的完整 719 步路线放到活体对手前只有 20.1%,
#      而活体 vN22c 是 54.9%;在录带池上搜到的 +8.3pp 到活体上是 −1.4pp。
#      真因:整条路线的市场单指向录制那局的商店库存,换局全非法。
#   ✅ 前 144 步不一样:townShopUnlockInterval=3,d0-6 商店解锁最少、状态最可预测,
#      冻结代价最小;而 thomastschinkel 实测「开局单独就值 84.6%」。
#   ✅ r5(自搜路线,~2460)vs tt_pub(拼公共回放,1642)= 800 分,判了"挖数据"的天花板。
#
# 靶场:稳定金牌池(闸A 对局时 rating≥2700 · 闸B 当前排名 · 闸C 窗口内 ≥3 天都在精英日包)。
#       按【对手】切搜索/留出,不按录带切。
#
# 安全阀:全部走 vN22p 的既有逻辑(雇工数对齐 / PLANT 原子预裁 / 段首预算守卫),
#       否则变异出来的生动作大多非法,搜索会在"引擎吞掉"的噪声上爬。
#
# ⚠️ 已知未决变量:vN22c 有跨步累积状态(_PX['hist'] 价格历史 / _PT / _LAST / _ROUTE),
#    vN22p 在前 144 步不调用它 => 接管时是冷的。WARM=1 会在前缀期空转调用一次保温。
#    这是【一个变量】,单独 A/B,不许和搜索混在一起读。
import os, sys, json, glob, time, random, hashlib, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
POOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_elite'
OUT = '/mnt/d/kaggle/data/index/routes'
LEN = 144
_T = None
_A = None


def _load_pool(paths):
    global _T
    if _T is None:
        _T = [(m['tape'], int(m['seed']), 1 - m['seat'])
              for m in (json.load(open(p)) for p in paths)]
    return _T


def _agent(warm):
    """在 worker 里装好 vN22p, 并把它的开局缓存改成内存注入(避免每个候选写一个文件)。"""
    global _A
    if _A is None:
        sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
        os.environ['OPENING'] = '<mem>'
        os.environ['OPEN_LEN'] = str(LEN)
        os.environ['OPEN_GUARD'] = '1'
        import grand_arena as GA
        _A = GA.load_agent(DEV + '/vN22p.py', 'p')
    return _A


def _play(args):
    prefix, paths, idxs, warm = args
    sys.path.insert(0, SIM)
    import kagsim
    T = _load_pool(paths)
    a = _agent(warm)
    out = []
    for k in idxs:
        tape, seed, seat = T[k]
        a._OPEN = prefix; a._OPEN_KEY = '<mem>'      # 内存注入开局
        for mod in ('_PX', '_PT', '_LAST', '_ROUTE', '_ZONES', '_KEEP'):
            d = getattr(a._BASE, mod, None)          # 每局清掉 vN22c 的跨局残留
            if isinstance(d, dict):
                d.clear()
                if mod == '_PX':
                    d.update({'hist': {}, 'hh': {}})
        g = kagsim.Game(seed)
        for i in range(719):
            o0, o1 = g.observe(0), g.observe(1)
            obs = o0 if seat == 0 else o1
            if warm and i < LEN:
                try:
                    a._BASE.agent(obs)               # 空转调用, 只为把价格历史等状态喂热
                except Exception:
                    pass
            try:
                A = a.agent(obs)
            except Exception:
                A = {'farmer': ['PASS'], 'hands': [], 'market': []}
            B = tape[i]
            g.step(A, B) if seat == 0 else g.step(B, A)
        f = g.observe(0)['farms']
        out.append(float(f[seat]['money'] - f[1 - seat]['money']))
    return out


def split(paths):
    by = collections.defaultdict(list)
    for i, p in enumerate(paths):
        by[json.load(open(p))['name']].append(i)
    s, h = [], []
    for n in sorted(by):
        (s if int(hashlib.md5(n.encode()).hexdigest()[:8], 16) % 2 == 0 else h).extend(by[n])
    return sorted(s), sorted(h), by


def vocab(paths):
    fv = collections.Counter(); hv = collections.Counter()
    for p in paths:
        for a in json.load(open(p))['tape'][:LEN]:      # 只用开局段的动作分布
            fv[tuple(a['farmer'])] += 1
            for h in a['hands']:
                hv[tuple(h)] += 1
    return ([list(x) for x, _ in fv.most_common(16)],
            [list(x) for x, _ in hv.most_common(30)])


def mutate(pref, fv, hv, rng, k):
    r = list(pref)
    for _ in range(k):
        t = rng.randrange(len(r))
        a = dict(r[t]); a['hands'] = [list(x) for x in a['hands']]
        if a['hands'] and rng.random() < 0.5:
            a['hands'][rng.randrange(len(a['hands']))] = list(rng.choice(hv))
        else:
            a['farmer'] = list(rng.choice(fv))
        r[t] = a
    return r


if __name__ == '__main__':
    from multiprocessing import Pool
    MODE = sys.argv[1] if len(sys.argv) > 1 else 'probe'
    WARM = int(os.environ.get('WARM', '0'))
    NS = int(os.environ.get('NSCREEN', '12'))
    paths = sorted(glob.glob(POOL + '/*.json'))
    S, H, by = split(paths)
    base = json.load(open(OUT + '/seed_route_vN22c.json'))[:LEN]
    fv, hv = vocab(paths)
    rng = random.Random(20260911)
    P = Pool(12, maxtasksperchild=8)

    def ev(prefs, idxs, warm=WARM):
        return [np.array(x, float) for x in
                P.map(_play, [(p, paths, idxs, warm) for p in prefs])]

    SCR = S[:NS]
    print('稳定金牌池 %d 条 / %d 个对手;搜索集 %d 局 / 留出集 %d 局(按对手切)'
          % (len(paths), len(by), len(S), len(H)))
    print('接管点 step %d(d%d);前缀词表 farmer %d 种 / hands %d 种;WARM=%d'
          % (LEN, LEN // 24, len(fv), len(hv), WARM))
    print()

    t0 = time.time()
    b_all = ev([base], list(range(len(paths))))[0]
    print('[探针0] 身份检查 —— 用 vN22c 自己录的前 144 步当开局:')
    print('        全池 胜 %d/%d = %.1f%%  均 %+.0f   [%.0fs, %.2f s/局]'
          % (int((b_all > 0).sum()), len(b_all), 100.0 * (b_all > 0).mean(), b_all.mean(),
             time.time() - t0, (time.time() - t0) / len(b_all)), flush=True)
    print('        对照 活体 vN22c 在同池: 35.4%%(17/48) / 中位 −9894  '
          '⇒ 差得多说明接管有损, 先修接管再搜')
    print()

    if MODE == 'probe':
        t1 = time.time()
        w_all = ev([base], list(range(len(paths))), warm=1)[0]
        print('[探针1] 保温接管(前缀期空转调用 vN22c 喂热价格历史):')
        print('        全池 胜 %d/%d = %.1f%%  均 %+.0f   (冷 %.1f%% / %+.0f)   [%.0fs]'
              % (int((w_all > 0).sum()), len(w_all), 100.0 * (w_all > 0).mean(), w_all.mean(),
                 100.0 * (b_all > 0).mean(), b_all.mean(), time.time() - t1), flush=True)
        json.dump({'cold': list(b_all), 'warm': list(w_all)},
                  open(OUT + '/seg0_probe.json', 'w'))
        P.close(); P.join(); sys.exit(0)

    # ---- 爬山 ----
    GENS = int(os.environ.get('GENS', '150'))
    LAM = int(os.environ.get('LAM', '24'))
    REPORT = int(os.environ.get('REPORT', '10'))
    cur = base
    s0 = ev([cur], SCR)[0]
    best = s0.mean()
    print('起点 搜索集(%d 局) 均 %+.0f 胜 %d' % (len(SCR), best, int((s0 > 0).sum())), flush=True)
    print()
    hdr = '%5s %11s %8s %7s %11s %8s %7s' % ('代', '搜索集均', '胜', '接受', '留出集均', '胜', '用时')
    print(hdr); print('-' * len(hdr))
    t0 = time.time(); acc = 0
    for g in range(1, GENS + 1):
        k = 4 if g < GENS * 0.3 else (2 if g < GENS * 0.7 else 1)
        cands = [mutate(cur, fv, hv, rng, k) for _ in range(LAM)]
        mm = np.array([r.mean() for r in ev(cands, SCR)])
        j = int(np.argmax(mm))
        if mm[j] > best:
            best = mm[j]; cur = cands[j]; acc += 1
        if g % REPORT == 0 or g == GENS:
            sc = ev([cur], SCR)[0]; hc = ev([cur], H)[0]
            print('%5d %11.0f %4d/%-3d %7d %11.0f %4d/%-3d %6.0fs'
                  % (g, sc.mean(), int((sc > 0).sum()), len(SCR), acc,
                     hc.mean(), int((hc > 0).sum()), len(H), time.time() - t0), flush=True)
            json.dump({'acts': cur}, open(OUT + '/seg0_best.json', 'w'))
    fin = ev([cur], list(range(len(paths))))[0]
    P.close(); P.join()
    print()
    print('=' * 78)
    print('全池 %d 局  起点 胜 %d = %.1f%% 均 %+.0f  →  搜到的 胜 %d = %.1f%% 均 %+.0f'
          % (len(fin), int((b_all > 0).sum()), 100.0 * (b_all > 0).mean(), b_all.mean(),
             int((fin > 0).sum()), 100.0 * (fin > 0).mean(), fin.mean()))
    print('=' * 78)
    print('落地: %s/seg0_best.json  ⇒ 下一步必须用 route_vs_live.py 在【活体】上复核' % OUT)
