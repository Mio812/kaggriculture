# 录带对手: 按 obs['step'] 回放 TAPE_FILE(天梯真实对手的 719 步动作流; 开环、对手盲)。用它自己的 seed 当城, 录带内的开店购买才合法。
import os, json
_T = json.load(open(os.environ['TAPE_FILE']))['tape']
_PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def agent(obs, config=None):
    t = obs.get('step', 0)
    return _T[t] if 0 <= t < len(_T) else _PASS
