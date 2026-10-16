# r5s4 与 vN22a 的同格畜舍连做: 记录每个单位在同一格上连续做的畜类动作序列(FEED/CARE/COLLECT_FERTILIZER).
import os, sys, json, glob, collections, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
A = {'FEED': 'F', 'CARE': 'C', 'COLLECT_FERTILIZER': 'G'}
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
TAPES = [t for t in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json')) if '105472346' in t or '105480369' in t]
ARMS = [('vN22a', 'vN22a.py', None), ('r5s4', 'v_r5s4pkg.py', None)]
if len(sys.argv) > 1:
    ARMS += [(x.split('|')[0], 'vN30a.py', json.loads(x.split('|')[1])) for x in sys.argv[1:]]
for lb, f, kn in ARMS:
    seqs = collections.Counter(); runlen = []
    for tp in TAPES:
        os.environ['TAPE_FILE'] = tp
        a = GA.load_agent(os.path.join(DEV, f), 'c')
        if kn: a._P.update(kn)
        b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
        g = kagsim.Game(json.load(open(tp))['seed'])
        cur = {}
        for t in range(719):
            o = g.observe(0); me = o['farms'][0]
            pos = [tuple(me['farmer'])] + [tuple(x) for x in me['hands']]
            act = a.agent(o); ops = [act.get('farmer')] + list(act.get('hands') or [])
            for ui, u in enumerate(ops):
                if not u or ui >= len(pos): continue
                k = u[0]
                if k in A:
                    p = pos[ui]
                    if cur.get(ui) and cur[ui][0] == p: cur[ui][1].append(A[k])
                    else:
                        if cur.get(ui): seqs[''.join(cur[ui][1])] += 1; runlen.append(len(cur[ui][1]))
                        cur[ui] = [p, [A[k]]]
                elif k not in MOVES:
                    if cur.get(ui): seqs[''.join(cur[ui][1])] += 1; runlen.append(len(cur[ui][1])); cur[ui] = None
            g.step(act, b.agent(g.observe(1)))
        for ui, v in cur.items():
            if v: seqs[''.join(v[1])] += 1; runlen.append(len(v[1]))
    tot = sum(seqs.values())
    print('%-7s 同格畜类连做段 %d 段/2局, 平均段长 %.2f 个动作 (F=喂 C=照料 G=收肥)' % (lb, tot, st.mean(runlen)))
    print('        %s' % '  '.join('%s:%d(%.0f%%)' % (s, n, 100.0*n/tot) for s, n in seqs.most_common(10)))
