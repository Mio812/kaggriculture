# 破局测试的数据源: 拿【真回放里高分席位的动作】当标签, 喂【回放里记录的真实 obs】。
#   arm A' = vNT1_bc (49 维)      arm B' = vNE3_bc (283 维引擎派生)
# 标签 = 老师那一步的动作映射进【我们自己的候选集】; 映射不到的行整行丢弃 ->
#   必须同时报【标签命中率】, 那是 top-1 的硬天花板(0906 的 14.9% 从没报过这个分母)。
#   用法: python teacher_run.py <A|B> [min_score] [max_eps] [procs]
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import numpy as np
import collect as CL

GOLD = '/mnt/d/kaggle/data/live_gold'
DEV = '/home/mio/kaggriculture/dev'
OUT = '/home/mio/kaggriculture/bcdata'
ARMS = {'A': DEV + '/vNT1_bc.py', 'B': DEV + '/vNE3_bc.py', 'W': DEV + '/vNE8_bc.py'}
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')


def teacher_list(min_score=2700):
    idx = json.load(open('/mnt/d/kaggle/data/index/episodes.json'))
    out = []
    for eid, v in idx.items():
        p = GOLD + '/' + eid + '.json'
        if not os.path.exists(p):
            continue
        for a in (v.get('agents') or []):
            s, seat = a.get('score'), a.get('seat')
            if s and s >= min_score and seat in (0, 1):
                out.append((int(eid), int(seat), float(s), v.get('date')))
    out.sort(key=lambda r: -r[2])
    return out


def units_of(o):
    f = o['farms'][o['player']]
    return [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]


def run_one(args):
    arm, eid, seat, idx_i = args
    jl = '%s/%sT/raw_%d_%d.jsonl' % (OUT, arm, eid, seat)
    npz = '%s/%sT/g_%d_%d.npz' % (OUT, arm, eid, seat)
    if os.path.exists(npz):
        return (eid, 0, 0, 0)
    for p in (jl, jl + '.err'):
        if os.path.exists(p):
            os.remove(p)
    os.environ['BC_DUMP'] = jl
    os.environ['BC_RATE'] = '1.0'
    os.environ['BC_ERR'] = jl + '.err'
    sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
    import grand_arena as GA
    mod = GA.load_agent(ARMS[arm], 't%d' % idx_i)
    if arm == 'W':
        for _k in ('wide_menu', 'wide_reach', 'wide_admit', 'wide_extra'): mod._P[_k] = 1
    d = json.load(open(GOLD + '/%d.json' % eid))
    steps = d['steps']
    T = len(steps)
    obss, acts = [], []
    for t in range(T):
        cell = steps[t][seat] if len(steps[t]) > seat else None
        o = (cell or {}).get('observation') or None
        if o is not None and 'player' not in o:
            o['player'] = seat
        obss.append(o)
        acts.append((cell or {}).get('action') or None)

    def ops_of(t):
        a = acts[t]
        if not a:
            return None
        return [a.get('farmer')] + list(a.get('hands') or [])

    n_dec = 0
    n_rounds = 0
    for t in range(T):
        o, a = obss[t], acts[t]
        if o is None or a is None or 'farms' not in o:
            continue
        try:
            u = units_of(o)
        except Exception:
            continue
        ops = ops_of(t)
        if ops is None:
            continue
        ops = ops[:len(u)] + [None] * max(0, len(u) - len(ops))
        n_rounds += len(u)
        # 移动动作的目标格 = 沿轨迹前推到它第一次做非移动动作时所站的格
        tgt = []
        for j in range(len(u)):
            op = ops[j]
            if not op:
                tgt.append(None)
                continue
            if op[0] not in MOVES:
                tgt.append(u[j])
                continue
            g = u[j]
            for t2 in range(t + 1, min(t + 25, T)):
                o2, a2 = obss[t2], acts[t2]
                if o2 is None or a2 is None or 'farms' not in o2:
                    break
                if o2.get('day') != o.get('day'):
                    break                       # 跨天雇工全换, 身份不可跨
                try:
                    u2 = units_of(o2)
                except Exception:
                    break
                if len(u2) != len(u):
                    break                       # 人数一变, 手的索引身份就断了
                op2 = ops_of(t2)
                if op2 is None or j >= len(op2) or not op2[j]:
                    break
                g = u2[j]
                if op2[j][0] not in MOVES:
                    break
            tgt.append(g)
        mod._TEACHER['ops'] = ops
        mod._TEACHER['tgt'] = tgt
        try:
            mod.agent(o)
            n_dec += 1
        except Exception:
            pass
    mod._TEACHER['ops'] = None
    mod._TEACHER['tgt'] = None
    n = CL.jsonl_to_npz(jl, npz, eid, 'valid') if os.path.exists(jl) else 0
    err = os.path.getsize(jl + '.err') if os.path.exists(jl + '.err') else 0
    if os.path.exists(jl):
        os.remove(jl)
    return (eid, n, n_rounds, err)


if __name__ == '__main__':
    from multiprocessing import Pool
    arm = sys.argv[1]
    mins = float(sys.argv[2]) if len(sys.argv) > 2 else 2700
    maxe = int(sys.argv[3]) if len(sys.argv) > 3 else 999
    procs = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    os.makedirs(OUT + '/' + arm + 'T', exist_ok=True)
    L = teacher_list(mins)[:maxe]
    print('老师席位 %d 个(分数 %.0f-%.0f), 局 %d' % (
        len(L), L[-1][2], L[0][2], len(set(r[0] for r in L))), flush=True)
    jobs = [(arm, eid, seat, i) for i, (eid, seat, s, dt) in enumerate(L)]
    t0 = time.time()
    tot = dec = 0
    with Pool(procs) as P:
        for eid, n, nd, err in P.imap_unordered(run_one, jobs):
            tot += n
            dec += nd
            print('  ep%d  行 %d / 派工轮次 %d (命中 %.1f%%)  累计 %d  %.0fs' % (eid, n, nd, 100.0*n*4/max(1,nd), tot, time.time() - t0), flush=True)
    print('arm %s 老师集: %d 行(已按 STRIDE=4 抽), 派工轮次 %d, 标签命中率 %.1f%% [= top-1 的硬天花板], %.0fs -> %s/%sT/'
          % (arm, tot, dec, 100.0*tot*4/max(1,dec), time.time() - t0, OUT, arm))
