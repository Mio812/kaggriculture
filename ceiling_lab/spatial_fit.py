"""Fit the simplest defensible spatial model:  moves_day = a*visits + b*units + c*shedtrips
plus alternatives, and report residuals on both streams."""
import pickle
import numpy as np

S = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/spatial.pkl', 'rb'))


def fit(X, y, names):
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ coef
    resid = y - pred
    ss = 1 - (resid ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return coef, pred, resid, ss


MODELS = {
    'M1  a*visits':                       lambda r: [r['visits']],
    'M2  a*visits + b*units':             lambda r: [r['visits'], r['units']],
    'M3  a*visits + b*units + c*shed':    lambda r: [r['visits'], r['units'], r['shedtrips']],
    'M4  a*visits + b*units*dist':        lambda r: [r['visits'], r['units'] * 2.0],
    'M5  a*visits + b*tiles + c*units':   lambda r: [r['visits'], r['tiles'], r['units']],
}

print('fit on each stream separately, then pooled (30 days each, day 0-29)')
for R in S + [{'label': 'POOLED', 'rows': S[0]['rows'] + S[1]['rows']}]:
    rows = [r for r in R['rows'] if r['visits'] > 0]
    y = np.array([r['moves'] for r in rows], float)
    print(f"\n--- {R['label']}  (n={len(rows)} days, total moves {y.sum():.0f}) ---")
    for name, f in MODELS.items():
        X = np.array([f(r) for r in rows], float)
        coef, pred, resid, ss = fit(X, y, name)
        print(f"  {name:32s} coef {np.round(coef, 3)}  R2 {ss:.3f}  "
              f"MAE {np.abs(resid).mean():6.1f}  worst {np.abs(resid).max():6.1f}  "
              f"bias {resid.mean():+6.1f}")

print('\n=== chosen model M2: moves = ALPHA*visits + BETA*units ===')
out = {}
for R in S + [{'label': 'POOLED', 'rows': S[0]['rows'] + S[1]['rows']}]:
    rows = [r for r in R['rows'] if r['visits'] > 0]
    y = np.array([r['moves'] for r in rows], float)
    X = np.array([[r['visits'], r['units']] for r in rows], float)
    coef, pred, resid, ss = fit(X, y, 'M2')
    out[R['label']] = coef
    print(f"  {R['label']:8s} ALPHA={coef[0]:.3f} moves/visit   BETA={coef[1]:.3f} "
          f"moves/unit-day   R2={ss:.3f}  MAE={np.abs(resid).mean():.1f} moves/day "
          f"({100*np.abs(resid).mean()/y.mean():.0f}% of the daily mean)")

print('\nresiduals by season phase (POOLED M2):')
rows = [r for r in S[0]['rows'] + S[1]['rows'] if r['visits'] > 0]
y = np.array([r['moves'] for r in rows], float)
X = np.array([[r['visits'], r['units']] for r in rows], float)
coef, pred, resid, _ = fit(X, y, 'M2')
for lo, hi in ((0, 5), (6, 12), (13, 22), (23, 29)):
    m = [i for i, r in enumerate(rows) if lo <= r['day'] <= hi]
    print(f"  days {lo:2d}-{hi:2d}: mean actual {y[m].mean():6.1f}  predicted "
          f"{pred[m].mean():6.1f}  bias {resid[m].mean():+6.1f}")

print('\nper-visit travel by task mix (POOLED): does animal work walk less than crop work?')
for R in S:
    rows = R['rows']
    va = sum(r['vis_animal'] for r in rows); vc = sum(r['vis_crop'] for r in rows)
    vh = sum(r['vis_harvest'] for r in rows)
    print(f"  {R['label']:6s} visits: crop {vc}  animal {va}  harvest {vh}   "
          f"total moves {sum(r['moves'] for r in rows)}  "
          f"outbound {sum(r['outbound'] for r in rows)}  "
          f"between {sum(r['between'] for r in rows)}")
# separate alpha for animal vs crop visits
rows = [r for r in S[0]['rows'] + S[1]['rows'] if r['visits'] > 0]
y = np.array([r['moves'] for r in rows], float)
X = np.array([[r['vis_crop'] + r['vis_harvest'], r['vis_animal'], r['units']]
              for r in rows], float)
coef, pred, resid, ss = fit(X, y, 'split')
print(f"  split model: crop/harvest visit {coef[0]:.2f} moves, animal visit {coef[1]:.2f} "
      f"moves, per unit-day {coef[2]:.2f}   R2 {ss:.3f} MAE {np.abs(resid).mean():.1f}")
