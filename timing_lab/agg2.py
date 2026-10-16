import json, statistics as st, os
BASE = '/mnt/d/kaggle/kaggriculture/timing_lab'
K = {'parent': '{}', 'V1': '{"hold_sell": "STRAWBERRY:17,TOMATO:21,EGG:21"}',
     'V2': '{"hold_sell": "TOMATO:21,EGG:21"}', 'V3': '{"hold_sell": "STRAWBERRY:17"}',
     'V1m0': '{"hold_drop_mode": 0, "hold_sell": "STRAWBERRY:17,TOMATO:21,EGG:21"}',
     'V1k4': '{"hold_k": 4.0, "hold_sell": "STRAWBERRY:17,TOMATO:21,EGG:21"}'}
for mode in ('R1A', 'R1B'):
    R = json.load(open(os.path.join(BASE, 'out_%s.json' % mode)))
    print('== %s 物流账 (每局) ==' % mode)
    print('%-6s %8s %8s %8s %8s %8s %8s %9s %9s' % ('arm', '走步', 'DROP', 'PLACE', '送仓合计', 'PASS', '动作数', '仓夜丢弃', '卖单落空'))
    for a, k in K.items():
        if k not in R: continue
        r = list(R[k].values())
        print('%-6s %8.0f %8.1f %8.1f %8.1f %8.0f %8.0f %9.1f %9.1f' % (
            a, st.mean(x['moves'] for x in r), st.mean(x['drops'] for x in r), st.mean(x['places'] for x in r),
            st.mean(x['drops'] + x['places'] for x in r), st.mean(x['passes'] for x in r), st.mean(x['acts'] for x in r),
            st.mean(x['shed_disc'] for x in r), st.mean(x['sell_dead'] for x in r)))
    print()
