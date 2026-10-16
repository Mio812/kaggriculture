# 给 planner_proto2 加 --obj pwin --scen S: 终选按 P(钱差>0) 排(场景 = 未开店抽签 seed × 对手供给水平), 不按均值。
import io
p = '/mnt/d/kaggle/kaggriculture/tools_win/planner_proto2.py'
s = io.open(p, encoding='utf-8').read()

old = "def rollout_candidate(seed, obs0, t0, cand, opp_stream, shops, mode, tail_acts=None, want_all=False):"
new = "def rollout_candidate(seed, obs0, t0, cand, opp_stream, shops, mode, tail_acts=None, want_all=False, scen_seed=None, level=1.0):"
assert s.count(old) == 1; s = s.replace(old, new)

old = "    g = kagsim.Game(seed); g.set_state(obs0, 0, seed, FAT)"
new = "    g = kagsim.Game(seed); g.set_state(obs0, 0, seed if scen_seed is None else scen_seed, FAT)   # scen_seed: 未开店抽签的场景"
assert s.count(old) == 1; s = s.replace(old, new)

old = "        g.step(A, {'farmer': ['PASS'], 'hands': [], 'market': opp_stream[t - t0] if mode_online_stream(opp_stream) else opp_stream[t]})"
new = """        mk = opp_stream[t - t0] if mode_online_stream(opp_stream) else opp_stream[t]
        if level != 1.0: mk = [[od[0], od[1], max(0, int(round(od[2] * level)))] + list(od[3:]) if (isinstance(od, (list, tuple)) and len(od) > 2 and isinstance(od[2], (int, float))) else od for od in mk]
        g.step(A, {'farmer': ['PASS'], 'hands': [], 'market': mk})"""
assert s.count(old) == 1; s = s.replace(old, new)

old = "    if want_all: return ((f[0]['money'] - f[1]['money']) if OBJ == 'diff' else f[0]['money']), day_acts, all_acts"
new = "    if want_all: return ((f[0]['money'] - f[1]['money']) if OBJ in ('diff', 'pwin') else f[0]['money']), day_acts, all_acts"
assert s.count(old) == 1; s = s.replace(old, new)
old = "    return (f[0]['money'] - f[1]['money']) if OBJ == 'diff' else f[0]['money'], day_acts"
new = "    return (f[0]['money'] - f[1]['money']) if OBJ in ('diff', 'pwin') else f[0]['money'], day_acts"
assert s.count(old) == 1; s = s.replace(old, new)

# 终选: pwin 时对 finalists 做 S 个场景, 按 (P(diff>0), 均 diff) 排
old = """        log.append((d, round(best[0]), 'plain' if (best[2] in ((), None)) else 'alt'))"""
new = """        if OBJ == 'pwin' and SCEN > 1:
            finalists = ([best[2]] + [c for c in (top if STAGE2 > 0 else cands) if c is not best[2]])[:max(2, STAGE2 if STAGE2 > 0 else len(cands))]
            LV = (1.0, 0.85, 1.15, 0.9, 1.1, 0.8, 1.2)
            scored = []
            for c in finalists:
                vals = []; acts0 = None
                for i in range(SCEN):
                    v, acts = rollout_candidate(seed, obs0, t0, c, stream, shops, cmode, scen_seed=seed + 7919 * (i + 1), level=LV[i % len(LV)])
                    vals.append(v); acts0 = acts0 or acts
                scored.append((sum(1 for v in vals if v > 0) / len(vals), sum(vals) / len(vals), acts0, c))
            pw, mv, acts0, c = max(scored, key=lambda x: (x[0], x[1]))
            best = (mv, acts0, c)
        log.append((d, round(best[0]), 'plain' if (best[2] in ((), None)) else 'alt'))"""
assert s.count(old) == 1; s = s.replace(old, new)

s = s.replace('STAGE2 = 0\n', 'STAGE2 = 0\nSCEN = 1\n')
s = s.replace('    global HORIZON, EVERY, OBJ, STAGE2', '    global HORIZON, EVERY, OBJ, STAGE2, SCEN')
s = s.replace("STAGE2 = int(arg('--stage2', 0))", "STAGE2 = int(arg('--stage2', 0)); SCEN = int(arg('--scen', 1))")
s = s.replace("stage2=%d  活体对手=%s  用时 %.0fs' % (cmode, omode, K, EVERY, HORIZON or 'full', OBJ, STAGE2, OPP, time.time() - t0))",
              "stage2=%d  scen=%d  活体对手=%s  用时 %.0fs' % (cmode, omode, K, EVERY, HORIZON or 'full', OBJ, STAGE2, SCEN, OPP, time.time() - t0))")
s = s.replace("_t%d_K%d.json' % (cmode, omode, EVERY, HORIZON, OBJ, STAGE2, OPP.replace('.py',''), TOWN0, K)",
              "_t%d_K%d_sc%d.json' % (cmode, omode, EVERY, HORIZON, OBJ, STAGE2, OPP.replace('.py',''), TOWN0, K, SCEN)")
io.open(p, 'w', encoding='utf-8').write(s)
print('planner_proto2: --obj pwin --scen S added')
