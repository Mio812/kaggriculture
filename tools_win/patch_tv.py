# 给 planner_proto2 加 --tv 1: 截断视野的终值代理(防视野边界清算)。
import io
p = '/mnt/d/kaggle/kaggriculture/tools_win/planner_proto2.py'
s = io.open(p, encoding='utf-8').read()
if '_terminal_value' in s:
    print('tv 已存在'); raise SystemExit
old = """    f = g.observe(0)['farms']
    if want_all: return ((f[0]['money'] - f[1]['money']) if OBJ in ('diff', 'pwin') else f[0]['money']), day_acts, all_acts"""
new = """    ob = g.observe(0); f = ob['farms']
    tv = _terminal_value(ob) if (TV and t_end < 719) else 0.0
    if want_all: return ((f[0]['money'] + tv - f[1]['money']) if OBJ in ('diff', 'pwin') else f[0]['money'] + tv), day_acts, all_acts"""
assert s.count(old) == 1; s = s.replace(old, new)
old = """    return (f[0]['money'] - f[1]['money']) if OBJ in ('diff', 'pwin') else f[0]['money'], day_acts"""
new = """    return (f[0]['money'] + tv - f[1]['money']) if OBJ in ('diff', 'pwin') else f[0]['money'] + tv, day_acts"""
assert s.count(old) == 1; s = s.replace(old, new)
tvfunc = '''
TV = 0
_INTERVAL = {'GOOSE': (1, 'EGG'), 'COW': (2, 'MILK'), 'SHEEP': (3, 'WOOL')}
def _terminal_value(ob):
    # 截断视野的终值代理(折 0.6): 仓+背货现价 + 牲畜剩余产出 + 作物待收。防止视野边界清算。
    pr = (ob.get('market') or {}).get('prices') or {}; day = ob['day']; priv = ob.get('private') or {}
    v = 0.0
    for it, q in (priv.get('shed') or {}).items():
        if it in pr: v += q * float(pr[it])
    for inv in (priv.get('inventories') or []):
        for it, q in inv.items():
            if it in pr: v += q * float(pr[it])
    for row in ob['farms'][0]['tiles']:
        for t in row:
            if not isinstance(t, dict): continue
            if t.get('animal') in _INTERVAL:
                iv, prod = _INTERVAL[t['animal']]; rem = max(0, (29 - day) // iv)
                v += rem * 2.0 * float(pr.get(prod, 0)) * 0.6 + t.get('yield_units', 0) * float(pr.get(prod, 0))
            elif t.get('kind') == 'PLANT':
                crop = t.get('crop'); age = day - t.get('planted_day', day); yu = t.get('yield_units', 0)
                if crop == 'STRAWBERRY': rem = sum(1 for a in (9, 11, 13, 15) if a > age); v += (yu + rem * 3.0) * float(pr.get(crop, 0)) * 0.6
                elif crop in pr: v += max(yu, 3.0) * float(pr.get(crop, 0)) * 0.6
    return v
'''
s = s.replace('HORIZON = 0\n', 'HORIZON = 0\n' + tvfunc, 1)
s = s.replace('    global HORIZON, EVERY, OBJ, STAGE2, SCEN', '    global HORIZON, EVERY, OBJ, STAGE2, SCEN, TV')
s = s.replace("SCEN = int(arg('--scen', 1))", "SCEN = int(arg('--scen', 1)); TV = int(arg('--tv', 0))")
s = s.replace("scen=%d  活体对手=%s  用时 %.0fs' % (cmode, omode, K, EVERY, HORIZON or 'full', OBJ, STAGE2, SCEN, OPP, time.time() - t0))",
              "scen=%d  tv=%d  活体对手=%s  用时 %.0fs' % (cmode, omode, K, EVERY, HORIZON or 'full', OBJ, STAGE2, SCEN, TV, OPP, time.time() - t0))")
s = s.replace("_K%d_sc%d.json' % (cmode, omode, EVERY, HORIZON, OBJ, STAGE2, OPP.replace('.py',''), TOWN0, K, SCEN)",
              "_K%d_sc%d_tv%d.json' % (cmode, omode, EVERY, HORIZON, OBJ, STAGE2, OPP.replace('.py',''), TOWN0, K, SCEN, TV)")
io.open(p, 'w', encoding='utf-8').write(s)
print('added --tv (terminal value proxy)')
