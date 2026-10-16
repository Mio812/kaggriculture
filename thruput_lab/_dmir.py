import os, sys, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV='/home/mio/kaggriculture/dev'
def play(mf,kn,of,seed,seat):
    a=GA.load_agent(os.path.join(DEV,mf),'c')
    if kn: a._P.update(kn)
    b=GA.load_agent(os.path.join(DEV,of),'o')
    g=kagsim.Game(seed)
    for _ in range(719):
        if seat==0: g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
        else: g.step(b.agent(g.observe(0)), a.agent(g.observe(1)))
    o=g.observe(seat); return o['farms'][seat]['money'], o['farms'][1-seat]['money']
dm=[]; dg=[]; cw=0; bw=0
for i in range(48):
    sd=1600000+37*i
    for seat in (0,1):
        cm,co=play('vN41a.py',{'dig_val_mode':1},'vN22a.py',sd,seat)
        rm,ro=play('vN22a.py',{},'vN22a.py',sd,seat)
        dm.append(cm-rm); dg.append((cm-co)-(rm-ro)); cw+= cm>co; bw+= rm>ro
n=len(dm); f=lambda v:(st.mean(v), st.stdev(v)/(n**0.5))
m1,s1=f(dm); m2,s2=f(dg)
print('D_P4 mirror n=%d | dMoney %+.0f (SE %.0f, %.1fSE) | dMargin %+.0f (SE %.0f, %.1fSE) | wins %d/%d base %d/%d'
      % (n,m1,s1,abs(m1)/s1,m2,s2,abs(m2)/s2,cw,n,bw,n))
