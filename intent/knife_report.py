# -*- coding: utf-8 -*-
# 0925 刀锋局解剖报告: 读 knife_anatomy.py 的逐局记录, 回答「刀锋局的钱差是在哪里输掉的」
#   ① 确定性核对(与闸门记录逐美元) ② 钱差分解: 逐品类收入差(再拆成 量效应 / 价效应) + 分类支出差 + 雇工费
#   ③ 刀锋负局 vs 刀锋胜局 的逐项对比(哪一项在负局里掉得最多) ④ 逐日钱差轨迹 ⑤ 无效动作 ⑥ 我方再选层(哪步换了带)
#   用法: python intent/knife_report.py <dir> [<dir> ...]   (可选 PAIR=<裸底盘目录> 做逐局配对: 判断层翻了哪些局)
import sys, os, json, glob, statistics as st
P = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
KNIFE = float(os.environ.get('KNIFE', '3000'))


def load_dir(d):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, 'knife_*.json'))):
        try: r = json.load(open(f))
        except Exception: continue
        out[(r['seed'], r['opp_seat'])] = r
    return out


def comp(r):
    """我方 − 对手 的钱差分解(终局遥测)。"""
    me, op = r['me'], r['opp_seat']; T = r['daily'][-1]['tel']; a, b = T[me], T[op]
    d = {}
    for it in P:
        ra, rb = a['sell_rev_by_item'].get(it, 0), b['sell_rev_by_item'].get(it, 0)
        qa, qb = a['sold_by_item'].get(it, 0), b['sold_by_item'].get(it, 0)
        pa = ra / qa if qa else 0.0; pb = rb / qb if qb else 0.0
        d['rev_' + it] = ra - rb
        pbar = pb if qb else pa
        d['qty_' + it] = (qa - qb) * pbar            # 量效应(按对手均价计)
        d['px_' + it] = qa * (pa - pb) if qa and qb else 0.0   # 价效应(同量下卖得贵/便宜)
        d['n_' + it] = qa - qb
    for k in ('spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid'):
        d[k] = -(a.get(k, 0) - b.get(k, 0))          # 支出少 = 正
    d['recon'] = sum(d['rev_' + it] for it in P) + sum(d[k] for k in ('spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid'))
    d['margin'] = r['margin_me']
    d['noop_me'] = sum(a['unit_noop'].values()); d['noop_op'] = sum(b['unit_noop'].values())
    d['dead_me'] = a.get('sell_dead_units', 0); d['dead_op'] = b.get('sell_dead_units', 0)
    d['disc_me'] = a.get('shed_discarded_units', 0); d['disc_op'] = b.get('shed_discarded_units', 0)
    return d


def mean(xs): return st.mean(xs) if xs else float('nan')


def report(d):
    R = load_dir(d); rs = list(R.values())
    print('\n==== %s: %d 局 ====' % (os.path.basename(d.rstrip('/')), len(rs)))
    mm = [r for r in rs if r.get('match') is False]
    print('确定性核对: 与闸门记录逐美元一致 %d / 不一致 %d / 无参照 %d' % (sum(1 for r in rs if r.get('match')), len(mm), sum(1 for r in rs if 'match' not in r)))
    C = {k: comp(r) for k, r in R.items()}
    bad = [k for k, c in C.items() if abs(c['recon'] - c['margin']) > 1.0]
    print('会计恒等(收入差 − 支出差 = 钱差)不成立的局: %d' % len(bad))
    kl = [k for k, c in C.items() if -KNIFE <= c['margin'] < 0]; kw = [k for k, c in C.items() if 0 < c['margin'] <= KNIFE]
    far_l = [k for k, c in C.items() if c['margin'] < -KNIFE]; far_w = [k for k, c in C.items() if c['margin'] > KNIFE]
    print('分组: 刀锋负 %d · 刀锋胜 %d · 远负 %d · 远胜 %d(刀锋 = |钱差| ≤ %d)' % (len(kl), len(kw), len(far_l), len(far_w), KNIFE))
    keys = ['rev_' + it for it in P] + ['spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid']
    print('\n钱差分解(我方 − 对手, 均值 $/局; 支出项: 我方少花 = 正)')
    print('%-18s %10s %10s %10s %12s' % ('项', '刀锋负', '刀锋胜', '负−胜', '全体'))
    rows = []
    for k in keys + ['margin']:
        a = mean([C[x][k] for x in kl]); b = mean([C[x][k] for x in kw]); c = mean([C[x][k] for x in C])
        rows.append((k, a, b, a - b, c))
    for k, a, b, dlt, c in rows:
        print('%-18s %10.0f %10.0f %10.0f %12.0f' % (k, a, b, dlt, c))
    print('\n逐品类 量效应 / 价效应(刀锋负 vs 刀锋胜, $/局)与件数差')
    for it in P:
        q1 = mean([C[x]['qty_' + it] for x in kl]); q2 = mean([C[x]['qty_' + it] for x in kw])
        p1 = mean([C[x]['px_' + it] for x in kl]); p2 = mean([C[x]['px_' + it] for x in kw])
        n1 = mean([C[x]['n_' + it] for x in kl]); n2 = mean([C[x]['n_' + it] for x in kw])
        print('  %-11s 量 %7.0f / %7.0f  价 %7.0f / %7.0f  件数差 %6.1f / %6.1f' % (it, q1, q2, p1, p2, n1, n2))
    tq = lambda ks: mean([sum(C[x]['qty_' + it] for it in P) for x in ks]); tp = lambda ks: mean([sum(C[x]['px_' + it] for it in P) for x in ks])
    print('  合计        量 %7.0f / %7.0f  价 %7.0f / %7.0f' % (tq(kl), tq(kw), tp(kl), tp(kw)))
    print('\n无效动作(我/对手, 均值/局): 刀锋负 %.1f / %.1f · 刀锋胜 %.1f / %.1f · 全体 %.1f / %.1f' % (
        mean([C[x]['noop_me'] for x in kl]), mean([C[x]['noop_op'] for x in kl]), mean([C[x]['noop_me'] for x in kw]), mean([C[x]['noop_op'] for x in kw]),
        mean([C[x]['noop_me'] for x in C]), mean([C[x]['noop_op'] for x in C])))
    print('卖单死单件数(我/对手): 全体 %.1f / %.1f;仓溢出丢弃件数(我/对手): 全体 %.1f / %.1f' % (
        mean([C[x]['dead_me'] for x in C]), mean([C[x]['dead_op'] for x in C]), mean([C[x]['disc_me'] for x in C]), mean([C[x]['disc_op'] for x in C])))
    # 逐日钱差轨迹
    print('\n逐日钱差(我方 − 对手, 日末, 均值): 天 = 0,3,6,...,29')
    for nm, ks in (('刀锋负', kl), ('刀锋胜', kw)):
        tr = []
        for dd in list(range(0, 30, 3)) + [29]:
            xs = []
            for x in ks:
                r = R[x]; me = r['me']; dl = r['daily']
                if dd < len(dl): xs.append(dl[dd]['money'][me] - dl[dd]['money'][1 - me])
            tr.append(mean(xs))
        print('  %-6s ' % nm + ' '.join('%7.0f' % v for v in tr))
    # 最后一天(d29)的钱差变化: 终局清仓段
    for nm, ks in (('刀锋负', kl), ('刀锋胜', kw)):
        xs = []
        for x in ks:
            r = R[x]; me = r['me']; ms = r['money_steps']
            m0 = ms[str(me)] if isinstance(ms, dict) and str(me) in ms else ms[me]; m1 = ms[str(1 - me)] if isinstance(ms, dict) and str(1 - me) in ms else ms[1 - me]
            xs.append(((m0[-1] - m1[-1]) - (m0[695] - m1[695]), (m0[695] - m1[695]) - (m0[671] - m1[671])))
        print('  %s: d29 当天钱差变化 均 %.0f · d28 当天 均 %.0f' % (nm, mean([a for a, b in xs]), mean([b for a, b in xs])))
    # 再选层
    def rep_sig(r):
        out = []
        for x in r.get('our_repicks') or []:
            out.append('%s:%s' % (x.get('step'), 'stay' if x.get('to') == x.get('from') else 'switch'))
        return ','.join(out) or '无'
    import collections
    for nm, ks in (('刀锋负', kl), ('刀锋胜', kw), ('远负', far_l)):
        c = collections.Counter()
        for x in ks:
            for y in (R[x].get('our_repicks') or []):
                c['%s_%s' % (y.get('step'), 'stay' if y.get('to') == y.get('from') else 'switch')] += 1
        print('  再选 %s: %s' % (nm, dict(sorted(c.items()))))
    return R, C


if __name__ == '__main__':
    out = {}
    for d in sys.argv[1:]:
        out[d] = report(d)
    PAIR = os.environ.get('PAIR')   # 形如 judged_dir:bare_dir, 逐局配对
    if PAIR:
        a, b = PAIR.split(':'); RA, RB = load_dir(a), load_dir(b)
        ks = sorted(set(RA) & set(RB))
        w_a = sum(1 for k in ks if RA[k]['margin_me'] > 0); w_b = sum(1 for k in ks if RB[k]['margin_me'] > 0)
        only_a = [k for k in ks if RA[k]['margin_me'] > 0 >= RB[k]['margin_me']]; only_b = [k for k in ks if RB[k]['margin_me'] > 0 >= RA[k]['margin_me']]
        print('\n==== 配对: %s vs %s, %d 局 ====' % (os.path.basename(a), os.path.basename(b), len(ks)))
        print('胜: 判断层 %d / 裸底盘 %d | 只判断层赢 %d / 只裸底盘赢 %d' % (w_a, w_b, len(only_a), len(only_b)))
        for nm, L in (('判断层翻负为胜', only_a), ('判断层翻胜为负', only_b)):
            print(' %s:' % nm)
            for k in L[:20]:
                ra, rb = RA[k], RB[k]
                reps = ['%s:%s' % (x.get('step'), 'switch' if x.get('to') != x.get('from') else 'stay') for x in (ra.get('our_repicks') or [])]
                print('   种子 %s 席 %d 店 %s | 判断层 %+.0f / 裸 %+.0f | 再选 %s' % (k[0], 1 - k[1], '|'.join(s[:4] for s in ra['shops'][:3]), ra['margin_me'], rb['margin_me'], ','.join(reps)))
