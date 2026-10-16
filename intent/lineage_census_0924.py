# -*- coding: utf-8 -*-
# 0924 血统普查(USER 审计:「专家在集中的池子里比通才得分高 —— 答案完全取决于池子的血统集中度」)。
#   指纹 = d0(步 0-23)农场动作(farmer + hands, 不含市场单)的 SHA-256 前 10 位(沿用 RUNS 678 的方法, 去掉市场单以免被对手反应污染);
#   另记开局市场签名(步 0-1 的麦单)作家族辅助标签。
#   参照:本地全部公开底盘 ext_*.py + 我方包, 在 kagsim 里对 PASS 跑 24 步(两席 × 两种子, 先验证指纹对种子/席位不变)。
#   输出:每个池(我方真实对手 / elite / top100 / elite_hold)的血统构成 + 按 rating 分段 + 未识别指纹的头部。
#   用法: python intent/lineage_census_0924.py [REF_ONLY=1]
import os, sys, json, glob, hashlib, collections, importlib.util, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
DEV = '/home/mio/kaggriculture/dev'; A = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
POOLS = [('我方真实对手(mine)', A + '/ladder_opp_tapes_mine'), ('elite', A + '/ladder_opp_tapes_elite'),
         ('top100', A + '/ladder_opp_tapes_top100'), ('elite_hold', A + '/elite_hold')]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
NSTEP = int(os.environ.get('NSTEP', '24'))


def farm_fp(tape):
    x = [{'f': (a or {}).get('farmer') or ['PASS'], 'h': [list(h) for h in ((a or {}).get('hands') or [])]} for a in tape[:NSTEP]]
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]


def open_sig(tape):
    out = []
    for t in (0, 1):
        for m in (((tape[t] if t < len(tape) else None) or {}).get('market') or []):
            if m and len(m) > 2 and m[1] == 'WHEAT': out.append(('B' if m[0] == 'BUY_PRODUCT' else 'S') + str(m[2]))
        out.append('|')
    return ''.join(out).strip('|') or '-'


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def ref_job(args):
    path, seed, seat = args
    import kagsim
    try:
        m = _load(path, 'ref_%d_%d' % (seed, seat))
        try: m._state.clear()
        except Exception: pass
        g = kagsim.Game(seed); tape = []
        for t in range(NSTEP):
            o = g.observe(seat); o['step'] = t
            try: a = m.agent(o, None)
            except Exception: a = PASS
            tape.append(a); g.step(a, PASS) if seat == 0 else g.step(PASS, a)
        return (os.path.basename(path), seed, seat, farm_fp(tape), open_sig(tape))
    except Exception as e:
        return (os.path.basename(path), seed, seat, 'ERR', str(e)[:60])


def short(n):
    n = n.replace('ext_', '').replace('.py', '').replace('ahmedberatozer_kaggriculture_', 'ahmed_').replace('nathanjacob_kaggriculture_', 'nj_')
    return n[:34]


if __name__ == '__main__':
    refs = sorted(glob.glob(DEV + '/ext_*.py')) + [DEV + '/sub_vT7%s_tet.py' % h for h in ('h17', 'h16', 'h14', 'h8') if os.path.exists(DEV + '/sub_vT7%s_tet.py' % h)]
    jobs = [(p, sd, st) for p in refs for sd in (1000003, 3000001) for st in (0, 1)]
    with mp.Pool(int(os.environ.get('NPROC', '4')), maxtasksperchild=2) as pool: res = pool.map(ref_job, jobs, chunksize=1)
    per = collections.defaultdict(set); osig = {}
    for name, sd, st, fp, os_ in res:
        per[name].add(fp); osig.setdefault(name, os_)
    inv = sum(1 for v in per.values() if len(v) == 1 and 'ERR' not in v)
    print('参照 %d 个 agent;指纹对种子×席位不变的 %d 个' % (len(per), inv))
    fp2names = collections.defaultdict(list)
    for name, fps in sorted(per.items()):
        for fp in fps:
            if fp != 'ERR': fp2names[fp].append(short(name))
        if len(fps) > 1 or 'ERR' in fps: print('  ⚠️ %-36s 指纹不唯一/报错: %s' % (short(name), sorted(fps)))
    print('参照指纹 → agent(同指纹 = 同一 d0 农场开局 = 同家族):')
    for fp, ns in sorted(fp2names.items(), key=lambda kv: -len(kv[1])):
        print('  %s  %s' % (fp, ', '.join(ns)))
    json.dump({fp: ns for fp, ns in fp2names.items()}, open(IDX + '/lineage_ref_fp_0924.json', 'w'), ensure_ascii=False, indent=0)
    if os.environ.get('REF_ONLY') == '1': sys.exit(0)
    for pname, d in POOLS:
        rs = []
        for f in glob.glob(d + '/*.json'):
            try: r = json.load(open(f))
            except Exception: continue
            t = r.get('tape') or []
            if len(t) < NSTEP: continue
            fp = farm_fp(t); rs.append({'fp': fp, 'fam': '/'.join(fp2names.get(fp, [])[:3]) or '未识别:' + fp, 'name': r.get('name'), 'rating': r.get('rating') or r.get('min_score') or r.get('lb_score'), 'won': r.get('won'), 'osig': open_sig(t)})
        if not rs: print('\n== %s: 空' % pname); continue
        c = collections.Counter(x['fam'] for x in rs); teams = collections.defaultdict(set)
        for x in rs: teams[x['fam']].add(x['name'])
        print('\n== %s:%d 席, %d 支队伍, %d 个指纹' % (pname, len(rs), len({x['name'] for x in rs}), len({x['fp'] for x in rs})))
        for fam, n in c.most_common(12):
            print('  %5.1f%%  %3d 席 %3d 队  %s' % (100 * n / len(rs), n, len(teams[fam]), fam[:90]))
        ident = sum(n for fam, n in c.items() if not fam.startswith('未识别'))
        print('  ⇒ 可归因到本地公开/我方 agent 的:%d/%d = %.1f%%;最大单一家族 %.1f%%' % (ident, len(rs), 100 * ident / len(rs), 100 * c.most_common(1)[0][1] / len(rs)))
