# -*- coding: utf-8 -*-
# 0914e:适应层挂钩 —— VX_REPLAN=1 时每日 h0(day ≥ VX_REPLAN_FROM, 每 VX_REPLAN_EVERY 天)用观测重解整季 LP 替换计划表;
#   对手供给按日观测(Δ库存 + 已开店排水 − 我方卖单)累计。任何异常 ⇒ 沿用旧计划。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

old1 = """PLAN = json.load(open(os.environ['VX_PLAN']))
"""
new1 = """PLAN = json.load(open(os.environ['VX_PLAN']))
REPLAN = os.environ.get('VX_REPLAN', '0') == '1'
REPLAN_FROM = int(os.environ.get('VX_REPLAN_FROM', '1'))
REPLAN_EVERY = int(os.environ.get('VX_REPLAN_EVERY', '1'))
REPLAN_OBJ = os.environ.get('VX_REPLAN_OBJ', 'diff')
_LPR = None
_PRIOR = None
if REPLAN:
    try:
        import lp_replan as _LPR
        _PRIOR = json.load(open(os.environ.get('VX_OPP_PRIOR', '/mnt/d/kaggle/data/index/lp/opp_prior_won_mean.json')))
    except Exception as _e:
        _LPR = None
        if os.environ.get('VX_RAISE'):
            raise


def _observe_opp(obs, day):
    \"\"\"每日 h0:上一天对手净供给 = Δ库存 + 已开店排水 − 我方卖单(地板价成交不进库存 ⇒ 低估, 无妨)。\"\"\"
    inv = (obs.get('market') or {}).get('inventory') or {}
    shops = list((obs.get('town') or {}).get('unlocked_shops') or [])
    prev = S.get('inv_prev')
    cum = S.setdefault('opp_cum', {})
    if prev is not None:
        sold = S.get('sold_yday', {})
        for it in PRODUCTS:
            if it in inv and it in prev:
                dr = drain_per_day(it, shops)
                cum[it] = cum.get(it, 0.0) + max(0.0, float(inv[it]) - float(prev[it]) + dr - float(sold.get(it, 0)))
    S['inv_prev'] = dict(inv)
    S['sold_yday'] = dict(S.get('sold_today', {}))
    S['sold_today'] = {}


def _maybe_replan(obs, day):
    global PLAN
    if not (REPLAN and _LPR is not None and day >= REPLAN_FROM and (day - REPLAN_FROM) % REPLAN_EVERY == 0 and day <= 27):
        return
    try:
        shops = list((obs.get('town') or {}).get('unlocked_shops') or [])
        fert_flags = dict(PLAN[min(29, day)].get('fert') or {})
        new_plan, _S = _LPR.replan(obs, day, _PRIOR, PLAN, fert_flags, S.get('opp_cum', {}), shops, objective=REPLAN_OBJ, verbose=DEBUG)
        if new_plan is not None and len(new_plan) == 30:
            PLAN = new_plan
    except Exception:
        if os.environ.get('VX_RAISE'):
            raise
"""
assert old1 in s; s = s.replace(old1, new1)

# 在 agent() 的 h0 分支里, compile_day 之前插入观测与重解;并记录当日卖单
old2 = """def agent(obs, config=None):
"""
new2 = """def _note_sells(orders):
    st = S.setdefault('sold_today', {})
    for o in orders or []:
        if o and o[0] == 'SELL':
            st[o[1]] = st.get(o[1], 0) + int(o[2])


def agent(obs, config=None):
"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK (part 1); now wire agent()')
