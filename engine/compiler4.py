# -*- coding: utf-8 -*-
# 本体 v3(0915):整日路线规划器(USER「消化不是模仿」后的结构改法)。从走路归因表消化出的三条原理:
#   ① 同一格上的活是一件事(FEE→CAR→COL→HAR / WAT→HAR→PLA→WAT):按「格作业」派工, 不按单个任务派工(旧法 CARE 0.4 步/次是因为同格任务被拆给两个人);
#   ② 一天是一条路:每个单位领一条按空间连成的作业序列(平行最廉插入 + 2-opt), 出发前在仓格一次取齐这条路要用的麦/肥/畜, 中途不回仓;
#   ③ 必做的活排在路的前段(喂/到期收/计划种/快死的浇), 可选的活(顺路浇、填充种、卸货)排后段 —— 路超时只砍可选的, 一天之内时序对结算无影响, 只有「当天做没做完」有影响。
# 只覆盖 Compiler.assign / tasks / unit_act(PICKUP 先走到仓格)/ market(h21 防夜里溢仓);主循环不动。
import collections
from compiler import Compiler, State, dist, nearest_core, CORE, T_EMPTY, T_WEED, T_PLANT, PRICE, SEED, CROPS, CROP_NAME, CROP_ID, ITEMS, FILL_CROP, step_toward, PRODUCT_OF

ORDER = {'PLACE': 0, 'FEED': 1, 'CARE': 2, 'COLLECT_FERTILIZER': 3, 'FERTILIZE': 4, 'WATER': 5, 'HARVEST': 6, 'PLANT': 7, 'DROP': 8}   # 同格作业内顺序(肥→水→收→种→(水))
MATERIAL = {'FEED': 'WHEAT', 'FERTILIZE': 'FERTILIZER'}


def hour_of(st): return int(st.S[2])


def nn_order(pos0, seq):
    """最近邻串起 + 2-opt(起点固定, 开放终点)"""
    rest = list(seq); out = []; p = pos0
    while rest:
        j = min(rest, key=lambda j: dist(p, j['xy'])); rest.remove(j); out.append(j); p = j['xy']
    if len(out) >= 3:
        improved = True
        while improved:
            improved = False
            for a in range(len(out) - 1):
                for b in range(a + 1, len(out)):
                    pa = pos0 if a == 0 else out[a - 1]['xy']
                    before = dist(pa, out[a]['xy']) + (dist(out[b]['xy'], out[b + 1]['xy']) if b + 1 < len(out) else 0)
                    after = dist(pa, out[b]['xy']) + (dist(out[a]['xy'], out[b + 1]['xy']) if b + 1 < len(out) else 0)
                    if after < before: out[a:b + 1] = out[a:b + 1][::-1]; improved = True
    return out


class Compiler4(Compiler):
    def __init__(self, plan, kglite, C, min_rate=6.0, slack=0, two_opt=True, cash_drop=300, water_all=False, drop_items=8, must_first=False, split_rate=0.0, pk_weight=3.0, **kw):
        kw.setdefault('bundle', True)
        super().__init__(plan, kglite, C, water_all=water_all, **kw)
        self.min_rate = min_rate; self.slack = slack; self.two_opt = two_opt; self.cash_drop = cash_drop; self.drop_items = drop_items; self.must_first = must_first; self.split_rate = split_rate; self.pk_weight = pk_weight
        self.pstats = collections.Counter(); self.cur_queues = {}; self.fert_stats = collections.Counter(); self.replan_hours = set(); self.trace_plan = -1; self.trace_hour = 2; self.overflow_drop = False; self.pump = False; self.pump_cash = 5000; self.endgame_drop = True; self.overflow_margin = 4; self.tour_log = None; self.step_guard = True; self.walk_cap = 0
        self.live_price = True; self.feed_price = True                        # 0915 傍晚验收后的默认: 按现价收/浇/喂, 终局卸货, 莓只在结算夜浇, 取货集中

    # ------------------------------------------------------------ 任务:父类任务 + 同格后续(浇后收 / 收后种)+ 重背包卸货
    def tasks(self, st, day, h):
        out = super().tasks(st, day, h)
        out = [task for task in out if not (task[0] == 'PLANT' and day + CROPS[task[2]][0] > 29)]   # 到不了首次产出的种植是纯浪费(萝卜/麦最晚 d27)
        if day == 29:                                                          # 终日: 最后处理的是 h22(step 718), 没有夜间结算 ⇒ 喂/照料/施肥/种/保命浇全无价值;增产窗内的浇水当场 +1 件仍有价值
            def keep(task):
                if task[0] in ('HARVEST', 'COLLECT_FERTILIZER', 'DROP', 'PICKUP'): return True
                if task[0] != 'WATER': return False
                t = st.tile(*task[1]); crop = CROP_NAME[t['what']]; fy, myd, mx, ong = CROPS[crop]; age = day - t['planted']
                return (not ong) and (myd + 1) // 2 <= age <= myd and t['yield'] < mx and age >= fy
            out = [task for task in out if keep(task)]
        keys = set(task[4] for task in out); add = []
        for task in out:
            k, xy, payload, need, key, value = task
            if k == 'WATER' and ('HARVEST', xy) not in keys:                    # 增产窗内先浇后收:浇完这格就能收(父类要等下一小时才生成 HARVEST)
                t = st.tile(*xy)
                if t['kind'] != T_PLANT: continue
                crop = CROP_NAME[t['what']]; fy, myd, mx, ong = CROPS[crop]; age = day - t['planted']
                if ong or not ((myd + 1) // 2 <= age <= myd) or t['yield'] >= mx or age < fy: continue
                y2 = min(mx, t['yield'] + (2 if t['fert_until'] >= day else 1))
                full = age >= myd or y2 >= mx
                if full or day in self.harv_days.get(xy, ()):
                    add.append(('HARVEST', xy, crop, None, ('HARVEST', xy), y2 * PRICE[crop] * (1.0 if full else self.planday_w))); keys.add(('HARVEST', xy))
        out = out + add; add = []
        for task in out:
            k, xy, payload, need, key, value = task
            if k != 'HARVEST' or ('PLANT', xy) in keys or day >= 28: continue
            t = st.tile(*xy)
            if t['kind'] != T_PLANT or CROPS[CROP_NAME[t['what']]][3]: continue           # 持续作物收后植株还在
            evs = self.plant_ev.get(xy); i = self.ev_ptr.get(xy, 0)
            crop = None
            if evs and i < len(evs) and evs[i][0] <= day: crop = evs[i][1]                # 计划事件已到期(父类为此生成的就是这个 HARVEST)
            elif day <= self.fill_last and not (evs and i < len(evs) and evs[i][0] <= day + (4 if FILL_CROP(day) == 'WHEAT' else 3)) \
                    and not any(pd <= day + 4 for (pd, pxy, _, _) in self.place_ev if pxy == xy): crop = FILL_CROP(day)
            if crop is None: continue
            fy, myd, mx, ong = CROPS[crop]
            add.append(('PLANT', xy, crop, None, ('PLANT', xy), PRICE[crop] * (8 if ong else mx) - SEED[crop])); keys.add(('PLANT', xy))
        out = out + add
        if day > 0:                                                             # 背包重了(≥ drop_items 件产品)⇒ 可选卸货作业;缺现金时手里有货就卸(d1 的肥不卸 = 没钱买麦 = 畜没喂);
            unfed = st.n_unfed() > 0                                             # 今晚会溢仓(仓 + 背包 + 今天待收 > 100)⇒ 背包 ≥4 件的必须白天回仓卸(卸了 h21 才卖得掉, 夜里入仓才不丢)
            carried = sum(sum(st.products(u).values()) for u in range(st.nu))
            harv = sum(st.tile(*task[1])['yield'] for task in out if task[0] == 'HARVEST')
            overflow = st.shed_total() + carried + harv - 100 > 0
            need_drop = set()
            if self.overflow_drop == 2 and 16 <= h <= 21:                        # v2: 傍晚按「夜里入仓投影」只让背包最重的单位回仓卸(仓在 h21-23 会卖光), 直到投影 ≤ 96
                proj = st.shed_total() + carried + harv
                for u in sorted(range(st.nu), key=lambda u: -sum(st.products(u).values())):
                    if proj <= 96: break
                    n = sum(st.products(u).values())
                    if n >= 3 and dist(st.pos[u], nearest_core(st.pos[u])) + 1 <= 23 - h: need_drop.add(u); proj -= n
            existing = {task[4][1]: i for i, task in enumerate(out) if task[0] == 'DROP'}   # 父类已生成的(可选)卸货任务: 必做时就地升级, 不再跳过(0915 夜: 之前被跳过 ⇒ 溢仓卸货从未成为必做)
            for u in range(st.nu):
                prods = st.products(u); n = sum(prods.values())
                if unfed and 'WHEAT' in prods: continue
                v = sum(q * PRICE[it] for it, q in prods.items()); task = None
                if n > 0 and st.money < self.cash_drop: task = ('DROP', nearest_core(st.pos[u]), (u, None), None, ('DROP', u), 1e6 + v)   # 必做
                elif u in need_drop: task = ('DROP', nearest_core(st.pos[u]), (u, None), None, ('DROP', u), 1e6 + v)
                elif self.overflow_drop == 1 and overflow and n >= 4 and h <= 20: task = ('DROP', nearest_core(st.pos[u]), (u, None), None, ('DROP', u), 1e6 + v)
                elif self.drop_items and n >= self.drop_items and u not in existing: task = ('DROP', nearest_core(st.pos[u]), (u, None), None, ('DROP', u), 0.3 * v)
                if task is None: continue
                if u in existing: out[existing[u]] = task
                else: out.append(task)
        return out

    def _is_must(self, st, day, task):
        """必做 = 今天不做就有不可逆损失:两天没喂的畜(今晚逃)/ 昨天没浇的作物(今晚死)/ 到期作物(明天起烂)。喂(dry=0)、放畜、计划种植只是高价值可选。"""
        k, xy, payload, need, key, value = task
        t = st.tile(*xy)
        if k == 'FEED' and t['dry'] >= 1: return True
        if k == 'WATER' and t['dry'] >= 1: return True
        if k == 'HARVEST' and t['kind'] == T_PLANT:
            crop = CROP_NAME[t['what']]; fy, myd, mx, ong = CROPS[crop]
            if not ong and day - t['planted'] >= myd: return True                # 到期不收明天起烂
        return False

    # ------------------------------------------------------------ 派工:空闲单位领整条路
    def assign(self, st, day, h, queues, t):
        self.cur_queues = queues
        if h in self.replan_hours and not getattr(self, '_replanned', None) == t:
            self._replanned = t; queues.clear()                                # 定时全员重排(从当前位置/背包重新成路, 吸收上午的超时偏差)
        if self._cache[0] != t: self._cache = (t, self.tasks(st, day, h))
        taken = set(task[4] for q in queues.values() for task in q)
        if getattr(self, '_step_t', None) != t: self._step_t = t; self._step_taken = set(taken)   # 本步开始时已在队列里的键(含本步已执行的)不再派给别人(0915 夜: 中途再派曾把刚做完的活重派 ⇒ 98 次浇水作废)
        if self.step_guard: taken |= self._step_taken
        pending = [task for task in self._cache[1] if task[4] not in taken]
        acted = getattr(self, '_acted', set())
        idle = [u for u in range(st.nu) if not queues.get(u) and u not in acted]
        if not pending: return
        left = (23 if day == 29 else 24) - h - self.slack                       # d29 只到 h22(step 718)
        queued_seed = collections.Counter(task[2] for q in queues.values() for task in q if task[0] == 'PLANT')
        seed_left = {c: st.seeds(c) - queued_seed[c] for c in CROP_ID}
        busy_need = collections.Counter()                                        # 忙单位路上还要用、但手里没有的材料(它们会回仓取)
        for u, q in queues.items():
            if not q: continue
            for it in ('WHEAT', 'FERTILIZER'):
                n = sum(1 for tk in q if MATERIAL.get(tk[0]) == it) - st.inv(u, it) - sum(tk[2][1] for tk in q if tk[0] == 'PICKUP' and tk[2][0] == it)
                if n > 0: busy_need[it] += n
        mat_left = {it: st.shed(it) - busy_need[it] + sum(st.inv(u, it) for u in idle) for it in ('WHEAT', 'FERTILIZER')}
        # ---- 格作业
        jobs = {}
        for task in pending:
            k, xy, payload, need, key, value = task
            if k == 'PICKUP': continue
            if k == 'DROP':
                jobs[('DROP', payload[0])] = {'xy': xy, 'tasks': [task], 'time': 1, 'value': value, 'must': value >= 1e6, 'need': collections.Counter(), 'only': payload[0], 'core': None}; continue
            if k == 'PLANT':
                if seed_left.get(payload, 0) <= 0: continue
                seed_left[payload] -= 1
            elif k == 'PLACE':
                if st.shed(payload[0]) <= 0 and not any(st.inv(u, payload[0]) > 0 for u in idle): continue
            elif k in MATERIAL:
                if mat_left[MATERIAL[k]] <= 0: continue
                mat_left[MATERIAL[k]] -= 1
            tm = 1 + ((2 if st.tile(*xy)['kind'] == T_WEED else 1) if k == 'PLANT' else 0) + (1 if k == 'PLACE' and st.tile(*xy)['kind'] in (T_EMPTY, T_WEED) else 0)
            must = self._is_must(st, day, task)
            jk = xy if (must or not self.split_rate or (value + 10.0) / tm >= self.split_rate) else (xy, 'opt')   # 低率的可选任务不搭必做作业的车, 单独成作业(同格相邻插入时 delta=0)
            j = jobs.get(jk)
            if j is None: j = jobs[jk] = {'xy': xy, 'tasks': [], 'time': 0, 'value': 0.0, 'must': False, 'need': collections.Counter(), 'only': None, 'core': xy if jk != xy else None}
            j['tasks'].append(task); j['value'] += value; j['time'] += tm
            if k in MATERIAL: j['need'][MATERIAL[k]] += 1
            if k == 'PLACE': j['need'][payload[0]] += 1
            if must: j['must'] = True
        for jk in [k for k in jobs if isinstance(k, tuple) and len(k) == 2 and k[1] == 'opt']:   # 同格没有主作业 ⇒ 不用拆
            if jk[0] not in jobs: jobs[jk[0]] = jobs.pop(jk); jobs[jk[0]]['core'] = None
        if not jobs: return
        for j in jobs.values(): j['tasks'].sort(key=lambda tk: ORDER.get(tk[0], 9))
        if not idle:
            self._repair(st, day, h, queues, left, [j for j in jobs.values() if j['must']]); return
        # ---- 平行最廉插入(先必做, 再按价值/工时)
        tours = {u: {'u': u, 'seq': [], 'time': 0, 'pos0': st.pos[u], 'need': collections.Counter(), 'pick': 0 if st.pos[u] in CORE else dist(st.pos[u], nearest_core(st.pos[u]))} for u in idle}
        def pick_time(T, j):                                                     # 这条路新增的取货小时(出发前在仓格一次取齐;不在仓格则先走过去)
            extra = 0
            for it, n in j['need'].items():
                if T['need'][it] == 0 and st.inv(T['u'], it) < n: extra += 1
            return extra
        order = sorted(jobs.values(), key=lambda j: (0 if j['must'] else 1, -(j['value'] + 10.0) / j['time']))
        for j in order:
            best = None
            for u, T in tours.items():
                if j['only'] is not None and j['only'] != u: continue
                seq = T['seq']; p0 = T['pos0']
                pk = pick_time(T, j); pk_walk = (T['pick'] if (pk and not any(T['need'].values())) else 0)
                core_i = next((ci for ci, jj in enumerate(seq) if j.get('core') is not None and jj['xy'] == j['core'] and jj.get('core') is None), None)
                for i in range(len(seq) + 1):
                    if core_i is not None and i <= core_i: continue                  # 附加作业只能排在同格主作业之后(收了才能种)
                    prev = p0 if i == 0 else seq[i - 1]['xy']; nxt = seq[i]['xy'] if i < len(seq) else None
                    delta = dist(prev, j['xy']) + ((dist(j['xy'], nxt) - dist(prev, nxt)) if nxt is not None else 0)
                    tt = T['time'] + delta + j['time'] + pk + pk_walk
                    if tt > left: continue
                    cand = (delta + (pk + pk_walk) * self.pk_weight, T['time'], u, i, delta + pk + pk_walk)
                    if best is None or cand < best: best = cand
            if day == self.trace_plan and h == self.trace_hour: print('    ins %s%s%s v%.0f t%d rate %.0f -> %s' % (''.join(tk[0][0] for tk in j['tasks']), j['xy'], '!' if j['must'] else '', j['value'], j['time'], (j['value'] + 10.0) / j['time'], ('u%d +%d (tour %dh)' % (best[2], best[0], tours[best[2]]['time'])) if best else 'NOFIT ' + ' '.join('u%d:%dh' % (u, T['time']) for u, T in tours.items())))
            if best is None: self.pstats['nofit'] += 1; continue
            _, _, u, i, d_ = best
            if not j['must'] and (j['value'] + 10.0) / (d_ + j['time']) < self.min_rate: self.pstats['lowrate'] += 1; continue
            if not j['must'] and self.walk_cap and d_ > self.walk_cap * j['time']: self.pstats['walkcap'] += 1; continue   # 可选作业不值得为它走太远(路线单位·日走 9.7 步做 12.3 个活)
            T = tours[u]; T['seq'].insert(i, j); T['time'] += d_ + j['time']
            for it, n in j['need'].items(): T['need'][it] += n
        # ---- 落成队列:取货(仓格)→ 必做作业(2-opt)→ 可选作业(2-opt)
        for u, T in tours.items():
            if not T['seq']: continue
            q = []; start = st.pos[u]
            for it, n in T['need'].items():
                short = n - st.inv(u, it)
                if short > 0: q.append(('PICKUP', nearest_core(st.pos[u]), (it, short), None, ('PICKUP', u, it), 400)); start = nearest_core(st.pos[u])
            merged = []                                                          # 附加作业紧跟主作业时并入主作业(2-opt 不会拆开它们)
            for j in T['seq']:
                if j.get('core') is not None and merged and merged[-1]['xy'] == j['xy'] and merged[-1].get('core') is None:
                    m = dict(merged[-1]); m['tasks'] = m['tasks'] + j['tasks']; m['time'] += j['time']; m['value'] += j['value']; merged[-1] = m
                else: merged.append(j)
            T['seq'] = merged
            if self.must_first:
                musts = [j for j in T['seq'] if j['must']]; opts = [j for j in T['seq'] if not j['must']]
                musts = nn_order(start, musts) if self.two_opt else musts
                opts = nn_order(musts[-1]['xy'] if musts else start, opts) if self.two_opt else opts
                seq = musts + opts
            else: seq = nn_order(start, T['seq']) if self.two_opt else T['seq']
            for a in range(len(seq)):                                            # 2-opt 后若附加作业跑到主作业前面, 移到主作业后
                if seq[a].get('core') is not None:
                    ci = next((ci for ci in range(len(seq)) if seq[ci]['xy'] == seq[a]['xy'] and seq[ci].get('core') is None), None)
                    if ci is not None and ci > a: seq.insert(ci + 1, seq.pop(a))
            if day == 29 and self.endgame_drop:                                   # 终局日: 背包里的货夜里不会再入仓(局在 h23 结束)⇒ 路的最后一站必须是仓格卸货, 放不下就砍掉末尾的活
                produces = lambda j: any(tk[0] in ('HARVEST', 'COLLECT_FERTILIZER') for tk in j['tasks'])
                if any(produces(j) for j in seq) or sum(st.products(u).values()) > 0:
                    while seq:
                        last = seq[-1]['xy']; c = nearest_core(last)
                        tt = T['time'] + dist(last, c) + 1
                        if tt <= left: break
                        j = seq.pop(); T['time'] -= j['time'] + (dist(seq[-1]['xy'] if seq else start, j['xy']))
                    c = nearest_core(seq[-1]['xy'] if seq else st.pos[u])
                    seq.append({'xy': c, 'tasks': [('DROP', c, (u, None), None, ('DROP', u, 29), 1e6)], 'time': 1, 'value': 1e6, 'must': True, 'need': collections.Counter(), 'only': u, 'core': None})
            for j in seq: q += j['tasks']
            queues[u] = q; self.pstats['tours'] += 1; self.pstats['jobs'] += len(seq)
            if self.tour_log is not None: self.tour_log.append([day, h, u, T['time'], len(q), None])
            if day == self.trace_plan: print('  plan d%d h%d u%d@%s 路 %d 小时: %s' % (day, h, u, st.pos[u], T['time'], ' '.join('%s%s' % (''.join(tk[0][0] for tk in j['tasks']), j['xy']) for j in seq)))
            for j in T['seq']: j['placed'] = True
        if day == self.trace_plan:
            left_jobs = [j for j in jobs.values() if not any(j in T['seq'] for T in tours.values())]
            if left_jobs: print('  plan d%d h%d 未派: %s' % (day, h, ' '.join('%s%s%s' % (''.join(tk[0][0] for tk in j['tasks']), j['xy'], '!' if j['must'] else '') for j in left_jobs)))
        self._repair(st, day, h, queues, left, [j for j in jobs.values() if j['must'] and not j.get('placed')])
        if self.tour_log is not None:                                          # 诊断: 同一键出现在两条队列里
            seen = {}
            for u, q in queues.items():
                for tk in q:
                    if tk[0] == 'PICKUP': continue
                    if tk[4] in seen and seen[tk[4]] != u: self.pstats['dup_' + tk[0]] += 1
                    seen[tk[4]] = u

    def _repair(self, st, day, h, queues, left, musts):
        """白天冒出来的必做作业(有麦了才能喂 / 缺现金要卸货 / 快死的浇)插进忙单位的路:按作业边界最廉插入, 缺材料时先绕仓格取"""
        if not musts: return
        def boundaries(q):
            out = [0]
            for i in range(1, len(q) + 1):
                if i == len(q) or q[i][1] != q[i - 1][1] or q[i][0] == 'PICKUP': out.append(i)
            return out
        for j in sorted(musts, key=lambda j: -j['value']):
            best = None
            for u in range(st.nu):
                q = queues.get(u)
                if not q: continue
                if j['only'] is not None and j['only'] != u: continue
                used = 0; pos = st.pos[u]
                for tk in q:
                    if tk[0] == 'PICKUP': used += 1 + dist(pos, tk[1]); pos = tk[1]; continue
                    used += dist(pos, tk[1]) + 1 + (1 if tk[0] == 'PLANT' else 0); pos = tk[1]
                spare = {}
                for it, n in j['need'].items():
                    held = st.inv(u, it) + sum(tk[2][1] for tk in q if tk[0] == 'PICKUP' and tk[2][0] == it) - sum(1 for tk in q if MATERIAL.get(tk[0]) == it or (tk[0] == 'PLACE' and tk[2][0] == it))
                    spare[it] = held
                short = {it: n - spare.get(it, 0) for it, n in j['need'].items() if n - spare.get(it, 0) > 0}
                if short and any(st.shed(it) < n for it, n in short.items()): continue
                for i in boundaries(q):
                    if i < len(q) and q[i][0] == 'PICKUP' and i > 0: continue
                    prev = st.pos[u] if i == 0 else q[i - 1][1]; nxt = q[i][1] if i < len(q) else None
                    if short:
                        c = nearest_core(prev); delta = dist(prev, c) + len(short) + dist(c, j['xy'])
                    else: delta = dist(prev, j['xy'])
                    delta += (dist(j['xy'], nxt) - dist(prev, nxt)) if nxt is not None else 0
                    if used + delta + j['time'] > left + 1: continue
                    cand = (delta, used, u, i, short)
                    if best is None or cand[:4] < best[:4]: best = cand
            if best is None and j['only'] is not None and not j['need'] and queues.get(j['only']):   # 指定单位的必做(回仓卸货): 放不下就砍它路尾的活, 直到走得到仓格
                u = j['only']; q = queues[u]
                def q_time(q):
                    pos = st.pos[u]; used = 0
                    for tk in q:
                        used += (1 if tk[0] == 'PICKUP' else 1 + (1 if tk[0] == 'PLANT' else 0)) + dist(pos, tk[1]); pos = tk[1]
                    return used, pos
                while q:
                    used, pos = q_time(q)
                    if used + dist(pos, j['xy']) + j['time'] <= left: break
                    last_xy = q[-1][1]
                    while q and q[-1][1] == last_xy: q.pop()
                queues[u] = q + j['tasks']; j['placed'] = True; self.pstats['repair_cut'] += 1; continue
            if best is None: self.pstats['repair_nofit'] += 1; continue
            delta, used, u, i, short = best; q = queues[u]; prev = st.pos[u] if i == 0 else q[i - 1][1]
            ins = []
            if short:
                c = nearest_core(prev)
                for it, n in short.items(): ins.append(('PICKUP', c, (it, n), None, ('PICKUP', u, it, h), 400))
            ins += j['tasks']; queues[u] = q[:i] + ins + q[i:]; j['placed'] = True; self.pstats['repair'] += 1

    # ------------------------------------------------------------ 市场:手里的麦只算「路上还要用」的;h21 防夜里溢仓
    def _held(self, st, item):
        tot = 0
        for u in range(st.nu):
            n = st.inv(u, item)
            if n <= 0: continue
            q = self.cur_queues.get(u) or []
            use = sum(1 for tk in q if MATERIAL.get(tk[0]) == item)
            tot += min(n, use)
        return tot

    def _reserve(self, st, day, item, na):
        """麦储备只在缺现金时留(买卖往返净零, 早上 h0 饲料闸会补买);肥同父类"""
        if item == 'WHEAT': return 2 * na if st.money < 3000 else (na if hour_of(st) < 21 else 0)
        return super()._reserve(st, day, item, na)

    def market(self, st, day, hour):
        self._hour = hour
        out = super().market(st, day, hour)
        if self.pump and day >= 1 and st.money > self.pump_cash:                # 麦泵(实验): 抽货步(h%4==0, 市场在抽货前结算)买进, 下一步(抽货后价高)卖出;自身净利很小, 看的是对对手的压价
            if hour % 4 == 0:
                room = 100 - st.shed_total(); k = min(room, int((st.money - self.pump_cash) / max(1.0, st.price('WHEAT'))), 100)
                if k > 0 and len(out) < 10: out.append(['BUY_PRODUCT', 'WHEAT', k]); self.pstats['pump_buy'] += k
            elif hour % 4 == 1:
                na = st.n_animals(); keep = self._reserve(st, day, 'WHEAT', na); k = st.shed('WHEAT') - keep - sum(int(m[2]) for m in out if m[0] == 'SELL' and m[1] == 'WHEAT')
                if k > 0: out.insert(0, ['SELL', 'WHEAT', k]); out = out[:10]; self.pstats['pump_sell'] += k
        if day == 0 or hour < 21: return out
        carried = sum(sum(st.products(u).values()) for u in range(st.nu))
        proj = sum(st.tile(*tk[1])['yield'] for q in self.cur_queues.values() for tk in (q or []) if tk[0] == 'HARVEST')   # h22-23 还会收进背包的
        excess = st.shed_total() + carried + proj + self.overflow_margin - 100      # h21/22/23 都查(h22-23 回仓卸下的货本来要等到明天 h1 才卖, 夜里先溢了)
        excess -= sum(int(m[2]) for m in out if m[0] == 'SELL')                # 本步已挂的卖单会先出仓
        if excess <= 0: return out
        stock = sorted(((st.shed(it), it) for it in ITEMS[:9] if st.shed(it) > 0), reverse=True)
        for n, it in stock:
            if excess <= 0: break
            k = min(n, excess); excess -= k
            for m in out:
                if m[0] == 'SELL' and m[1] == it: m[2] = int(m[2]) + k; k = 0; break
            if k > 0 and len(out) < 10: out.append(['SELL', it, k])
        self.pstats['overflow_sell'] += 1
        return out

    # ------------------------------------------------------------ 执行:PICKUP 先走到仓格
    def unit_act(self, st, u, queue, day):
        while queue and queue[0][0] == 'PICKUP':
            k, xy, payload, need, key, value = queue[0]; pos = st.pos[u]
            if pos not in CORE:
                mv = step_toward(pos, xy)
                if mv: return mv
            queue.pop(0)
            have = st.shed(payload[0])
            if have > 0: return ['PICKUP', payload[0], min(payload[1], have)]
        act = super().unit_act(st, u, queue, day)
        if self.tour_log is not None and not queue:
            for rec in reversed(self.tour_log):
                if rec[2] == u and rec[0] == day and rec[5] is None: rec[5] = int(st.S[2]); break
        if act and act[0] == 'FERTILIZE':
            t = st.tile(*st.pos[u]); self.fert_stats[(CROP_NAME[t['what']][:4], day - t['planted'])] += 1
        return act
