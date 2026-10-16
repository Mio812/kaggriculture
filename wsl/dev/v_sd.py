import importlib.util, os, sys
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sixday_src', 'main_uniq.py')
_s = importlib.util.spec_from_file_location('sixday_uniq_m', _p); _m = importlib.util.module_from_spec(_s); sys.modules['sixday_uniq_m'] = _m; _s.loader.exec_module(_m)
def agent(obs, configuration=None): return _m.agent(obs, configuration)
