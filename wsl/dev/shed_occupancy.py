# 仓容探针: 逐日 仓内件数峰值 / h23 手上待入库件数 / 溢出丢弃估计(引擎 shedCapacity=100, 溢出丢弃 [引擎L _drop_inventories_to_shed])
# 用法: python shed_occupancy.py vN8c.py 300001 [opp=pass]
import sys
from kaggle_environments import make

path = sys.argv[1] if len(sys.argv) > 1 else 'vN8c.py'
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 300001
opp = sys.argv[3] if len(sys.argv) > 3 else 'pass'
env = make('kaggriculture', configuration={'seed': seed})
env.run([path, opp])
print('== %s seed%d vs %s (final %.0f) ==' % (path, seed, opp, env.state[0]['reward'] or 0))
print('day shedmax  h23shed h23hands  overflow  (shed items by kind at h23)')
tot_over = 0
for d in range(30):
    smax = 0; s23 = h23 = 0; kinds = {}
    for h in range(24):
        si = d * 24 + h
        if si >= len(env.steps): break
        priv = env.steps[si][0]['observation']['private']
        shed = priv.get('shed') or {}
        s = sum(shed.values()); smax = max(smax, s)
        if h == 23:
            s23 = s; kinds = {k: v for k, v in shed.items() if v}
            h23 = sum(sum(iv.values()) for iv in (priv.get('inventories') or []))
    over = max(0, s23 + h23 - 100); tot_over += over
    print('%3d %7d %8d %8d %9d  %s' % (d, smax, s23, h23, over, kinds))
print('估计溢出丢弃合计: %d 件' % tot_over)
