p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()
old = '''    if _cache_only:
        return dict(ok=True, cached=True)
    res = linprog(c, A_ub=A_ub_m, b_ub=np.array(rhs),
                  A_eq=A_eq_m, b_eq=np.array(eq_rhs),
                  bounds=list(zip(lb, ub)), method="highs")
    if not res.success:
        if safe and not elastic:'''
new = '''    if _cache_only:
        return dict(ok=True, cached=True)
    if not elastic:
        res = linprog(c, A_ub=A_ub_m, b_ub=np.array(rhs),
                      A_eq=A_eq_m, b_eq=np.array(eq_rhs),
                      bounds=list(zip(lb, ub)), method="highs")
    if not elastic and not res.success:
        if safe and not elastic:'''
if old in s:
    s = s.replace(old, new, 1)
    print('guard applied')
else:
    print('ANCHOR MISSING -- guard NOT applied')

dead = '''    if elastic:
        M = len(tags); sl = res.x[-M:]
        viol = {}
        for tg, v in zip(tags, sl):
            if v > 1e-6:
                viol[tg] = viol.get(tg, 0.0) + v
        if viol_only:
            return dict(ok=True, elastic=True, viol=viol)
        res.x = res.x[:-M]
        _relaxed = viol
    duals = {}'''
if dead in s:
    s = s.replace(dead, '    duals = {}', 1)
    print('removed duplicate elastic post-block')
open(p, 'w').write(s)
