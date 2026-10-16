# -*- coding: utf-8 -*-
# 0914q(C 线第二刀):
#   ① 裁剪只在「装箱装不下」时做:先装箱, 装不下的组的步数才是真缺口, 按操作价值从低到高裁掉那么多步再装(原来用单线估计 capacity = Σcap − 2n,
#      每天凭空短 ~36 步 ⇒ 天天裁掉 CARE/COLLECT ⇒ 奶 190/259、肥 314/373, 而单位下午还空转 40 步)。
#   ② 季末萝卜规则绕过「首产前一天计划不要」的闸(plan 里萝卜为 0 时该闸把补种全挡掉)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

# ---- ① 把裁剪 + 装箱包成一个循环 ----
old1 = """    keep = [g for g in groups]
    dropped = 0
    line, tot = line_cost(keep)
    capacity = sum(cap_u.values()) - 2 * n_units          # 每单位取料步(麦/肥)上限 2
    if tot > capacity and not VALTRIM:                    # 旧法:按固定优先级整组丢
        keep = sorted(keep, key=prio)
        while keep and tot > capacity:
            keep.pop(); dropped += 1
            line, tot = line_cost(keep)
    if tot > capacity:
        vals = {}"""
new1 = """    keep = [g for g in groups]
    dropped = 0
    line, tot = line_cost(keep)
    capacity = sum(cap_u.values()) - 2 * n_units          # 每单位取料步(麦/肥)上限 2
    if PACKTRIM:
        capacity = 10 ** 9                                # 0914q:不按单线估计预裁, 交给装箱循环
    if tot > capacity and not VALTRIM:                    # 旧法:按固定优先级整组丢
        keep = sorted(keep, key=prio)
        while keep and tot > capacity:
            keep.pop(); dropped += 1
            line, tot = line_cost(keep)
    if tot > capacity:
        vals = {}"""
assert old1 in s; s = s.replace(old1, new1)

old2 = """    share = tot / float(n_units) + 4
    queues = {i: [] for i in range(n_units)}
    used = {i: 0 for i in range(n_units)}
    pos_u = {i: CORE[0] for i in range(n_units)}
    wheat_u = collections.Counter()
    fert_u = collections.Counter()
    ui = 0
    def _place(j, g, c, np_):
        queues[j] += [(op, (None if op.startswith(chr(80)+"ICKUP") else g[0])) for op in g[1]]
        used[j] += c; pos_u[j] = np_; wheat_u[j] += g[2]; fert_u[j] += g[5]
    for g in line:
        placed = False
        j = ui
        while j < n_units:                                          # ① 顺着蛇形线往后填, 份额是软目标
            c, np_ = gcost(pos_u[j], g)
            fixed = (1 if (wheat_u[j] or g[2]) else 0) + (1 if (fert_u[j] or g[5]) else 0)
            if used[j] + c + fixed <= cap_u[j] and (used[j] + c <= share or used[j] == 0):
                _place(j, g, c, np_); ui = j; placed = True
                break
            j += 1
        if not placed and PACKFB:                                   # ② 份额都满:放进剩余硬容量最大的单位(0914j:原实现在此直接丢组)
            best = None
            for j in range(n_units):
                c, np_ = gcost(pos_u[j], g)
                fixed = (1 if (wheat_u[j] or g[2]) else 0) + (1 if (fert_u[j] or g[5]) else 0)
                if used[j] + c + fixed <= cap_u[j]:
                    rem = cap_u[j] - used[j] - c
                    if best is None or rem > best[0]:
                        best = (rem, j, c, np_)
            if best is not None:
                _place(best[1], g, best[2], best[3]); placed = True
        if not placed:
            dropped += 1
"""
new2 = """    def pack(line, tot):
        share = tot / float(n_units) + 4
        queues = {i: [] for i in range(n_units)}
        used = {i: 0 for i in range(n_units)}
        pos_u = {i: CORE[0] for i in range(n_units)}
        wheat_u = collections.Counter()
        fert_u = collections.Counter()
        ui = 0
        unplaced = []
        def _place(j, g, c, np_):
            queues[j] += [(op, (None if op.startswith(chr(80)+"ICKUP") else g[0])) for op in g[1]]
            used[j] += c; pos_u[j] = np_; wheat_u[j] += g[2]; fert_u[j] += g[5]
        for g in line:
            placed = False
            j = ui
            while j < n_units:                                      # ① 顺着蛇形线往后填, 份额是软目标
                c, np_ = gcost(pos_u[j], g)
                fixed = (1 if (wheat_u[j] or g[2]) else 0) + (1 if (fert_u[j] or g[5]) else 0)
                if used[j] + c + fixed <= cap_u[j] and (used[j] + c <= share or used[j] == 0):
                    _place(j, g, c, np_); ui = j; placed = True
                    break
                j += 1
            if not placed and PACKFB:                               # ② 份额都满:放进剩余硬容量最大的单位
                best = None
                for j in range(n_units):
                    c, np_ = gcost(pos_u[j], g)
                    fixed = (1 if (wheat_u[j] or g[2]) else 0) + (1 if (fert_u[j] or g[5]) else 0)
                    if used[j] + c + fixed <= cap_u[j]:
                        rem = cap_u[j] - used[j] - c
                        if best is None or rem > best[0]:
                            best = (rem, j, c, np_)
                if best is not None:
                    _place(best[1], g, best[2], best[3]); placed = True
            if not placed:
                unplaced.append(g)
        return queues, used, pos_u, wheat_u, fert_u, unplaced
    queues, used, pos_u, wheat_u, fert_u, unplaced = pack(line, tot)
    if PACKTRIM and unplaced:                                       # 0914q:装不下的步数 = 真缺口, 按价值裁那么多再装(最多 3 轮)
        for _round in range(3):
            need = sum(len(g[1]) + 2 for g in unplaced)
            trims = []
            for gi, g in enumerate(keep):
                for oi, (v, must) in enumerate(op_values(g)):
                    if not must:
                        trims.append((v, gi, oi))
            trims.sort()
            removed = collections.defaultdict(set)
            cut = 0
            for v, gi, oi in trims:
                if cut >= need:
                    break
                removed[gi].add(oi); cut += 1
            if not removed:
                break
            new_keep = []
            for gi, g in enumerate(keep):
                if gi in removed:
                    ops = [op for oi, op in enumerate(g[1]) if oi not in removed[gi]]
                    if not ops:
                        dropped += 1
                        continue
                    g = (g[0], ops, g[2], g[3], g[4], (0 if 'FERTILIZE' in [g[1][oi] for oi in removed[gi]] else g[5]))
                new_keep.append(g)
            keep = new_keep
            line, tot = line_cost(keep)
            queues, used, pos_u, wheat_u, fert_u, unplaced = pack(line, tot)
            if not unplaced:
                break
    dropped += len(unplaced)
"""
assert old2 in s; s = s.replace(old2, new2)

# ---- ② 季末萝卜绕过水平闸 ----
old3 = """        if int(PLAN[min(29, day + CROPS[c]['fyd'] - 1)][c]) < count[c] + 1:
            continue                                   # 首产前一天计划已不要这么多 ⇒ 不补种(d1 补瓜 d11 收 ✓, d2 起不补)"""
new3 = """        if int(PLAN[min(29, day + CROPS[c]['fyd'] - 1)][c]) < count[c] + 1 and not (TAIL_CARROT and c == 'CARROT' and day >= 25):
            continue                                   # 首产前一天计划已不要这么多 ⇒ 不补种(d1 补瓜 d11 收 ✓, d2 起不补)"""
assert old3 in s; s = s.replace(old3, new3)
old4 = """TAIL_CARROT = os.environ.get('VX_TAIL_CARROT', '0') == '1'   # 季末空格全种萝卜(0914p)"""
new4 = """TAIL_CARROT = os.environ.get('VX_TAIL_CARROT', '0') == '1'   # 季末空格全种萝卜(0914p)
PACKTRIM = os.environ.get('VX_PACKTRIM', '0') == '1'         # 装箱失败才裁(0914q)"""
assert old4 in s; s = s.replace(old4, new4)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
