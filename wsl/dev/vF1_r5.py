# F1 真身代理: yhay81/three-day-shop-router(hybrid_shopforge_3day_frontier_state_router_r5)本地编译版; 农场+市场动作来自录制路线, 72 步预算守卫, step 360 按首店/市场肥库存/对手种植数切路线
import importlib.util, os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f1r5', 'main.py')
_spec = importlib.util.spec_from_file_location('f1r5_main', _p); _m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
def agent(obs, configuration=None):
    return _m.agent(obs, configuration)
