# -*- coding: utf-8 -*-
# 0925: kagsim_tel(D 盘带计数器副本)与原 kagsim 对拍 —— 两条录带对放, 逐日记录双方钱;每个引擎单独一个进程(pybind 同名模块不能同进程共存)
#   用法: python kagsim_tel_parity.py <engine_dir> <out.json>
import sys, json, glob
sys.path.insert(0, sys.argv[1]); import kagsim
fs = sorted(glob.glob('/mnt/d/kaggle/data/analysis/gate_v57_g924_h20/*.json'))
res = []
for j in range(4):
    ra, rb = json.load(open(fs[2 * j])), json.load(open(fs[2 * j + 1]))
    kagsim.set_shop_schedule(ra['shops']); g = kagsim.Game(ra['seed']); traj = []
    for t in range(719):
        g.step(ra['tape'][t], rb['tape'][t])
        if t % 24 == 23 or t == 718:
            o = g.observe(0)['farms']; traj.append([o[0]['money'], o[1]['money'], sum(o[0].get('shed', {}).values()) if isinstance(o[0].get('shed'), dict) else 0])
    kagsim.set_shop_schedule([])
    tel = g.telemetry(0)
    res.append({'seed': ra['seed'], 'traj': traj, 'tel': {k: (dict(v) if hasattr(v, 'items') else v) for k, v in tel.items()}})
json.dump(res, open(sys.argv[2], 'w'))
print(sys.argv[1], 'done, final', [r['traj'][-1][:2] for r in res])
