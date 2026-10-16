import importlib.util, os, sys
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r5x_pkg', 'main.py')
_spec = importlib.util.spec_from_file_location('r5xpkg_main', _p); _m = importlib.util.module_from_spec(_spec); sys.modules['r5xpkg_main'] = _m; _spec.loader.exec_module(_m)
def agent(obs, configuration=None): return _m.agent(obs, configuration)
