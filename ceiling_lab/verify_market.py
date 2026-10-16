"""End-to-end check of the market simulation against the engine:
buy N wheat at step 0, sell them back at step 1 (after the town has drained wheat once),
and compare the engine's money delta with the model's prediction."""
import sys
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import kagsim, mkt

PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
for N in (20, 60, 95):
    g = kagsim.Game(999)
    g.step({'farmer': ['PASS'], 'hands': [], 'market': [['BUY_PRODUCT', 'WHEAT', N]]}, PASS)
    o = g.observe(0); m1 = o['farms'][0]['money']; inv1 = o['market']['inventory']['WHEAT']
    g.step({'farmer': ['PASS'], 'hands': [], 'market': [['SELL', 'WHEAT', N]]}, PASS)
    o = g.observe(0); m2 = o['farms'][0]['money']; inv2 = o['market']['inventory']['WHEAT']

    # model
    inv = float(mkt.I0)
    cost = 0.0
    for _ in range(N):
        cost += mkt.price('WHEAT', inv - 1); inv -= 1
    # step-0 town consume: shops (none unlocked yet) + centre (1 of each)
    inv -= 1
    rev = 0.0
    for _ in range(N):
        p = mkt.price('WHEAT', inv); rev += p
        if p > 1: inv += 1
    print(f"N={N:3d}  engine: money 3000 -> {m1:.0f} -> {m2:.0f} (net {m2-3000:+.0f}), "
          f"inv {inv1} -> {inv2}")
    print(f"       model : cost {cost:.0f}, revenue {rev:.0f} (net {rev-cost:+.0f}), "
          f"final inv {inv:.0f}")
    assert abs((m2 - 3000) - (rev - cost)) < 1e-6, "MISMATCH"
print("market model matches the engine exactly on buy/sell round-trips.")
