import os, sys, importlib.util
_d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ecobot')
_spec = importlib.util.spec_from_file_location('ecobot_main', os.path.join(_d, 'main.py'))
_m = importlib.util.module_from_spec(_spec); sys.modules['ecobot_main'] = _m; _spec.loader.exec_module(_m)
agent = _m.agent
