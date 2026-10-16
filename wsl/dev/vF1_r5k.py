# F1 真身代理(Kaggle 云端编译的 agent.so, USER 提供 D:\download\agent.so)
import importlib.util, os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f1r5_kaggle', 'main.py')
_spec = importlib.util.spec_from_file_location('f1r5k_main', _p); _m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
def agent(obs, configuration=None):
    return _m.agent(obs, configuration)
