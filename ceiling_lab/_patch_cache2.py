"""Make the cached matrix + state-free RHS reusable: build the constraint block only on a
cache miss, and add the (small) state-dependent RHS deltas on every call."""
import re
p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()
if '_STATE_FREE' in s:
    print('already'); raise SystemExit

# 1. unique tags + state-free RHS inside the build block
s = s.replace("        addrow(r, avail - fixed, 'labour_d%d' % t)",
              "        addrow(r, avail, 'labour_d%d' % t)")
s = s.replace("        addrow(r, float(tiles_now) - used, 'tiles_d%d' % t)",
              "        addrow(r, 0.0, 'tiles_d%d' % t)")
s = s.replace("            addrow(r, base - const, 'sellavail_d%d' % t)",
              "            addrow(r, 0.0, 'sellavail_%s_d%d' % (it, t))")
s = s.replace("        addrow(cum.copy(), float(cash0), 'cash_d%d' % t)",
              "        addrow(cum.copy(), 0.0, 'cash_d%d' % t)")
s = s.replace("            eq_rows.append(r); eq_rhs.append(base - const)",
              "            eq_rows.append(r); eq_rhs.append(0.0); eq_tags.append("
              "'stock_%s_d%d' % (it, t))")
s = s.replace("    tags = []\n", "    tags = []\n    eq_tags = []\n")
s = s.replace("    for di in range(ND):\n        r = R(); r[idx[\"k\"] + di] = 1.0\n"
              "        for j in range(max_hands):\n"
              "            r[idx[\"w\"] + di * max_hands + j] = -1.0\n"
              "        eq_rows.append(r); eq_eq = 0",
              "")  # no-op safety

# the k[t] equality rows also need tags
s = s.replace("        eq_rows.append(r); eq_rhs.append(0.0)\n\n    # cumulative tranche",
              "        eq_rows.append(r); eq_rhs.append(0.0); eq_tags.append('k_d%d' % di)\n"
              "\n    # cumulative tranche")

# 2. wrap the build block so it only runs on a cache miss
start = s.index("    def R():\n        return SRow()")
end = s.index("    if elastic:\n        M = len(rows)")
block = s[start:end]
indented = "\n".join(("    " + ln) if ln.strip() else ln for ln in block.split("\n"))
wrapper = ("    if cached is None:\n" + indented +
           "        _MATRIX_CACHE[ckey] = (_to_csr(rows, NV), _to_csr(eq_rows, NV),\n"
           "                               list(tags), list(rhs), list(eq_rhs),\n"
           "                               list(eq_tags), rows, eq_rows)\n"
           "    A_ub_m, A_eq_m, tags, rhs0, eq_rhs0, eq_tags, rows, eq_rows = "
           "_MATRIX_CACHE[ckey]\n"
           "    rhs = list(rhs0); eq_rhs = list(eq_rhs0)\n"
           "    _ti = {t: i for i, t in enumerate(tags)}\n"
           "    _ei = {t: i for i, t in enumerate(eq_tags)}\n"
           "    _STATE_FREE = True\n"
           "    for t in days:\n"
           "        fixed = sum(_AP[(A, d)]['hours'].get(t, 0.0) for A, d in pre_animals)\n"
           "        fixed += sum(CL[L]['hours'].get(t - d, 0.0) for L, d in pre_plants)\n"
           "        rhs[_ti['labour_d%d' % t]] -= fixed\n"
           "        used = sum(1 for L, d in pre_plants if (t - d) in CL[L]['occ'])\n"
           "        used += sum(1 for A, d in pre_animals if d <= t)\n"
           "        rhs[_ti['tiles_d%d' % t]] += float(tiles_now) - used\n"
           "        rhs[_ti['cash_d%d' % t]] += float(cash0)\n"
           "    for it in ITEMS:\n"
           "        for di, t in enumerate(days):\n"
           "            cst = 0.0\n"
           "            for L, d in pre_plants:\n"
           "                cst += CL[L]['use'].get(t - d, {}).get(it, 0)\n"
           "            for A, d in pre_animals:\n"
           "                if d <= t:\n"
           "                    cst += _AP[(A, d)]['use'].get(t, {}).get(it, 0)\n"
           "            base = float((start_stock or {}).get(it, 0)) if di == 0 else 0.0\n"
           "            rhs[_ti['sellavail_%s_d%d' % (it, t)]] += base - cst\n"
           "            cst2 = 0.0\n"
           "            for L, d in pre_plants:\n"
           "                cst2 -= CL[L]['prod'].get(t - d, {}).get(it, 0)\n"
           "                cst2 += CL[L]['use'].get(t - d, {}).get(it, 0)\n"
           "            for A, d in pre_animals:\n"
           "                if d <= t:\n"
           "                    cst2 -= _AP[(A, d)]['prod'].get(t, {}).get(it, 0)\n"
           "                    cst2 += _AP[(A, d)]['use'].get(t, {}).get(it, 0)\n"
           "            eq_rhs[_ei['stock_%s_d%d' % (it, t)]] += base - cst2\n")
s = s[:start] + wrapper + s[end:]

# 3. the post-build csr block is now redundant
s = s.replace("    if cached is None:\n        A_ub_m = _to_csr(rows, NV); A_eq_m = _to_csr(eq_rows, NV)\n"
              "        _MATRIX_CACHE[ckey] = (A_ub_m, A_eq_m, list(tags))\n"
              "    else:\n"
              "        A_ub_m, A_eq_m, _ = cached\n", "")
open(p, 'w').write(s)
print('patched rhs-delta cache')
