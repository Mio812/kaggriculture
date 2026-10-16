# 八路线版 + 外科式麦买单保护: 只在「麦价高于基准」时缩减 BUY_PRODUCT WHEAT 的量, 其它订单一行不碰
import importlib.util, os, sys
_d = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('sdw_m', os.path.join(_d, 'sixday_src', 'main_uniq.py'))
_m = importlib.util.module_from_spec(_s); sys.modules['sdw_m'] = _m; _s.loader.exec_module(_m)
PX_REF = float(os.environ.get('SDW_PXREF', '27'))     # 麦基准价(引擎 base 25, 开局微涨)
STEP_MAX = int(os.environ.get('SDW_STEP', '2'))       # 只保护开局这几步
MODE = int(os.environ.get('SDW_MODE', '1'))           # 1 = 按等额预算缩量; 2 = 价高于阈值就砍到 keep_frac
KEEP = float(os.environ.get('SDW_KEEP', '0.6'))
def agent(obs, configuration=None):
    act = _m.agent(obs, configuration)
    try:
        step = int(obs.get('step', 0))
        if step <= STEP_MAX:
            px = float(((obs.get('market') or {}).get('prices') or {}).get('WHEAT', PX_REF))
            if px > PX_REF:
                out = []
                for od in (act.get('market') or []):
                    if str(od[0]).upper() == 'BUY_PRODUCT' and od[1] == 'WHEAT' and len(od) >= 3:
                        n = int(od[2])
                        q = int(n * PX_REF / px) if MODE == 1 else int(n * KEEP)
                        if q > 0: out.append(['BUY_PRODUCT', 'WHEAT', q])
                    else: out.append(list(od) if isinstance(od, (list, tuple)) else od)
                act['market'] = out
    except Exception:
        pass
    return act
