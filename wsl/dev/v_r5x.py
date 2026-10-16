# r5 + 我方市场层(0904): 只改 market 列表, 不动 farmer/hands. 三条(可开关):
#  A) 出货限幅: 浅市场品类每笔跌幅 <= THROTTLE(d28 前), 超出部分留到下一步
#  B) 补卖: 仓里 r5 没挂单的成品, 在不超过限幅的前提下补挂(不超过 10 单上限)
#  C) 第 718 步兜底清仓(719 不执行)
import importlib.util, os, math
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f1r5', 'main.py')
_spec = importlib.util.spec_from_file_location('f1r5x_main', _p); _m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
THROTTLE = float(os.environ.get('R5X_THROTTLE', '0.15')); TOPUP = int(os.environ.get('R5X_TOPUP', '1')); ENDSELL = int(os.environ.get('R5X_ENDSELL', '1'))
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
def agent(obs, configuration=None):
    act = _m.agent(obs, configuration)
    try:
        mk = list(act.get('market') or []); step = int(obs.get('step', 0)); day = step // 24
        priv = obs.get('private') or {}; shed = dict(priv.get('shed') or {})
        inv = dict(((obs.get('market') or {}).get('inventory') or {}))
        if not inv: inv = {k: 10000 for k in _PROD}
        out = []; sold = {}
        for od in mk:
            if isinstance(od, (list, tuple)) and len(od) >= 3 and str(od[0]).upper() == 'SELL' and od[1] in _MKT and day < 28:
                q = _cap(od[1], float(inv.get(od[1], 10000)) + sold.get(od[1], 0), int(od[2]))
                if q > 0: out.append([od[0], od[1], q]); sold[od[1]] = sold.get(od[1], 0) + q
            else: out.append(list(od) if isinstance(od, (list, tuple)) else od)
        if ENDSELL and step >= 717:
            have = {k: int(v) for k, v in shed.items() if k in _PROD and int(v) > 0}
            for it, v in sorted(have.items(), key=lambda kv: -_price(kv[0], 10000)):
                if len(out) >= 10: break
                if it not in sold: out.append(['SELL', it, v]); sold[it] = v
        elif TOPUP and day >= 2:
            have = {k: int(v) for k, v in shed.items() if k in ('MILK', 'WOOL', 'EGG', 'STRAWBERRY', 'MELON', 'TOMATO', 'CARROT') and int(v) > 0}
            for it, v in sorted(have.items(), key=lambda kv: -_price(kv[0], 10000) * kv[1]):
                if len(out) >= 10: break
                left = v - sold.get(it, 0)
                if left > 0:
                    q = _cap(it, float(inv.get(it, 10000)) + sold.get(it, 0), left)
                    if q > 0: out.append(['SELL', it, q]); sold[it] = sold.get(it, 0) + q
        act['market'] = out[:10]
    except Exception:
        pass
    return act
