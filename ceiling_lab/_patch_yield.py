p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()
if 'yield_mult' not in s:
    s = s.replace(
        "                fix_plan=None, hands_cap=None, elastic=False, verbose=False):",
        "                fix_plan=None, hands_cap=None, elastic=False, yield_mult=1.0,\n"
        "                verbose=False):")
    s = s.replace(
        "    CL = crop_lines()\n    days = list(range(start_day, NDAY))\n    ND = len(days)",
        "    CL = crop_lines()\n"
        "    if yield_mult != 1.0:\n"
        "        for _L in CL.values():\n"
        "            _L['prod'] = {t: {i: v * yield_mult for i, v in dd.items()}\n"
        "                          for t, dd in _L['prod'].items()}\n"
        "    days = list(range(start_day, NDAY))\n    ND = len(days)")
    s = s.replace(
        "    _APROF = ", "    _APROF_UNUSED = ")   # no-op guard
    s = s.replace(
        "        for A in ANI:\n            a = idx[(\"m\", A)]\n"
        "            for dj, d in enumerate(days):\n                if d <= t:\n"
        "                    pr = _APROF[(A, d)]\n"
        "                    r[a + dj] += sign_prod * pr[\"prod\"].get(t, {}).get(it, 0)\n"
        "                    r[a + dj] += sign_use * pr[\"use\"].get(t, {}).get(it, 0)",
        "        for A in ANI:\n            a = idx[(\"m\", A)]\n"
        "            for dj, d in enumerate(days):\n                if d <= t:\n"
        "                    pr = _APROF[(A, d)]\n"
        "                    r[a + dj] += sign_prod * pr[\"prod\"].get(t, {}).get(it, 0) * (\n"
        "                        yield_mult if it != 'FERTILIZER' else 1.0)\n"
        "                    r[a + dj] += sign_use * pr[\"use\"].get(t, {}).get(it, 0)")
    open(p, 'w').write(s)
    print('patched yield_mult')
else:
    print('already')
