p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()
if 'def addrow' not in s:
    s = s.replace(
        "    rows, rhs, eq_rows, eq_rhs = [], [], [], []",
        "    rows, rhs, eq_rows, eq_rhs = [], [], [], []\n"
        "    tags = []\n\n"
        "    def addrow(r, b, tag):\n"
        "        rows.append(r); rhs.append(b); tags.append(tag)\n")
    pairs = [
        ("            rows.append(r); rhs.append(float(w))",
         "            addrow(r, float(w), 'tranche')"),
        ("        rows.append(r); rhs.append(avail - fixed)",
         "        addrow(r, avail - fixed, 'labour_d%d' % t)"),
        ("        rows.append(r); rhs.append(float(tiles_now) - used)",
         "        addrow(r, float(tiles_now) - used, 'tiles_d%d' % t)"),
        ("        rows.append(r); rhs.append(0.0)\n    for q in range(3):",
         "        addrow(r, 0.0, 'landorder')\n    for q in range(3):"),
        ("        rows.append(r); rhs.append(1.0)",
         "        addrow(r, 1.0, 'landonce')"),
        ("        rows.append(r); rhs.append(float(SHED))",
         "        addrow(r, float(SHED), 'shed_d%d' % di)"),
        ("            rows.append(r); rhs.append(base - const)",
         "            addrow(r, base - const, 'sellavail_d%d' % t)"),
        ("        rows.append(cum.copy()); rhs.append(float(cash0))",
         "        addrow(cum.copy(), float(cash0), 'cash_d%d' % t)"),
    ]
    for a, b in pairs:
        assert a in s, a[:60]
        s = s.replace(a, b)
    s = s.replace(
        "                fix_plan=None, hands_cap=None, verbose=False):",
        "                fix_plan=None, hands_cap=None, elastic=False, verbose=False):")
    s = s.replace(
        "    res = linprog(c, A_ub=csr_matrix(np.array(rows)), b_ub=np.array(rhs),",
        "    if elastic:\n"
        "        M = len(rows)\n"
        "        A = np.hstack([np.array(rows), -np.eye(M)])\n"
        "        c = np.concatenate([c, np.full(M, 1e5)])\n"
        "        lb = np.concatenate([lb, np.zeros(M)])\n"
        "        ub = np.concatenate([ub, np.full(M, np.inf)])\n"
        "        eq_rows = [np.concatenate([r, np.zeros(M)]) for r in eq_rows]\n"
        "        rows = list(A)\n"
        "    res = linprog(c, A_ub=csr_matrix(np.array(rows)), b_ub=np.array(rhs),")
    s = s.replace(
        "    if not res.success:\n        return dict(ok=False, msg=res.message)",
        "    if not res.success:\n        return dict(ok=False, msg=res.message)\n"
        "    if elastic:\n"
        "        M = len(tags); sl = res.x[-M:]\n"
        "        viol = {}\n"
        "        for tg, v in zip(tags, sl):\n"
        "            if v > 1e-6:\n"
        "                viol[tg] = viol.get(tg, 0.0) + v\n"
        "        return dict(ok=True, elastic=True, viol=viol)")
    open(p, 'w').write(s)
    print('patched')
else:
    print('already patched')
