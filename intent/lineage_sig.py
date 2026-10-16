# -*- coding: utf-8 -*-
# 0927 USER「其他血脉的模型呢, 我们不要遗漏」:本地全部公开 agent 按开局签名分族(第 0-11 步市场单 + 第 144 步起 2 步单位动作),
#   与验收面板已有对手对照, 每族取最新文件当代表。用法: python intent/lineage_sig.py
import os, sys, glob, json, hashlib, importlib.util, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
DEV = '/home/mio/kaggriculture/dev'
def sig(fn):
    import kagsim
    try:
        s = importlib.util.spec_from_file_location('a_' + os.path.basename(fn)[:-3], fn); A = importlib.util.module_from_spec(s); s.loader.exec_module(A)
        s = importlib.util.spec_from_file_location('b_' + os.path.basename(fn)[:-3], DEV + '/ext_tetsutani_dpts_0925old.py'); B = importlib.util.module_from_spec(s); s.loader.exec_module(B)
        kagsim.set_shop_schedule(['PIZZA_SHOP', 'FARMERS_MARKET', 'BAKERY', 'YARN_STORE', 'PET_CAFE', 'BRUNCH_SPOT', 'SMOOTHIE_SHOP', 'BAKERY']); g = kagsim.Game(4000001)
        mk = []; money = []
        for t in range(146):
            o0 = g.observe(0); o0['step'] = t; o1 = g.observe(1); o1['step'] = t
            a = A.agent(o0, None); b = B.agent(o1, None)
            if t < 12: mk.append(a.get('market') or [])
            if t in (23, 47, 143): money.append(o0['farms'][0]['money'])
            g.step(a, b)
        return fn, hashlib.md5(json.dumps(mk).encode()).hexdigest()[:8], money, json.dumps(mk[0])[:90]
    except Exception as e:
        return fn, 'ERR', [], str(e)[:80]
if __name__ == '__main__':
    fs = sorted(f for f in glob.glob(DEV + '/ext_*.py') if '_hid_' not in f)
    with mp.Pool(6, maxtasksperchild=1) as pool: R = pool.map(sig, fs, chunksize=1)
    groups = {}
    for fn, h, money, s0 in R: groups.setdefault(h, []).append((os.path.getmtime(fn), os.path.basename(fn), money, s0))
    for h, L in sorted(groups.items(), key=lambda kv: -max(x[0] for x in kv[1])):
        L.sort(reverse=True)
        print('族 %s(%d 个)d0/d1/d6 钱 %s | 第 0 步单 %s' % (h, len(L), L[0][2], L[0][3]))
        print('     ', ' '.join(x[1].replace('ext_', '')[:40] for x in L))
