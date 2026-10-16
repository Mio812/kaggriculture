# 八路线版 + 次日雇工圈存(外科式): d0 期间, 若本步买单会把钱压到 RESERVE 以下, 按顺序削减买单数量(SELL 一行不动)
import importlib.util, os, sys
_d = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('sdr_m', os.path.join(_d, 'sixday_src', 'main_uniq.py'))
_m = importlib.util.module_from_spec(_s); sys.modules['sdr_m'] = _m; _s.loader.exec_module(_m)
RESERVE = float(os.environ.get('SDR_RESERVE', '150'))   # fib(1..10) 合计 143
LASTDAY = int(os.environ.get('SDR_LASTDAY', '0'))       # 只保护到第几天
_UNIT = {'COW': 400.0, 'SHEEP': 500.0, 'GOOSE': 300.0, 'WHEAT': 10.0, 'CARROT': 20.0, 'TOMATO': 50.0, 'STRAWBERRY': 100.0, 'MELON': 80.0}
def agent(obs, configuration=None):
    act = _m.agent(obs, configuration)
    try:
        day = int(obs.get('step', 0)) // 24
        if day <= LASTDAY:
            me = obs['farms'][int(obs.get('player', 0))]; money = float(me.get('money', 0))
            px = (obs.get('market') or {}).get('prices') or {}
            out = []; budget = money - RESERVE
            for od in (act.get('market') or []):
                k = str(od[0]).upper()
                if k == 'SELL' or k == 'HIRE':
                    out.append(list(od) if isinstance(od, (list, tuple)) else od); continue
                if k in ('BUY_PRODUCT', 'BUY_SEED', 'BUY_ANIMAL') and len(od) >= 3:
                    unit = float(px.get(od[1], 0)) or _UNIT.get(od[1], 25.0)
                    n = int(od[2]); q = int(max(0, min(n, budget // max(1.0, unit))))
                    if q > 0: out.append([od[0], od[1], q]); budget -= q * unit
                else:
                    out.append(list(od) if isinstance(od, (list, tuple)) else od)
            act['market'] = out
    except Exception:
        pass
    return act
