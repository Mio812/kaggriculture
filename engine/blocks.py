# -*- coding: utf-8 -*-
# J2 块编译器(0914):把「项目块」(自雇 2 人在 SE 象限两行种萝卜/番茄, 逐日浇/施/收/补种)编译成开环动作, 合并进路线带,
#   供精确引擎 rollout 当候选评估。编译 = 在 kglite 里从当前状态逐步仿真(对手用给定录带), 每步读平铺观测决定两名块工的动作(只依赖我方农场状态),
#   产出 steps ≥ from_step 的完整动作字典列表(路线动作 + 块工动作 + 块采购/卖单)。约定同番茄块:块工的 HIRE 排在路线当步雇佣单之后(h1 放不下推 h2),
#   块工下标 = 路线当日到该步为止的雇佣数;日终背包自动入仓, 次日 h1 挂 SELL 卖掉块产品。
#   引擎事实(0914 探针):萝卜 种当日必浇;种后第 2/3 天浇水各 +1(施肥 +2), d+3 当天浇后收(不收到 d+4 只剩 1);收后可当日补种。
import array
CROP_SEED_COST = {'CARROT': 20, 'TOMATO': 50, 'WHEAT': 10, 'STRAWBERRY': 100, 'MELON': 80}
ROWS = ([(5, 5), (6, 5), (7, 5), (8, 5), (9, 5)], [(5, 6), (6, 6), (7, 6), (8, 6), (9, 6)])
CORE = ((4, 4), (5, 4), (4, 5), (5, 5))


def _tile(S, c, p, x, y):
    base = c['FBASE'] + p * c['FLEN'] + 4 + 2 * c['MAXU'] + (y * 10 + x) * c['NT']
    return S[base:base + c['NT']]      # kind, what, planted_day, watered, dry, yield, lifespan, fert_until, has_animal, fed, cared, fert_avail, bonus


def _positions(S, c, p):
    d = c['FBASE'] + p * c['FLEN']; nu = int(S[d + 3]); MAXU = c['MAXU']
    return [(int(S[d + 4 + u]), int(S[d + 4 + MAXU + u])) for u in range(nu)]


def _shed(S, c, p, item):
    pv = c['FBASE'] + p * c['FLEN'] + 4 + 2 * c['MAXU'] + 100 * c['NT']
    return int(S[pv + 1 + item])


def _seeds(S, c, p, crop_id):
    pv = c['FBASE'] + p * c['FLEN'] + 4 + 2 * c['MAXU'] + 100 * c['NT']
    return int(S[pv + 1 + c['N_ITEMS'] + crop_id])


def _unit_inv(S, c, p, u, item):
    pv = c['FBASE'] + p * c['FLEN'] + 4 + 2 * c['MAXU'] + 100 * c['NT']; iv = pv + 1 + c['N_ITEMS'] + c['N_CROPS']
    for k in range(c['INVP']):
        if int(S[iv + (u * c['INVP'] + k) * 2]) == item: return int(S[iv + (u * c['INVP'] + k) * 2 + 1])
    return 0


def route_hires_upto(T, step):
    d0 = (step // 24) * 24
    return sum(1 for t in range(d0, step + 1) if t < len(T) for m in (T[t].get('market') or []) if m and m[0] == 'HIRE')


class CarrotWorker:
    """一名块工一天的状态机:走到自己那一行, 逐格 浇/(施)/收/补种, 做完 PASS。"""
    def __init__(self, row, crop, crop_id, fert):
        self.row = row; self.crop = crop; self.cid = crop_id; self.ti = 0; self.fert = fert; self.picked = False
    def act(self, S, c, p, u, day, pos, seeds_left):
        # 取肥(在仓核格才行)
        if self.fert and not self.picked and pos in CORE:
            self.picked = True; f = _shed(S, c, p, 8)
            if f > 0 and _unit_inv(S, c, p, u, 8) < 5: return ['PICKUP', 'FERTILIZER', min(5, f)]
        while self.ti < len(self.row):
            tx, ty = self.row[self.ti]
            if pos[0] != tx: return ['EAST' if pos[0] < tx else 'WEST']
            if pos[1] != ty: return ['SOUTH' if pos[1] < ty else 'NORTH']
            t = _tile(S, c, p, tx, ty); kind = int(t[0]); what = int(t[1]); planted = int(t[2]); watered = int(t[3]); yld = int(t[5]); fert_until = int(t[7])
            is_mine = kind == 5 and what == self.cid
            if kind == 2: return ['DIG']                                   # 草
            if kind == 0 and seeds_left[0] > 0: seeds_left[0] -= 1; return ['PLANT', self.crop]
            if is_mine:
                age = day - planted
                if self.crop == 'CARROT':
                    if age >= 3 and yld > 0: return ['HARVEST']            # 收后本格变空, 下轮循环补种
                    if self.fert and age in (2, 3) and fert_until < day and _unit_inv(S, c, p, u, 8) > 0: return ['FERTILIZE']
                    if not watered: return ['WATER']
                elif self.crop == 'TOMATO':
                    if yld > 0 and age >= 8: return ['HARVEST']
                    if self.fert and age >= 7 and fert_until < day and _unit_inv(S, c, p, u, 8) > 0: return ['FERTILIZE']
                    if not watered and (age % 2 == 0 or age >= 7): return ['WATER']
            self.ti += 1
        return ['PASS']


def compile_block(kglite, C, S_start, from_step, route_T, opp_tape_rec, my=0, crop='CARROT', start_day=None, fert=False, end_day=29, seed_hint=0, shops=None, buy_land=True, n_units=2):
    """从状态 S_start(step from_step 的观测)起, 在 kglite 里逐步仿真路线 + 块, 返回 (合并后的动作字典列表[从 0 起, from_step 前照抄路线], 编译期终局钱对)。"""
    crop_id = {'CARROT': 1, 'TOMATO': 2, 'WHEAT': 0}[crop]
    start_day = start_day if start_day is not None else (from_step // 24)
    L = kglite.Lite(1)
    if shops is not None: kglite.set_shop_schedule(shops)
    L.set_flat(S_start, seed_hint)
    p = my; out = [dict(route_T[t]) for t in range(from_step)]
    workers = None; hired_idx = None; REC = C['REC']
    for step in range(from_step, 719):
        S = L.observe_flat()
        day = step // 24; h = step % 24
        a = route_T[step] if step < len(route_T) else {'farmer': ['PASS'], 'hands': [], 'market': []}
        farmer = list(a.get('farmer') or ['PASS']); hands = [list(x) for x in (a.get('hands') or [])]; mkt = [list(m) for m in (a.get('market') or [])]
        active = start_day <= day <= end_day
        if active and h == 1 and workers is None:
            n_route_h1 = sum(1 for m in mkt if m and m[0] == 'HIRE')
            pre = []
            if day == start_day:
                if buy_land and int(S[C['FBASE'] + p * C['FLEN'] + 2]) < 4: pre.append(['BUY_LAND'])
                pre.append(['BUY_SEED', crop, 5 * n_units])
            else:
                pre.append(['SELL', crop, 60])
                if crop == 'CARROT' and (day - start_day) % 3 == 0: pre.append(['BUY_SEED', crop, 5 * n_units])   # 补种日前补种子
            hire = [['HIRE']] * n_units
            if len(mkt) + len(pre) + len(hire) <= 10:
                mkt = mkt + pre + hire; hired_idx = route_hires_upto(route_T, step); workers = 'pending'
            else:
                room = 10 - len(mkt) - len(hire)
                mkt = mkt + pre[:max(0, room)] + hire; hired_idx = route_hires_upto(route_T, step); workers = 'pending'
        elif active and h == 2 and workers == 'pending':
            workers = [CarrotWorker(ROWS[k], crop, crop_id, fert) for k in range(n_units)]
        if active and isinstance(workers, list):
            pos = _positions(S, C, p); seeds_left = [_seeds(S, C, p, crop_id)]
            acts = []
            for k, w in enumerate(workers):
                u = hired_idx + 1 + k
                if u < len(pos): acts.append(w.act(S, C, p, u, day, pos[u], seeds_left))
                else: acts.append(['PASS'])
            hands = hands[:hired_idx] + acts + hands[hired_idx:]
        if h == 23: workers = None                                          # 雇工夜里消失
        act = {'farmer': farmer, 'hands': hands, 'market': mkt}
        out.append(act)
        recA = kglite.encode_tape([act], 1, C); recB = array.array('i', opp_tape_rec[step * REC:(step + 1) * REC])
        if my == 0: L.step_rec(recA, recB)
        else: L.step_rec(recB, recA)
    if shops is not None: kglite.set_shop_schedule([])
    return out, (L.money(my), L.money(1 - my))
