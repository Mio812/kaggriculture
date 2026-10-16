# 区块路线搜索(0905, USER:「公开的能做出来,我们搜不出来吗」)
# 方法 = yhay81 的原方法(区块换带 + 边界处测), 但候选带来自我们合法持有的公开源码, 选路由我们的尺子拟合。
# 八路线版的段结构: seg0 1 条 · seg1 2 条 · seg2 1 条 · seg3 3 条 · seg4 5 条 = 1×2×1×3×5 = 30 条完整赛季路线。
# 做法: 编译出「强制指定 (s1,s2,s3,s4)」的变体, 在尺子上逐段坐标下降, 找最优组合; 与 r5 / 八路线原版对照。
# 用法: python seg_search.py TAG [--seeds 12] [--pool public]
import os, sys, subprocess, itertools, json, time
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV; SRC = '/home/mio/kaggriculture/dev/sixday_src'; OUT = '/mnt/d/kaggle/data/search'
NROUTES = {1: 2, 2: 1, 3: 3, 4: 5}
PY = '/home/mio/lz/bin/python'


def build(combo):
    """combo = (s1,s2,s3,s4) -> 编译出强制该组合的 agent, 返回 dev 下的包装器名"""
    name = 'sd_%d%d%d%d' % combo
    pkg = os.path.join(DEV, name + '_pkg')
    if os.path.exists(os.path.join(pkg, 'agent_%s.so' % name)) and os.path.exists(os.path.join(DEV, 'v_%s.py' % name)):
        return 'v_%s.py' % name
    os.makedirs(pkg, exist_ok=True)
    src = open(os.path.join(SRC, 'policy.cpp'), encoding='utf-8', errors='replace').read()
    old = """        case 1: selected_[1] = select_segment_1(features); break;
        case 2: selected_[2] = select_segment_2(features); break;
        case 3: selected_[3] = select_segment_3(features); break;
        case 4: selected_[4] = select_segment_4(features); break;"""
    new = """        case 1: selected_[1] = %d; break;
        case 2: selected_[2] = %d; break;
        case 3: selected_[3] = %d; break;
        case 4: selected_[4] = %d; break;""" % combo
    assert src.count(old) == 1, 'anchor not found'
    open('/tmp/policy_%s.cpp' % name, 'w', encoding='utf-8').write(src.replace(old, new))
    r = subprocess.run(['g++', '-O2', '-std=c++17', '-shared', '-fPIC', '-I' + SRC, '-I' + os.path.join(SRC, 'include'),
                        '/tmp/policy_%s.cpp' % name, os.path.join(SRC, 'submission_bridge.cpp'),
                        '-o', os.path.join(pkg, 'agent_%s.so' % name)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]
    main = open(os.path.join(SRC, 'agent_main.py'), encoding='utf-8').read()
    main = main.replace('f"agent.{extension}"', 'f"agent_%s.{extension}"' % name)
    open(os.path.join(pkg, 'main.py'), 'w', encoding='utf-8').write(main)
    open(os.path.join(DEV, 'v_%s.py' % name), 'w', encoding='utf-8').write(
        'import importlib.util, os, sys\n'
        "_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '%s_pkg', 'main.py')\n" % name +
        "_s = importlib.util.spec_from_file_location('%s_m', _p); _m = importlib.util.module_from_spec(_s); sys.modules['%s_m'] = _m; _s.loader.exec_module(_m)\n" % (name, name) +
        'def agent(obs, configuration=None): return _m.agent(obs, configuration)\n')
    return 'v_%s.py' % name


def evaluate(cands, opps, seeds):
    import multiprocessing as mp

    def job(t):
        c, o, s, seat = t
        try:
            import kagsim; kagsim.set_fixed_shops(True)
            me, op = GA.play(os.path.join(DEV, c), os.path.join(DEV, o), s, seat)
            return t, me, op
        except Exception:
            return t, 0.0, 0.0
    jobs = [(c, o, s, seat) for c in cands for o in opps for s in seeds for seat in (0, 1)]
    with mp.Pool(int(os.environ.get('SEG_PROCS', '10'))) as pool:
        res = pool.map(_job_wrap, jobs, chunksize=2)
    agg = {}
    for (c, o, s, seat), me, op in res:
        a = agg.setdefault(c, {}); b = a.setdefault(o, [0.0, 0])
        b[0] += 1.0 if me > op else (0.5 if me == op else 0.0); b[1] += 1
    out = {}
    for c, per in agg.items():
        sc = {o: 100.0 * v[0] / v[1] for o, v in per.items()}
        out[c] = {'per': sc, 'mean': sum(sc.values()) / len(sc), 'min': min(sc.values())}
    return out


def _job_wrap(t):
    c, o, s, seat = t
    try:
        import kagsim; kagsim.set_fixed_shops(True)
        me, op = GA.play(os.path.join(DEV, c), os.path.join(DEV, o), s, seat)
        return t, me, op
    except Exception:
        return t, 0.0, 0.0


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else 'seg'
    nseeds = int(sys.argv[sys.argv.index('--seeds') + 1]) if '--seeds' in sys.argv else 12
    seeds = [1510000 + 10000 * i for i in range(nseeds)]
    hold = [2510000 + 10000 * i for i in range(nseeds)]
    opps = ['v48_agent.py', 'vF1_r5.py', 'v_pk58.py', 'v_ik.py', 'v_hfx.py']
    ref = evaluate(['vF1_r5.py'], opps, seeds)
    print('参照 r5(排除自身镜像): %s' % {k[:5]: round(v) for k, v in ref['vF1_r5.py']['per'].items()}, flush=True)
    cur = (0, 0, 0, 0); log = []
    base = build(cur)
    r = evaluate([base], opps, seeds)
    best = r[base]['mean']
    print('八路线原版(强制 0,0,0,0): mean %.1f%% %s' % (best, {k[:5]: round(v) for k, v in r[base]['per'].items()}), flush=True)
    for rd in range(2):
        for seg in (4, 3, 1):
            cands = []
            for v in range(NROUTES[seg]):
                combo = list(cur); combo[seg - 1] = v; combo = tuple(combo)
                cands.append((combo, build(combo)))
            rr = evaluate([c[1] for c in cands], opps, seeds)
            win = max(cands, key=lambda c: rr[c[1]]['mean'])
            line = 'round %d seg%d: %s' % (rd, seg, {str(c[0]): round(rr[c[1]]['mean'], 1) for c in cands})
            print(line, flush=True); log.append(line)
            if rr[win[1]]['mean'] > best:
                best = rr[win[1]]['mean']; cur = win[0]
                print('   采纳 %s -> mean %.1f%%' % (str(cur), best), flush=True)
    fin = build(cur)
    hr = evaluate([fin, 'vF1_r5.py'], opps, hold)
    print('最优组合 %s: 训练 mean %.1f%% | 留出 mean %.1f%% (r5 留出 %.1f%%)' % (str(cur), best, hr[fin]['mean'], hr['vF1_r5.py']['mean']), flush=True)
    print('   留出逐族: %s' % {k[:5]: round(v) for k, v in hr[fin]['per'].items()}, flush=True)
    json.dump({'combo': cur, 'train_mean': best, 'hold': hr[fin]['per']}, open(os.path.join(OUT, 'seg_%s.json' % tag), 'w'))


if __name__ == '__main__':
    main()
