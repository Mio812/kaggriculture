import os, math
_BASE = None
SIM_D = float(os.environ.get('R5X_SIMD', '0'))
ENDDAY = int(os.environ.get('R5X_ENDDAY', '99'))
RIVAL_K = float(os.environ.get('R5X_RIVALK', '0'))
FLOOR_PX = float(os.environ.get('R5X_FLOORPX', '0'))
MAX_Q = float(os.environ.get('R5X_MAXQ', '0'))
THROTTLE = float(os.environ.get('R5X_THROTTLE', '0')); TOPUP = int(os.environ.get('R5X_TOPUP', '1')); ENDSELL = int(os.environ.get('R5X_ENDSELL', '1'))
_SHALLOW = ('MELON', 'WOOL', 'STRAWBERRY', 'MILK')
_PROD = ('MILK', 'WOOL', 'EGG', 'STRAWBERRY', 'MELON', 'TOMATO', 'CARROT', 'FERTILIZER', 'WHEAT')
_MKT = {'WHEAT': (25, 400, 'sqrt', 0.80, 'log', 0.20), 'CARROT': (35, 450, 'hinge', 1.00, 'sqrt', 0.70), 'TOMATO': (60, 200, 'hinge', 0.40, 'sqrt', 0.60),
        'STRAWBERRY': (120, 100, 'sqrt', 0.70, 'linear', 1.60), 'MELON': (250, 300, 'log', 0.20, 'sq', 3.60), 'EGG': (50, 332, 'linear', 0.40, 'log', 0.20),
        'MILK': (160, 122, 'sqrt', 0.60, 'linear', 1.60), 'WOOL': (200, 105, 'log', 0.20, 'sq', 3.20), 'FERTILIZER': (100, 200, 'linear', 0.40, 'linear', 0.40)}
def _shape(f, x, T):
    x = max(0.0, x)
    return x if f == 'linear' else (x * x if f == 'sq' else (math.sqrt(x) if f == 'sqrt' else (math.log(1.0 + x) if f == 'log' else max(0.0, x))))
def _price(item, inv):
    base, T, bf, bt, af, at = _MKT[item]
    v = base - at * base / _shape(af, T, T) * _shape(af, inv - 10000, T) if inv >= 10000 else base + bt * base / _shape(bf, T, T) * _shape(bf, 10000 - inv, T)
    return max(1.0, v)
def _cap(item, inv0, want):
    if THROTTLE <= 0 or item not in _SHALLOW: return want
    lim = _price(item, inv0) * (1.0 - THROTTLE); lo, hi = 0, want
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if _price(item, inv0 + mid - 1) >= lim: lo = mid
        else: hi = mid - 1
    return max(1, lo) if want > 0 else 0


_CAPPROD = {'WOOL': 'S', 'MILK': 'C', 'EGG': 'G', 'STRAWBERRY': 'B'}
def _rival_heavy(obs):
    # 按品类抢跑: 对手在某品的产能 >= 我方 x RIVAL_K 时开闸(默认关)
    if RIVAL_K <= 0: return False
    try:
        farms = obs.get('farms') or []
        if len(farms) < 2: return False
        me = int(obs.get('player', 0)); op = 1 - me
        def cap(f):
            c = {'S': 0, 'C': 0, 'G': 0, 'B': 0}
            for row in f.get('tiles') or []:
                for t in row:
                    if isinstance(t, dict):
                        if t.get('animal'): c[t['animal'][0]] += 1
                        elif t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY': c['B'] += 1
            return c
        a = cap(farms[me]); b = cap(farms[op])
        for k in ('S', 'C', 'B'):
            if b[k] >= max(1, a[k]) * RIVAL_K: return True
        return False
    except Exception:
        return False

def _mirror_ok(obs):
    # 相似度闸门: 只在对手可见农场形态与我方接近时启用补卖(同族镜像); 阈值 SIM_D, 0 = 不设闸
    if SIM_D <= 0: return True
    try:
        farms = obs.get('farms') or []
        if len(farms) < 2: return True
        me = int(obs.get('player', 0)); op = 1 - me
        def prof(f):
            c = {'C': 0, 'S': 0, 'G': 0, 'P': 0, 'W': 0, 'B': 0, 'M': 0, 'T': 0, 'E': 0}
            for row in f.get('tiles') or []:
                for t in row:
                    if isinstance(t, dict):
                        if t.get('animal'): c[t['animal'][0]] += 1
                        elif t.get('kind') == 'PLANT':
                            cr = t.get('crop', '')
                            c['W' if cr == 'WHEAT' else ('B' if cr == 'STRAWBERRY' else ('M' if cr == 'MELON' else 'T'))] += 1
                        elif t.get('kind') in ('PASTURE', 'COOP'): c['P'] += 1
                    elif t is None: c['E'] += 1
            c['H'] = len(f.get('hands') or [])
            return c
        a = prof(farms[me]); b = prof(farms[op])
        d = sum(abs(a[k] - b[k]) for k in a)
        return d <= SIM_D
    except Exception:
        return True

def _wrapped(obs, configuration=None):
    act = _BASE(obs, configuration)
    try:
        mk = list(act.get('market') or []); step = int(obs.get('step', 0)); day = step // 24
        priv = obs.get('private') or {}; shed = dict(priv.get('shed') or {})
        inv = dict(((obs.get('market') or {}).get('inventory') or {}))
        if not inv: inv = {k: 10000 for k in _PROD}
        out = []; sold = {}
        for od in mk:
            if isinstance(od, (list, tuple)) and len(od) >= 3 and str(od[0]).upper() == 'SELL' and od[1] in _MKT:
                out.append(list(od)); sold[od[1]] = sold.get(od[1], 0) + int(od[2])
            else: out.append(list(od) if isinstance(od, (list, tuple)) else od)
        if ENDSELL and day >= int(ENDDAY):
            have = {k: int(v) for k, v in shed.items() if k in _PROD and int(v) > 0}
            for it in sorted(have, key=lambda k: -_price(k, 10000)):
                if len(out) >= 10: break
                if it not in sold: out.append(['SELL', it, 999]); sold[it] = have[it]
        elif ENDSELL and step >= 717:
            have = {k: int(v) for k, v in shed.items() if k in _PROD and int(v) > 0}
            for it, v in sorted(have.items(), key=lambda kv: -_price(kv[0], 10000)):
                if len(out) >= 10: break
                if it not in sold: out.append(['SELL', it, v]); sold[it] = v
        elif TOPUP and day >= 2 and (_mirror_ok(obs) or _rival_heavy(obs)):
            have = {k: int(v) for k, v in shed.items() if k in ('MILK', 'WOOL', 'EGG', 'STRAWBERRY', 'MELON', 'TOMATO', 'CARROT') and int(v) > 0}
            for it, v in sorted(have.items(), key=lambda kv: -_price(kv[0], 10000) * kv[1]):
                if len(out) >= 10: break
                left = v - sold.get(it, 0)
                if left > 0:
                    if FLOOR_PX > 0 and _price(it, float(inv.get(it, 10000)) + sold.get(it, 0)) < FLOOR_PX and day < 28: continue
                    q = _cap(it, float(inv.get(it, 10000)) + sold.get(it, 0), left)
                    if MAX_Q > 0 and day < 28: q = min(q, int(MAX_Q))
                    if q > 0: out.append(['SELL', it, q]); sold[it] = sold.get(it, 0) + q
        act['market'] = out[:10]
    except Exception:
        pass
    return act

def wrap(base_agent):
    global _BASE
    _BASE = base_agent
    return _wrapped
