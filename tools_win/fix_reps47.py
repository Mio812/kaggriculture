# REPS47: straw_fert_val_k 在所有施肥模式生效(原只在 mode 2 ⇒ mode 1 下惰性); 默认 1.0 等价
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "                        T('FERTILIZE', (x, y), ['FERTILIZE'], (_V['fert_k'] * p_straw * 2.0 * (_P['straw_fert_val_k'] if _sfm == 2 else 1.0)) - p_fert, need='FERT')"
new = "                        T('FERTILIZE', (x, y), ['FERTILIZE'], (_V['fert_k'] * p_straw * 2.0 * _P['straw_fert_val_k']) - p_fert, need='FERT')"
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS47: straw_fert_val_k 全模式生效(对源文本替换) =====",
               "OLD47 = " + repr(old), "NEW47 = " + repr(new), "assert s.count(OLD47) == 1, ('ANCHOR47', s.count(OLD47))", "s = s.replace(OLD47, NEW47)", ""])
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS47 added')
