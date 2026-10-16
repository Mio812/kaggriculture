# -*- coding: utf-8 -*-
# 0927 对手 vs 候选底盘逐步差异:喂对手真实观测, 列出前 N 个动作不一致步(对手实际 vs 底盘会做的), 看它改了什么。
#   用法: python intent/diff_vs_chassis.py <sub> <ep> <底盘.py> [N=20]
import os, sys, json, importlib.util
sub, ep, ch = sys.argv[1], sys.argv[2], sys.argv[3]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 20
J = json.load(open('/mnt/d/kaggle/data/ladder_%s/%s.json' % (sub, ep))); ST = J['steps']
r = {str(x['ep']): x for x in json.load(open('/mnt/d/kaggle/data/ladder_%s/rows.json' % sub))}[ep]
rw = [ST[-1][s].get('reward') for s in (0, 1)]; me = 0 if abs((rw[0] or 0) - r['my_reward']) < 1 else 1; seat = 1 - me
spec = importlib.util.spec_from_file_location('ch', ch); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def norm(a):
    a = a or PASS
    return ([str(x) for x in (a.get('farmer') or ['PASS'])], [[str(y) for y in h] for h in (a.get('hands') or [])], [[str(y) for y in o] for o in (a.get('market') or []) if o])
k = 0
for t in range(719):
    o = json.loads(json.dumps(ST[t][seat]['observation'] if 'farms' in ST[t][seat]['observation'] else ST[t][0]['observation'])); o['step'] = t; o['player'] = seat
    o['private'] = ST[t][seat]['observation'].get('private') or o.get('private')
    try: p = norm(m.agent(o, None))
    except Exception as e: p = norm(None)
    a = norm(ST[t + 1][seat].get('action') if t + 1 < len(ST) else None)
    if p != a:
        k += 1
        du = [(i, x, y) for i, (x, y) in enumerate(zip([p[0]] + p[1], [a[0]] + a[1])) if x != y]
        print('步 %3d (d%d h%d) 钱 %s' % (t, t // 24, t % 24, o['farms'][seat]['money']))
        if du: print('      单位差异(单位, 底盘, 实际):', du[:4])
        if p[2] != a[2]: print('      市场 底盘:', p[2], '\n      市场 实际:', a[2])
        if k >= N: break
