p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()
if 'duals=' not in s:
    s = s.replace(
        "    return dict(ok=True, res=res, x=x, idx=idx, days=days, lines=lines, ANI=ANI, CL=CL,",
        "    duals = {}\n"
        "    try:\n"
        "        mg = res.ineqlin.marginals\n"
        "        for tg, m in zip(tags, mg):\n"
        "            duals[tg] = duals.get(tg, 0.0) + float(-m)\n"
        "    except Exception:\n"
        "        pass\n"
        "    return dict(ok=True, res=res, x=x, idx=idx, days=days, lines=lines, ANI=ANI,"
        " CL=CL, duals=duals, tags=tags,")
    open(p, 'w').write(s)
    print('patched duals')
else:
    print('already')
