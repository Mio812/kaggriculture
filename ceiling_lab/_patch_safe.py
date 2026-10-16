p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()
if 'relaxed=' not in s:
    # elastic branch: keep going and produce a real plan, reporting what it relaxed
    s = s.replace(
        "        M = len(tags); sl = res.x[-M:]\n"
        "        viol = {}\n"
        "        for tg, v in zip(tags, sl):\n"
        "            if v > 1e-6:\n"
        "                viol[tg] = viol.get(tg, 0.0) + v\n"
        "        return dict(ok=True, elastic=True, viol=viol)\n",
        "        M = len(tags); sl = res.x[-M:]\n"
        "        viol = {}\n"
        "        for tg, v in zip(tags, sl):\n"
        "            if v > 1e-6:\n"
        "                viol[tg] = viol.get(tg, 0.0) + v\n"
        "        if viol_only:\n"
        "            return dict(ok=True, elastic=True, viol=viol)\n"
        "        res.x = res.x[:-M]\n"
        "        _relaxed = viol\n")
    s = s.replace("                move_alpha=None, move_fixed=None, _cache_only=False,\n"
                  "                verbose=False):",
                  "                move_alpha=None, move_fixed=None, _cache_only=False,\n"
                  "                viol_only=False, safe=False, verbose=False):")
    s = s.replace("    alpha = MOVE_ALPHA if move_alpha is None else move_alpha",
                  "    _relaxed = {}\n"
                  "    alpha = MOVE_ALPHA if move_alpha is None else move_alpha")
    # safe mode: if the strict solve is infeasible, redo it elastically
    s = s.replace("    if not res.success:\n        return dict(ok=False, msg=res.message)\n"
                  "    if elastic:",
                  "    if not res.success:\n"
                  "        if safe and not elastic:\n"
                  "            kw = dict(opp_daily=opp_daily, objective=objective,\n"
                  "                      start_day=start_day, cash0=cash0, eff=eff,\n"
                  "                      logi=logi, max_hands=max_hands, tiles0=tiles0,\n"
                  "                      start_stock=start_stock, start_state=start_state,\n"
                  "                      fix_plan=fix_plan, hands_cap=hands_cap,\n"
                  "                      yield_mult=yield_mult, move_alpha=move_alpha,\n"
                  "                      move_fixed=move_fixed, elastic=True)\n"
                  "            return solve_daily(**kw)\n"
                  "        return dict(ok=False, msg=res.message)\n"
                  "    if elastic:")
    s = s.replace("    return dict(ok=True, res=res, x=x, idx=idx, days=days, lines=lines, ANI=ANI, CL=CL, duals=duals, tags=tags,",
                  "    return dict(ok=True, relaxed=_relaxed, res=res, x=x, idx=idx, days=days,"
                  " lines=lines, ANI=ANI, CL=CL, duals=duals, tags=tags,")
    open(p, 'w').write(s)
    print('patched safe fallback')
else:
    print('already')
