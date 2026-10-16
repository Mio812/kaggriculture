import importlib.util, os, sys
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'joce_pkg', 'main.py')
_s = importlib.util.spec_from_file_location('joce_m', _p); _m = importlib.util.module_from_spec(_s); sys.modules['joce_m'] = _m; _s.loader.exec_module(_m)
def agent(obs, configuration=None):
    # upstream agent() only takes observation (no configuration arg) -- arity shim,
    # same pattern already used by dev/v_ik.py in this arena.
    try: return _m.agent(obs, configuration)
    except TypeError: return _m.agent(obs)
