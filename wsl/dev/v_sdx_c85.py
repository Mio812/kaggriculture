# 八路线版 + 我方市场层(镜像闸门, 只增不改) + 开局买单按现金缩量(防「开局麦价被抢跑」连锁崩)
import importlib.util, os, sys
_d = os.path.dirname(os.path.abspath(__file__))
def _load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
os.environ.setdefault('R5X_SIMD', '4')
_L = _load('v_layer_sdx', os.path.join(_d, 'v_layer.py'))
_B = _load('sixday_sdx', os.path.join(_d, 'sixday_src', 'main_uniq.py'))
_inner = _L.wrap(_B.agent)
_CAP = float(os.environ.get('SDX_CASHCAP', '0.85'))   # 0 = 关; >0: 开局买单总额不超过 现金 × CAP
_PX = {'WHEAT': 25.0, 'FERTILIZER': 100.0, 'COW': 400.0, 'SHEEP': 500.0, 'GOOSE': 300.0}
def agent(obs, configuration=None):
    act = _inner(obs, configuration)
    try:
        if _CAP > 0 and int(obs.get('step', 0)) <= 1:
            money = float((obs.get('farms') or [{}])[int(obs.get('player', 0))].get('money', 0))
            px = (obs.get('market') or {}).get('prices') or {}
            budget = money * _CAP; out = []
            for od in (act.get('market') or []):
                k = str(od[0]).upper()
                if k in ('BUY_PRODUCT', 'BUY_SEED') and len(od) >= 3:
                    unit = float(px.get(od[1], _PX.get(od[1], 25.0))) or 25.0
                    q = int(min(int(od[2]), max(0, budget // unit)))
                    if q > 0: out.append([od[0], od[1], q]); budget -= q * unit
                else: out.append(list(od) if isinstance(od, (list, tuple)) else od)
            act['market'] = out
    except Exception:
        pass
    return act
