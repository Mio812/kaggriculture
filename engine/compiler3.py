# -*- coding: utf-8 -*-
# 本体 E2c(0915):扫带式派工 —— 从路线数据消化出的原理, 不读任何录带:
#   ① 每天把有活的格子按蛇形顺序切成 K 条带(K = 当日单位数), 按工作量均分, 每单位一条带;
#   ② 单位起步先在仓格把这条带要用的麦(喂几头取几件)和肥(要施几格取几件)一次取够;
#   ③ 沿带蛇形走, 每到一格把该格所有活做完(种→浇 / 喂→照料→收肥→收产品 / 收→种→浇), 不回头, 不为单个任务跨图;
#   ④ 带做完的单位回到贪心(捡剩余任务);路过仓格顺手卸货(基类已有)。
#   对照: 路线每单位·日 走 9.7 步 / 有效 12.3 件 / 每格 1.3 件;贪心 v2.4 走 11.0 / 9.6 / 0.9。
import collections
from compiler import *   # noqa

BUNDLE_ORDER = {'HARVEST': 0, 'FEED': 1, 'PLANT': 2, 'FERTILIZE': 3, 'WATER': 4, 'CARE': 5, 'COLLECT_FERTILIZER': 6, 'PLACE': 7}


class Compiler3(Compiler):
    def __init__(self, *a, itin_path='', band_hours=(0, 1, 2, 12), **kw):
        super().__init__(*a, **kw); self.band_hours = set(band_hours); self.sweep_stats = collections.Counter()

    def _snake(self, tiles):
        """蛇形顺序: 行主序, 奇数行反向"""
        rows = collections.defaultdict(list)
        for (x, y) in tiles: rows[y].append((x, y))
        out = []
        for y in sorted(rows):
            r = sorted(rows[y]); out += r if y % 2 == 0 else r[::-1]
        return out

    def _bands(self, st, pending, K, day):
        """有活的格子 → 蛇形 → 按工作量均分成 K 条带;返回 [(tiles, tasks_in_order)]"""
        work = collections.defaultdict(list)
        for task in pending:
            if task[0] in ('DROP', 'PICKUP'): continue
            if task[0] == 'HARVEST':                                           # 扫带不收未满产的非持续作物(路过就收会把 4 龄 4 件的麦收成 2 龄 2 件;让位收割留给贪心)
                t = st.tile(*task[1])
                if t['kind'] == T_PLANT:
                    crop = CROP_NAME[t['what']]; fy, myd, mx, ong = CROPS[crop]
                    if not ong and t['yield'] < mx and (day - t['planted']) < myd: continue
            if task[0] == 'WATER' and task[5] < 20: continue                   # 保险性浇水不进带
            work[task[1]].append(task)
        import math
        # v2: 扇区而非横条 —— 以仓格中心 (4.5,4.5) 为圆心按角度排序, 按工作量切成 K 个扇区(每个单位从仓格旁的畜栏起步向外扫, 包围盒紧凑, 路线数据里雇工的形态);
        #     扇区内按 (离仓格距离, 角度) 排序 = 由内向外扫
        cx = cy = 4.5
        ang = lambda xy: math.atan2(xy[1] - cy, xy[0] - cx)
        order = sorted(work, key=ang); total = sum(len(work[xy]) + (1 if any(tk[0] == 'PLANT' for tk in work[xy]) else 0) for xy in order)
        if not order or K <= 0: return []
        target = total / K; bands = []; cur = []; acc = 0
        for xy in order:
            w = len(work[xy]) + (1 if any(tk[0] == 'PLANT' for tk in work[xy]) else 0)
            cur.append(xy); acc += w
            if acc >= target and len(bands) < K - 1: bands.append(cur); cur = []; acc = 0
        if cur: bands.append(cur)
        out = []
        for tiles in bands:
            tiles = sorted(tiles, key=lambda xy: (abs(xy[0] - cx) + abs(xy[1] - cy), ang(xy)))
            q = []
            for xy in tiles: q += sorted(work[xy], key=lambda tk: BUNDLE_ORDER.get(tk[0], 9))
            out.append((tiles, q))
        return out

    def assign(self, st, day, h, queues, t):
        if self._cache[0] != t: self._cache = (t, self.tasks(st, day, h))
        if True:                                                               # 每小时: 空闲单位(新雇/带做完)重新划带, 不落回单任务贪心
            free = [u for u in range(st.nu) if not queues.get(u)]
            if free:
                taken = set(task[4] for q in queues.values() for task in q)
                pending = [task for task in self._cache[1] if task[4] not in taken]
                bands = self._bands(st, pending, len(free), day)
                # 带 ↔ 单位: 按带首格离单位的距离贪心配对
                for tiles, q in bands:
                    if not free or not q: continue
                    u = min(free, key=lambda u: dist(st.pos[u], tiles[0])); free.remove(u)
                    nfeed = sum(1 for tk in q if tk[0] == 'FEED' and tk[3] == 'WHEAT'); nfert = sum(1 for tk in q if tk[0] == 'FERTILIZE')
                    pre = []
                    if nfeed and st.inv(u, 'WHEAT') < nfeed and st.shed('WHEAT') > 0: pre.append(('PICKUP', nearest_core(st.pos[u]), ('WHEAT', min(5, nfeed - st.inv(u, 'WHEAT'), st.shed('WHEAT'))), None, ('PICKUP', u), 400))
                    if nfert and st.inv(u, 'FERTILIZER') < nfert and st.shed('FERTILIZER') > 0: pre.append(('PICKUP', nearest_core(st.pos[u]), ('FERTILIZER', min(5, nfert - st.inv(u, 'FERTILIZER'), st.shed('FERTILIZER'))), None, ('PICKUP2', u), 300))
                    queues[u] = pre + q; self.sweep_stats['bands'] += 1; self.sweep_stats['tiles'] += len(tiles)
        super().assign(st, day, h, queues, t)                                  # 剩余空闲单位 / 带做完的单位: 贪心捡任务

    def unit_act(self, st, u, queue, day):
        # 取货任务要先走到仓格
        while queue and queue[0][0] == 'PICKUP':
            k, xy, payload, need, key, value = queue[0]; pos = st.pos[u]
            if pos not in CORE: return step_toward(pos, nearest_core(pos))
            queue.pop(0)
            if st.shed(payload[0]) > 0: return ['PICKUP', payload[0], min(payload[1], st.shed(payload[0]))]
        return super().unit_act(st, u, queue, day)
