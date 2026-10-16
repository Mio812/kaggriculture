p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
a1 = "# 旋钮落地断言(坑 75): 生成文件里的 _P 必须含全部旋钮" + NL
a2 = "_mP = re.search(r'^_P = (\{.*\})$', s, flags=re.M); _land = eval(_mP.group(1)); _miss = [k for k in P if k not in _land]; assert not _miss, ('knobs not landed', _miss)" + NL
assert s.count(a1) == 1 and s.count(a2) == 1
s = s.replace(a1, '').replace(a2, '')
anchor = 'ast.parse(s)'
seg = "# @@KNOB_ASSERT@@ 新 REPS 段一律插在此行之前; 旋钮落地断言(坑 75)" + NL + a2
i = s.index(anchor); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('assert moved before ast.parse')
