# -*- coding: utf-8 -*-
# 意识①(0914):从我方可见的市场库存变化, 逐步反推对手的净供给(卖−买), 与回放里对手的真实成交对账。
#   方法(精确版):在 kglite 里用 step t 的我方观测 set_state, 只放我方动作、对手 PASS ⇒ 得到「对手不动时」的库存 inv_solo[t+1];
#   对手净供给 = inv_obs[t+1] − inv_solo[t+1](排水/我方成交/$1 规则都已在引擎里处理;残余误差 = 锁步配对下 $1 边界)。
#   用法: python intent/opp_supply_infer.py <replay.json>...
import os, sys, json, glob, array
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
PASS_REC = kglite.encode_tape([PASS], 1, C)


def infer(st, my):
    """返回 [(step, item, 推断对手净供给, 真实对手净供给)];真实 = 用对手观测同法重放我方 PASS 得到的对手贡献。"""
    op = 1 - my; out = []; L = kglite.Lite(1)
    for t in range(min(718, len(st) - 1)):
        o0 = dict(st[t][my]['observation']); o1 = st[t + 1][my]['observation']; o0.setdefault('step', t)
        a_me = kglite.encode_tape([(st[t + 1][my].get('action') or PASS)], 1, C)
        a_op = kglite.encode_tape([(st[t + 1][op].get('action') or PASS)], 1, C)
        # 我方单方重放
        L.set_flat(kglite.encode_state(o0, my, C, None), 0)
        L.step_rec(a_me, PASS_REC) if my == 0 else L.step_rec(PASS_REC, a_me)
        S = L.observe_flat(); inv_solo = {it: int(S[12 + i]) for i, it in enumerate(ITEMS)}
        # 对手单方重放(真值口径, 用对手的观测)
        o0o = dict(st[t][op]['observation']); o0o.setdefault('step', t)
        L.set_flat(kglite.encode_state(o0o, op, C, None), 0)
        L.step_rec(PASS_REC, a_op) if my == 0 else L.step_rec(a_op, PASS_REC)
        S2 = L.observe_flat(); inv_opsolo = {it: int(S2[12 + i]) for i, it in enumerate(ITEMS)}
        # 双方都不动的库存(只有排水)
        L.set_flat(kglite.encode_state(o0, my, C, None), 0); L.step_rec(PASS_REC, PASS_REC)
        S3 = L.observe_flat(); inv_none = {it: int(S3[12 + i]) for i, it in enumerate(ITEMS)}
        inv1 = o1['market']['inventory']
        for it in ITEMS:
            est = inv1[it] - inv_solo[it]
            true = inv_opsolo[it] - inv_none[it]
            out.append((t, it, est, true))
    return out


if __name__ == '__main__':
    files = []
    for a in sys.argv[1:]: files += sorted(glob.glob(a))
    for fn in files:
        j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']; my = 1 if 'Mio' in str(names[1]) else 0
        rows = infer(st, my); exact = sum(1 for r in rows if r[2] == r[3]); off1 = sum(1 for r in rows if abs(r[2] - r[3]) <= 1)
        tot_est = sum(r[2] for r in rows); tot_true = sum(r[3] for r in rows)
        bad = [r for r in rows if abs(r[2] - r[3]) > 1][:5]
        print('%s 席%d: 逐步逐品 %d 项, 精确 %d (%.1f%%), 误差≤1 %d (%.1f%%) | 整局对手净供给 推断 %d vs 真 %d | 大误差样例 %s' % (fn.split('/')[-1][:9], my, len(rows), exact, 100.0 * exact / len(rows), off1, 100.0 * off1 / len(rows), tot_est, tot_true, bad))
