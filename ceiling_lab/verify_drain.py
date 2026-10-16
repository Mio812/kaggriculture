"""Verify the drain / price model against the real fast engine: both players PASS,
watch market inventory + prices for 719 steps over several seeds."""
import sys, statistics
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import kagsim
import mkt

PASS = {'farmer': [['PASS']], 'hands': [], 'market': []}
seeds = [300001, 1500000, 1400000, 7, 424242]
rows = {}
for sd in seeds:
    g = kagsim.Game(sd)
    while not g.done:
        g.step(PASS, PASS)
    o = g.observe(0)
    inv = o['market']['inventory']
    rows[sd] = dict(inv)
    shops = o['town']['unlocked_shops']
    print(sd, 'shops:', sorted(shops))

print()
hdr = f"{'item':12s} {'model I0-drain':>14s} " + " ".join(f"{s:>9d}" for s in seeds) + f" {'mean':>8s}"
print(hdr); print('-' * len(hdr))
for it in mkt.ITEMS:
    obs = [rows[s][it] for s in seeds]
    print(f"{it:12s} {mkt.I0-mkt.CUM_DRAIN[it]:14.1f} " +
          " ".join(f"{v:9d}" for v in obs) + f" {statistics.mean(obs):8.1f}")

print()
print("price at that inventory (model vs engine, per seed)")
for it in mkt.ITEMS:
    mp = mkt.price(it, mkt.I0 - mkt.CUM_DRAIN[it])
    eng = [mkt.price(it, rows[s][it]) for s in seeds]
    print(f"{it:12s} model {mp:5d}   engine {eng}")

# also check price fn agreement directly against engine-reported prices
g = kagsim.Game(300001)
for _ in range(200):
    g.step(PASS, PASS)
o = g.observe(0)
bad = 0
for it, invv in o['market']['inventory'].items():
    if mkt.price(it, invv) != o['market']['prices'][it]:
        bad += 1
        print('PRICE MISMATCH', it, invv, mkt.price(it, invv), o['market']['prices'][it])
print('price-function mismatches after 200 steps:', bad)
