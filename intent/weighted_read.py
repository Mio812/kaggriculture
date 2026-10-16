# -*- coding: utf-8 -*-
# 综合读数(USER 0910 规矩:强度一律报「对手分段 × 顶端人群频率」加权表, 单池数只作分段证据)。
#   分段 = 对手第 9 天(216 步)农场状态簇(血统内)/ 非血统;频率 = 状态索引里(≥2700 顶级局)各簇席位占比。
#   人群样本:精英池(ladder_opp_tapes_top100 + elite)与活对手池(mine + high)。
# 用法: NSEED=3 python intent/weighted_read.py <agent.py|spec> [...]
import os, sys, json, glob, collections, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import agent_vs_pool as AVP
from multiprocessing import Pool
AN = '/mnt/d/kaggle/data/analysis'
IDX = '/mnt/d/kaggle/data/index'
S = json.load(open(IDX + '/tape_states.json'))
K144 = os.environ.get('K144', '8ce01e427b/ec858a3b58')


def seg_of(path):
    k = os.path.basename(path)[:-5]
    v = S.get(k)
    if v is None:
        return '非血统(无索引)'
    if v['144']['tiles_nw'] + '/' + v['144']['farmer'] != K144:
        return '非血统'
    return '血统:' + v['216']['tiles_nw'][:6]


def parse(spec):
    parts = spec.split('|')
    env = {}
    for kv in (parts[2] if len(parts) > 2 else '').split(','):
        if '=' in kv:
            k, v = kv.split('=', 1); env[k] = v
    return parts[0], (parts[1] if len(parts) > 1 else ''), json.dumps(env)


if __name__ == '__main__':
    specs = sys.argv[1:]
    NS = int(os.environ.get('NSEED', '3'))
    SEEDS = [1000003 + 7919 * (i + 9900) for i in range(NS)]
    pools = {'精英池': sorted(glob.glob(AN + '/ladder_opp_tapes_top100/*.json') + glob.glob(AN + '/ladder_opp_tapes_elite/*.json')),
             '活对手池': sorted(glob.glob(AN + '/ladder_opp_tapes_mine/*.json') + glob.glob(AN + '/ladder_opp_tapes_high/*.json'))}
    lin = {k: v for k, v in S.items() if v['144']['tiles_nw'] + '/' + v['144']['farmer'] == K144}
    c216 = collections.Counter('血统:' + v['216']['tiles_nw'][:6] for v in lin.values())
    freq = {'非血统': (len(S) - len(lin)) / float(len(S))}
    for k, n in c216.items():
        freq[k] = n / float(len(S))
    jobs = []
    for sp in specs:
        path, tape, env = parse(sp)
        for pn, ps in pools.items():
            for p in ps:
                for s in SEEDS:
                    jobs.append((sp, pn, p, s, path, tape, env))
    t0 = time.time()
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=40)
    res = P.map(AVP._g, [(path, tape, env, p, s) for sp, pn, p, s, path, tape, env in jobs], chunksize=6)
    P.close(); P.join()
    W = collections.defaultdict(lambda: [0, 0])
    for (sp, pn, p, s, _a, _b, _c), (me, op) in zip(jobs, res):
        sg = seg_of(p)
        W[(sp, pn, sg)][0] += me > op; W[(sp, pn, sg)][1] += 1
        W[(sp, pn, 'ALL')][0] += me > op; W[(sp, pn, 'ALL')][1] += 1
    print('[%.0fs] %d 局;索引 %d 席位, 血统 %d(%.1f%%);频率 = 顶级局索引簇占比' % (time.time() - t0, len(jobs), len(S), len(lin), 100.0 * len(lin) / len(S)))
    names = [os.path.basename(sp.split('|')[0])[:16] for sp in specs]
    for pn in pools:
        segs = sorted({sg for (sp, p2, sg) in W if p2 == pn and sg != 'ALL'}, key=lambda sg: -freq.get(sg, 0))
        print('== 人群样本 %s(%d 条带 × %d 种子)' % (pn, len(pools[pn]), NS))
        print('   %-16s %6s | %s' % ('分段', '顶端频率', ' | '.join('%-13s' % n for n in names)))
        for sg in segs:
            row = []
            for sp in specs:
                w, n = W.get((sp, pn, sg), [0, 0])
                row.append('%4.0f%% (%2d)' % (100.0 * w / n, n) if n else '%13s' % '-')
            if any(W.get((sp, pn, sg), [0, 0])[1] >= 3 for sp in specs):
                print('   %-16s %5.1f%% | %s' % (sg, 100 * freq.get(sg, 0), ' | '.join('%-13s' % r for r in row)))
        tot, wtd = [], []
        for sp in specs:
            w, n = W[(sp, pn, 'ALL')]; tot.append('%5.1f%%' % (100.0 * w / n))
            num = den = 0.0
            for sg in segs:
                w2, n2 = W.get((sp, pn, sg), [0, 0])
                if n2 and sg in freq:
                    num += freq[sg] * w2 / n2; den += freq[sg]
            wtd.append('%5.1f%%' % (100 * num / den) if den else '-')
        print('   %-16s %6s | %s' % ('未加权合计', '', ' | '.join('%-13s' % t for t in tot)))
        print('   %-16s %6s | %s' % ('按顶端频率加权', '', ' | '.join('%-13s' % t for t in wtd)))
