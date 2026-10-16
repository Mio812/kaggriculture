p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
prev = "P.update({'routine_mode': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'routine_mode': 0})")
assert s.count("s = s.replace(m.group(0), '_P = ' + repr(P))") == 1, s.count("s = s.replace(m.group(0), '_P = ' + repr(P))")
open(p, 'w', encoding='utf-8').write(s); print('generator: single final _P replace')
v = '/home/mio/kaggriculture/tools/verify_hypothesis.py'; t = open(v, encoding='utf-8').read()
old = "    return 'hyp_base_%s.py' % base_name, 'hyp_%s.py' % name, unknown"
new = NL.join(["    # 冒烟: 两份都必须能跑 30 步(0903: 缺键 KeyError 曾被当成 null 判决)",
               "    import importlib.util, kagsim",
               "    for fn in ('hyp_base_%s.py' % base_name, 'hyp_%s.py' % name):",
               "        spec = importlib.util.spec_from_file_location('smk', os.path.join(DEV, fn)); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); g = kagsim.Game(1)",
               "        for _ in range(30): g.step(mod.agent(g.observe(0)), {'farmer': ['PASS'], 'hands': [], 'market': []})",
               "        assert g.observe(0)['farms'][0]['money'] > 0, fn",
               old])
assert t.count(old) == 1; t = t.replace(old, new); open(v, 'w', encoding='utf-8').write(t); print('verify: smoke added')
