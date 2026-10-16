# -*- coding: utf-8 -*-
"""造对照用的"傻"计划: 只改卖出时点, 不改组成。
  night2123_all : 8 个品类每天 h21-23 三小时各清一次仓("all")
  night21_all   : 只在 h21 清一次(与 LP 计划的 [21,21,*] 时点对齐, 但量不设上限)
用来把「LP 的时点效应」与「LP 的品类/数量组成效应」拆开。
"""
import datetime, json, os

LAB = '/mnt/d/kaggle/kaggriculture/mpc_lab'
ITEMS = ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO', 'FERTILIZER', 'WHEAT')


def build(name, windows, note):
    days = [{'day': d, 'sell': {it: [list(w) for w in windows] for it in ITEMS},
             'plant': {}, 'herd': {}, 'hands': 0, 'buy': {}, 'land': None} for d in range(30)]
    p = {'schema': 'mpc_plan_v1',
         'meta': {'source': 'synthetic', 'granularity': 'day', 'note': note,
                  'generated': datetime.datetime.now().isoformat(timespec='seconds')},
         'days': days}
    f = os.path.join(LAB, 'plans', '%s.json' % name)
    json.dump(p, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wrote', f)


build('night2123_all', [[21, 23, 'all']], '每天 h21/22/23 各清一次仓(全品类), 只动时点不动组成')
build('night21_all', [[21, 21, 'all']], '每天只在 h21 清一次仓(全品类), 与 LP 计划的时点对齐')
