# -*- coding: utf-8 -*-
"""把一个 agent 在一局里【自己实际走出来的逐日轨迹】提成 mpc_plan_v1 计划文件(VN40_BUILD 09-08 门的考题)。

记什么(每天一行; 口径与 vN40a 的偏差台账逐字一致, 两边一起改才有意义):
  herd {COW,SHEEP,GOOSE}  已放栏 + 仓里 + 各单位背上(= vN22a 采购用的 own 口径), 取【次日 h0】
  plant {crop}            当日结束时的地块数, 取【次日 h0】; --basis stock 时 = 地块 + 手上未种的种子
  hands                   当日雇工数, 取【h23 动作前】(引擎每晚 n_units 归 1, 次日 h0 看到的是 0)
  land                    当日买下的象限(或 null); h0 才看见 uq 变化 = 记在前一天
  ⚠ 地块/畜群/种子必须取次日 h0: h23 那一步的买单是在动作快照【之后】才结算的, 按 h23 动作前取
    会系统性漏掉当天最后一小时的采购(实测: 父版本 d6h23 买 3 袋莓种, 跟踪版就永远少这 3 袋)。
  sell {item:[[h,h,q]]}   当日逐品【下单】件数, day 粒度 —— ⚠ 只是记录, vN40a 完全不读
  sell_cap {item:q}       当日逐品下单总量, 给 plan_sell_cap=1 时当【上限】用(默认关)
  buy {item:q}            当日 BUY_PRODUCT 下单件数(schema 占位, 不被消费)

用法:
  python extract_plan_from_run.py --agent vN22a.py --tape <tape.json> --out plans/x.json
  python extract_plan_from_run.py --agent vN22a.py --all-tapes --outdir plans/vN22a
"""
import argparse, datetime, glob, json, os, sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')

DEV = '/home/mio/kaggriculture/dev'
TAPEDIR = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'
ITEMS = ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO', 'FERTILIZER', 'WHEAT', 'CARROT')
CROPS = ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')
SPECIES = ('COW', 'SHEEP', 'GOOSE')


def snapshot(obs, seat):
    """从【动作之前】的一份 obs 里读 herd(own 口径) / plant(已种地块) / seeds(未种种子) / hands。"""
    f = obs['farms'][seat]
    priv = obs.get('private') or {}
    plant = {c: 0 for c in CROPS}
    herd = {s: 0 for s in SPECIES}
    for row in f['tiles']:
        for t in row:
            if not isinstance(t, dict):
                continue
            an = t.get('animal')
            if an in herd:
                herd[an] += 1
            elif t.get('kind') == 'PLANT' and t.get('crop') in plant:
                plant[t['crop']] += 1
    shed = priv.get('shed') or {}
    for s in SPECIES:
        herd[s] += int(shed.get(s, 0))
    for iv in (priv.get('inventories') or []):
        for s in SPECIES:
            herd[s] += int((iv or {}).get(s, 0))
    sd = priv.get('seeds') or {}
    seeds = {c: int(sd.get(c, 0)) for c in CROPS}
    return plant, herd, len(f.get('hands') or []), seeds


def run_and_extract(agent_file, tape, seat=0, knobs=None, steps=719, basis='tiles'):
    """跑一局(我方 = agent_file, 对手 = 录带), 返回 (plan, result)。

    basis: 'tiles' = plant 记【已种地块】(schema 字面口径);
           'stick'/'stock' = plant 记【已种地块 + 手上未种的种子】。
    ⚠ 自跟踪保真必须用 stock: vN22a 的买种规则瞄的就是这个存量(n_crop + seeds < cap),
      按 tiles 提出来的目标天生比它实际追的低一个「种子缓冲」, 跟踪就会系统性少买少种
      —— 与 plan_schema.md 里「下单量 vs 成交量」是同一族口径坑。
    """
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, agent_file), 'c')
    if knobs:
        a._P.update(knobs)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    seed = int(json.load(open(tape))['seed'])
    g = kagsim.Game(seed)

    state, hands_of, sold, buys, lands = {}, {}, {}, {}, {}
    prev_uq = None
    for t in range(steps):
        ob = g.observe(seat)
        d, h = ob['day'], ob['hour']
        uq = tuple(sorted(ob['farms'][seat].get('unlocked_quadrants') or []))
        if prev_uq is not None and uq != prev_uq:
            new = [q for q in uq if q not in prev_uq]
            if new:
                lands[d if h > 0 else d - 1] = new[0]   # h0 才看见 = 昨天 h23 那一步买的
        prev_uq = uq
        # ⚠口径: 地块/畜群/种子的【当日终值】要取【次日 h0】那份 obs —— h23 那一步的买单是在快照之后才结算的,
        #   按 h23 动作前取会系统性漏掉当天最后一小时的采购(实测: 父版本 d6h23 买 3 袋莓种, 跟踪版就永远少这 3 袋)。
        #   雇工反过来必须在 h23 动作前取: 引擎每晚 n_units=1, 次日 h0 看到的是 0。
        if h == 0 and d >= 1:
            pl_, hd_, _, sd_ = snapshot(ob, seat)
            state[d - 1] = (pl_, hd_, sd_)
        if h == 23:
            hands_of[d] = snapshot(ob, seat)[2]
        if t == steps - 1:
            pl_, hd_, hn_, sd_ = snapshot(ob, seat)     # 719 步跑不到 d29h23/d30h0, 用最后一格补
            state.setdefault(d, (pl_, hd_, sd_)); hands_of.setdefault(d, hn_)
        act = a.agent(ob)
        opp = b.agent(g.observe(1 - seat))
        # SELL/BUY 记【下单量】(不是成交量): 计划是「打算做什么」, 且下单量口径自跟踪才能逐分复现
        for o in (act.get('market') or [])[:10]:
            if not o:
                continue
            if o[0] == 'SELL' and len(o) > 2 and int(o[2]) > 0:
                sold.setdefault((d, h), {})
                sold[(d, h)][o[1]] = sold[(d, h)].get(o[1], 0) + int(o[2])
            elif o[0] == 'BUY_PRODUCT' and len(o) > 2 and int(o[2]) > 0:
                buys.setdefault(d, {})
                buys[d][o[1]] = buys[d].get(o[1], 0) + int(o[2])
        g.step(act, opp) if seat == 0 else g.step(opp, act)

    fin = g.observe(seat)
    res = {'tape': os.path.basename(tape), 'seed': seed, 'seat': seat,
           'me': fin['farms'][seat]['money'], 'op': fin['farms'][1 - seat]['money']}
    res['diff'] = res['me'] - res['op']

    days = []
    for d in range(30):
        sell, cap = {}, {}
        for it in ITEMS:
            hs = [h for h in range(24) if sold.get((d, h), {}).get(it, 0) > 0]
            if hs:
                tot = sum(sold[(d, h)][it] for h in hs)
                sell[it] = [[hs[0], hs[-1], int(tot)]]     # day 粒度: 一条窗口 = 当日总量
                cap[it] = int(tot)
        plant, herd, sds = state.get(d, ({c: 0 for c in CROPS}, {s: 0 for s in SPECIES}, {c: 0 for c in CROPS}))
        hands = hands_of.get(d, 0)
        tgt = ({c: plant[c] + sds.get(c, 0) for c in CROPS} if basis in ('stock', 'stick') else dict(plant))
        days.append({'day': d, 'sell': sell, 'sell_cap': cap,
                     'plant': tgt, 'plant_tiles': dict(plant), 'plant_seeds': dict(sds),
                     'herd': herd, 'hands': hands,
                     'buy': {k: int(v) for k, v in sorted(buys.get(d, {}).items()) if v},
                     'land': lands.get(d)})
    meta = {'source': 'self-run', 'agent': agent_file, 'tape': os.path.basename(tape),
            'seed': seed, 'player': seat, 'granularity': 'day',
            'basis': 'issued', 'plant_basis': basis, 'snapshot_at': 'plant/herd/seeds@next-day-h0, hands@h23-pre',
            'final_money': res['me'], 'opp_money': res['op'],
            'generated': datetime.datetime.now().isoformat(timespec='seconds'),
            'note': 'vN40a 消费 herd/plant/hands/land(+sell_cap 需 plan_sell_cap=1); sell 窗口不被消费'}
    return {'schema': 'mpc_plan_v1', 'meta': meta, 'days': days}, res


def summarize(plan):
    print('  %-11s %s' % ('day', ' '.join('%3d' % d for d in range(30))))
    for c in CROPS:
        r = [e['plant'].get(c, 0) for e in plan['days']]
        if any(r):
            print('  %-11s %s' % ('plant ' + c[:5], ' '.join(('%3d' % v if v else '  .') for v in r)))
    for s in SPECIES:
        r = [e['herd'].get(s, 0) for e in plan['days']]
        if any(r):
            print('  %-11s %s' % ('herd ' + s[:5], ' '.join(('%3d' % v if v else '  .') for v in r)))
    print('  %-11s %s' % ('hands', ' '.join('%3d' % (e['hands'] or 0) for e in plan['days'])))
    print('  %-11s %s' % ('land', ' '.join('%3s' % (e['land'] or '.') for e in plan['days'])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--agent', default='vN22a.py')
    ap.add_argument('--tape', default=None)
    ap.add_argument('--all-tapes', action='store_true')
    ap.add_argument('--seat', type=int, default=0)
    ap.add_argument('--knobs', default='')
    ap.add_argument('--out', default=None)
    ap.add_argument('--outdir', default='/mnt/d/kaggle/kaggriculture/vn40_lab/plans')
    ap.add_argument('--basis', default='tiles', choices=['tiles', 'stock'])
    ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args()
    knobs = json.loads(a.knobs) if a.knobs else None
    tapes = sorted(glob.glob(os.path.join(TAPEDIR, '*.json'))) if a.all_tapes else [a.tape]
    assert tapes and tapes[0], '要么 --tape 要么 --all-tapes'
    os.makedirs(a.outdir, exist_ok=True)
    for tp in tapes:
        plan, res = run_and_extract(a.agent, tp, a.seat, knobs, basis=a.basis)
        out = a.out if (a.out and not a.all_tapes) else os.path.join(
            a.outdir, os.path.basename(tp).split('_')[0] + '.json')
        json.dump(plan, open(out, 'w'), indent=1)
        print('%s  me=%.0f op=%.0f diff=%+.0f -> %s' % (os.path.basename(tp), res['me'], res['op'], res['diff'], out))
        if not a.quiet:
            summarize(plan)


if __name__ == '__main__':
    main()
