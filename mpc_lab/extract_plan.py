# -*- coding: utf-8 -*-
"""把一局录像里某个玩家的【实际逐日卖出流】提成 mpc_lab/plan_schema.md v1 的计划文件。

两种来源:
  kagsim  在 kagsim 里跑一个 agent 模块 vs 一条录带, 用 telemetry['sold_by_item'] 逐步差分 —— 精确(引擎自己报的成交件数)
  replay  天梯回放 JSON。默认把【两个玩家的动作流】一起塞回 kagsim(seed=info.seed)重放, 再逐步差分
          telemetry —— 实测这条路能把 105458810 的终局钱数复现到分毫不差($100,171 = rewards[0]),
          所以是精确口径, 不是近似。--approx 才走下面那条纯读 JSON 的近似路。

⚠ 为什么「读 action 里的 SELL 件数」会错得离谱(实测 keiz MILK 312 单 -> 近似只认出 15):
  引擎一步之内的顺序是 apply_unit_actions -> process_market(sim.hpp:341-342), 即【同一小时先 DROP 再卖】
  是合法的; obs 里看到的 shed 是本步单位动作【之前】的存量。keiz 大量使用「本小时把奶放进仓 + 同一小时卖掉」,
  近似口径按 obs 的 shed 截断就把这些全判成没成交。(顺带: vN22a 的 sell_all 也是拿 obs 的 shed 定量,
  所以我们自己也从来卖不到「本小时刚放进仓」的那批货。)

replay --approx 近似的口径与已知误差:
  引擎 commit_unit(SELL) 只有一种失败方式 —— 仓里该品为 0(见 kaggriculture-cppsim/sim/sim.hpp:616)。
  所以「成交件数 = min(下单量, 该时刻仓存)」是准的, 只要仓存算对。逐单按下标顺序扣减仓存;
  同一小时里 BUY_PRODUCT(WHEAT/FERTILIZER)会先补仓, 这里按 min(n, 100-仓总量) 补(忽略钱不够的情况)。
  ⚠ kaggle-environments 的下标约定(实测确认, 见 105458810 的 t=1/t=2):
      steps[t]['action']      = 把状态从 t-1 推到 t 的那个动作(t=0 是占位 PASS)
      steps[t]['observation'] = 该动作【执行后】的状态
    所以「动作 steps[t].action 执行前的仓存/日时」要去 steps[t-1].observation 里取。
    天梯录带(ladder_opp_tapes)也是这么切的: tape[i] == steps[i+1].action。
  --validate 会把两个玩家的动作流一起塞回 kagsim(seed 取 info.seed)跑一遍, 用 telemetry 对账。

用法:
  python extract_plan.py kagsim --agent vN22a.py --tape <tape.json> --out plans/x.json [--granularity hour|run|day]
  python extract_plan.py replay --replay <live_gold/1054....json> --team keiz --out plans/keiz.json [--granularity ...] [--validate]
"""
import argparse, datetime, json, os, sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')

DEV = '/home/mio/kaggriculture/dev'
ITEMS = ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO', 'FERTILIZER', 'WHEAT', 'CARROT')
CROPS = ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO', 'CARROT')
SPECIES = ('COW', 'SHEEP', 'GOOSE')
SHED_CAP = 100


# ---------------------------------------------------------------- 窗口化
def to_windows(hourly, gran):
    """hourly: {hour: qty>0} -> [[h0,h1,q], ...]"""
    hs = sorted(h for h, q in hourly.items() if q > 0)
    if not hs:
        return []
    if gran == 'hour':
        return [[h, h, int(hourly[h])] for h in hs]
    if gran == 'day':
        return [[hs[0], hs[-1], int(sum(hourly[h] for h in hs))]]
    out, start, prev, acc = [], hs[0], hs[0], hourly[hs[0]]
    for h in hs[1:]:
        if h == prev + 1:
            acc += hourly[h]; prev = h
        else:
            out.append([start, prev, int(acc)]); start = prev = h; acc = hourly[h]
    out.append([start, prev, int(acc)])
    return out


def regranulate(plan, gran):
    """把一份 granularity=hour 的计划改成 run/day 粒度(卖出总量逐日逐品不变)。"""
    assert plan['meta'].get('granularity') == 'hour', 'regranulate 只接受 hour 粒度的输入'
    out = json.loads(json.dumps(plan))
    out['meta'] = dict(plan['meta']); out['meta']['granularity'] = gran
    out['meta']['regranulated_from'] = 'hour'
    for e in out['days']:
        ns = {}
        for it, ws in (e['sell'] or {}).items():
            hourly = {}
            for w in ws:
                hourly[int(w[0])] = hourly.get(int(w[0]), 0) + (0 if isinstance(w[2], str) else int(w[2]))
            nw = to_windows(hourly, gran)
            if nw:
                ns[it] = nw
        e['sell'] = ns
    return out


def farm_snapshot(farm, priv):
    """从一份 obs 里读出 plant/herd/hands 存量(schema 占位字段用)。"""
    plant = {c: 0 for c in CROPS}
    herd = {s: 0 for s in SPECIES}
    for row in farm['tiles']:
        for t in row:
            if not isinstance(t, dict):
                continue
            an = t.get('animal')
            if an in herd:
                herd[an] += 1
            elif t.get('kind') == 'PLANT' and t.get('crop') in plant:
                plant[t['crop']] += 1
    shed = (priv or {}).get('shed') or {}
    for s in SPECIES:
        herd[s] += int(shed.get(s, 0))
    for iv in ((priv or {}).get('inventories') or []):
        for s in SPECIES:
            herd[s] += int((iv or {}).get(s, 0))
    return ({k: v for k, v in plant.items() if v} or {}), herd, len(farm.get('hands') or [])


def build_plan(sold, snaps, buys, lands, gran, meta):
    """sold[(day,hour)][item] -> qty ; snaps[day] -> (plant, herd, hands) ; buys[day][item] ; lands[day]"""
    days = []
    for d in range(30):
        sell = {}
        for it in ITEMS:
            hourly = {h: sold.get((d, h), {}).get(it, 0) for h in range(24)}
            w = to_windows(hourly, gran)
            if w:
                sell[it] = w
        plant, herd, hands = snaps.get(d, ({}, {s: 0 for s in SPECIES}, 0))
        days.append({'day': d, 'sell': sell, 'plant': plant, 'herd': herd,
                     'hands': hands, 'buy': {k: int(v) for k, v in sorted(buys.get(d, {}).items()) if v},
                     'land': lands.get(d)})
    return {'schema': 'mpc_plan_v1', 'meta': meta, 'days': days}


def summarize(plan):
    """按品类逐日打印件数 + 总计, 方便肉眼核对。"""
    rows = {}
    for e in plan['days']:
        for it, ws in (e['sell'] or {}).items():
            rows.setdefault(it, {})[e['day']] = sum(w[2] for w in ws if not isinstance(w[2], str))
    order = [it for it in ITEMS if it in rows]
    print('  %-11s %s   总计' % ('品类', ' '.join('%4d' % d for d in range(30))))
    for it in order:
        r = rows[it]
        print('  %-11s %s  %6d' % (it, ' '.join(('%4d' % r[d] if r.get(d) else '   .') for d in range(30)), sum(r.values())))
    nw = sum(len(w) for e in plan['days'] for w in e['sell'].values())
    print('  窗口数 %d, 总件数 %d' % (nw, sum(sum(r.values()) for r in rows.values())))
    return rows


# ---------------------------------------------------------------- kagsim 源
def from_kagsim(args):
    import kagsim, grand_arena as GA
    tape = args.tape
    os.environ['TAPE_FILE'] = tape
    td = json.load(open(tape))
    seed = int(args.seed) if args.seed else int(td['seed'])
    seat = int(args.seat)
    a = GA.load_agent(os.path.join(DEV, args.agent), 'c')
    if args.knobs:
        a._P.update(json.loads(args.knobs))
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(seed)

    sold, snaps, buys, lands = {}, {}, {}, {}
    prev_tel = {it: 0 for it in ITEMS}
    prev_uq = None
    for t in range(719):
        ob = g.observe(seat)
        d, h = ob['day'], ob['hour']
        act = a.agent(ob)
        opp = b.agent(g.observe(1 - seat))
        g.step(act, opp) if seat == 0 else g.step(opp, act)
        tel = g.telemetry(seat)['sold_by_item']
        row = {}
        if getattr(args, 'issued', False):
            # 记【下单量】而不是【成交量】: 用来把钩子本身的正确性与「下单-成交缺口」分开考
            for o in (act.get('market') or []):
                if o and o[0] == 'SELL' and len(o) > 2 and int(o[2]) > 0:
                    row[o[1]] = row.get(o[1], 0) + int(o[2])
            for it in ITEMS:
                prev_tel[it] = int(tel.get(it, 0))
        else:
            for it in ITEMS:
                k = int(tel.get(it, 0)) - prev_tel[it]
                if k > 0:
                    row[it] = k
                prev_tel[it] = int(tel.get(it, 0))
        if row:
            sold[(d, h)] = row
        for o in (act.get('market') or [])[:10]:
            if o and o[0] == 'BUY_PRODUCT' and len(o) > 2:
                buys.setdefault(d, {}).setdefault(o[1], 0)
                buys[d][o[1]] += int(o[2])
        ob2 = g.observe(seat)
        uq = tuple(sorted(ob2['farms'][seat].get('unlocked_quadrants') or []))
        if prev_uq is not None and uq != prev_uq:
            new = [q for q in uq if q not in prev_uq]
            if new:
                lands[d] = new[0]
        prev_uq = uq
        if h == 23 or t == 718:
            snaps[d] = farm_snapshot(ob2['farms'][seat], ob2.get('private'))
    fin = g.observe(seat)
    tel = g.telemetry(seat)
    meta = {'source': 'kagsim', 'agent': args.agent, 'tape': os.path.basename(tape), 'seed': seed,
            'player': seat, 'granularity': args.granularity,
            'final_money': fin['farms'][seat]['money'], 'opp_money': fin['farms'][1 - seat]['money'],
            'basis': 'issued' if getattr(args, 'issued', False) else 'executed',
            'sold_units': tel['sold_units'], 'sell_revenue': round(tel['sell_revenue'], 1),
            'sell_dead_units': tel['sell_dead_units'],
            'discarded': {k: v for k, v in tel['discarded_by_item'].items() if v},
            'note': ('SELL 下单量(未成交的也算)' if getattr(args, 'issued', False) else
                     'sold_by_item 逐步差分, 成交件数精确') + '; buy 字段是【下单量】非成交量',
            'generated': datetime.datetime.now().isoformat(timespec='seconds')}
    return build_plan(sold, snaps, buys, lands, args.granularity, meta)


# ---------------------------------------------------------------- replay 源
def _seat_of(rep, team):
    names = rep['info']['TeamNames']
    seat = None
    for i, n in enumerate(names):
        if team.lower() in str(n).lower():
            seat = i
    assert seat is not None, '在 TeamNames=%s 里找不到 %r' % (names, team)
    return seat, names


def from_replay_engine(args):
    """把两条动作流塞回 kagsim 重放, telemetry 逐步差分 —— 精确口径。"""
    import kagsim
    rep = json.load(open(args.replay))
    seat, names = _seat_of(rep, args.team)
    steps = rep['steps']
    seed = int(rep['info']['seed'])
    g = kagsim.Game(seed)
    sold, snaps, buys, lands = {}, {}, {}, {}
    prev_tel = {it: 0 for it in ITEMS}
    prev_uq = None
    for t in range(1, min(720, len(steps))):        # steps[t].action = 第 t-1 步的动作
        ob = g.observe(seat)
        d, h = ob['day'], ob['hour']
        act = (steps[t][seat] or {}).get('action') or {'farmer': ['PASS'], 'hands': [], 'market': []}
        a0 = (steps[t][0] or {}).get('action') or {'farmer': ['PASS'], 'hands': [], 'market': []}
        a1 = (steps[t][1] or {}).get('action') or {'farmer': ['PASS'], 'hands': [], 'market': []}
        g.step(a0, a1)
        tel = g.telemetry(seat)['sold_by_item']
        row = {}
        for it in ITEMS:
            k = int(tel.get(it, 0)) - prev_tel[it]
            if k > 0:
                row[it] = k
            prev_tel[it] = int(tel.get(it, 0))
        if row:
            sold[(d, h)] = row
        for o in (act.get('market') or [])[:10]:
            if o and o[0] == 'BUY_PRODUCT' and len(o) > 2:
                buys.setdefault(d, {}).setdefault(o[1], 0)
                buys[d][o[1]] += int(o[2])
        ob2 = g.observe(seat)
        uq = tuple(sorted(ob2['farms'][seat].get('unlocked_quadrants') or []))
        if prev_uq is not None and uq != prev_uq:
            new = [q for q in uq if q not in prev_uq]
            if new:
                lands[d] = new[0]
        prev_uq = uq
        if h == 23 or t == min(719, len(steps) - 1):
            snaps[d] = farm_snapshot(ob2['farms'][seat], ob2.get('private'))
    fin = g.observe(seat)
    tel = g.telemetry(seat)
    truth = rep.get('rewards', [None, None])[seat]
    meta = {'source': 'replay+kagsim', 'replay': os.path.basename(args.replay), 'ep': rep['info'].get('EpisodeId'),
            'team': names[seat], 'teams': names, 'seed': seed, 'player': seat,
            'granularity': args.granularity, 'final_money': fin['farms'][seat]['money'],
            'replay_reward': truth, 'money_match': (truth is not None and abs(fin['farms'][seat]['money'] - truth) < 1e-6),
            'opp_money': fin['farms'][1 - seat]['money'],
            'sold_units': tel['sold_units'], 'sell_revenue': round(tel['sell_revenue'], 1),
            'discarded': {k: v for k, v in tel['discarded_by_item'].items() if v},
            'note': '两条动作流开环重放进 kagsim, telemetry 逐步差分; money_match=True 即该局被逐分复现',
            'generated': datetime.datetime.now().isoformat(timespec='seconds')}
    plan = build_plan(sold, snaps, buys, lands, args.granularity, meta)
    if args.validate:
        ap = argparse.Namespace(**vars(args)); ap.granularity = 'hour'
        approx = from_replay(ap)
        aa, bb = {}, {}
        for e in approx['days']:
            for it, ws in e['sell'].items():
                aa[it] = aa.get(it, 0) + sum(w[2] for w in ws)
        for e in plan['days']:
            for it, ws in e['sell'].items():
                bb[it] = bb.get(it, 0) + sum(w[2] for w in ws)
        plan['meta']['approx_vs_engine'] = {it: [aa.get(it, 0), bb.get(it, 0)] for it in sorted(set(aa) | set(bb))}
    return plan


def from_replay(args):
    rep = json.load(open(args.replay))
    seat, names = _seat_of(rep, args.team)
    steps = rep['steps']
    sold, snaps, buys, lands = {}, {}, {}, {}
    prev_uq = None
    n_orders_over10 = 0
    for t in range(1, len(steps)):
        act = (steps[t][seat] or {}).get('action') or {}
        ob = (steps[t - 1][seat] or {}).get('observation') or {}     # 动作执行【前】的状态
        ob_post = (steps[t][seat] or {}).get('observation') or {}    # 执行后的状态
        if 'day' not in ob:
            continue
        d, h = ob['day'], ob['hour']
        shed = dict((ob.get('private') or {}).get('shed') or {})
        tot = sum(int(v) for v in shed.values())
        orders = list(act.get('market') or [])
        if len(orders) > 10:
            n_orders_over10 += 1
        row = {}
        for o in orders[:10]:
            if not o:
                continue
            if o[0] == 'SELL' and len(o) > 2:
                it = o[1]
                k = min(int(o[2]), int(shed.get(it, 0)))
                if k > 0:
                    shed[it] = int(shed.get(it, 0)) - k
                    tot -= k
                    row[it] = row.get(it, 0) + k
            elif o[0] == 'BUY_PRODUCT' and len(o) > 2:
                it = o[1]
                k = max(0, min(int(o[2]), SHED_CAP - tot))
                shed[it] = int(shed.get(it, 0)) + k
                tot += k
                buys.setdefault(d, {}).setdefault(it, 0)
                buys[d][it] += int(o[2])
        if row:
            sold[(d, h)] = row
        uq = tuple(sorted((ob_post.get('farms') or ob['farms'])[seat].get('unlocked_quadrants') or []))
        if prev_uq is not None and uq != prev_uq:
            new = [q for q in uq if q not in prev_uq]
            if new:
                lands[d] = new[0]
        prev_uq = uq
        if (h == 23 or t == len(steps) - 1) and ob_post.get('farms'):
            snaps[d] = farm_snapshot(ob_post['farms'][seat], ob_post.get('private'))
    meta = {'source': 'replay', 'replay': os.path.basename(args.replay), 'ep': rep['info'].get('EpisodeId'),
            'team': names[seat], 'teams': names, 'seed': rep['info'].get('seed'), 'player': seat,
            'granularity': args.granularity, 'final_money': rep.get('rewards', [None, None])[seat],
            'opp_money': rep.get('rewards', [None, None])[1 - seat],
            'note': '⚠近似: 成交件数 = min(下单量, obs 里的仓存), 会漏掉「同一小时先 DROP 再卖」的那部分; 超过 10 单的步数 %d' % n_orders_over10,
            'generated': datetime.datetime.now().isoformat(timespec='seconds')}
    return build_plan(sold, snaps, buys, lands, args.granularity, meta)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='src', required=True)
    k = sub.add_parser('kagsim')
    k.add_argument('--agent', required=True)
    k.add_argument('--tape', required=True)
    k.add_argument('--seat', default=0)
    k.add_argument('--seed', default=None)
    k.add_argument('--knobs', default=None)
    k.add_argument('--issued', action='store_true', help='记 SELL 下单量而非成交量(自跟踪保真测试用)')
    r = sub.add_parser('replay')
    r.add_argument('--replay', required=True)
    r.add_argument('--team', required=True)
    r.add_argument('--approx', action='store_true', help='用纯读 JSON 的近似口径(会漏同小时 DROP->SELL), 默认走 kagsim 重放')
    r.add_argument('--validate', action='store_true', help='同时跑近似口径, 把两者逐品类差额写进 meta')
    for p in (k, r):
        p.add_argument('--granularity', default='hour', choices=('hour', 'run', 'day'))
        p.add_argument('--out', required=True)
        p.add_argument('--quiet', action='store_true')
    args = ap.parse_args()
    if args.src == 'kagsim':
        plan = from_kagsim(args)
    else:
        plan = from_replay(args) if args.approx else from_replay_engine(args)
    out = args.out if os.path.isabs(args.out) else os.path.join('/mnt/d/kaggle/kaggriculture/mpc_lab', args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(plan, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if not args.quiet:
        print('== %s  gran=%s' % (out, args.granularity))
        print('  meta: %s' % json.dumps(plan['meta'], ensure_ascii=False)[:400])
        summarize(plan)


if __name__ == '__main__':
    main()
