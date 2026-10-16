# -*- coding: utf-8 -*-
# 任意 agent(可带 TAPE_FILE 环境)vs 前 100 + elite 录带池(池带原生席位, agent 坐对面), K 个全新种子;报池胜率/均钱差。
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
AN = '/mnt/d/kaggle/data/analysis'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
_AG = {}


def _g(args):
    agent_path, tape_file, env_json, pool, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    for k, v in json.loads(env_json).items():
        os.environ[k] = v
    if tape_file:
        os.environ['TAPE_FILE'] = tape_file
    import kagsim, grand_arena as GA
    key = (agent_path, tape_file, env_json)
    if key not in _AG:
        _AG[key] = GA.load_agent(agent_path, 'avp_%d' % (abs(hash(key)) % 10 ** 8))
    a = _AG[key]
    Pj = json.load(open(pool)); Pt = Pj['tape']; sp = int(Pj.get('seat', 0))
    if os.environ.get('FIX_SHOPS', '0') == '1':                       # 0914: 强制录带原局店序, 免得我方动作改了除草 rng 把对手的计划打错店
        sh = Pj.get('shops')
        if not sh:
            global _SHOPS_IDX
            if '_SHOPS_IDX' not in globals(): _SHOPS_IDX = json.load(open('/mnt/d/kaggle/data/index/shops_by_ep_seat.json'))
            sh = _SHOPS_IDX.get(os.path.basename(pool)[:-5])
        names = [(x[1] if isinstance(x, (list, tuple)) else x) for x in (sh or [])]
        kagsim.set_shop_schedule(names if len(names) >= 8 else [])
    else:
        kagsim.set_shop_schedule([])
    try: a._J1['repicks'] = []; a._J1['mlock'] = []                    # 0924: 再选日志是只写的, 每局清空以便逐局归因(不影响决策);0925 镜像锁日志同理
    except Exception: pass
    g = kagsim.Game(int(seed))
    for i in range(719):
        o = g.observe(1 - sp)
        try: A = a.agent(o)
        except Exception: A = dict(PASS)
        b = Pt[i] if i < len(Pt) else PASS
        if sp == 0: g.step(b, A)
        else: g.step(A, b)
    f = g.observe(0)['farms']
    me, op = float(f[1 - sp]['money']), float(f[sp]['money'])
    OD = os.environ.get('OUT_DIR')
    if OD:                                                              # 0924: 逐局记录(与 record_live_pool 同格式)⇒ gate_report 可配对 + 报 book 命中率/三层归因
        reps = [{k: x.get(k) for k in ('step', 'from', 'to', 'book', 'prior', 'evaluated', 'model', 'cands')} for x in ((getattr(a, '_J1', None) or {}).get('repicks') or [])]
        pe = os.path.basename(pool)[:-5]
        rec = {'seed': int(seed), 'seat': sp, 'shops': list(Pj.get('shops') or []), 'pool_ep': pe, 'won': int(op > me), 'bank': op, 'opp_bank': me,
               'name': Pj.get('name'), 'tape': Pt[:24], 'our_repicks': reps, 'our_mlock': list((getattr(a, '_J1', None) or {}).get('mlock') or [])}
        os.makedirs(OD, exist_ok=True); fn = os.path.join(OD, '%s_%d.json' % (pe, int(seed)))
        json.dump(rec, open(fn + '.tmp', 'w')); os.replace(fn + '.tmp', fn)
    return me, op


if __name__ == '__main__':
    from multiprocessing import Pool
    K = int(os.environ.get('K', '4'))
    I0 = int(os.environ.get('SEED_I0', '0'))                           # 0925: 复现用全新种子(从第 I0 个种子起取 K 个)
    SEEDS = [1000003 + 7919 * (i + 6000) for i in range(I0, I0 + K)]
    pool_files = []
    for d in os.environ.get('POOL_DIRS', 'ladder_opp_tapes_top100,ladder_opp_tapes_elite').split(','):
        for f in sorted(glob.glob(os.path.join(AN, d, '*.json'))):
            j = json.load(open(f))
            if j.get('seat') is not None and len(j.get('tape') or []) >= 719:
                pool_files.append(f)
    # 参数:每个候选 "agent.py|tape.json|ENV1=a,ENV2=b"(tape 与 ENV 可空)
    cands = []
    for arg in sys.argv[1:]:
        parts = arg.split('|'); ag = parts[0]; tp = parts[1] if len(parts) > 1 and parts[1] else None
        env = dict(kv.split('=', 1) for kv in parts[2].split(',')) if len(parts) > 2 and parts[2] else {}
        cands.append((ag, tp, json.dumps(env, sort_keys=True), arg))
    print('候选 %d × 池 %d × %d 种子' % (len(cands), len(pool_files), K), flush=True)
    P = Pool(int(os.environ.get('NPROC', '12')), maxtasksperchild=200); t0 = time.time()
    for ag, tp, env, label in cands:
        res = P.map(_g, [(ag, tp, env, p, s) for p in pool_files for s in SEEDS], chunksize=8)
        me = np.array([r[0] for r in res]); op = np.array([r[1] for r in res])
        print('%-70s 池胜率 %5.1f%%  均钱差 %+7.0f  我方均钱 %.0f' % (label[-70:], 100.0 * (me > op).mean(), (me - op).mean(), me.mean()), flush=True)
    P.close(); P.join(); print('[%.0fs]' % (time.time() - t0))
