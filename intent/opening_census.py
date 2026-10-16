# -*- coding: utf-8 -*-
# 0914 开局普查:tapes_all 全人群录带(带 min_score)按 step0/1 小麦市场单分型, 按分段计数 ⇒ 标准泵(13/30/卖30)在各分段的占比 = 寄生开局的打击面
import json, glob, collections, sys
def sig(T):
    m0 = [tuple(m) for m in (T[0].get("market") or []) if m and m[0] in ("BUY_PRODUCT", "SELL") and len(m) > 2 and m[1] == "WHEAT"]
    return " ".join(("B" if m[0] == "BUY_PRODUCT" else "S") + str(m[2]) for m in m0) or "(无麦单)"
bands = [(0, 2000), (2000, 2300), (2300, 2600), (2600, 2800), (2800, 9999)]
cnt = {b: collections.Counter() for b in bands}; tot = {b: 0 for b in bands}; n = 0; days = collections.Counter()
for f in sorted(glob.glob("/mnt/d/kaggle/data/analysis/tapes_all/*.json")):
    try: P = json.load(open(f))
    except Exception: continue
    T = P.get("tape") or []
    if len(T) < 2: continue
    sc = float(P.get("min_score") or 0); s = sig(T); n += 1; days[str(P.get("day"))[:10]] += 1
    for b in bands:
        if b[0] <= sc < b[1]: cnt[b][s] += 1; tot[b] += 1
print("录带数 %d;日期分布 %s" % (n, sorted(days.items())[-6:]))
for b in bands:
    if not tot[b]: continue
    top = cnt[b].most_common(8)
    print("分段 %d-%d n=%d | 标准泵 B13 B30 S30 = %.1f%% | 其余: %s" % (b[0], b[1], tot[b], 100.0 * cnt[b].get("B13 B30 S30", 0) / tot[b], ", ".join("%s %.0f%%" % (k, 100.0 * v / tot[b]) for k, v in top if k != "B13 B30 S30")))
