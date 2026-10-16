# -*- coding: utf-8 -*-
# dev_vT4.py 加 VT4_MKT=keep:保留录带买单;卖单换成「仓里有的全卖, 但扣掉录带未来 K 步(VT4_KEEP_K, 默认 24)要 PICKUP 的投入品(麦/肥/种子无关)」。
#   目的:把「卖法」与「投入品被卖掉」分开 —— 0913 只测过 tape(101.5k)与 dump(50.9k, 肥全卖 ⇒ 施肥链断)。
p = '/mnt/d/kaggle/kaggriculture/dev_vT4.py'
s = open(p, encoding='utf-8').read()
old = """_state = {'cur': int(_R.get('base', 0)), 'switches': 0, 'step_seen': -1}
"""
new = """KEEP_K = int(os.environ.get('VT4_KEEP_K', '24'))
KEEP_LOTS = os.environ.get('VT4_KEEP_LOTS', '0') == '1'      # 1 = 只在 h≡1 mod 4 卖(抽货节拍), 0 = 每小时卖


def _future_pickups(T, step, K):
    need = {}
    for t in range(step + 1, min(len(T), step + 1 + K)):
        a = T[t]
        for u in [a.get('farmer')] + list(a.get('hands') or []):
            if u and u[0] == 'PICKUP' and len(u) >= 3 and u[1] in _SELL_ITEMS:
                need[u[1]] = need.get(u[1], 0) + int(u[2] or 0)
    return need


def _keep_sells(obs, T, step):
    pv = obs.get('private') or {}
    shed = pv.get('shed') or {}
    need = _future_pickups(T, step, KEEP_K)
    hour = step % 24
    if KEEP_LOTS and hour % 4 != 1 and not (step // 24 == 29 and hour >= 18):
        return []
    out = []
    for it in _SELL_ITEMS:
        have = int(shed.get(it, 0) or 0) - int(need.get(it, 0))
        if have > 0:
            out.append(['SELL', it, have])
    return out


_state = {'cur': int(_R.get('base', 0)), 'switches': 0, 'step_seen': -1}
"""
assert old in s; s = s.replace(old, new)
old2 = """    if MKT_MODE == 'dump':
        mkt = [m for m in mkt if not (m and str(m[0]).startswith('SELL'))] + _dump_sells(obs)
"""
new2 = """    if MKT_MODE == 'dump':
        mkt = [m for m in mkt if not (m and str(m[0]).startswith('SELL'))] + _dump_sells(obs)
    elif MKT_MODE == 'keep':
        mkt = [m for m in mkt if not (m and str(m[0]).startswith('SELL'))] + _keep_sells(obs, T, step)
"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
