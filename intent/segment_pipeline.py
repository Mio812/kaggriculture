# -*- coding: utf-8 -*-
# 离线淘金管线 MVS:挖 N 个 144 步开局段 → 用逐位精确仿真器在【真实录带对手池】上高通量筛选。
#
# 依据(0910f/0910g 源码侦查):
#   yhay81 的 `policy.cpp` 对仿真器引用 **为零**(运行时不搜索),而 `sim.hpp` 自述用途是
#   「trivially copyable state **so search can snapshot and fork episodes**」
#   ⇒ 那个逐位精确仿真器是【离线基建】:他们不是裸重放挖来的带, 而是离线大浪淘沙, 只把活下来的烤进 .so。
#   我们今天测的「裸重放」全崩(金池 −19k~−118k、Zenith Ye −15k~−61k、我们自己的也崩)——
#   测的不是他们做的事。缺的就是这一步筛选。
#
# 适应度(USER 定):144 步录像开局 + vN22c 反应器接管 576 步,跑完录带尺的【最终胜率】。
#   只有 vN22c 能平滑接盘且最终获胜的开局才算数。
#
# ⛔ 仪器纪律(今天 4 次跨 job 进程污染:care_waste 漏 g.step / source_diff 动作段空 /
#    开局缓存粘连 / buffer full capacity:7)⇒ 全部 Pool 用 maxtasksperchild=1,每 job 全新进程。
import os, sys, json, glob, csv, math, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'
G = '/mnt/d/kaggle/data/gold_pool'
SEG = '/mnt/d/kaggle/data/index/segments'
LEN = 144


# ---------------------------------------------------------------- 挖段
def _mine(args):
    ep, seat, team, rating, bank = args
    f = os.path.join(G, 'replays', '%s.json' % ep)
    if not os.path.exists(f):
        return None
    try:
        d = json.load(open(f))
    except Exception:
        return None
    st = d.get('steps') or []
    if len(st) < LEN + 1:
        return None
    acts = []
    for t in range(LEN):
        try:
            a = st[t + 1][seat].get('action')   # 回放里 action 是【产生】该观测的动作 => 整体前移一步(0910 逐字节验证 40/40)
        except Exception:
            return None
        if not isinstance(a, dict):
            return None
        acts.append({'farmer': a.get('farmer') or ['PASS'],
                     'hands': list(a.get('hands') or []),
                     'market': list(a.get('market') or [])})
    nm = 'seg_%s_s%d.json' % (ep, seat)
    json.dump({'acts': acts, 'ep': ep, 'seat': seat, 'team': team,
               'rating': rating, 'bank': bank},
              open(os.path.join(SEG, nm), 'w'))
    return nm


# ---------------------------------------------------------------- 评估
def _eval(args):
    opening, tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    if opening:
        os.environ['OPENING'] = opening
    else:
        os.environ.pop('OPENING', None)
    os.environ['OPEN_LEN'] = str(LEN); os.environ['OPEN_GUARD'] = '1'
    os.environ['TAPE_FILE'] = tp
    import kagsim, grand_arena as GA
    a = GA.load_agent(DEV + '/vN22p.py', 'a')
    b = GA.load_agent(DEV + '/tape_agent.py', 'b')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        A = a.agent(o0) if seat == 0 else a.agent(o1)
        g.step(A, b.agent(o1)) if seat == 0 else g.step(b.agent(o0), A)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return me - op


def pool(n):
    from multiprocessing import Pool
    return Pool(n, maxtasksperchild=1)      # ⛔ 每 job 全新进程, 杜绝跨 job 污染


if __name__ == '__main__':
    NMINE = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    os.makedirs(SEG, exist_ok=True)
    t00 = time.time()

    # ---- 选候选:金池 manifest 里 replay 在盘、按 bank 排序、每队限 3 条 ----
    rows = list(csv.DictReader(open(os.path.join(G, 'gold_manifest.csv'))))
    cand = []
    for r in rows:
        try:
            if int(r.get('replay', 0)) != 1: continue
            cand.append((float(r['bank']), r['episode_id'], int(r['seat']), r['team'], int(r['rating'])))
        except Exception:
            continue
    cand.sort(key=lambda x: -x[0])
    per = collections.Counter(); pick = []
    for bank, ep, seat, team, rating in cand:
        if per[team] >= 3: continue
        per[team] += 1; pick.append((ep, seat, team, rating, bank))
        if len(pick) >= NMINE: break
    print('金池 manifest %d 行 → 回放在盘 %d → 取 %d 条(每队≤3)bank %.0f~%.0f'
          % (len(rows), len(cand), len(pick), pick[-1][4], pick[0][4]), flush=True)

    P = pool(12)
    made = [x for x in P.map(_mine, pick) if x]
    P.close(); P.join()
    print('挖出 %d 个 144 步开局段  [%.0fs]' % (len(made), time.time() - t00), flush=True)

    # ---- 对手池 ----
    tapes = sorted(glob.glob(AN + '/ladder_opp_tapes_ourband/*.json')) + \
            [f for f in sorted(glob.glob(AN + '/ladder_opp_tapes_new/*.json'))
             if '765581' not in os.path.basename(f)]
    FULL = [(t, s) for t in tapes for s in (0, 1)]
    S1 = FULL[::7]                                  # 一阶段:稀疏抽样, 只淘汰灾难
    print('对手池 全量 %d 局;一阶段抽样 %d 局' % (len(FULL), len(S1)), flush=True)

    P = pool(12)
    base_full = np.array(P.map(_eval, [(None, t, s) for t, s in FULL]), float)
    P.close(); P.join()
    bw = int((base_full > 0).sum())
    print('基线 纯 vN22c:胜 %d/%d = %.1f%%  钱差均 %+.0f  [%.0fs]'
          % (bw, len(FULL), 100.0 * bw / len(FULL), base_full.mean(), time.time() - t00), flush=True)
    base_s1 = base_full[::7] if len(base_full) == len(FULL) else None

    # ---- 一阶段:淘汰灾难 ----
    print(); print('一阶段筛选(%d 局/段)…' % len(S1), flush=True)
    surv = []
    P = pool(12)
    for i, nm in enumerate(made):
        pth = os.path.join(SEG, nm)
        d = np.array(P.map(_eval, [(pth, t, s) for t, s in S1]), float)
        w = int((d > 0).sum())
        if w >= max(1, int(0.60 * (base_s1 > 0).sum())):     # 只要不比基线差太多就留
            surv.append((nm, w))
        if (i + 1) % 25 == 0:
            print('  %3d/%d 已筛, 存活 %d  [%.0fs]' % (i + 1, len(made), len(surv), time.time() - t00), flush=True)
    P.close(); P.join()
    print('一阶段存活 %d/%d(基线该子集胜 %d/%d)  [%.0fs]'
          % (len(surv), len(made), int((base_s1 > 0).sum()), len(S1), time.time() - t00), flush=True)

    # ---- 二阶段:全量 68 局 ----
    surv.sort(key=lambda x: -x[1])
    surv = surv[:60]
    print(); print('二阶段:全量 %d 局 × %d 段…' % (len(FULL), len(surv)), flush=True)
    out = []
    P = pool(12)
    for i, (nm, _) in enumerate(surv):
        pth = os.path.join(SEG, nm)
        d = np.array(P.map(_eval, [(pth, t, s) for t, s in FULL]), float)
        w = int((d > 0).sum())
        out.append((w, float(d.mean()), nm))
        if (i + 1) % 10 == 0:
            print('  %3d/%d  当前最好 胜 %d/%d  [%.0fs]'
                  % (i + 1, len(surv), max(o[0] for o in out), len(FULL), time.time() - t00), flush=True)
    P.close(); P.join()
    out.sort(reverse=True)
    json.dump([{'wins': w, 'money': m, 'seg': n} for w, m, n in out],
              open('/mnt/d/kaggle/data/index/segment_screen.json', 'w'))
    print()
    print('=' * 84)
    print('淘金结果(基线 纯 vN22c = 胜 %d/%d = %.1f%%, 钱 %+.0f)'
          % (bw, len(FULL), 100.0 * bw / len(FULL), base_full.mean()))
    print('=' * 84)
    print('%-34s %10s %8s %12s %s' % ('段', '胜/68', '胜率', '钱差均', '判决'))
    for w, m, n in out[:15]:
        meta = json.load(open(os.path.join(SEG, n)))
        tag = '★★ 优于基线' if w > bw else ('= 基线' if w == bw else '')
        print('%-34s %10s %7.1f%% %+12.0f %s'
              % (n[:34], '%d/%d' % (w, len(FULL)), 100.0 * w / len(FULL), m, tag))
    best = out[0]
    print()
    print('★ 最好一段:%s 胜 %d/%d(基线 %d) 钱 %+.0f' % (best[2], best[0], len(FULL), bw, best[1]))
    print('总用时 %.0f s' % (time.time() - t00))
