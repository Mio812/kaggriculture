# -*- coding: utf-8 -*-
# 本体 E1 v1.6(0914):计划 → 动作 闭环编译器。输入 = plan_extract 的计划(每格种植事件/收割日、放畜、雇工/日、采购(种子/畜/地)/日)+ 引擎逐步状态(kglite)。
# 规则依据 = ENGINE_RULES.md(sim.hpp 逐行);数据依据 = intent/route_trajectory.py(路线逐日轨迹)。
# 版本史(单机, 路线 0 计划, 录带 182,927):
#  v1   0        派工只在 h0/h2, 种下当日不浇 ⇒ 全死(规则 L458/L757 没读到)
#  v1.1 28,731   种后即浇 + 每小时幂等重派 + 隔日浇水规则
#  v1.2 78,337   畜产品 HARVEST + 卖单在前 + 被拒单重试
#  v1.4 90,681   卖单 = 仓存减储备全卖(计划配额作废) + 投入品闭环闸(取代计划买麦/买肥) + 产品 DROP
#  v1.5 98,656   持续作物按龄施肥(莓 9/13) + 带麦单位喂完即可卸
#  v1.6 本版     ① h1 买地/买畜先于雇工(10 单上限曾截掉 d11 的买地 ⇒ 全局只有 2 象限);② 派工改为「价值/工时」率贪心
#                  (最近任务贪心让 DROP/FERTILIZE 这类远而值钱的任务永远轮不到);③ 站在仓格且带产品即卸货
import array, collections
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER', 'GOOSE', 'COW', 'SHEEP']
CROP_ID = {'WHEAT': 0, 'CARROT': 1, 'TOMATO': 2, 'STRAWBERRY': 3, 'MELON': 4}; CROP_NAME = {v: k for k, v in CROP_ID.items()}
ANIMAL_ID = {'GOOSE': 9, 'COW': 10, 'SHEEP': 11}; ANIMAL_NAME = {v: k for k, v in ANIMAL_ID.items()}
CROPS = {'WHEAT': (2, 4, 6, False), 'CARROT': (2, 3, 4, False), 'TOMATO': (8, 8, 4, True), 'STRAWBERRY': (10, 10, 4, True), 'MELON': (10, 12, 6, False)}  # first_yield, max_yield_day, max_yield, ongoing
FERT_AGES = {'STRAWBERRY': {9: 2, 10: 1, 13: 2, 14: 1}, 'TOMATO': {7: 2, 8: 1, 10: 2, 11: 1}}   # 龄 → 该肥能盖住的结算次数(盖 day..day+2;莓结算在 9/11/13/15 龄夜, 番茄 7/8/9/10 龄夜)⇒ 每次 +1 件
PRICE = {'WHEAT': 25, 'CARROT': 35, 'TOMATO': 60, 'STRAWBERRY': 120, 'MELON': 250, 'EGG': 50, 'MILK': 160, 'WOOL': 200, 'FERTILIZER': 100}   # 基准价(市场表 base)
SEED = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
PRODUCT_OF = {'GOOSE': 'EGG', 'COW': 'MILK', 'SHEEP': 'WOOL'}
CORE = [(4, 4), (5, 4), (4, 5), (5, 5)]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
T_EMPTY, T_LOCKED, T_WEED, T_COOP, T_PASTURE, T_PLANT = range(6)
HIGH = ('MELON', 'MILK', 'WOOL', 'STRAWBERRY', 'EGG')


class State:
    """平铺状态的读取器(字段序 = kg_capi.cpp put_tile)"""
    def __init__(self, S, c, p):
        self.S = S; self.c = c; self.p = p; d = c['FBASE'] + p * c['FLEN']; self.d = d; self.MAXU = c['MAXU']
        self.money = S[d]; self.nu = int(S[d + 3]); self.quads = int(S[d + 2])
        self.pos = [(int(S[d + 4 + u]), int(S[d + 4 + self.MAXU + u])) for u in range(self.nu)]
        self.tl = d + 4 + 2 * self.MAXU; self.pv = self.tl + 100 * c['NT']; self._tiles = {}
    def tile(self, x, y):
        k = (x, y)
        if k in self._tiles: return self._tiles[k]
        b = self.tl + (y * 10 + x) * self.c['NT']; t = self.S[b:b + self.c['NT']]
        r = {'kind': int(t[0]), 'what': int(t[1]), 'planted': int(t[2]), 'watered': int(t[3]), 'dry': int(t[4]), 'yield': int(t[5]), 'fert_until': int(t[7]), 'animal': int(t[8]), 'fed': int(t[9]), 'cared': int(t[10]), 'fert_avail': int(t[11])}
        self._tiles[k] = r; return r
    def shed(self, item): return int(self.S[self.pv + 1 + ITEMS.index(item)])
    def price(self, item): return float(self.S[21 + ITEMS.index(item)]) if ITEMS.index(item) < 9 else 0.0   # 当前市场报价(kglite 平铺 S[21..29])
    def shed_total(self): return sum(int(self.S[self.pv + 1 + i]) for i in range(len(ITEMS)))
    def seeds(self, crop): return int(self.S[self.pv + 1 + self.c['N_ITEMS'] + CROP_ID[crop]])
    def inv(self, u, item):
        iv = self.pv + 1 + self.c['N_ITEMS'] + self.c['N_CROPS']; it = ITEMS.index(item)
        for k in range(self.c['INVP']):
            if int(self.S[iv + (u * self.c['INVP'] + k) * 2]) == it: return int(self.S[iv + (u * self.c['INVP'] + k) * 2 + 1])
        return 0
    def products(self, u):
        iv = self.pv + 1 + self.c['N_ITEMS'] + self.c['N_CROPS']; out = {}
        for k in range(self.c['INVP']):
            it = int(self.S[iv + (u * self.c['INVP'] + k) * 2]); n = int(self.S[iv + (u * self.c['INVP'] + k) * 2 + 1])
            if n > 0 and it < 9: out[ITEMS[it]] = n
        return out
    def n_animals(self):
        if not hasattr(self, '_na'): self._na = sum(1 for y in range(10) for x in range(10) if self.tile(x, y)['animal'])
        return self._na
    def n_unfed(self): return sum(1 for y in range(10) for x in range(10) if self.tile(x, y)['animal'] and not self.tile(x, y)['fed'])
    def census(self):
        crops = collections.Counter(); animals = collections.Counter(); weeds = 0
        for y in range(10):
            for x in range(10):
                t = self.tile(x, y)
                if t['kind'] == T_PLANT: crops[CROP_NAME[t['what']][:4]] += 1
                elif t['kind'] == T_WEED: weeds += 1
                elif t['animal']: animals[ANIMAL_NAME[t['what']][:4]] += 1
        return dict(crops), dict(animals), weeds


def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
def nearest_core(pos): return min(CORE, key=lambda c: dist(pos, c))
def FILL_CROP(day): return 'WHEAT' if day <= 25 else 'CARROT'               # 空闲格填充作物: 麦 4 天一轮(d25 前), 之后萝卜 3 天一轮


def step_toward(pos, tgt):
    if pos[0] != tgt[0]: return ['EAST' if pos[0] < tgt[0] else 'WEST']
    if pos[1] != tgt[1]: return ['SOUTH' if pos[1] < tgt[1] else 'NORTH']
    return None


class Compiler:
    def __init__(self, plan, kglite, C, bundle=True, onpath=False, harvest_full=False, zones=False, zone_pen=6, global_pairs=False, chain=0, water_all=False, vrp=False, vrp_min_rate=4.0, plant_urg=0, chore_routes=False, drop_min=0):
        self.plan = plan; self.kl = kglite; self.C = C; self.bundle = bundle; self.onpath = onpath; self.harvest_full = harvest_full
        self.chore_routes = chore_routes; self.drop_min = drop_min             # 畜栏巡路 / 顺路卸货的最低携带价值(路线 d10+ 只卸 29 次, 我们 92 次)
        self.vrp = vrp; self.vrp_min_rate = vrp_min_rate                       # 整日路线规划(最廉插入)取代逐小时挑任务(v2.6 实测 −38k, 材料/队列交互有 bug, 默认关)
        self.plant_urg = plant_urg                                             # 种植价值每小时递增量(当日截止)
        self.global_pairs = global_pairs                                       # 全局配对(所有单位×任务按率排序成对)而非逐单位贪心
        self.water_all = water_all                                             # 路线式: 所有未浇作物都给低价值浇水任务(顺路就浇), 而不只在规则要求时浇
        self.zones = zones; self.zone_pen = zone_pen; self.zone_of = {}       # 分区: unit -> 象限(0 NW 1 NE 2 SW 3 SE), 出区任务加 zone_pen 小时代价
        self.chain = chain                                                     # 扫街: 领到任务后再串最多 chain 个相邻(≤2 格)的活, 走一趟做一片(路线 1110 次浇水几乎不多走路)
        self.plant_ev = {}                                                     # tile -> [(day, crop)] 按日排序
        for k, ev in plan['plant'].items():
            x, y = map(int, k.split(',')); self.plant_ev[(x, y)] = sorted((int(d), c) for d, c in ev)
        self.ev_ptr = {t: 0 for t in self.plant_ev}
        self.harv_days = {}
        for k, ds in plan['harvest'].items():
            x, y = map(int, k.split(',')); self.harv_days[(x, y)] = set(ds)
        self.fert_days = {}
        for k, ds in plan.get('fertilize', {}).items():
            x, y = map(int, k.split(',')); self.fert_days[(x, y)] = set(ds)
        builds = {(b[0], tuple(b[2])): b[3] for b in plan['build']}
        self.place_ev = [(d, tuple(xy), an, builds.get((d, tuple(xy)), 'BUILD_COOP' if an == 'GOOSE' else 'BUILD_PASTURE')) for d, h, xy, an in plan['place']]
        self.hires = {int(k): v for k, v in plan['hires'].items()}
        self.buys = {int(k): v for k, v in plan['buys'].items()}; self.sells = {int(k): v for k, v in plan['sells'].items()}
        self._cache = (-1, None); self.retry = []; self.skipped_ev = 0; self.hire_carry = 0; self.carry = []
        self.harv_stats = collections.defaultdict(collections.Counter)         # crop -> Counter[(age, yield)]
        self.skip_stats = collections.Counter()
        self.planday_w = 0.5; self.market_plan = False; self.market_override = None; self.final_chunk = False
        self.live_price = False; self.water_events = True; self.fert_grain = False; self.feed_price = False; self.sell_hourly = False; self.fill_last = 26

    # ---------------------------------------------------------------- 投入品需求(按规则)
    def fert_need(self, st, day, ahead=0):
        """今天(及未来 ahead 天)按规则要施肥的格数(持续作物到龄且当日未施肥)+ 计划里的非持续作物施肥日"""
        n = 0
        for y in range(10):
            for x in range(10):
                t = st.tile(x, y)
                if t['kind'] != T_PLANT: continue
                crop = CROP_NAME[t['what']]; ages = FERT_AGES.get(crop)
                for k in range(ahead + 1):
                    if ages and (day + k - t['planted']) in ages and t['fert_until'] < day + k: n += 1
                    elif not ages and (day + k) in self.fert_days.get((x, y), ()): n += 1
        return n

    def fill_need(self, st, day):
        """本小时任务表里填充作物的 PLANT 数(含计划的同作物事件)− 持有种子 = 要补买的种子(≤10)"""
        fc = FILL_CROP(day); tasks = self._cache[1] or []
        return min(10, sum(1 for task in tasks if task[0] == 'PLANT' and task[2] == fc) - st.seeds(fc))

    def carry_value(self, st, u, day, unfed, need_fert):
        """单位背包里可卸下去卖的产品价值(带饲料且还有畜没喂 / 带肥且还有格要施 ⇒ 0)"""
        prods = st.products(u)
        if not prods or ('WHEAT' in prods and unfed) or ('FERTILIZER' in prods and need_fert): return 0
        if sum(prods.values()) < 2 and not any(it in prods for it in HIGH): return 0
        v = sum(n * PRICE[it] for it, n in prods.items())
        if day >= 12 and v < self.drop_min: return 0                           # 现金不紧(d12 后)时小额携带不值得回仓卸货, 夜里自动入仓
        return v

    def _reserve(self, st, day, item, na):
        """卖单不动的储备:麦 = 两天饲料;肥 = 今明两天按规则要施的"""
        if item == 'WHEAT': return 2 * na
        if item == 'FERTILIZER': return self.fert_need(st, day, 1)
        return 0

    def _held(self, st, item):
        """全体单位背包里的该物(子类可只算「路上还要用」的部分)"""
        return sum(st.inv(u, item) for u in range(st.nu))

    # ---------------------------------------------------------------- 市场
    def market(self, st, day, hour):
        if day == 0:                                                           # d0 = 开局壳, 照计划原单(雇工 → 采购 → 卖单)
            out = [['HIRE']] * self.hires.get(0, 0) if hour == 1 else []
            for m in self.buys.get(0, []):
                if m[0] == hour: out.append(list(m[1:]))
            for m in self.sells.get(0, []):
                if m[0] == hour: out.append(['SELL', m[1], m[2]])
            return out[:10]
        out = []                                                               # d1 起, 单内顺序 = 先进钱后花钱: 卖单(h≡1 mod 4)→ 投入品闸 → 买地/买畜(h1)→ 雇工(h1, 溢出到 h2)→ 重试(≤4)→ 顺延单 → 计划采购(种子)
        na = st.n_animals()
        if self.market_plan:                                                   # 照计划卖(路线的卖单节拍与件数, 按仓存封顶)+ h21 扫尾;计划里的买麦/买肥(泵)也照做
            final = day == 29 and hour >= 18; queued = collections.Counter()
            for m in self.sells.get(day, []):
                if m[0] != hour: continue
                item = m[1]; avail = st.shed(item) - (0 if final else self._reserve(st, day, item, na)) - queued[item]
                q = min(int(m[2]), avail)
                if q > 0: out.append(['SELL', item, q]); queued[item] += q
            if hour == 21 or final:
                for item in ITEMS[:9]:
                    avail = st.shed(item) - (0 if final else self._reserve(st, day, item, na)) - queued[item]
                    if avail > 0: out.append(['SELL', item, avail]); queued[item] += avail
        elif hour % 4 == 1 or day == 29 or (self.sell_hourly and 1 <= hour <= 21):   # 卖单: 仓存减储备;缺现金(< $3000)时一次全卖, 否则摊到剩余时段
            final = day == 29 and hour >= 18; tight = st.money < 3000
            slots = 1 if (final or tight) else max(1, len([x for x in (1, 5, 9, 13, 17, 21) if x >= hour]))
            if self.sell_hourly and not (final or tight): slots = max(1, 22 - hour)    # 每小时小批卖(对手的卖单集中在 h≡1 mod 4 的步, 错开 + 让店抽货回价)
            if day == 29 and hour >= 18: final = True; slots = max(1, 23 - hour)                     # 终局: 最后处理 h22, h18 起每小时均摊卖光
            if self.final_chunk and day == 29 and hour >= 12: final = True; slots = max(1, 23 - hour)
            elif self.final_chunk and day == 29: slots = max(1, len([x for x in (1, 5, 9) if x >= hour]) + 1)
            for item in ITEMS[:9]:
                reserve = self._reserve(st, day, item, na)
                avail = st.shed(item) - (0 if final else reserve)
                if avail <= 0: continue
                out.append(['SELL', item, -(-avail // slots)])
        if hour <= 16:                                                         # 投入品闸(闭环, 取代计划里的买麦/买肥; 排在计划采购之前 ⇒ 现金先喂畜): 没喂的畜 > 仓麦 + 背包麦 ⇒ 补买;今天要施的肥同理
            needw = st.n_unfed() - st.shed('WHEAT') - self._held(st, 'WHEAT')
            if needw > 0: out.append(['BUY_PRODUCT', 'WHEAT', needw])
            needf = self.fert_need(st, day) - st.shed('FERTILIZER') - self._held(st, 'FERTILIZER')
            if hour == 0 and needf > 0: out.append(['BUY_PRODUCT', 'FERTILIZER', needf])
            fill = self.fill_need(st, day)                                     # 空闲格补种(麦/萝卜)的种子按需买
            if fill > 0: out.append(['BUY_SEED', FILL_CROP(day), fill])
        pb = [list(m[1:]) for m in self.buys.get(day, []) if m[0] == hour and (self.market_plan or m[1] != 'BUY_PRODUCT') and not (m[1] == 'BUY_SEED' and m[2] in ('WHEAT', 'CARROT'))]   # 麦/萝卜种子由填充闸按需买;market_plan 时计划的买麦/买肥(泵)照做
        if hour == 0:                                                          # 雇工在 h0(路线 215/260 次在 h0: 雇工 h1 就能干活, 比 h1 雇多 1 小时/人·日 = 全局 +305 工时)
            k = max(0, min(self.hires.get(day, 0), 10 - len(out))); out = [['HIRE']] * k + out; self.hire_carry = self.hires.get(day, 0) - k
        elif hour in (1, 2) and self.hire_carry > 0:
            k = max(0, min(self.hire_carry, 10 - len(out))); out = [['HIRE']] * k + out; self.hire_carry -= k
        if hour == 1:
            out += [b for b in pb if b[0] in ('BUY_LAND', 'BUY_ANIMAL')]; pb = [b for b in pb if b[0] not in ('BUY_LAND', 'BUY_ANIMAL')]
        rt = [r for r in self.retry if r[0] != 'HIRE' or hour <= 4]; out += rt[:4]; self.retry = rt[4:]   # 被拒单重试: 雇工只在上午重试, 每小时最多 4 条, 其余顺延
        out += self.carry + pb; self.carry = []
        self.carry = [m for m in out[10:] if m[0] != 'SELL']                   # 超过 10 单的采购顺延到下一小时(曾静默截掉 d11 的买地/种子)
        return out[:10]                                                        # 引擎每步每方最多 10 单(sim.hpp L156/L544)

    # ---------------------------------------------------------------- 任务(幂等, 由状态+计划推导; 带价值)
    def tasks(self, st, day, h):
        out = []; seen = set()
        def add(k, xy, payload=None, need=None, value=0, key=None):
            key = key or (k, xy)
            if key in seen: return
            seen.add(key); out.append((k, xy, payload, need, key, value))
        for (d, xy, an, bop) in self.place_ev:
            if d <= day and not st.tile(*xy)['animal']: add('PLACE', xy, (an, bop), an, 600)
        for xy, evs in self.plant_ev.items():
            i = self.ev_ptr[xy]; t = st.tile(*xy)
            while i < len(evs) and t['kind'] == T_PLANT and t['planted'] >= evs[i][0] and t['what'] == CROP_ID[evs[i][1]]: i += 1   # 已完成的事件
            while i + 1 < len(evs) and evs[i + 1][0] <= day: i += 1; self.skipped_ev += 1                                          # 多个到期事件只执行最晚的(锁定格解锁后种最新意图)
            self.ev_ptr[xy] = i
            if i >= len(evs): continue
            d, crop = evs[i]
            if d > day: continue
            fy, myd, mx, ong = CROPS[crop]
            if t['kind'] in (T_EMPTY, T_WEED): add('PLANT', xy, crop, None, PRICE[crop] * (8 if ong else mx) - SEED[crop] + self.plant_urg * h)   # 种植也有当日截止(今天不种 = 这格白闲一天), 价值随小时递增
            elif t['kind'] == T_PLANT and t['yield'] > 0 and day - t['planted'] >= CROPS[CROP_NAME[t['what']]][0] and (not self.harvest_full or CROP_NAME[t['what']] != crop):   # harvest_full: 让位给不同作物才提前收
                add('HARVEST', xy, CROP_NAME[t['what']], None, t['yield'] * PRICE[CROP_NAME[t['what']]])
        if day <= self.fill_last:                                              # 空闲格填充(规则, 不在计划里): 已解锁的空格/草格, 计划 4 天内不用 ⇒ 种麦(d26 起萝卜), 种子按需买;最晚 d27(§7.18)
            fc = FILL_CROP(day); cyc = 4 if fc == 'WHEAT' else 3
            for y in range(10):
                for x in range(10):
                    xy = (x, y); t = st.tile(x, y)
                    if t['kind'] not in (T_EMPTY, T_WEED) or ('PLANT', xy) in seen or ('PLACE', xy) in seen: continue
                    evs = self.plant_ev.get(xy); i = self.ev_ptr.get(xy, 0)
                    if evs and i < len(evs) and evs[i][0] <= day + cyc: continue
                    if any(pd <= day + cyc for (pd, pxy, _, _) in self.place_ev if pxy == xy): continue
                    add('PLANT', xy, fc, None, PRICE[fc] * cyc - SEED[fc] + 60)   # +60 = 空格长草/闲置的机会成本
        for y in range(10):
            for x in range(10):
                t = st.tile(x, y); xy = (x, y)
                if t['kind'] == T_PLANT:
                    crop = CROP_NAME[t['what']]; fy, myd, mx, ong = CROPS[crop]; age = day - t['planted']; pr = PRICE[crop]
                    lp = max(1.0, st.price(crop)) if self.live_price else pr                                # 看价格的决策: 收/浇/施的价值用当前市场价
                    win = (not ong) and (myd + 1) // 2 <= age <= myd and not t['watered'] and t['yield'] < mx   # 增产窗内还没浇: 先浇再收(路线 WAT→HAR→PLA→WAT; 收前不浇 = 白丢 1 件)
                    if t['yield'] > 0 and age >= fy and not win:
                        if ong or age >= myd or t['yield'] >= mx: add('HARVEST', xy, crop, None, t['yield'] * max(lp, 0.5 * pr))
                        elif not self.harvest_full and day in self.harv_days.get(xy, ()): add('HARVEST', xy, crop, None, self.planday_w * t['yield'] * pr)   # 计划收割日但未满产: 默认半价(明天多浇一次多 1 件), 让位给有截止的活
                    iv = {'TOMATO': 1, 'STRAWBERRY': 2}.get(crop, 0); since = age + 1 - fy
                    event = ong and since >= 0 and since % max(1, iv) == 0 and since // max(1, iv) + 1 <= mx  # 今晚结算(持续作物只在结算夜浇了才 +1, 其余天浇是白做)
                    if not t['watered']:
                        if t['dry'] >= 1: add('WATER', xy, crop, None, 6 * pr)                                  # 不浇今晚死
                        elif not ong and (myd + 1) // 2 <= age <= myd: add('WATER', xy, crop, None, lp * (2 if t['fert_until'] >= day else 1))   # 增产窗
                        elif ong and event and t['fert_until'] >= day: add('WATER', xy, crop, None, lp)         # 施肥中的持续作物结算夜: 浇了才 +2
                        elif ong and event and self.water_events: add('WATER', xy, crop, None, 15)              # 结算夜没施肥: 浇不加件, 只保持隔日浇的节律
                        elif self.water_all: add('WATER', xy, crop, None, 15)                                  # 路线式: 顺路就浇(低价值, 只在近处/没别的活时做)
                    if t['fert_until'] < day:
                        if age in FERT_AGES.get(crop, ()): add('FERTILIZE', xy, crop, 'FERTILIZER', FERT_AGES[crop][age] * lp)   # 持续作物按规则龄施肥(值 = 盖住的结算次数 × 价)
                        elif not ong and self.fert_grain and 1 <= age <= 2 and t['yield'] + 2 * (myd - max(age, (myd + 1) // 2) + 1) > mx:   # 麦/萝卜: 增产窗内每次浇 +2, 封顶 mx ⇒ 净增件 × 价 − 肥价 > 0 才施
                            gain = min(mx, 1 + 2 * (myd - (myd + 1) // 2 + 1)) - min(mx, 1 + (myd - (myd + 1) // 2 + 1)); fp = max(1.0, st.price('FERTILIZER')) if self.live_price else PRICE['FERTILIZER']
                            if gain * lp - fp > 0: add('FERTILIZE', xy, crop, 'FERTILIZER', gain * lp - fp)
                        elif not ong and day in self.fert_days.get(xy, ()): add('FERTILIZE', xy, crop, 'FERTILIZER', pr)   # 其余照计划
                elif t['animal']:
                    an = ANIMAL_NAME[t['what']]; pp = PRICE[PRODUCT_OF[an]]
                    if t['yield'] > 0: add('HARVEST', xy, an, None, t['yield'] * (max(0.5 * pp, st.price(PRODUCT_OF[an])) if self.live_price else pp))                          # 畜产品也用 HARVEST 收(sim.hpp L495)
                    if not t['fed']:
                        fv = (3000 if t['dry'] >= 1 else 700) + 100 * h                                    # 当日硬截止: 昨天没喂的今晚不喂就逃(整只畜的价值), 否则随小时递增
                        if self.feed_price and t['dry'] < 1: fv = max(60.0, st.price(PRODUCT_OF[an])) + 100 * h   # 看价格喂: 今天喂+照料换下次结算 +1 件, 值 = 该产品现价(毛 $1 时不值一趟)
                        add('FEED', xy, an, 'WHEAT', fv)
                    if not t['cared']: add('CARE', xy, an, None, pp)
                    if t['fert_avail']: add('COLLECT_FERTILIZER', xy, an, None, PRICE['FERTILIZER'])
        if day > 0:                                                            # 背包里有可卖产品 ⇒ 回仓卸货(当日即可卖出)
            unfed = st.n_unfed() > 0; need_fert = any(task[0] == 'FERTILIZE' for task in out)
            for u in range(st.nu):
                v = self.carry_value(st, u, day, unfed, need_fert)
                if v > 0: add('DROP', nearest_core(st.pos[u]), (u, None), None, v * (0.5 if day < 12 else 0.25), ('DROP', u))
        return out

    def assign(self, st, day, h, queues, t):
        """空闲单位领任务:最大化 (价值+10)/工时(工时 = 走路 + 取货绕路 + 动作), 当天做不完的不领"""
        if self._cache[0] != t: self._cache = (t, self.tasks(st, day, h))
        taken = set(task[4] for q in queues.values() for task in q)
        pending = [task for task in self._cache[1] if task[4] not in taken]
        left = 24 - h
        queued_seed = collections.Counter(task[2] for q in queues.values() for task in q if task[0] == 'PLANT')
        if self.bundle and h <= 16 and self.chore_routes:                      # 畜栏巡路(0915, 从走路归因消化: 路线 FEED 1.1 步/次 CARE 0.1 COLLECT 0.03, 我们 1.7/0.4/0.1):
            taken0 = set(task[4] for q in queues.values() for task in q)      #   没喂的栏按就近串成每人一条巡路, 起步取够麦, 一栏上 喂→照料→收肥→收产品 连做, 不按率拆散
            pend0 = [task for task in self._cache[1] if task[4] not in taken0]
            pens = sorted(set(task[1] for task in pend0 if task[0] == 'FEED')); free = [u for u in range(st.nu) if not queues.get(u)]
            if pens and free and st.shed('WHEAT') + sum(st.inv(u, 'WHEAT') for u in free) > 0:
                import math
                cap = max(1, math.ceil(len(pens) / len(free))); remaining = list(pens); by_tile = collections.defaultdict(list)
                for task in pend0:
                    if task[1] in pens and task[0] in ('FEED', 'CARE', 'COLLECT_FERTILIZER', 'HARVEST'): by_tile[task[1]].append(task)
                order = {'FEED': 0, 'CARE': 1, 'COLLECT_FERTILIZER': 2, 'HARVEST': 3}
                for u in sorted(free, key=lambda u: min(dist(st.pos[u], p) for p in pens)):
                    if not remaining: break
                    route = []; pos = st.pos[u]
                    while remaining and len(route) < cap:
                        p = min(remaining, key=lambda q: dist(pos, q)); route.append(p); remaining.remove(p); pos = p
                    have = st.inv(u, 'WHEAT'); need = len(route) - have; q = []
                    if need > 0 and st.shed('WHEAT') > 0: q.append(('PICKUP', nearest_core(st.pos[u]), ('WHEAT', min(5, need, st.shed('WHEAT'))), None, ('PICKUP', u), 400))
                    for p in route: q += sorted(by_tile[p], key=lambda tk: order.get(tk[0], 9))
                    if q: queues[u] = q
        elif self.bundle and h <= 16:                                          # 旧法: 站在仓格且空手的单位先按「没喂头数 − 大家手里的麦」取麦
            uncovered = st.n_unfed() - sum(st.inv(u, 'WHEAT') for u in range(st.nu)); shed_w = st.shed('WHEAT')
            for u in range(st.nu):
                if uncovered <= 0 or shed_w <= 0: break
                if queues.get(u) or st.pos[u] not in CORE or st.inv(u, 'WHEAT') > 0: continue
                n = min(5, uncovered, shed_w); queues[u] = [('PICKUP', st.pos[u], ('WHEAT', n), None, ('PICKUP', u), 400)]; uncovered -= n; shed_w -= n
        zone = lambda xy: (0 if xy[1] < 5 else 2) + (0 if xy[0] < 5 else 1)
        if self.zones and h in (0, 2):                                         # 分区: 按各象限待办价值把单位分过去(每单位领价值最高的「剩余价值/已分人数」象限)
            zv = collections.Counter()
            for task in pending:
                if task[0] not in ('DROP', 'PICKUP'): zv[zone(task[1])] += task[5]
            zn = collections.Counter(); self.zone_of = {}
            for u in range(st.nu):
                z = max(zv, key=lambda z: zv[z] / (zn[z] + 1)) if zv else 0
                self.zone_of[u] = z; zn[z] += 1
        zone_has = collections.Counter(zone(task[1]) for task in pending if task[0] not in ('DROP', 'PICKUP')) if self.zones else None
        def task_cost(u, task):
            """该单位做该任务的工时(走路 + 取货绕路 + 动作 [+ 出区代价]);None = 不可做"""
            k, xy, payload, need, key, value = task; pos = st.pos[u]
            if k == 'DROP' and payload[0] != u: return None
            if k == 'PLANT' and st.seeds(payload) - queued_seed[payload] <= 0: return None
            extra = (2 if st.tile(*xy)['kind'] == T_WEED else 1) if k == 'PLANT' else 0          # 种+浇(+挖草)
            if need and st.inv(u, need) <= 0:
                if st.shed(need) <= 0: return None
                c = nearest_core(pos); cost = dist(pos, c) + 1 + dist(c, xy) + 1 + extra
            else: cost = dist(pos, xy) + 1 + extra
            if self.zones and k not in ('DROP', 'PICKUP') and not (k == 'FEED' and value >= 3000):
                zu = self.zone_of.get(u)
                if zu is not None and zone(xy) != zu and zone_has[zu] > 0: cost += self.zone_pen   # 出区(本区还有活)加代价
            return cost if cost <= left else None
        free = [u for u in range(st.nu) if not queues.get(u)]
        if self.bundle:                                                        # 脚下这格还有活(材料在手/种子够)⇒ 先做完再走(路线的 HAR→PLA→WAT / FEE→CAR→COL 连做)
            for u in list(free):
                here = None
                for i, task in enumerate(pending):
                    k, xy, payload, need, key, value = task
                    if xy != st.pos[u] or k == 'DROP' or (need and st.inv(u, need) <= 0) or (k == 'PLANT' and st.seeds(payload) - queued_seed[payload] <= 0): continue
                    if here is None or value > here[0]: here = (value, i)
                if here is not None:
                    task = pending.pop(here[1]); queues[u] = [task]; free.remove(u)
                    if task[0] == 'PLANT': queued_seed[task[2]] += 1
        if self.vrp:                                                           # 整日路线规划(VRP 最廉插入): 任务按价值降序, 插到「路线增量工时」最小的单位路线位置上, 路线总工时 ≤ 剩余小时
            def extra_of(task): return (2 if st.tile(*task[1])['kind'] == T_WEED else 1) if task[0] == 'PLANT' else 0
            def route_used(u):
                pos = st.pos[u]; s = 0
                for tk in queues.get(u, []):
                    if tk[0] == 'PICKUP': s += 1; continue
                    s += dist(pos, tk[1]) + 1 + extra_of(tk); pos = tk[1]
                return s
            used = {u: route_used(u) for u in range(st.nu)}
            def holds(u, item): return st.inv(u, item) + sum(tk[2][1] for tk in queues.get(u, []) if tk[0] == 'PICKUP' and tk[2][0] == item) - sum(1 for tk in queues.get(u, []) if tk[3] == item)
            for task in sorted(pending, key=lambda x: -x[5]):
                k, xy, payload, need, key, value = task
                if k == 'DROP':
                    u = payload[0]
                    if not queues.get(u): queues[u] = [task]; used[u] = dist(st.pos[u], xy) + 1
                    continue
                if k == 'PLANT' and st.seeds(payload) - queued_seed[payload] <= 0: continue
                ex = extra_of(task); best = None
                for u in range(st.nu):
                    if need and holds(u, need) <= 0 and not (k == 'PLACE' and st.pos[u] in CORE and st.shed(need) > 0): continue
                    q = queues.setdefault(u, []); pos0 = st.pos[u]
                    for j in range(len(q) + 1):
                        prev = pos0 if j == 0 else q[j - 1][1]; nxt = q[j][1] if j < len(q) else None
                        if j < len(q) and q[j][0] == 'PICKUP': continue                     # 不插在取货前
                        delta = dist(prev, xy) + 1 + ex + ((dist(xy, nxt) - dist(prev, nxt)) if nxt is not None else 0)
                        if used[u] + delta > left: continue
                        if best is None or delta < best[0]: best = (delta, u, j)
                if best is None or (value + 10.0) / best[0] < self.vrp_min_rate: continue
                delta, u, j = best; queues[u].insert(j, task); used[u] += delta
                if k == 'PLANT': queued_seed[payload] += 1
            pending = [tk for tk in pending if not any(tk is x for q in queues.values() for x in q)]
        elif self.global_pairs:                                                # 全局配对: 所有(单位, 任务)对按率排序, 依次成对(近的人做近的活, 而不是谁先挑谁跨图)
            pairs = []
            for u in free:
                for i, task in enumerate(pending):
                    c = task_cost(u, task)
                    if c is not None: pairs.append(((task[5] + 10.0) / c, u, i))
            pairs.sort(reverse=True); done_u = set(); done_i = set()
            for rate, u, i in pairs:
                if u in done_u or i in done_i: continue
                task = pending[i]
                if task[0] == 'PLANT' and st.seeds(task[2]) - queued_seed[task[2]] <= 0: continue
                queues[u] = [task]; done_u.add(u); done_i.add(i)
                if task[0] == 'PLANT': queued_seed[task[2]] += 1
            pending = [task for i, task in enumerate(pending) if i not in done_i]; free = [u for u in free if u not in done_u]
        else:                                                                  # 逐单位贪心(旧)
            for u in free:
                best = None
                for i, task in enumerate(pending):
                    c = task_cost(u, task)
                    if c is None: continue
                    rate = (task[5] + 10.0) / c
                    if best is None or rate > best[0]: best = (rate, i)
                if best is not None:
                    task = pending.pop(best[1]); queues[u] = [task]
                    if task[0] == 'PLANT': queued_seed[task[2]] += 1
        if self.chain:                                                         # 扫街链: 刚领到任务的单位, 再串最多 chain 个与上一任务 ≤2 格的活(不需缺的材料), 走一趟做一片
            for u in range(st.nu):
                q = queues.get(u)
                if not q or len(q) != 1 or q[0][0] in ('DROP', 'PICKUP'): continue
                last = q[0][1]; used = 0
                for _ in range(self.chain):
                    cand = None
                    for i, task in enumerate(pending):
                        k, xy, payload, need, key, value = task
                        if k in ('DROP', 'PICKUP') or value < 20 or dist(last, xy) > 2 or (need and st.inv(u, need) <= 0): continue
                        if k == 'PLANT' and st.seeds(payload) - queued_seed[payload] <= 0: continue
                        d2 = dist(last, xy)
                        if cand is None or d2 < cand[0] or (d2 == cand[0] and value > cand[2]): cand = (d2, i, value)
                    if cand is None: break
                    task = pending.pop(cand[1]); q.append(task); last = task[1]
                    if task[0] == 'PLANT': queued_seed[task[2]] += 1
        if self.bundle and self.onpath:                                        # 路过顺手做(v2.1 实测 −5.5k, 默认关):在途单位若脚下这格有不需材料的活, 先做 1 小时再走
            for u in range(st.nu):
                q = queues.get(u)
                if not q or q[0][1] == st.pos[u]: continue
                for i, task in enumerate(pending):
                    k, xy, payload, need, key, value = task
                    if xy == st.pos[u] and k in ('WATER', 'HARVEST', 'CARE', 'COLLECT_FERTILIZER') and value >= 20:
                        q.insert(0, pending.pop(i)); break

    # ---------------------------------------------------------------- 单位执行
    def unit_act(self, st, u, queue, day):
        while queue:
            k, xy, payload, need, key, value = queue[0]; pos = st.pos[u]
            if need and st.inv(u, need) <= 0:
                if pos in CORE:
                    have = st.shed(need)
                    if have <= 0: queue.pop(0); continue
                    return ['PICKUP', need, 1 if k == 'PLACE' else min(have, 5)]
                return step_toward(pos, nearest_core(pos))
            if k == 'DROP':
                if pos != xy: return step_toward(pos, xy)
                queue.pop(0); return ['DROP']
            if k == 'PICKUP':
                queue.pop(0)
                if pos in CORE and st.shed(payload[0]) > 0: return ['PICKUP', payload[0], min(payload[1], st.shed(payload[0]))]
                continue
            mv = step_toward(pos, xy)
            if mv: return mv
            t = st.tile(*xy)
            if k == 'PLANT':
                if int(st.S[2]) >= 23: queue.pop(0); continue                     # h23 种下没法当天浇 ⇒ 今晚必死, 不种
                if t['kind'] == T_WEED: return ['DIG']
                if t['kind'] == T_EMPTY and st.seeds(payload) > 0:
                    queue[0] = ('WATER', xy, payload, None, ('WATER', xy), 0); return ['PLANT', payload]
                self.skip_stats['PLANT' + ('/noseed' if t['kind'] == T_EMPTY else '/occupied')] += 1; queue.pop(0); continue
            if k == 'WATER':
                queue.pop(0)
                if t['kind'] == T_PLANT and not t['watered']: return ['WATER']
                self.skip_stats['WATER' + ('/watered' if t['watered'] else '/noplant')] += 1
                continue
            if k == 'HARVEST':
                queue.pop(0)
                if t['yield'] > 0 and (t['kind'] == T_PLANT or t['animal']):
                    if t['kind'] == T_PLANT: self.harv_stats[CROP_NAME[t['what']]][(day - t['planted'], t['yield'])] += 1
                    return ['HARVEST']
                self.skip_stats['HARVEST'] += 1; continue
            if k == 'FERTILIZE':
                queue.pop(0)
                if t['kind'] == T_PLANT and st.inv(u, 'FERTILIZER') > 0: return ['FERTILIZE']
                self.skip_stats['FERTILIZE' + ('/nofert' if t['kind'] == T_PLANT else '/noplant')] += 1; continue
            if k == 'FEED':
                queue.pop(0)
                if t['animal'] and not t['fed'] and st.inv(u, 'WHEAT') > 0: return ['FEED']
                self.skip_stats['FEED' + ('/nowheat' if (t['animal'] and not t['fed']) else '/fed')] += 1; continue
            if k == 'CARE':
                queue.pop(0)
                if t['animal'] and not t['cared']: return ['CARE']
                self.skip_stats['CARE'] += 1; continue
            if k == 'COLLECT_FERTILIZER':
                queue.pop(0)
                if t['animal'] and t['fert_avail']: return ['COLLECT_FERTILIZER']
                self.skip_stats['COLLECT'] += 1; continue
            if k == 'PLACE':
                an, bop = payload
                if t['kind'] == T_EMPTY: return [bop]
                if t['kind'] == T_WEED: return ['DIG']
                if t['kind'] in (T_COOP, T_PASTURE) and not t['animal'] and st.inv(u, an) > 0: queue.pop(0); return ['PLACE', an, 1]
                queue.pop(0); continue
            queue.pop(0)
        return None

    # ---------------------------------------------------------------- 主循环
    def run(self, seed, opp_tape_rec=None, shops=None, steps=719, log=None, trace_day=-1, start_step=0, start_state=None, prefix_acts=None):
        """从 seed 的第 0 步(或 start_state 的第 start_step 步: 中途接管)执行到 steps;返回 (动作列表, 我方钱, 对方钱, 遥测)。prefix_acts = 接管前的动作(只为返回完整动作序列)"""
        kl, C = self.kl, self.C
        L = kl.Lite(seed)
        if shops: kl.set_shop_schedule(shops)
        if start_state is not None: L.set_flat(start_state)
        REC = C['REC']; PASS_REC = kl.encode_tape([PASS], 1, C); acts = list(prefix_acts or []); queues = {}; prev_nu = -1
        for t in range(start_step, steps):
            S = L.observe_flat(); st = State(S, C, 0); day = t // 24; h = t % 24
            if h == 0:
                queues = {}
                if log is not None:
                    cr, an, wd = st.census(); tel = L.telemetry(0)
                    log.append({'day': day, 'money': round(st.money), 'quads': st.quads, 'crops': cr, 'animals': an, 'weeds': wd, 'shed': st.shed_total(), 'shedc': {it[:4]: st.shed(it) for it in ITEMS if st.shed(it)},
                                'sold': {k[:4]: int(v) for k, v in tel['sold'].items() if v}, 'disc': {k[:4]: int(v) for k, v in tel['discarded'].items() if v}, 'rev': round(tel['sell_revenue']), 'spend': round(tel['total_spend'])})
            if st.nu != prev_nu: queues = {}; prev_nu = st.nu                  # 单位数变化(雇工出现)⇒ 全体重派
            if h == 23 and log is not None:                                    # 日终审计:没喂/没照料/没收肥的畜, 畜栏里没收的产品, 增产窗没浇的麦/瓜, 空闲格(空/草)
                au = {'unfed': 0, 'uncared': 0, 'uncoll': 0, 'unharv': 0, 'win_dry': 0, 'idle': 0}
                for y in range(10):
                    for x in range(10):
                        tt = st.tile(x, y)
                        if tt['animal']:
                            au['unfed'] += not tt['fed']; au['uncared'] += not tt['cared']; au['uncoll'] += tt['fert_avail']; au['unharv'] += tt['yield']
                        elif tt['kind'] == T_PLANT:
                            cn = CROP_NAME[tt['what']]; fy, myd, mx, ong = CROPS[cn]; ag = day - tt['planted']
                            if not ong and (myd + 1) // 2 <= ag <= myd and not tt['watered'] and tt['yield'] < mx: au['win_dry'] += 1
                        elif tt['kind'] in (T_EMPTY, T_WEED): au['idle'] += 1
                pk = set(task[1] for task in self.tasks(st, day, h) if task[0] == 'PLANT')
                au['idle_task'] = sum(1 for xy in pk if st.tile(*xy)['kind'] in (T_EMPTY, T_WEED))   # 空闲格里有待种任务的(= 劳动/种子没跟上), 其余是计划本就不用的格
                au['seeds'] = st.seeds('WHEAT') + st.seeds('CARROT'); au['seeds_s'] = st.seeds('STRAWBERRY')
                log[-1]['audit'] = au
            self._acted = set()                                               # 本步已出动作的单位(队列刚空的单位不能在同一步被再派: 它已经做过的活会被重派 ⇒ 131 次浇水作废, 0915 夜)
            self.assign(st, day, h, queues, t)
            unfed = st.n_unfed() > 0; need_fert = self._cache[1] is not None and any(task[0] == 'FERTILIZE' for task in self._cache[1])
            units = []
            for u in range(st.nu):
                act = None
                if day > 0 and st.pos[u] in CORE and self.carry_value(st, u, day, unfed, need_fert) > 0: act = ['DROP']; queues[u] = [q for q in queues.get(u, []) if q[0] != 'DROP']   # 顺路卸货
                if act is None: act = self.unit_act(st, u, queues.get(u, []), day)
                if act is None:
                    queues[u] = []; self.assign(st, day, h, queues, t)
                    act = self.unit_act(st, u, queues.get(u, []), day) or ['PASS']
                self._acted.add(u)
                units.append(act)
            cnt = collections.Counter()                                        # 每作物 PLANT 数 ≤ 种子数(引擎原子校验, 超出则本步该作物全部作废, sim.hpp L360)
            for i, act in enumerate(units):
                if act[0] == 'PLANT':
                    cnt[act[1]] += 1
                    if cnt[act[1]] > st.seeds(act[1]): units[i] = ['PASS']; queues[i] = []
            mk = self.market(st, day, h)
            if self.market_override is not None and t in self.market_override:   # 实验: 用录带的市场单替换本体的(本体只管农场), h21 仍扫尾卖仓存
                mk = [list(m) for m in self.market_override[t] if m][:10]
                if h == 21 and len(mk) < 10:
                    na = st.n_animals(); have = set(m[1] for m in mk if m[0] == 'SELL')
                    for item in ITEMS[:9]:
                        avail = st.shed(item) - self._reserve(st, day, item, na)
                        if avail > 0 and item not in have and len(mk) < 10: mk.append(['SELL', item, avail])
            if day == trace_day:                                               # 逐小时追踪(与基准同一轨迹)
                desc = []
                for u in range(st.nu):
                    pr = st.products(u); q = queues.get(u, []); tk = '%s%s' % (q[0][0][:3], q[0][1]) if q else '-'
                    desc.append('u%d@%d,%d%s %s>%s' % (u, st.pos[u][0], st.pos[u][1], ('[' + ','.join('%s%d' % (kk[:2], v) for kk, v in pr.items()) + ']') if pr else '', tk, units[u][0][:4] + (str(units[u][1])[:3] if len(units[u]) > 1 else '')))
                print('h%02d $%5.0f 仓麦%d 肥%d 未喂%d | %s | %s' % (h, st.money, st.shed('WHEAT'), st.shed('FERTILIZER'), st.n_unfed(), ' '.join(desc), mk))
            a = {'farmer': units[0] if units else ['PASS'], 'hands': units[1:], 'market': mk}
            acts.append(a)
            recA = kl.encode_tape([a], 1, C)
            recB = array.array('i', opp_tape_rec[t * REC:(t + 1) * REC]) if opp_tape_rec is not None else PASS_REC
            tel0 = L.telemetry(0); L.step_rec(recA, recB); tel1 = L.telemetry(0)
            for key, op in (('refused_land', 'BUY_LAND'), ('refused_animal', 'BUY_ANIMAL'), ('refused_seed', 'BUY_SEED'), ('refused_product', 'BUY_PRODUCT'), ('refused_hire', 'HIRE')):
                dd = tel1[key] - tel0[key]
                if dd <= 0: continue
                for m in mk:                                                   # 被拒的单下一小时重试(钱到位即成交)
                    if m[0] != op: continue
                    if op in ('HIRE', 'BUY_LAND'): self.retry.append([op]); dd -= 1
                    else: k = min(dd, int(m[2])); self.retry.append([op, m[1], k]); dd -= k
                    if dd <= 0: break
        if shops: kl.set_shop_schedule([])
        return acts, L.money(0), L.money(1), L.telemetry(0)
