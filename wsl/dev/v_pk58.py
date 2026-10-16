# 公开件本地代理: pk58(见 SOURCES 0904)
import importlib.util, os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pk58', 'main.py')
_spec = importlib.util.spec_from_file_location('pk58_main', _p); _m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
_fn = getattr(_m, 'agent', None) or getattr(_m, 'kaggle_agent_v58', None)
def agent(obs, configuration=None):
    try: return _fn(obs, configuration)
    except TypeError: return _fn(obs)
