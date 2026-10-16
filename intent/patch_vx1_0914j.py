# -*- coding: utf-8 -*-
# 0914j:① 派工装箱 bug —— 组装不进「当前单位的均摊份额」时 ui 一路后移, 走到最后一个单位之后剩下的组全部丢掉(d6 丢 3 组 = 最远的瓜没浇, 2 格枯死, 其余晚熟, 瓜钱 d10 拿不到);
#          修法:份额只是软目标, 装不进就退回到「剩余硬容量最大的单位」;真装不下才丢。
#        ② 现金缺口封顶 2500(写死)去掉:缺口 = 圈存 + 计划今天买不起的种子/畜(计划驱动), 卖到够为止。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old1 = """    for g in line:
        placed = False
        while ui < n_units:
            c, np_ = gcost(pos_u[ui], g)
            fixed = (1 if (wheat_u[ui] or g[2]) else 0) + (1 if (fert_u[ui] or g[5]) else 0)
            if used[ui] + c + fixed <= cap_u[ui] and (used[ui] + c <= share or used[ui] == 0):
                queues[ui] += [(op, (None if op.startswith(chr(80)+"ICKUP") else g[0])) for op in g[1]]
                used[ui] += c; pos_u[ui] = np_; wheat_u[ui] += g[2]; fert_u[ui] += g[5]
                placed = True
                break
            ui += 1
        if not placed:
            dropped += 1
"""
new1 = """    def _place(j, g, c, np_):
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
        if not placed:                                              # ② 份额都满:放进剩余硬容量最大的单位(0914j:原实现在此直接丢组)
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
assert old1 in s; s = s.replace(old1, new1)
old2 = """             cash_need=reserve + min(unmet, 2500), fert_reserve=len(fert_jobs))"""
new2 = """             cash_need=reserve + (unmet if CASH_NEED_FULL else min(unmet, 2500)), fert_reserve=len(fert_jobs))"""
assert old2 in s; s = s.replace(old2, new2)
old3 = """MDROP = os.environ.get('VX_MDROP', '0') == '1'           # 上午入仓(0914h)"""
new3 = """MDROP = os.environ.get('VX_MDROP', '0') == '1'           # 上午入仓(0914h)
CASH_NEED_FULL = os.environ.get('VX_NEEDFULL', '0') == '1'   # 现金缺口不封顶(0914j)"""
assert old3 in s; s = s.replace(old3, new3)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
