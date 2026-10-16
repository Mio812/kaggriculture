# -*- coding: utf-8 -*-
"""造 plan_schema.md 里引用的最小示例计划(能跑, 不是候选)。"""
import datetime, json, os

LAB = '/mnt/d/kaggle/kaggriculture/mpc_lab'
days = []
for d in range(30):
    sell = {
        'STRAWBERRY': [[17, 17, 40]],          # 每天 h17 卖 40 莓(不够就卖多少算多少)
        'MILK': [[23, 23, 'all']],             # 奶蛋毛 h23 清仓
        'EGG': [[23, 23, 'all']],
        'WOOL': [[23, 23, 'all']],
        'MELON': [[12, 20, 12]],               # 瓜 h12-20 摊 12 件(mode=1 时每小时 1-2 件)
        'TOMATO': [[23, 23, 'all']],
        'FERTILIZER': [[23, 23, 'all']],       # 仍受 fert_keep 截断
        'WHEAT': [],                           # 口粮麦一律不卖
    }
    days.append({'day': d, 'sell': sell,
                 'plant': {'STRAWBERRY': 24, 'MELON': 12, 'WHEAT': 6},
                 'herd': {'COW': 6, 'SHEEP': 4, 'GOOSE': 0}, 'hands': 9,
                 'buy': {'WHEAT': 12}, 'land': ('NE' if d == 5 else None)})
p = {'schema': 'mpc_plan_v1',
     'meta': {'source': 'handwritten example', 'granularity': 'day',
              'note': 'plan_schema.md 的示例; 只演示格式, 不是候选',
              'generated': datetime.datetime.now().isoformat(timespec='seconds')},
     'days': days}
f = os.path.join(LAB, 'plans', 'example_minimal.json')
json.dump(p, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('wrote', f)
