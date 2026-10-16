p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/plan_from_lp.py'
s = open(p).read()
if 'def solve_robust' not in s:
    fn = '''def solve_robust(**kw):
    """Never return without a plan.  A live mid-game state can be genuinely infeasible for
    the strict model (e.g. a herd whose next-day feed cannot come out of the shed), and an
    in-game replanner must still emit something: diagnose why, then retry with the binding
    state constraints loosened, reporting what was relaxed."""
    S = DL.solve_daily(**kw)
    if S.get('ok'):
        S['relaxations'] = []
        return S
    diag = DL.solve_daily(elastic=True, viol_only=True, **kw)
    viol = diag.get('viol', {}) if diag.get('ok') else {}
    for tag, relax in (('opening shed stock dropped', dict(start_stock=None)),
                       ('opening cash x3', dict(cash0=kw.get('cash0', 3000) * 3)),
                       ('both', dict(start_stock=None,
                                     cash0=kw.get('cash0', 3000) * 3))):
        k2 = dict(kw); k2.update(relax)
        S = DL.solve_daily(**k2)
        if S.get('ok'):
            S['relaxations'] = [tag]
            S['infeasibility'] = viol
            return S
    return dict(ok=False, infeasibility=viol)


'''
    s = s.replace('def build_plan(S, sell_hour=21, meta=None):', fn +
                  'def build_plan(S, sell_hour=21, meta=None):')
    s = s.replace('    S = DL.solve_daily(**kw)\n    if not S[\'ok\']:',
                  '    S = solve_robust(**kw)\n    if not S[\'ok\']:')
    open(p, 'w').write(s)
    print('added solve_robust')
else:
    print('already')
