import importlib.util, os, sys
_d = os.path.dirname(os.path.abspath(__file__))
def _load(n):
    s = importlib.util.spec_from_file_location(n + "_m", os.path.join(_d, n + ".py")); m = importlib.util.module_from_spec(s); sys.modules[n + "_m"] = m; s.loader.exec_module(m); return m
_L = _load("v_layer"); _B = _load("v_pk58")
agent = _L.wrap(_B.agent)
