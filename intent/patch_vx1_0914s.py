# -*- coding: utf-8 -*-
# 0914s(C 线第三刀:把空转填满):装箱后每个单位剩下的步数, 用「被裁掉的可选操作」(CARE / COLLECT / 窗口浇水 / 施肥 / 种植)就近填满,
#   价值高、离得近的先填。证据:同局账每天空转 40 步, 同时 CARE/COLLECT 被裁 → 奶 174/259、肥 229/373。env VX_FILL=1。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """    dropped += len(unplaced)
"""
new = """    dropped += len(unplaced)
    if FILL:
        # 收集可选单步:被裁掉的 op(removed)+ 没放下的组里的非必做 op;必做 op 也可填(整组没放下时 FEED 最要紧)
        singles = []
        seen = set()
        for g in groups:
            ov = op_values(g)
            for oi, op in enumerate(g[1]):
                if op.startswith(chr(80) + 'ICKUP') or op == 'GO' or op.startswith('PLACE') or op.startswith('BUILD'):
                    continue
                singles.append((ov[oi][0], g[0], op))
        placed_ops = collections.Counter()
        for q in queues.values():
            for op, t in q:
                placed_ops[(t, op)] += 1
        need_ops = collections.Counter((t, op) for _v, t, op in singles)
        avail = []
        for v, t, op in singles:
            k = (t, op)
            if placed_ops[k] > 0:
                placed_ops[k] -= 1
                continue
            avail.append((v, t, op))
        avail.sort(key=lambda x: -x[0])
        for i in range(n_units):
            rem = cap_u[i] - used[i]
            pos = pos_u[i]
            while rem >= 2 and avail:
                best = None
                for k2, (v, t, op) in enumerate(avail):
                    c = _dist(pos, t) + 1
                    if c <= rem:
                        sc = v / float(c)
                        if best is None or sc > best[0]:
                            best = (sc, k2, c)
                if best is None:
                    break
                v, t, op = avail.pop(best[1])
                if op == 'FEED':
                    wheat_u[i] += 1
                if op == 'FERTILIZE':
                    fert_u[i] += 1
                queues[i].append((op, t)); used[i] += best[2]; pos = t; rem = cap_u[i] - used[i]
            pos_u[i] = pos
"""
assert old in s; s = s.replace(old, new)
old2 = """PACKTRIM = os.environ.get('VX_PACKTRIM', '0') == '1'         # 装箱失败才裁(0914q)"""
new2 = """PACKTRIM = os.environ.get('VX_PACKTRIM', '0') == '1'         # 装箱失败才裁(0914q)
FILL = os.environ.get('VX_FILL', '0') == '1'                 # 空闲步数就近填可选操作(0914s)"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
