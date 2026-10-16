"""Does the recommended rule fit in the 100-unit shed?  (T6 died on exactly this.)"""
import pickle, sys, os, glob, json
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
import numpy as np
import mkt
from derive_feasible import delay_to

DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
R = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/hourly.pkl', 'rb'))


def shed_trace(tape):
    os.environ['TAPE_FILE'] = tape
    seed = json.load(open(tape))['seed']
    A = GA.load_agent(f'{DEV}/vN22a.py', 'c')
    B = GA.load_agent(f'{DEV}/tape_agent.py', 'o')
    g = kagsim.Game(seed)
    tot = []
    for t in range(719):
        o0 = g.observe(0)
        tot.append(sum(o0['private']['shed'].values()))
        g.step(A.agent(o0) or {}, B.agent(g.observe(1)) or {})
    return tot


RULES = {
    'STRAWBERRY->h17 + TOMATO/EGG->h21':
        lambda s: delay_to(delay_to(s, ['STRAWBERRY'], [17]), ['TOMATO', 'EGG'], [21]),
    'all->h21 (T6)': lambda s: delay_to(s, list(mkt.ITEMS), [21]),
}
print(f"{'tape':22s} {'parent peak':>11s} " +
      ' '.join(f"{k[:26]:>28s}" for k in RULES))
for g in R[:6]:
    tape = [t for t in TAPES if os.path.basename(t) == g['tape']][0]
    tot = shed_trace(tape)
    line = f"{g['tape'][:20]:22s} {max(tot):11d} "
    for name, f in RULES.items():
        m = f(g['sells'][0])
        peak = 0
        for d in range(30):
            held = 0
            for h in range(24):
                t = d * 24 + h
                if t >= 719:
                    break
                held += sum(g['sells'][0][it][t] - m[it][t] for it in mkt.ITEMS)
                peak = max(peak, tot[t] + held)
        line += f"{('peak %d %s' % (peak, 'OK' if peak <= 100 else 'OVER')):>28s} "
    print(line)
