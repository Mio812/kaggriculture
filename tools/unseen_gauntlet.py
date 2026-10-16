# 未见对手角斗: 用「从未进过竞技场/搜索池」的对手评估两个候选, 判断搜索结果是否只学会打训练池
# 对手 = pool.json 里第 7-16 条活体带(竞技场只用前 6) + 我方旧血统(v28/v25a/v20 若存在)
# 用法: python unseen_gauntlet.py A.py B.py [seed0=1400000] [per=2]
import os, sys, json, importlib.util, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA
import kagsim

A, B = sys.argv[1], sys.argv[2]
seed0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1400000
per = int(sys.argv[4]) if len(sys.argv) > 4 else 2
DEV = GA.DEV
pool = json.load(open('/mnt/d/kaggle/data/opp_live/pool.json'))
opps = [nm + '.py' for nm in pool[6:]] + [f for f in ('v28.py', 'v25a.py', 'v20.py') if os.path.exists(os.path.join(DEV, f))]
opps = [o for o in opps if os.path.exists(os.path.join(DEV, o))]
print('未见对手 %d: %s' % (len(opps), ' '.join(o[:-3] for o in opps)))
t0 = time.time()
tot = {A: [0.0, 0.0, 0], B: [0.0, 0.0, 0]}
print('%-26s %14s %14s %8s' % ('对手', A[:-3] + ' 均差', B[:-3] + ' 均差', 'B−A'))
for o in opps:
    row = {}
    for cand in (A, B):
        ds = []; ms = []; os_ = []
        for i in range(per):
            for seat in (0, 1):
                me, op = GA.play(os.path.join(DEV, cand), os.path.join(DEV, o), seed0 + i * 37, seat)
                ds.append(me - op); ms.append(me); os_.append(op)
        row[cand] = (sum(ds) / len(ds), sum(ms) / len(ms), sum(os_) / len(os_))
        tot[cand][0] += sum(ds); tot[cand][1] += sum(ms); tot[cand][2] += len(ds)
    print('%-26s %+14.0f %+14.0f %+8.0f   (我 %.0f→%.0f, 对 %.0f→%.0f)' % (
        o[:-3][:26], row[A][0], row[B][0], row[B][0] - row[A][0], row[A][1], row[B][1], row[A][2], row[B][2]))
for cand in (A, B):
    n = max(1, tot[cand][2])
    print('%s 合计: 均差 %+.0f/局  我方均钱 %.0f  (%d 局)' % (cand, tot[cand][0] / n, tot[cand][1] / n, n))
print('B−A 合计 %+.0f/局  (%.0fs)' % (tot[B][0] / max(1, tot[B][2]) - tot[A][0] / max(1, tot[A][2]), time.time() - t0))
