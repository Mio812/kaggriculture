# -*- coding: utf-8 -*-
# 对手分支 playbook(vT6 第二层「判断」):
#   对手分支 O = 血统里 216 步 tiles_nw 簇(前 NB 大的簇);每簇取 REPS 条代表带(自身池分最高、且本地有带文件);
#   我方成员按其 216 步状态分组为分支 B;对每个 (B, O):成员整带 vs O 的代表带 × K 种子, 按胜率(再按均差)排名。
#   落地到路由表 JSON 的 'playbook': {B216: {O216: [成员下标...]}}, 另存留出代表(HOLD 条/簇)供验证。
# 用法: NB=20 REPS=4 HOLD=3 K=2 python intent/build_playbook.py <router6 json> <out router6 json>
import os, sys, json, glob, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import tape_matrix as TM
AN = '/mnt/d/kaggle/data/analysis'
IDX = '/mnt/d/kaggle/data/index'
if __name__ == '__main__':
    from multiprocessing import Pool
    NB = int(os.environ.get('NB', '20')); REPS = int(os.environ.get('REPS', '4')); HOLD = int(os.environ.get('HOLD', '3')); K = int(os.environ.get('K', '2'))
    SEEDS = [1000003 + 7919 * (i + 9700) for i in range(K)]
    R = json.load(open(sys.argv[1])); members = R['members']
    S = json.load(open(IDX + '/tape_states.json'))
    rank = {os.path.basename(r['file'])[:-5]: r for r in json.load(open(IDX + '/tape_rank_all.json'))}
    k144 = members[0]['state']['144']
    lineage = {k: v for k, v in S.items() if v['144']['tiles_nw'] + '/' + v['144']['farmer'] == k144}
    c216 = collections.Counter(v['216']['tiles_nw'] for v in lineage.values())
    files = {}
    for d in ('tapes_all', 'ladder_opp_tapes_mine', 'ladder_opp_tapes_high', 'sub_56122747_tapes'):
        for f in glob.glob(AN + '/' + d + '/*.json'):
            files.setdefault(os.path.basename(f)[:-5], f)
    def own_score(k):
        r = rank.get(k); s = (r.get('s2') or r.get('s1')) if r else None
        return (s[0] * 100 + s[1] / 1000.0) if s else (50.0 if k in files else -1)
    reps = {}; hold = {}
    for O, n in c216.most_common(NB):
        ks = sorted([k for k, v in lineage.items() if v['216']['tiles_nw'] == O and k in files], key=lambda k: -own_score(k))
        reps[O] = [files[k] for k in ks[:REPS]]; hold[O] = [files[k] for k in ks[REPS:REPS + HOLD]]
    groups = collections.defaultdict(list)
    for i, m in enumerate(members):
        groups[m['state']['216']].append(i)
    jobs = []
    for B, idxs in groups.items():
        for i in idxs:
            for O in reps:
                for p in reps[O]:
                    for s in SEEDS:
                        jobs.append((i, O, p, s))
    print('成员 %d(216 分支 %d)× 对手分支 %d × 代表 %d × 种子 %d = %d 局' % (len(members), len(groups), len(reps), REPS, K, len(jobs)), flush=True)
    tmp = IDX + '/pb_members'; os.makedirs(tmp, exist_ok=True)
    for i, m in enumerate(members):
        json.dump({'seat': m.get('seat', 0), 'tape': m['tape']}, open('%s/%d.json' % (tmp, i), 'w'))
    t0 = time.time(); P = Pool(12, maxtasksperchild=300)
    res = P.map(TM._g, [('%s/%d.json' % (tmp, i), p, s) for i, O, p, s in jobs], chunksize=64); P.close(); P.join()
    agg = collections.defaultdict(lambda: [0, 0.0, 0])
    for (i, O, p, s), (me, op) in zip(jobs, res):
        a = agg[(i, O)]; a[0] += me > op; a[1] += me - op; a[2] += 1
    playbook = {}
    for B, idxs in groups.items():
        playbook[B] = {}
        for O in reps:
            ranked = sorted(idxs, key=lambda i: (-agg[(i, O)][0] / max(1, agg[(i, O)][2]), -agg[(i, O)][1]))
            playbook[B][O] = ranked[:5]
    R['playbook'] = playbook
    R['playbook_meta'] = {'reps': {O: [os.path.basename(p) for p in ps] for O, ps in reps.items()}, 'hold': {O: [os.path.basename(p) for p in ps] for O, ps in hold.items()}, 'K': K}
    json.dump(R, open(sys.argv[2], 'w'))
    print('[%.0fs] playbook 落地 %s:分支 %d × 对手簇 %d;留出代表 %d 条' % (time.time() - t0, sys.argv[2], len(playbook), len(reps), sum(len(v) for v in hold.values())))
    # 摘要:每个对手簇, 最好成员相对该分支平均的提升
    for O in list(reps)[:8]:
        line = []
        for B, idxs in list(groups.items())[:3]:
            ws = [agg[(i, O)][0] / max(1, agg[(i, O)][2]) for i in idxs]
            line.append('%s: 均 %.0f%% 最好 %.0f%% (n=%d)' % (B[:6], 100 * sum(ws) / len(ws), 100 * max(ws), len(idxs)))
        print('  对手簇 %s(%d 条): %s' % (O[:6], c216[O], ' | '.join(line)))
