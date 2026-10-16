import importlib.util, os, sys
_d = os.path.dirname(os.path.abspath(__file__))
def _load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
os.environ['R5X_SIMD'] = '0'
os.environ['R5X_FLOORPX'] = '20'
os.environ['R5X_MAXQ'] = '12'
_L = _load('v_layer_op_f20q12', os.path.join(_d, 'v_layer.py')); _B = _load('f1r5_op_f20q12', os.path.join(_d, 'f1r5', 'main.py'))
agent = _L.wrap(_B.agent)
