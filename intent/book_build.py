# -*- coding: utf-8 -*-
# 离线最优反应表 book(0920, 试点 book_pilot 24 局: 基线 15 → book 18, 神谕 21):
#   对每个条目 (我方席位, d9 已知三店): 用本体(PKG)对反应式对手(OPP)实打 —— 先跑一局到底拿 d9 候选(再选记录的 top-N + 基线), 再对 F 条采样未来店序逐候选强制续跑,
#   取 F 条未来平均差额最高的候选写进表;线上 d9 命中条目直接选它(不再靠饱和的 rollout)。逐局落盘可续跑(analysis/book_<opptag>/)。
#   用法: PKG=<本体> OPP=<对手> [ENTRIES=pool:<池目录>|all] [F=2] [TOPN=4] [STEP=216] [NPROC=8] [LIMIT=64] [OUT=index/book_<opptag>.json] python intent/book_build.py
import os, sys, json, glob, random, hashlib, itertools, multiprocessing as mp, time
os.environ.setdefault('BASE', ''); os.environ.setdefault('MODE', 'trace'); os.environ.setdefault('DIR', '/tmp')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import h2h_oracle as H
STEP = int(os.environ.get('STEP', '216')); F = int(os.environ.get('F', '2')); TOPN = int(os.environ.get('TOPN', '4')); NPROC = int(os.environ.get('NPROC', '8')); LIMIT = int(os.environ.get('LIMIT', '64'))
OPP_MIX = [p for p in os.environ.get('OPP_MIX', '').split(',') if p]   # 0924: 对手混合 —— 第 k 条未来对第 k % len 个对手实打, 表 = 对对手分布的最优反应(不是单一对手的专家)
OTAG = os.environ.get('MIX_TAG') if OPP_MIX else os.path.basename(H.OPP).replace('ext_', '').replace('.py', '').replace('2945', ''); AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
OUT = os.environ.get('OUT', '%s/book_%s%s.json' % (IDX, OTAG, '' if STEP == 216 else '_s%d' % STEP)); WD = '%s/book_%s' % (AN, OTAG) + ('' if STEP == 216 else '_s%d' % STEP); os.makedirs(WD, exist_ok=True)
SHOPS = H.SHOPS; ENTRIES = os.environ.get('ENTRIES', 'all'); NK = STEP // 72
PRIOR = json.load(open(os.environ['PRIOR'])) if os.environ.get('PRIOR') else None; PRIOR_K = int(os.environ.get('PRIOR_K', '2'))   # 0920 晚: 候选 = 基线 + rollout 序 top-(TOPN-PRIOR_K) + 带级先验 top-PRIOR_K(n≥10 按胜率)   # 已知店数: d3 起每 3 天开一家 ⇒ 144→2, 216→3, 288→4


def _dump(x, f):
    t = f + '.tmp%d' % os.getpid(); json.dump(x, open(t, 'w')); os.replace(t, f)      # 原子写: 被杀也不留半截文件


def _load(f):
    try: return json.load(open(f))
    except Exception:
        try: os.remove(f)                                                                   # 半截/损坏 ⇒ 删掉重算, 不让续跑崩
        except OSError: pass
        return None


def entry_id(seat, pre): return '%d|%s' % (seat, '|'.join(pre))
def eseed(eid): return 1500000 + int(hashlib.md5(eid.encode()).hexdigest()[:6], 16) % 400000
def futures(eid, pre):
    rng = random.Random(eseed(eid)); return [list(pre) + [rng.choice(SHOPS) for _ in range(8 - len(pre))] for _ in range(F)]


def cand_list(tr):
    ch = tr['chosen']; order = [x for x in tr['order'] if x != ch]
    if PRIOR:
        pri = sorted([x for x in order if PRIOR.get(str(x), {}).get('n', 0) >= 10], key=lambda x: (-PRIOR[str(x)]['wr'], -PRIOR[str(x)]['mean']))[:PRIOR_K]
        rest = [x for x in order if x not in pri][:max(0, TOPN - len(pri))]
        return ([ch] if ch is not None else []) + rest + pri
    return ([ch] if ch is not None else []) + order[:TOPN]


def trace_job(args):
    eid, seat, pre = args; f = '%s/%s_trace.json' % (WD, eid.replace('|', '_'))
    if os.path.exists(f):
        x = _load(f)
        if x is not None: return x
    sh = futures(eid, pre)[0]; r = H.play(eseed(eid), sh, 1 - seat)
    vals = (r.get('vals') or {}); vals = vals.get(str(STEP), vals.get(STEP, {}))
    chosen = next((x['to'] for x in r['repicks'] if x['step'] == STEP), None)
    order = [int(k) for k, v in sorted(vals.items(), key=lambda kv: -kv[1])]
    key = r.get('key_at')
    known = list((((r.get('obs_at') or {}).get('town') or {}).get('unlocked_shops')) or [])
    x = {'eid': eid, 'seat': seat, 'pre': pre, 'key': key, 'known': known, 'chosen': chosen, 'order': order[:24], 'margin0': r['margin'], 'won0': r['won']}
    _dump(x, f); return x


SAVE_TAPES = os.environ.get('SAVE_TAPES', '0') == '1'; WDT = WD + '_tapes'
if SAVE_TAPES: os.makedirs(WDT, exist_ok=True)


def cand_job(args):
    eid, seat, pre, k, rid = args; f = '%s/%s_f%d_%d.json' % (WD, eid.replace('|', '_'), k, rid); ft = '%s/%s_f%d_%d.json' % (WDT, eid.replace('|', '_'), k, rid)
    if os.path.exists(f) and (not SAVE_TAPES or os.path.exists(ft)):
        x = _load(f)
        if x is not None: return x
    sh = futures(eid, pre)[k]; op = OPP_MIX[k % len(OPP_MIX)] if OPP_MIX else None
    r = H.play(eseed(eid), sh, 1 - seat, force={STEP: rid}, opp_path=op)
    x = {'eid': eid, 'k': k, 'rid': rid, 'margin': r['margin'], 'won': r['won'], 'shops': sh, 'opp': os.path.basename(op or H.OPP)}; _dump(x, f)
    if SAVE_TAPES: _dump(dict(x, my_tape=r['my_tape'], opp_tape=r['opp_tape'], key_at=r.get('key_at'), repicks=r['repicks']), ft)
    return x


if __name__ == '__main__':
    if ENTRIES.startswith('list:'):
        ents = [(entry_id(s, tuple(p)), s, list(p)) for s, p in json.load(open(ENTRIES[5:]))]
    elif ENTRIES.startswith('pool:'):
        ents = {}
        for f in glob.glob(ENTRIES[5:] + '/*.json'):
            r = json.load(open(f)); seat = 1 - int(r['seat']); pre = tuple(r['shops'][:NK]); ents[entry_id(seat, pre)] = (seat, pre)
        ents = [(k, v[0], list(v[1])) for k, v in sorted(ents.items())]
    else:
        ents = [(entry_id(s, p), s, list(p)) for s in (0, 1) for p in itertools.product(SHOPS, repeat=NK)]
    done = [e for e in ents if os.path.exists('%s/%s_trace.json' % (WD, e[0].replace('|', '_')))]
    todo = [e for e in ents if e not in done][:LIMIT]; ents = done + todo
    print('book %s: 条目 %d(已有追踪 %d, 本次 %d), F=%d TOPN=%d' % (OTAG, len(ents), len(done), len(todo), F, TOPN), flush=True); t0 = time.time()
    with mp.Pool(NPROC, maxtasksperchild=4) as pool: traces = pool.map(trace_job, ents, chunksize=1) if ents else []
    print('  追踪完成 [%.0fs]' % (time.time() - t0), flush=True)
    tasks = []
    for tr in traces:
        rids = cand_list(tr)
        for k in range(F):
            for rid in rids:
                if not os.path.exists('%s/%s_f%d_%d.json' % (WD, tr['eid'].replace('|', '_'), k, rid)) or (SAVE_TAPES and not os.path.exists('%s/%s_f%d_%d.json' % (WDT, tr['eid'].replace('|', '_'), k, rid))): tasks.append((tr['eid'], tr['seat'], tr['pre'], k, rid))
    if os.environ.get('TRACE_ONLY', '0') == '1': print('  只追踪(TRACE_ONLY), 完成 [%.0fs]' % (time.time() - t0)); sys.exit(0)
    print('  候选续跑待跑 %d' % len(tasks), flush=True)
    if tasks:
        with mp.Pool(NPROC, maxtasksperchild=4) as pool: pool.map(cand_job, tasks, chunksize=1)
    # 0924 期望-n 断言(审计:静默丢弃不完整条目 + 照常出汇总 = 假 PASS 的生成方式):
    exp_e = len(traces); exp_c = 0; have_c = 0; part = 0; nokey = 0; nochoice = 0
    for tr in traces:
        rids = cand_list(tr); ok = True; nochoice += (len(rids) < 2)          # 216 层本来无可选(<2 候选)⇒ 不可能有表项, 单独报, 免得看起来像 n 悄悄变小
        for rid in rids:
            for k in range(F):
                exp_c += 1
                if os.path.exists('%s/%s_f%d_%d.json' % (WD, tr['eid'].replace('|', '_'), k, rid)): have_c += 1
                else: ok = False
        part += (not ok); nokey += (not tr.get('key'))
    print('  【期望-n】条目 期望 %d / 不完整 %d / 缺 d9 键 %d / 无可选(<2 候选)%d ⇒ 应有表项 %d | 候选续跑 期望 %d / 实有 %d (F=%d TOPN=%d)' % (exp_e, part, nokey, nochoice, exp_e - nochoice, exp_c, have_c, F, TOPN), flush=True)
    COMPLETE = (part == 0 and have_c == exp_c and exp_e > 0)
    if not COMPLETE and os.environ.get('ALLOW_PARTIAL', '0') != '1':
        OUT = OUT[:-5] + '.partial.json' if OUT.endswith('.json') else OUT + '.partial'
        print('  ⛔ 表不完整 —— 只写诊断用 %s, 不写正式表;退出码 3' % OUT, flush=True)
    # 汇总成表(含之前所有已完成条目)
    book = json.load(open(OUT)) if os.path.exists(OUT) else {'step': STEP, 'nk': NK, 'opp': OTAG, 'F': F, 'entries': {}}
    book['nk'] = NK
    for tf in glob.glob(WD + '/*_trace.json'):
        tr = json.load(open(tf)); sc = {}
        for f_ in glob.glob('%s/%s_f0_*.json' % (WD, tr['eid'].replace('|', '_'))):          # 汇总时收所有已评估过的候选(不同协议的候选并集), 要求 F 条未来齐全
            rid = int(os.path.basename(f_).rsplit('_', 1)[1][:-5])
            fs = ['%s/%s_f%d_%d.json' % (WD, tr['eid'].replace('|', '_'), k, rid) for k in range(F)]
            if all(os.path.exists(f) for f in fs): ms = [json.load(open(f))['margin'] for f in fs]; sc[rid] = sum(ms) / len(ms)
        if len(sc) < 2 or not tr.get('key'): continue
        best = max(sc, key=lambda x: (sc[x], x == tr['chosen']))
        book['entries']['%s|%s' % (tr['eid'], tr['key'])] = {'rid': best, 'mean': sc[best], 'chosen': tr['chosen'], 'chosen_mean': sc.get(tr['chosen']), 'cands': {str(k): v for k, v in sc.items()}, 'known': tr['known']}
    json.dump(book, open(OUT, 'w'), indent=0)
    ne = len(book['entries']); nchg = sum(1 for v in book['entries'].values() if v['rid'] != v['chosen'])
    print('  表 %s: %d 条目(期望 %d), 换选 %d 条(%.0f%%), 平均提升 %+.0f  [%.0fs]' % (OUT, ne, exp_e, nchg, 100 * nchg / max(1, ne), sum((v['mean'] - (v['chosen_mean'] or 0)) for v in book['entries'].values()) / max(1, ne), time.time() - t0))
    if not COMPLETE: sys.exit(3)
