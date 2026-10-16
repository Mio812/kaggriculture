# -*- coding: utf-8 -*-
# C 测量:把活体对战的终局钱差按品类拆成【产能差】与【价格损耗】,再拆支出侧,与终局钱差对账。
#
#   产能差  V_gap[c] = (对手卖出量 − 我方卖出量) × 该局该品类的成交均价(双方合并)
#   价格损耗 E_base[c] = 我方卖出量 × (d0 基准价 − 我方实际成交均价)          —— 总损耗(含自己砸的)
#            E_opp[c]  = 我方卖出量 × (同基因组【单机】成交均价 − 活体成交均价)  —— 只归因对手的那部分
#   支出差  按 种子 / 产品(饲料·肥) / 畜 / 地 / 雇工 分列
#   对账:终局钱差 ≈ (我方收入 − 对手收入) − (我方支出 − 对手支出), 残差打印出来。
# 成交价估计:每笔 SELL 按 (下单前报价 + 下单后报价)/2 × 件数(梯形近似批内价格下滑)。
# 参照系 = 引擎:基准价是 d0 报价;单机局是同种子对 PASS。对手只是环境。
import os, sys, json, collections, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
VR2 = os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py')     # 执行器 A/B 用副本, 不动主文件(CEM 在跑)
OUT = '/mnt/d/kaggle/data/index/cem_vr2'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
SEED_COST = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
ANIMAL_COST = {'GOOSE': 300, 'COW': 400, 'SHEEP': 500}
LAND_PRICE = [1000, 2000, 4000]


def _fib(n):
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _game(args):
    """返回双方的 卖出件数/收入/支出 与终局钱。opp=None 表示单机(对 PASS)。"""
    genome_path, opp, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    os.environ['VR2_GENOME'] = genome_path
    import kagsim, grand_arena as GA
    a = GA.load_agent(VR2, 'vr2g_' + os.path.basename(genome_path).replace('.json', ''))
    b = GA.load_agent(DEV + '/' + opp, 'o_' + opp.replace('.py', '')) if opp else None
    g = kagsim.Game(int(seed))
    units = [collections.Counter(), collections.Counter()]
    rev = [collections.Counter(), collections.Counter()]
    spend = [collections.Counter(), collections.Counter()]
    land = [0, 0]; hires_today = [0, 0]; last_day = -1
    base_px = None
    for i in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        d = i // 24
        if d != last_day:
            hires_today = [0, 0]; last_day = d
        px_pre = dict((o0.get('market') or {}).get('prices') or {})
        if base_px is None:
            base_px = dict(px_pre)
        try: A = a.agent(o0)
        except Exception: A = dict(PASS)
        if b is not None:
            try: B = b.agent(o1)
            except Exception: B = dict(PASS)
        else:
            B = dict(PASS)
        g.step(A, B)
        px_post = dict((g.observe(0).get('market') or {}).get('prices') or {})
        for who, act in ((0, A), (1, B)):
            for m in act.get('market') or []:
                if not m: continue
                op = m[0]
                if op == 'SELL' and len(m) > 2:
                    it = m[1]; n = int(m[2])
                    p = 0.5 * (px_pre.get(it, 0) + px_post.get(it, px_pre.get(it, 0)))
                    units[who][it] += n; rev[who][it] += n * p
                elif op == 'BUY_SEED' and len(m) > 2:
                    spend[who]['种子'] += int(m[2]) * SEED_COST.get(m[1], 0)
                elif op == 'BUY_PRODUCT' and len(m) > 2:
                    spend[who]['产品(饲料/肥)'] += int(m[2]) * px_pre.get(m[1], 0)
                elif op == 'BUY_ANIMAL' and len(m) > 2:
                    spend[who]['畜'] += int(m[2]) * ANIMAL_COST.get(m[1], 0)
                elif op == 'BUY_LAND':
                    if land[who] < 3:
                        spend[who]['地'] += LAND_PRICE[land[who]]; land[who] += 1
                elif op == 'HIRE':
                    spend[who]['雇工'] += _fib(hires_today[who]); hires_today[who] += 1
    f = g.observe(0)['farms']
    return dict(seed=seed, opp=opp, money=[float(f[0]['money']), float(f[1]['money'])],
                units=[dict(units[0]), dict(units[1])], rev=[dict(rev[0]), dict(rev[1])],
                spend=[dict(spend[0]), dict(spend[1])], base_px=base_px)


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '4'))
    SEEDS = [1000003 + 7919 * (i + 3100) for i in range(N)]
    GEN = os.environ.get('GENOME', OUT + '/g_pivot3.json')
    OPPS = os.environ.get('OPPS', 'vF1_r5.py,tt_pub.py,vN22c.py').split(',')
    P = Pool(12, maxtasksperchild=2)
    t0 = time.time()
    solo = {r['seed']: r for r in P.map(_game, [(GEN, None, s) for s in SEEDS])}
    live = {o: P.map(_game, [(GEN, o, s) for s in SEEDS]) for o in OPPS}
    P.close(); P.join()
    print('C 测量:钱差按品类拆解  基因组 %s  %d 种子/对手  [%.0fs]' % (os.path.basename(GEN), N, time.time() - t0))
    print('参照系 = 引擎:基准价 = d0 报价;E_opp 用同种子【单机】成交均价做反事实。对手只是环境。')
    for o in OPPS:
        R = live[o]
        n = len(R)
        base = R[0]['base_px']
        print()
        print('=' * 100)
        md = np.mean([r['money'][0] - r['money'][1] for r in R])
        print('对手 %-10s  终局钱差 均 %+.0f   我方 %.0f / 对手 %.0f' % (o.replace('.py', ''), md,
              np.mean([r['money'][0] for r in R]), np.mean([r['money'][1] for r in R])))
        print('=' * 100)
        print('%-11s %6s %6s %6s %6s %6s %6s %9s %9s %9s %9s' % (
            '品类', '我卖', '对卖', '基准价', '单机价', '我价', '对价', '产能差', '损耗总', '损耗·对手', '收入差'))
        print('-' * 100)
        tot = collections.Counter()
        for it in ITEMS:
            mu = np.mean([r['units'][0].get(it, 0) for r in R]); ou = np.mean([r['units'][1].get(it, 0) for r in R])
            mr = np.mean([r['rev'][0].get(it, 0) for r in R]); orv = np.mean([r['rev'][1].get(it, 0) for r in R])
            if mu + ou < 0.5:
                continue
            mp = mr / mu if mu > 0 else 0.0; op_ = orv / ou if ou > 0 else 0.0
            pooled = (mr + orv) / max(1e-9, mu + ou)
            su = np.mean([solo[r['seed']]['units'][0].get(it, 0) for r in R])
            sr = np.mean([solo[r['seed']]['rev'][0].get(it, 0) for r in R])
            sp = sr / su if su > 0 else mp
            bp = base.get(it, 0)
            v_gap = (ou - mu) * pooled
            e_base = mu * (bp - mp)
            e_opp = mu * (sp - mp)
            rd = mr - orv
            tot['v'] += v_gap; tot['eb'] += e_base; tot['eo'] += e_opp; tot['rd'] += rd
            tot['mr'] += mr; tot['or'] += orv
            print('%-11s %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f %9.0f %9.0f %9.0f %9.0f'
                  % (it, mu, ou, bp, sp, mp, op_, v_gap, e_base, e_opp, rd))
        print('-' * 100)
        print('%-11s %6s %6s %6s %6s %6s %6s %9.0f %9.0f %9.0f %9.0f'
              % ('合计', '', '', '', '', '', '', tot['v'], tot['eb'], tot['eo'], tot['rd']))
        print()
        cats = ('种子', '产品(饲料/肥)', '畜', '地', '雇工')
        ms = {c: np.mean([r['spend'][0].get(c, 0) for r in R]) for c in cats}
        os_ = {c: np.mean([r['spend'][1].get(c, 0) for r in R]) for c in cats}
        print('支出   ' + '  '.join('%s 我%.0f/对%.0f' % (c, ms[c], os_[c]) for c in cats))
        sd = sum(ms.values()) - sum(os_.values())
        print('收入差 %+.0f  −  支出差 %+.0f  =  %+.0f   vs 终局钱差 %+.0f   残差 %+.0f(成交价梯形近似等)'
              % (tot['rd'], sd, tot['rd'] - sd, md, md - (tot['rd'] - sd)))
        print('读法:产能差 = 对手多卖的量按成交价折钱;损耗·对手 = 我方卖的量 × (单机价 − 活体价) = 被对手挤掉的利润区。')
    json.dump({'solo': list(solo.values()), 'live': live}, open(OUT + '/gap_decomp.json', 'w'))
