# -*- coding: utf-8 -*-
# 0926 细节审计: 同底盘自镜像局里, 对手(裸 tetsutani)在 216/288/360 的农场键是否等于「它的原生路线」在路由表里记录的同步键?
#   等于 ⇒ 再选时可以用原生路线当精确对手模型(现役: 我方表路线 ×3, 不含原生路线)。重放 knife_selfm_h26 的双方真实动作(kagsim, 无 agent)。
import sys, os, json, glob, importlib.util, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
D = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/kaggle/data/analysis/knife_selfm_h26'
spec = importlib.util.spec_from_file_location('m', '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h28_tet.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m._hybrid_load(); ns = m._HY['ns']; keys = m._R.get('state_keys') or {}; idmap = m._R.get('v43_idmap') or {}
def native_oid(shops):
    s2 = tuple(shops[:2]); use_new = s2.count('YARN_STORE') <= 0
    vid = ns['_R108_SHOP_ROUTES'].get(s2, 100) if use_new else ns['_R110_OLD_SHOPS'].get(s2, 0)
    vid = ns['_V92_TABLE'].get(s2, vid)
    return vid if vid < 13 else int(idmap.get(str(vid), -1)), vid
hit = collections.Counter(); tot = collections.Counter(); anykey = collections.Counter(); ex = []
for f in sorted(glob.glob(os.path.join(D, 'knife_*.json'))):
    r = json.load(open(f)); A = r['acts']; acts = [A['0'], A['1']] if isinstance(A, dict) else A; op = r['opp_seat']
    oid, vid = native_oid(r['shops'])
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed'])
    for t in range(361):
        if t in (144, 216, 288, 360):
            o = g.observe(op); o['player'] = op; k = m._j1_key(o)
            tot[t] += 1; want = (keys.get(str(oid)) or {}).get(str(t))
            hit[t] += int(want == k)
            anykey[t] += int(any((kk or {}).get(str(t)) == k for kk in keys.values()))
            if t == 216 and len(ex) < 3: ex.append((r['idx'], oid, vid, want, k))
        if t < 360: g.step(acts[0][t], acts[1][t])
    kagsim.set_shop_schedule([])
print('对手键 == 原生路线记录键:', {t: '%d/%d' % (hit[t], tot[t]) for t in sorted(tot)})
print('对手键 == 任一路线/语料键:', {t: '%d/%d' % (anykey[t], tot[t]) for t in sorted(tot)})
print('样例(216):', ex)
