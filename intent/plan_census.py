# -*- coding: utf-8 -*-
# 顶端队计划层普查(0916):从日包(或指定回放目录)取某几支队的席位, 逐局抽「计划层」量:畜群购买时刻表 / 买地日 / 雇工数(峰值与首日) /
#   逐品类卖出件数 / 麦交易件数 / 钱曲线(d6/9/12/15/18/21/24/27/终局)/ 种植次数按作物;按队取中位数汇总, 并列出与参照队的差。
#   用法: TEAMS="M & M & P & Q,DSM,Sida Zuo,Majkel1337" [REF=MioValentine REF_DIR=/mnt/d/kaggle/data/ladder_56254179] [MAXG=40] python intent/plan_census.py
import os, sys, json, glob, csv, collections, statistics, datetime
from multiprocessing import Pool
DAILY = '/mnt/d/kaggle/data/daily'; IDX = '/mnt/d/kaggle/data/index'
TEAMS = [t.strip() for t in os.environ.get('TEAMS', 'M & M & P & Q,DSM,Sida Zuo,Majkel1337').split(',') if t.strip()]
REF = os.environ.get('REF', 'MioValentine'); REF_DIR = os.environ.get('REF_DIR', '/mnt/d/kaggle/data/ladder_56254179'); MAXG = int(os.environ.get('MAXG', '40'))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
DAYS = (6, 9, 12, 15, 18, 21, 24, 27, 29)


def one(args):
    path, team = args
    try: J = json.load(open(path))
    except Exception: return None
    names = (J.get('info') or {}).get('TeamNames') or ['?', '?']
    if team not in names: return None
    s = names.index(team); ST = J['steps']; rew = J.get('rewards') or [None, None]
    acts = [((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
    r = {'team': team, 'ep': os.path.basename(path)[:-5], 'money': rew[s], 'opp_money': rew[1 - s], 'herd': collections.defaultdict(list), 'land': [], 'hires_day': collections.Counter(), 'sold': collections.Counter(), 'plant': collections.Counter(), 'churn': 0, 'curve': {}, 'buy_prod': collections.Counter(), 'seeds': collections.Counter()}
    for t, a in enumerate(acts):
        d = t // 24
        for m in (a.get('market') or []):
            if not m: continue
            if m[0] == 'BUY_ANIMAL': r['herd'][m[1]].append((d, int(m[2])))
            elif m[0] == 'BUY_LAND': r['land'].append(d)
            elif m[0] == 'HIRE': r['hires_day'][d] += 1
            elif m[0] == 'SELL' and len(m) > 2: r['sold'][m[1]] += int(m[2])
            elif m[0] == 'BUY_PRODUCT':
                r['buy_prod'][m[1]] += int(m[2])
                if m[1] == 'WHEAT' and int(m[2]) >= 20: r['churn'] += int(m[2])
            elif m[0] == 'BUY_SEED': r['seeds'][m[1]] += int(m[2])
        for u in [a.get('farmer') or ['PASS']] + list(a.get('hands') or []):
            if u and u[0] == 'PLANT' and len(u) > 1: r['plant'][u[1]] += 1
        if t % 24 == 0 and d in DAYS:
            try: r['curve'][d] = ST[t][s]['observation']['farms'][s]['money']
            except Exception: pass
    try: r['curve'][29] = rew[s]
    except Exception: pass
    r['hands_peak'] = max((len(a.get('hands') or []) for a in acts), default=0)
    try:                                                                  # 成交口径: kagsim 重放两席动作, 读遥测(卖出件/产量/支出/丢弃), 并按 d0-20 / d21-26 / d27-29 切收入
        sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
        acts_o = [((ST[t + 1][1 - s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
        g = kagsim.Game(int((J.get('info') or {}).get('seed'))); rev_marks = {}
        for t in range(719):
            g.step(*((acts[t], acts_o[t]) if s == 0 else (acts_o[t], acts[t])))
            if t in (20 * 24 + 23, 26 * 24 + 23): rev_marks[t // 24] = g.telemetry(s)['sell_revenue']
            if t == 26 * 24 + 23: fill26 = {k: int(v) for k, v in g.telemetry(s)['sold_by_item'].items()}; shed26 = dict(g.observe(s).get('private', {}).get('shed') or {})
        tel = g.telemetry(s); f = g.observe(0)['farms']
        r['fill'] = {k: int(v) for k, v in tel['sold_by_item'].items()}; r['prod'] = {k: int(v) for k, v in tel['produced_by_item'].items()}
        r['rev'] = tel['sell_revenue']; r['spend'] = tel['total_spend']; r['disc'] = int(tel['shed_discarded_units'])
        r['rev_win'] = {'d0-20': rev_marks.get(20, 0), 'd21-26': rev_marks.get(26, 0) - rev_marks.get(20, 0), 'd27-29': tel['sell_revenue'] - rev_marks.get(26, 0)}
        r['sim_money'] = f[s]['money']
        r['fill_late'] = {k: int(v) - fill26.get(k, 0) for k, v in tel['sold_by_item'].items()}; r['shed26'] = shed26
    except Exception as e:
        r['fill'] = {}; r['prod'] = {}; r['rev'] = 0; r['spend'] = 0; r['disc'] = 0; r['rev_win'] = {}; r['sim_money'] = None; r['fill_late'] = {}; r['shed26'] = {}
    r['herd'] = {k: v for k, v in r['herd'].items()}; r['hires_day'] = dict(r['hires_day']); r['sold'] = dict(r['sold']); r['plant'] = dict(r['plant']); r['buy_prod'] = dict(r['buy_prod']); r['seeds'] = dict(r['seeds'])
    return r


def summarize(rows):
    n = len(rows); med = lambda xs: statistics.median(xs) if xs else 0
    out = {'n': n, 'money': med([r['money'] for r in rows if r['money'] is not None]), 'win': sum(1 for r in rows if r['money'] is not None and r['opp_money'] is not None and r['money'] > r['opp_money'])}
    for an in ('COW', 'SHEEP', 'GOOSE'):
        tot = [sum(q for _, q in r['herd'].get(an, [])) for r in rows]; first = [min((d for d, _ in r['herd'].get(an, [])), default=99) for r in rows]
        out[an] = (med(tot), med(first))
        tl = collections.Counter()
        for r in rows:
            for d, q in r['herd'].get(an, []): tl[d] += q
        out[an + '_tl'] = {d: round(v / n, 1) for d, v in sorted(tl.items()) if v / n >= 0.3}
    out['land'] = med([len(r['land']) for r in rows]); out['land_days'] = collections.Counter(d for r in rows for d in r['land'])
    out['hands_peak'] = med([r['hands_peak'] for r in rows]); out['hires_total'] = med([sum(r['hires_day'].values()) for r in rows])
    out['sold'] = {it: med([r['sold'].get(it, 0) for r in rows]) for it in ITEMS}
    out['plant'] = {k: med([r['plant'].get(k, 0) for r in rows]) for k in ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')}
    out['churn'] = med([r['churn'] for r in rows]); out['churn_games'] = sum(1 for r in rows if r['churn'] >= 200)
    out['feed_buy'] = med([r['buy_prod'].get('WHEAT', 0) - r['churn'] for r in rows]); out['fert_buy'] = med([r['buy_prod'].get('FERTILIZER', 0) for r in rows])
    out['curve'] = {d: med([r['curve'].get(d) for r in rows if r['curve'].get(d) is not None]) for d in DAYS}
    out['fill'] = {it: med([r['fill'].get(it, 0) for r in rows]) for it in ITEMS}; out['prod'] = {it: med([r['prod'].get(it, 0) for r in rows]) for it in ITEMS}
    out['rev'] = med([r['rev'] for r in rows]); out['spend'] = med([r['spend'] for r in rows]); out['disc'] = med([r['disc'] for r in rows])
    out['rev_win'] = {k: med([r['rev_win'].get(k, 0) for r in rows]) for k in ('d0-20', 'd21-26', 'd27-29')}
    out['fill_late'] = {it: med([r['fill_late'].get(it, 0) for r in rows]) for it in ITEMS}
    out['shed26'] = {it: med([r['shed26'].get(it, 0) for r in rows]) for it in ITEMS}
    return out


if __name__ == '__main__':
    today = datetime.date.today(); jobs = []
    feats = {}
    for f in glob.glob(IDX + '/ep_features/*.json'):
        try:
            j = json.load(open(f)); feats[j['ep']] = j
        except Exception: pass
    for ep, j in feats.items():
        for s in j['seats']:
            if s['team'] in TEAMS and os.path.exists(DAILY + '/%s.json' % ep): jobs.append((DAILY + '/%s.json' % ep, s['team']))
    per_team = collections.Counter(); jobs2 = []
    for p, t in sorted(jobs, key=lambda x: -int(os.path.basename(x[0])[:-5])):
        if per_team[t] < MAXG: jobs2.append((p, t)); per_team[t] += 1
    if REF and os.path.isdir(REF_DIR):
        for p in sorted(glob.glob(REF_DIR + '/*.json'))[:MAXG]:
            if os.path.basename(p) != 'rows.json': jobs2.append((p, REF))
    with Pool(int(os.environ.get('NPROC', '8'))) as P: rows = [r for r in P.map(one, jobs2, chunksize=2) if r]
    by = collections.defaultdict(list)
    for r in rows: by[r['team']].append(r)
    S = {t: summarize(v) for t, v in by.items()}
    order = [t for t in TEAMS + [REF] if t in S]
    print('计划层普查(中位数;日包窗口 + 参照 %s 来自 %s)' % (REF, os.path.basename(REF_DIR)))
    print('%-22s' % '队' + ''.join('%14s' % t[:13] for t in order))
    def row(label, f):
        print('%-22s' % label + ''.join('%14s' % f(S[t]) for t in order))
    row('局数 / 胜', lambda s: '%d/%d' % (s['n'], s['win'])); row('终局钱(中位)', lambda s: '%.0f' % s['money'])
    for an in ('COW', 'SHEEP', 'GOOSE'): row('%s 总数/首买日' % an, lambda s, an=an: '%.0f / d%.0f' % s[an])
    for an in ('COW', 'SHEEP', 'GOOSE'): row('  %s 时刻表(日:均)' % an[:2], lambda s, an=an: ' '.join('%d:%.1f' % (d, v) for d, v in list(s[an + '_tl'].items())[:6]))
    row('买地次数', lambda s: '%.0f' % s['land']); row('买地日(次数)', lambda s: ' '.join('d%d:%d' % (d, c) for d, c in sorted(s['land_days'].items())[:5]))
    row('雇工峰值 / 总雇次', lambda s: '%.0f / %.0f' % (s['hands_peak'], s['hires_total']))
    for k in ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON'): row('种 %s' % k[:5], lambda s, k=k: '%.0f' % s['plant'][k])
    for it in ITEMS: row('成交 %s(产)' % it[:5], lambda s, it=it: '%.0f (%.0f)' % (s['fill'][it], s['prod'][it]))
    row('收入 / 支出 / 丢弃', lambda s: '%.0f/%.0f/%.0f' % (s['rev'], s['spend'], s['disc']))
    for k in ('d0-20', 'd21-26', 'd27-29'): row('收入 %s' % k, lambda s, k=k: '%.0f' % s['rev_win'][k])
    for it in ITEMS: row('d27-29 成交 %s' % it[:5], lambda s, it=it: '%.0f' % s['fill_late'][it])
    for it in ITEMS: row('d26 夜仓存 %s' % it[:5], lambda s, it=it: '%.0f' % s['shed26'][it])
    row('麦交易件/局(局数)', lambda s: '%.0f (%d)' % (s['churn'], s['churn_games'])); row('饲料麦买 / 买肥', lambda s: '%.0f / %.0f' % (s['feed_buy'], s['fert_buy']))
    for d in DAYS: row('钱 d%d' % d, lambda s, d=d: '%.0f' % (s['curve'].get(d) or 0))
    json.dump({t: {k: (v if not isinstance(v, collections.Counter) else dict(v)) for k, v in S[t].items()} for t in order}, open(IDX + '/plan_census_%s.json' % today.isoformat(), 'w'), ensure_ascii=False, default=str)
