"""Replace dense row construction with sparse rows + a module-level matrix cache.
The constraint MATRIX depends only on (start_day, alpha, eff, logi, max_hands, yield_mult);
opponent, prices, cash and the pre-existing farm state enter only through c / bounds / rhs.
"""
p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()

if 'class SRow' not in s:
    helper = '''

class SRow(dict):
    """Sparse constraint row: dict {column: coefficient}."""
    __slots__ = ()

    def __setitem__(self, k, v):
        if isinstance(k, slice):
            for i in range(k.start, k.stop):
                if v:
                    dict.__setitem__(self, i, v)
            return
        if v:
            dict.__setitem__(self, k, v)
        elif k in self:
            dict.__delitem__(self, k)

    def __getitem__(self, k):
        return dict.get(self, k, 0.0)

    def copy(self):
        r = SRow()
        dict.update(r, self)
        return r


def _to_csr(rows, ncol):
    from scipy.sparse import coo_matrix
    import numpy as _np
    ri, ci, vv = [], [], []
    for i, r in enumerate(rows):
        for cix, v in r.items():
            if v:
                ri.append(i); ci.append(cix); vv.append(v)
    if not ri:
        return coo_matrix((len(rows), ncol)).tocsr()
    return coo_matrix((_np.array(vv, float),
                       (_np.array(ri), _np.array(ci))),
                      shape=(len(rows), ncol)).tocsr()


_MATRIX_CACHE = {}


def prebuild_matrices(days=range(NDAY), **kw):
    """Build and cache the constraint matrix for every start_day (call once at game
    start).  Returns the number of cached matrices."""
    for d in days:
        solve_daily(start_day=int(d), _cache_only=True, **kw)
    return len(_MATRIX_CACHE)
'''
    s = s.replace('\ndef offsets(', helper + '\n\ndef offsets(')

    s = s.replace("    def R():\n        return np.zeros(NV)",
                  "    def R():\n        return SRow()")
    s = s.replace("    c = np.zeros(NV)\n    lb = np.zeros(NV)",
                  "    ckey = (start_day, alpha, eff, logi, max_hands, yield_mult, tiles0)\n"
                  "    cached = _MATRIX_CACHE.get(ckey)\n"
                  "    c = np.zeros(NV)\n    lb = np.zeros(NV)")
    s = s.replace("    res = linprog(c, A_ub=csr_matrix(np.array(rows)), b_ub=np.array(rhs),\n"
                  "                  A_eq=csr_matrix(np.array(eq_rows)), b_eq=np.array(eq_rhs),\n"
                  "                  bounds=list(zip(lb, ub)), method=\"highs\")",
                  "    if cached is None:\n"
                  "        A_ub_m = _to_csr(rows, NV); A_eq_m = _to_csr(eq_rows, NV)\n"
                  "        _MATRIX_CACHE[ckey] = (A_ub_m, A_eq_m, list(tags))\n"
                  "    else:\n"
                  "        A_ub_m, A_eq_m, _ = cached\n"
                  "    if _cache_only:\n"
                  "        return dict(ok=True, cached=True)\n"
                  "    res = linprog(c, A_ub=A_ub_m, b_ub=np.array(rhs),\n"
                  "                  A_eq=A_eq_m, b_eq=np.array(eq_rhs),\n"
                  "                  bounds=list(zip(lb, ub)), method=\"highs\")")
    s = s.replace("                move_alpha=None, move_fixed=None, verbose=False):",
                  "                move_alpha=None, move_fixed=None, _cache_only=False,\n"
                  "                verbose=False):")
    # elastic path still needs dense; guard it
    s = s.replace("    if elastic:\n        M = len(rows)\n"
                  "        A = np.hstack([np.array(rows), -np.eye(M)])",
                  "    if elastic:\n        M = len(rows)\n"
                  "        dense = np.zeros((M, NV))\n"
                  "        for _i, _r in enumerate(rows):\n"
                  "            for _cix, _v in _r.items():\n"
                  "                dense[_i, _cix] = _v\n"
                  "        A = np.hstack([dense, -np.eye(M)])")
    s = s.replace("        eq_rows = [np.concatenate([r, np.zeros(M)]) for r in eq_rows]\n"
                  "        rows = list(A)",
                  "        deq = np.zeros((len(eq_rows), NV))\n"
                  "        for _i, _r in enumerate(eq_rows):\n"
                  "            for _cix, _v in _r.items():\n"
                  "                deq[_i, _cix] = _v\n"
                  "        eq_rows = list(np.hstack([deq, np.zeros((len(eq_rows), M))]))\n"
                  "        rows = list(A)\n"
                  "        cached = None")
    # elastic uses the dense path -> restore the dense linprog call for it
    s = s.replace("    if cached is None:\n        A_ub_m = _to_csr(rows, NV)",
                  "    if elastic:\n"
                  "        res = linprog(c, A_ub=csr_matrix(np.array(rows)), b_ub=np.array(rhs),\n"
                  "                      A_eq=csr_matrix(np.array(eq_rows)), b_eq=np.array(eq_rhs),\n"
                  "                      bounds=list(zip(lb, ub)), method=\"highs\")\n"
                  "        if not res.success:\n"
                  "            return dict(ok=False, msg=res.message)\n"
                  "        M = len(tags); sl = res.x[-M:]\n"
                  "        viol = {}\n"
                  "        for tg, v in zip(tags, sl):\n"
                  "            if v > 1e-6:\n"
                  "                viol[tg] = viol.get(tg, 0.0) + v\n"
                  "        return dict(ok=True, elastic=True, viol=viol)\n"
                  "    if cached is None:\n        A_ub_m = _to_csr(rows, NV)")
    open(p, 'w').write(s)
    print('patched sparse + cache')
else:
    print('already')
