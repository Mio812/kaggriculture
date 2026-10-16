# 公开件本地代理: indarkarhana Shape-the-Shop TOP10(e776 规则网络 + 路线归档)
import importlib.util, os, sys
_d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ik'); sys.path.insert(0, _d)
_spec = importlib.util.spec_from_file_location('ik_main', os.path.join(_d, 'main.py')); _m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
_fn = getattr(_m, 'agent', None) or getattr(_m, 'kaggriculture_e776_agent', None)
def agent(obs, configuration=None):
    try: return _fn(obs, configuration)
    except TypeError: return _fn(obs)
