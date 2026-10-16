p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old_px = "    def px(it, d):" + NL + "        now = float(mkpx.get(it, d)); h_ = _PX['hist'].get(it)" + NL + "        return max(now, float(h_[-1][1])) if h_ else now   # hist[-1] = 今日首小时价(对手倾销前)"
new_px = NL.join([
 "    def px(it, d):",
 "        # 估值参考价: mode 0 = max(现价, 今晨价); 1 = 近 24 小时均价; 2 = max(现价, 24h 均价). 排障(1520000 d18 h8): 奶价被昨夜倾销砸到 $7, 照料估值 4-9 ⇒ 全天不照料, 而当日实际成交均价 $35",
 "        now = float(mkpx.get(it, d)); h_ = _PX['hist'].get(it); hh = _PX['hh'].get(it) or []",
 "        m24 = (sum(hh[-24:]) / len(hh[-24:])) if hh else now",
 "        mode = _P['ref_px_mode']",
 "        if mode == 1: return m24",
 "        if mode == 2: return max(now, m24)",
 "        return max(now, float(h_[-1][1])) if h_ else now",
])
assert s.count(repr(old_px)[1:-1]) >= 0
old_hist = "    for it, pp in mkpx.items():" + NL + "        h_ = _PX['hist'].setdefault(it, [])" + NL + "        if not h_ or h_[-1][0] != day: h_.append((day, float(pp)))"
new_hist = old_hist + NL + "        _PX.setdefault('hh', {}).setdefault(it, []).append(float(pp))" + NL + "        if len(_PX['hh'][it]) > 48: del _PX['hh'][it][:-48]"
old_coll = "                        T('COLLECT_FERTILIZER', (x, y), ['COLLECT_FERTILIZER'], max(p_fert, _V['collect_min']))"
new_coll = "                        T('COLLECT_FERTILIZER', (x, y), ['COLLECT_FERTILIZER'], max(p_fert, _V['collect_min']) * (1.0 + _P['collect_perish_k']))   # 今天不收 = 明天那件没了(fertilizer_available 不累积)"
seg = NL.join([
 "# ===== 参考价模式 + 收肥易腐项(派工转储 1520000 d18: 照料 val 4-9 / 收肥 55 输给 7 步外的 224 收获) =====",
 "OLD16 = [" + repr(old_px) + ", " + repr(old_hist) + ", " + repr(old_coll) + "]",
 "NEW16 = [" + repr(new_px) + ", " + repr(new_hist) + ", " + repr(new_coll) + "]",
 "for a_, b_ in zip(OLD16, NEW16):",
 "    assert s.count(a_) == 1, ('ANCHOR16', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "s = s.replace(\"_PX = {'hist': {}}\", \"_PX = {'hist': {}, 'hh': {}}\", 1)",
 "P.update({'ref_px_mode': 0, 'collect_perish_k': 0.0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor)
s = s[:i] + seg + s[i:]
prev = "P.update({'drop_risk_frac': 0.0, 'drop_risk_h': 0}); P['drop_eve_h'] = 18   # 默认 = 旧行为(总是按负载升值); 风险门用 0.8/12/20" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'drop_risk_frac': 0.0, 'drop_risk_h': 0}); P['drop_eve_h'] = 18   # 默认 = 旧行为(总是按负载升值); 风险门用 0.8/12/20")
open(p, 'w', encoding='utf-8').write(s); print('REPS16 added')
