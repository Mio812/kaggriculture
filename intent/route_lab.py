# -*- coding: utf-8 -*-
# 自搜路线 —— 第 0 步:地基 + 三个探针(先证明基础设施是对的, 再开搜)。
#
# 为什么走这条路(0911 的账):
#   vN22c 天梯 1368.5,r5(裸)约 2460 —— 同一个引擎、同一套规则,差 ~1,100 分。
#   r5 是【路线型】:715/720 步照放录制路线, 全局只有 5 个决策点;我们是反应式贪心执行器。
#   而 tt_pub 同样是路线型却只有 1642 ⇒ 差别不在"路线型", 在【路线是自己搜出来的还是抄来的】。
#   (单维模仿系统性为负: single-dim-imitation-fails)
#
# 为什么现在才敢搜(0911 实测算力):
#   引擎跑完 719 步只要 **3 毫秒**;而 vN22c 一局要 **0.9 秒**(300 倍)。
#   ⇒ 路线 vs 路线的评估几乎免费, 12 核每小时上千万局。
#   我们过去所有搜索都把活体 agent 当被测体, 所以只搜得起几百个候选。
#
# ⛔ 抽带/录路线一律 steps[t+1] 语义(0910 逐字节验证 40/40)。这里我们自己录, 直接记 agent 的输出。
# ⛔ 录带对手只放原生席位。
import os, sys, json, glob, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
POOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_elite'
OUT = '/mnt/d/kaggle/data/index/routes'


def _imports():
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    return kagsim, GA


def record(args):
    """录一条路线: 让 agent 在 (seed, 对手录带) 这一局里跑, 逐步记下它【实际输出】的动作。"""
    agent_path, tp, my_seat = args
    kagsim, GA = _imports()
    os.environ['TAPE_FILE'] = tp
    m = json.load(open(tp))
    a = GA.load_agent(agent_path, 'a')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(m['seed']))
    route = []
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            act = a.agent(o0 if my_seat == 0 else o1)
        except Exception:
            act = {'farmer': ['PASS'], 'hands': [], 'market': []}
        act = {'farmer': list(act.get('farmer') or ['PASS']),
               'hands': [list(x) for x in (act.get('hands') or [])],
               'market': [list(x) for x in (act.get('market') or [])]}
        route.append(act)
        opp = b.agent(o1 if my_seat == 0 else o0)
        g.step(act, opp) if my_seat == 0 else g.step(opp, act)
    f = g.observe(0)['farms']
    me, op = (f[my_seat]['money'], f[1 - my_seat]['money'])
    return route, float(me - op), float(me)


def play_route(args):
    """把一条固定路线放进 (seed, 对手录带) 里跑。这是搜索的内循环 —— 3 毫秒一局。"""
    route, tp, my_seat, seed_override = args
    kagsim, GA = _imports()
    m = json.load(open(tp))
    T = m['tape']
    seed = int(seed_override if seed_override is not None else m['seed'])
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    g = kagsim.Game(seed)
    for i in range(719):
        A = route[i] if i < len(route) else PASS
        B = T[i]
        g.step(A, B) if my_seat == 0 else g.step(B, A)
    f = g.observe(0)['farms']
    return float(f[my_seat]['money'] - f[1 - my_seat]['money']), float(f[my_seat]['money'])


if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(OUT, exist_ok=True)
    ARM = sys.argv[1] if len(sys.argv) > 1 else 'vN22c.py'
    tapes = sorted(glob.glob(POOL + '/*.json'))
    meta = {t: json.load(open(t)) for t in tapes}
    jobs = [(t, 1 - meta[t]['seat']) for t in tapes]
    print('稳定精英池:%d 条录带 / %d 个对手' % (len(tapes), len(set(meta[t]['name'] for t in tapes))))
    print('被录 agent:%s' % ARM)
    print()

    t0 = time.time()
    P = Pool(12, maxtasksperchild=1)
    rec = P.map(record, [(DEV + '/' + ARM, t, s) for t, s in jobs])
    P.close(); P.join()
    live = np.array([r[1] for r in rec], float)
    print('[探针1] 活体基线:胜 %d/%d = %.1f%%  中位钱差 %+.0f   [%.0fs]'
          % (int((live > 0).sum()), len(live), 100.0 * (live > 0).mean(), np.median(live),
             time.time() - t0), flush=True)

    # 探针2: 把刚录的路线原地重放 —— 必须逐字节等于活体(证明录制无损)
    t1 = time.time()
    P = Pool(12, maxtasksperchild=1)
    same = P.map(play_route, [(rec[i][0], jobs[i][0], jobs[i][1], None) for i in range(len(jobs))])
    P.close(); P.join()
    d = np.array([x[0] for x in same], float)
    bad = int((np.abs(d - live) > 0.5).sum())
    print('[探针2] 原地重放:%d/%d 与活体逐字节相同  %s   [%.1fs, %.4f s/局]'
          % (len(d) - bad, len(d), '✅ 录制无损' if bad == 0 else '★录制有损, 先修这个',
             time.time() - t1, (time.time() - t1) / max(1, len(d))), flush=True)
    if bad:
        sys.exit(1)

    # 探针3: 换局 —— 同一条路线放到【别的对手/别的种子】上, 量迁移损失
    t2 = time.time()
    best = int(np.argmax(live))
    R = rec[best][0]
    P = Pool(12, maxtasksperchild=1)
    cross = P.map(play_route, [(R, jobs[i][0], jobs[i][1], None) for i in range(len(jobs))])
    P.close(); P.join()
    c = np.array([x[0] for x in cross], float)
    print('[探针3] 换局重放(取活体钱差最高的那条路线, 放到全池):')
    print('        胜 %d/%d = %.1f%%  中位钱差 %+.0f   (活体 %.1f%% / %+.0f)   [%.1fs]'
          % (int((c > 0).sum()), len(c), 100.0 * (c > 0).mean(), np.median(c),
             100.0 * (live > 0).mean(), np.median(live), time.time() - t2), flush=True)
    print()
    print('=' * 78)
    print('算力换算:路线内循环 %.4f s/局 ⇒ 12 核每小时可评估 %.0f 万局'
          % ((time.time() - t1) / max(1, len(d)),
             12 * 3600 / max(1e-9, (time.time() - t1) / max(1, len(d))) / 1e4))
    print('=' * 78)
    json.dump({'arm': ARM, 'live': list(live), 'cross': list(c),
               'best_idx': best, 'best_tape': jobs[best][0]},
              open(OUT + '/probe_%s.json' % ARM.replace('.py', ''), 'w'))
    json.dump(R, open(OUT + '/seed_route_%s.json' % ARM.replace('.py', ''), 'w'))
    print('种子路线已存:%s/seed_route_%s.json' % (OUT, ARM.replace('.py', '')))
