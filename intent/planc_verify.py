# -*- coding: utf-8 -*-
# M1 闸:编译器对引擎的预测必须准。预测不准, 后面 CEM 搜出来的全是幻觉。
#
# 做法:单格实验。农夫一人, 严格按 crop_schedule() 的日程走:
#   每天早上农夫被引擎重置到 (4,4)(= 仓门格)
#   → 若当天要施肥, 先 PICKUP FERTILIZER
#   → 走到目标格, 逐小时执行当天的 ops
#   → 收获日走回仓门格 PLACE 入仓(仓可见, 才能计数)
# 比对 仓里的实际产量 vs 编译期预测。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
from planc import CROPS, CROP_NAMES, crop_schedule, HALF
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim

SHED = (HALF - 1, HALF - 1)          # (4,4) —— 引擎每天早上把农夫放这里, 且它是仓门格
TILE = (3, 3)                        # 环 1, NW 象限


def step_toward(cur, dst):
    (x, y), (tx, ty) = cur, dst
    if x > tx: return ['WEST'], (x - 1, y)
    if x < tx: return ['EAST'], (x + 1, y)
    if y > ty: return ['NORTH'], (x, y - 1)
    if y < ty: return ['SOUTH'], (x, y + 1)
    return None, cur


def run(crop, fertilized=True, trace=False):
    need, pred, dead = crop_schedule(crop, 0, fertilized)
    g = kagsim.Game(1000003)
    pos = SHED
    log = []
    for step in range(719):
        day, hour = step // 24, step % 24
        if hour == 0:
            pos = SHED                                   # 引擎每晚重置
        act = {'farmer': ['PASS'], 'hands': [], 'market': []}
        if step == 0:
            act['market'] = [['BUY_SEED', crop, 1], ['BUY_PRODUCT', 'FERTILIZER', 30]]
        ops = list(need.get(day, []))
        if day == 0:
            ops = ['PLANT'] + ops
        # 当天的小任务队列:先(可选)取肥, 再走到地里做完 ops, 收获日再回仓入库
        queue = []
        if fertilized and 'FERTILIZE' in ops:
            queue.append(('PICKUP', SHED))
        for o in ops:
            queue.append((o, TILE))
        if 'HARVEST' in ops:
            queue.append(('PLACE', SHED))
        # 按小时推进:不在目标格就走一步, 在了就做一个 op
        done = 0
        h = 0
        cur = pos
        for hh in range(hour + 1):
            pass
        # 重放当天已消耗的小时数 —— 用 per-day 计数器实现更简单, 改用状态机
        act = _tick(g, crop, queue, day, hour, pos, act, log if trace else None)
        pos = act.pop('_pos')
        g.step(act, {'farmer': ['PASS'], 'hands': [], 'market': []})
    o = g.observe(0)
    shed = (o.get('private') or {}).get('shed') or {}
    return pred, int(shed.get(crop, 0)), log


_STATE = {}


def _tick(g, crop, queue, day, hour, pos, act, log):
    """极简状态机:每天重置进度指针, 逐小时推进 queue。"""
    if hour == 0:
        _STATE['i'] = 0
    i = _STATE.get('i', 0)
    if i >= len(queue):
        act['_pos'] = pos
        return act
    op, dst = queue[i]
    mv, npos = step_toward(pos, dst)
    if mv is not None:
        act['farmer'] = mv
        act['_pos'] = npos
        return act
    m = {'PLANT': ['PLANT', crop], 'WATER': ['WATER'], 'WATER_KEEPALIVE': ['WATER'],
         'FERTILIZE': ['FERTILIZE'], 'HARVEST': ['HARVEST'],
         'PICKUP': ['PICKUP', 'FERTILIZER', 3], 'PLACE': ['PLACE', crop, 20]}
    act['farmer'] = m[op]
    _STATE['i'] = i + 1
    if log is not None:
        log.append('d%-2d h%-2d %s' % (day, hour, act['farmer']))
    act['_pos'] = pos
    return act


if __name__ == '__main__':
    print('=' * 74)
    print('M1 闸:编译期预测产量  vs  真引擎实测(单格, 农夫一人, 严格照日程)')
    print('=' * 74)
    for fert, lab in ((True, '施肥'), (False, '不施肥')):
        print()
        print('【%s】' % lab)
        print('%-12s %8s %8s %8s   %s' % ('作物', '预测', '实测', '差', '判定'))
        print('-' * 56)
        ok = n = 0
        for c in CROP_NAMES:
            pred, got, _ = run(c, fert)
            good = (got == pred)
            ok += good; n += 1
            print('%-12s %8d %8d %8d   %s' % (c, pred, got, got - pred, '✅' if good else '★不符'))
        print('  通过 %d/%d' % (ok, n))
