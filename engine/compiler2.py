# -*- coding: utf-8 -*-
# 本体 E2b(0915):派工判官。逐小时率贪心是短视的(v2.4 solo 86.8%): 争议派工(某单位前几名候选率相近)用引擎把当天剩余小时按贪心策略 rollout 到夜间结算后,
#   以终值(钱 + 仓存×价 + 作物/畜状态估值)比较, 选终值最高的派工。离线用(自造续带), 不受线上 1 s 限制。
#   用法: 同 compiler.Compiler, 多 lookahead(每单位备选数)/ la_ratio(备选率下限 = ratio × 最优率)/ la_last_hour(此小时之后不再判官)。
import array, collections
from compiler import *   # noqa: 常量/State/Compiler


class Compiler2(Compiler):
    def __init__(self, *a, lookahead=3, la_ratio=0.5, la_last_hour=18, la_max_units=8, **kw):
        super().__init__(*a, **kw)
        self.lookahead = lookahead; self.la_ratio = la_ratio; self.la_last_hour = la_last_hour; self.la_max_units = la_max_units
        self._in_rollout = False; self._opp_rec = None; self.la_stats = collections.Counter()

    # ---------------------------------------------------------------- 可克隆的局内状态
    def _snap(self): return (dict(self.ev_ptr), list(self.retry), list(self.carry), self.hire_carry, self.skipped_ev)
    def _restore(self, s): self.ev_ptr, self.retry, self.carry, self.hire_carry, self.skipped_ev = dict(s[0]), list(s[1]), list(s[2]), s[3], s[4]

    # ---------------------------------------------------------------- 一小时的动作(派工之后)
    def _actions(self, st, queues, t, day, h):
        unfed = st.n_unfed() > 0; need_fert = self._cache[1] is not None and any(task[0] == 'FERTILIZE' for task in self._cache[1])
        units = []
        for u in range(st.nu):
            act = None
            if day > 0 and st.pos[u] in CORE and self.carry_value(st, u, day, unfed, need_fert) > 0: act = ['DROP']; queues[u] = [q for q in queues.get(u, []) if q[0] != 'DROP']
            if act is None: act = self.unit_act(st, u, queues.get(u, []), day)
            if act is None:
                queues[u] = []; self.assign(st, day, h, queues, t)
                act = self.unit_act(st, u, queues.get(u, []), day) or ['PASS']
            units.append(act)
        cnt = collections.Counter()
        for i, act in enumerate(units):
            if act[0] == 'PLANT':
                cnt[act[1]] += 1
                if cnt[act[1]] > st.seeds(act[1]): units[i] = ['PASS']; queues[i] = []
        return units, self.market(st, day, h)

    def _retry_from(self, tel0, tel1, mk):
        for key, op in (('refused_land', 'BUY_LAND'), ('refused_animal', 'BUY_ANIMAL'), ('refused_seed', 'BUY_SEED'), ('refused_product', 'BUY_PRODUCT'), ('refused_hire', 'HIRE')):
            dd = tel1[key] - tel0[key]
            if dd <= 0: continue
            for m in mk:
                if m[0] != op: continue
                if op in ('HIRE', 'BUY_LAND'): self.retry.append([op]); dd -= 1
                else: k = min(dd, int(m[2])); self.retry.append([op, m[1], k]); dd -= k
                if dd <= 0: break

    def _opp_at(self, t):
        REC = self.C['REC']
        return array.array('i', self._opp_rec[t * REC:(t + 1) * REC]) if self._opp_rec is not None else self._pass_rec

    # ---------------------------------------------------------------- 终值
    def _terminal(self, L):
        st = State(L.observe_flat(), self.C, 0); v = st.money
        for it in ITEMS[:9]: v += st.shed(it) * PRICE[it]
        for u in range(st.nu):
            for it, n in st.products(u).items(): v += n * PRICE[it]
        for y in range(10):
            for x in range(10):
                t = st.tile(x, y)
                if t['kind'] == T_PLANT:
                    crop = CROP_NAME[t['what']]; fy, myd, mx, ong = CROPS[crop]; pr = PRICE[crop]
                    if t['dry'] >= 2: continue
                    v += pr * (t['yield'] + (3 if ong else 0.5 * max(0, mx - t['yield'])))
                elif t['animal']:
                    an = ANIMAL_NAME[t['what']]; v += 400 + t['yield'] * PRICE[PRODUCT_OF[an]] - (450 if t['dry'] >= 1 else 0)
        return v

    # ---------------------------------------------------------------- 当日剩余小时 rollout(贪心策略)
    def _rollout_day(self, L, queues, t, day):
        snap = self._snap(); cache = self._cache; self._in_rollout = True
        Lc = self.kl.Lite(1); Lc.set_flat(L.observe_flat()); q = {u: list(v) for u, v in queues.items()}; prev_nu = -1
        for tt in range(t, min(719, (day + 1) * 24)):
            st = State(Lc.observe_flat(), self.C, 0); h = tt % 24
            if prev_nu >= 0 and st.nu != prev_nu: q = {}
            prev_nu = st.nu; self._cache = (-1, None)
            if tt != t: self.assign(st, day, h, q, tt)
            units, mk = self._actions(st, q, tt, day, h)
            a = {'farmer': units[0] if units else ['PASS'], 'hands': units[1:], 'market': mk}
            tel0 = Lc.telemetry(0); Lc.step_rec(self.kl.encode_tape([a], 1, self.C), self._opp_at(tt)); self._retry_from(tel0, Lc.telemetry(0), mk)
        v = self._terminal(Lc); self._restore(snap); self._cache = cache; self._in_rollout = False
        return v

    # ---------------------------------------------------------------- 派工 = 贪心 + 争议处的判官
    def assign(self, st, day, h, queues, t, L=None):
        before = {u: (queues.get(u) or [None])[0] for u in range(st.nu)}
        super().assign(st, day, h, queues, t)
        if L is None or self._in_rollout or self.lookahead <= 0 or h > self.la_last_hour: return
        taken = set(task[4] for q in queues.values() for task in q); pending = [task for task in self._cache[1] if task[4] not in taken]
        left = 24 - h; done = 0
        for u in range(st.nu):
            q = queues.get(u)
            if not q or before.get(u) is q[0] or q[0][0] in ('DROP', 'PICKUP'): continue   # 只审这小时新领的任务
            pos = st.pos[u]; alts = []
            for task in pending:
                k, xy, payload, need, key, value = task
                if k == 'DROP' or (need and st.inv(u, need) <= 0 and st.shed(need) <= 0): continue
                if k == 'PLANT' and st.seeds(payload) <= 0: continue
                extra = (2 if st.tile(*xy)['kind'] == T_WEED else 1) if k == 'PLANT' else 0
                c = (dist(pos, nearest_core(pos)) + 1 + dist(nearest_core(pos), xy) + 1 + extra) if (need and st.inv(u, need) <= 0) else (dist(pos, xy) + 1 + extra)
                if c > left: continue
                alts.append(((value + 10.0) / c, task))
            if not alts: continue
            k0, xy0, p0, n0, key0, v0 = q[0]; c0 = max(1, dist(pos, xy0) + 1); r0 = (v0 + 10.0) / c0
            alts = [x for x in sorted(alts, key=lambda x: -x[0]) if x[0] >= self.la_ratio * r0][:self.lookahead]
            if not alts: continue
            best = (self._rollout_day(L, queues, t, day), q[0]); self.la_stats['contested'] += 1
            for r, task in alts:
                queues[u] = [task]; v = self._rollout_day(L, queues, t, day)
                if v > best[0] + 1e-6: best = (v, task)
            if best[1] is not q[0]: self.la_stats['changed'] += 1
            queues[u] = [best[1]]
            done += 1
            if done >= self.la_max_units: break

    # ---------------------------------------------------------------- 主循环(与 Compiler.run 同, 派工带 L)
    def run(self, seed, opp_tape_rec=None, shops=None, steps=719, log=None, trace_day=-1, start_step=0, start_state=None, prefix_acts=None):
        kl, C = self.kl, self.C
        L = kl.Lite(seed)
        if shops: kl.set_shop_schedule(shops)
        if start_state is not None: L.set_flat(start_state)
        self._opp_rec = opp_tape_rec; self._pass_rec = kl.encode_tape([PASS], 1, C); acts = list(prefix_acts or []); queues = {}; prev_nu = -1
        for t in range(start_step, steps):
            S = L.observe_flat(); st = State(S, C, 0); day = t // 24; h = t % 24
            if h == 0:
                queues = {}
                if log is not None:
                    cr, an, wd = st.census(); tel = L.telemetry(0)
                    log.append({'day': day, 'money': round(st.money), 'quads': st.quads, 'crops': cr, 'animals': an, 'weeds': wd, 'shed': st.shed_total(), 'shedc': {it[:4]: st.shed(it) for it in ITEMS if st.shed(it)},
                                'sold': {k[:4]: int(v) for k, v in tel['sold'].items() if v}, 'disc': {k[:4]: int(v) for k, v in tel['discarded'].items() if v}, 'rev': round(tel['sell_revenue']), 'spend': round(tel['total_spend'])})
            if st.nu != prev_nu: queues = {}; prev_nu = st.nu
            self._cache = (-1, None)
            self.assign(st, day, h, queues, t, L)
            units, mk = self._actions(st, queues, t, day, h)
            a = {'farmer': units[0] if units else ['PASS'], 'hands': units[1:], 'market': mk}; acts.append(a)
            tel0 = L.telemetry(0); L.step_rec(kl.encode_tape([a], 1, C), self._opp_at(t)); self._retry_from(tel0, L.telemetry(0), mk)
        if shops: kl.set_shop_schedule([])
        return acts, L.money(0), L.money(1), L.telemetry(0)
