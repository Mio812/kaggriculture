# -*- coding: utf-8 -*-
# 0927 USER「细节上深究一下是不是虚假的数据」:用官方 kaggle_environments 引擎(非 kagsim)跑 h50 vs 裸 Step1009, 两个席位,
#   记第 23 步双方现金、第 49 步双方牛数、终局钱。用法: python intent/official_engine_check.py <我方包> <对手> <seed> <我方席位>
import sys, json
from kaggle_environments import make
OUR, OPP, SEED, ME = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
env = make('kaggriculture', configuration={'seed': SEED})
agents = [OUR, OPP] if ME == 0 else [OPP, OUR]
env.run(agents)
op = 1 - ME
def cows(t, s):
    ob = env.steps[t][0]['observation']
    return sum(1 for row in ob['farms'][s]['tiles'] for x in row if isinstance(x, dict) and x.get('animal') == 'COW')
def money(t, s): return env.steps[t][0]['observation']['farms'][s]['money']
st = [env.steps[-1][s]['status'] for s in (0, 1)]
print('官方引擎 seed %d 我方席 %d | 状态 %s | 第 23 步现金 我 %s 对手 %s | 第 49 步牛 我 %d 对手 %d | 终局 我 %s 对手 %s | 步数 %d' % (
    SEED, ME, st, money(23, ME), money(23, op), cows(49, ME), cows(49, op), env.steps[-1][ME]['reward'], env.steps[-1][op]['reward'], len(env.steps)))
