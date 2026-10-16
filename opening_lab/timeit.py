import os, sys, time, glob, json
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
os.environ['TAPE_FILE'] = TAPES[0]
t0 = time.time()
a = GA.load_agent(os.path.join(DEV, 'vN18c.py'), 'c')
b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
seed = json.load(open(TAPES[0]))['seed']
g = kagsim.Game(seed)
for _ in range(719):
    g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
f = g.observe(0)['farms']
print('one tape game %.1fs  me=%.0f opp=%.0f' % (time.time() - t0, f[0]['money'], f[1]['money']))
t0 = time.time()
a = GA.load_agent(os.path.join(DEV, 'vN18c.py'), 'c')
b = GA.load_agent(os.path.join(DEV, 'vN18c.py'), 'o')
g = kagsim.Game(1510000)
for _ in range(719):
    g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
f = g.observe(0)['farms']
print('one mirror game %.1fs  s0=%.0f s1=%.0f' % (time.time() - t0, f[0]['money'], f[1]['money']))
