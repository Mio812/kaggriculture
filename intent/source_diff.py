# -*- coding: utf-8 -*-
# 「读了但是没记住」的机械解法: 不靠我复述, 直接 diff 引擎 vs agent。
#   ① 引擎支持的动作 vs agent 真的发出过的动作
#   ② 观测里有的字段 vs agent 真的读过的字段
#   ③ agent 内部硬编码的常数表 vs 引擎权威值
import re, io, os, sys, json, glob, collections
import importlib.util as ilu
ENG = None
for p in ('/mnt/d/kaggle/kaggriculture/kaggriculture.py', '/home/mio/kaggriculture/kaggriculture.py'):
    if os.path.exists(p): ENG = p; break
E = io.open(ENG, encoding='utf-8').read()
A = io.open('/home/mio/kaggriculture/dev/vN22c.py', encoding='utf-8').read()
sp = ilu.spec_from_file_location('K', ENG); K = ilu.module_from_spec(sp); sp.loader.exec_module(K)

print('=' * 92)
print('① 引擎支持的动作 vs agent 代码里出现的动作')
print('=' * 92)
# 从引擎里抓所有被比较的动作字符串
eng_ops = set(re.findall(r"op\s*==\s*'([A-Z_]+)'", E)) | set(re.findall(r"kind\s*==\s*'([A-Z_]+)'", E))
eng_ops |= set(re.findall(r"'(NORTH|SOUTH|EAST|WEST|PASS|PICKUP|DROP|PLACE|PLANT|WATER|HARVEST|FERTILIZE|DIG|BUILD_COOP|BUILD_PASTURE|FEED|COLLECT_FERTILIZER|CARE)'", E))
mkt_ops = set(re.findall(r"'(BUY_SEED|BUY_ANIMAL|BUY_PRODUCT|SELL|HIRE|BUY_LAND)'", E))
for tag, ops in (('单位动作', sorted(o for o in eng_ops if o in
                  {'NORTH','SOUTH','EAST','WEST','PASS','PICKUP','DROP','PLACE','PLANT','WATER','HARVEST','FERTILIZE','DIG','BUILD_COOP','BUILD_PASTURE','FEED','COLLECT_FERTILIZER','CARE'})),
                 ('市场动作', sorted(mkt_ops))):
    print('  %s:' % tag)
    for o in ops:
        used = ("'%s'" % o) in A
        print('    %-22s %s' % (o, '已用' if used else '⛔ agent 里根本没有'))

print()
print('=' * 92)
print('② 观测字段 vs agent 读过的字段')
print('=' * 92)
FIELDS = {
 'obs 顶层': ['player', 'day', 'hour', 'step', 'farms', 'market', 'town', 'private'],
 'farm': ['money', 'tiles', 'farmer', 'hands', 'unlocked_quadrants', 'hires_today'],
 'private': ['shed', 'seeds', 'inventories'],
 'plant tile': ['kind', 'crop', 'planted_day', 'watered_today', 'consecutive_unwatered',
                'yield_units', 'max_lifespan_step', 'fertilized_until_day'],
 'animal tile': ['animal', 'placed_day', 'fed_today', 'consecutive_unfed', 'cared_today',
                 'fertilizer_available', 'pending_care_bonus'],
 'market/town': ['inventory', 'prices', 'unlocked_shops'],
}
for grp, fs in FIELDS.items():
    print('  %s:' % grp)
    for f in fs:
        n = A.count("'%s'" % f) + A.count('"%s"' % f)
        print('    %-24s %s' % (f, ('读了 %d 处' % n) if n else '⛔ 一次都没读'))

print()
print('=' * 92)
print('③ agent 硬编码常数 vs 引擎权威值')
print('=' * 92)
# _MKT: (base, T, below_func, below_target, above_func, above_target)
m = re.search(r"_MKT\s*=\s*\{(.*?)\n\}", A, re.S) or re.search(r"_MKT\s*=\s*\{(.*?)\}\n", A, re.S)
agent_mkt = {}
for it, tup in re.findall(r"'([A-Z_]+)':\s*\(([^)]*)\)", m.group(1) if m else ''):
    parts = [x.strip().strip("'") for x in tup.split(',')]
    agent_mkt[it] = parts
MP = getattr(K, 'MARKET_PARAMS', {})
bad = 0
for it, v in sorted(MP.items()):
    a_ = agent_mkt.get(it)
    if not a_:
        print('  %-12s ⛔ agent 表里缺这一项' % it); bad += 1; continue
    eng = [str(v.get('base')), str(v.get('T')), str(v.get('below_func')), str(v.get('below_target')),
           str(v.get('above_func')), str(v.get('above_target'))]

    diff = []
    for i, (x, y) in enumerate(zip(a_, eng)):
        try:
            same = abs(float(x) - float(y)) < 1e-9
        except ValueError:
            same = (x == y)
        if not same: diff.append('%s:%s≠%s' % (['base','T','bf','bt','af','at'][i], x, y))
    print('  %-12s %s' % (it, '一致' if not diff else '⛔ ' + ' '.join(diff)))
    if diff: bad += 1
print('  => %d/%d 项不一致' % (bad, len(MP)))

print()
print('=' * 92)
print('④ 引擎里的顶层常数 —— agent 有没有对应物')
print('=' * 92)
for nm in sorted(d for d in dir(K) if d.isupper() and not d.startswith('_')):
    v = getattr(K, nm)
    if callable(v): continue
    sv = repr(v)
    print('  %-26s %-46s %s' % (nm, sv[:46], '(agent 提到)' if nm in A else '⛔ agent 未提'))
