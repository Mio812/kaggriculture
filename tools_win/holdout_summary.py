# 留出块汇总: 读 planner_proto_v2 JSON(town0=100 的 36 城 × 家族), 主判据 = 配对胜率差(ties 0.5, 城级配对向量算双侧 SE), 副判据 = 均 Δ钱差。
# 用法: python holdout_summary.py <json...>   (每个 JSON = 一个家族 × 一席; 多个 JSON 合并成池, 并分家族打印)
import json, sys, math, re
def wr(m, o): return 1.0 if m > o else (0.5 if m == o else 0.0)
pool = []
for f in sys.argv[1:]:
    j = json.load(open(f)); fam = re.search(r'_(v_pk58|v_ik|v_hfx|v48_agent|tape_agent[^.]*?_s\d+|vN\d+\w*)', f); fam = fam.group(1) if fam else f
    rows = []
    for r in j:
        bm, bo = r['base']; pm, po = r['planned']
        rows.append((r['seed'], wr(pm, po) - wr(bm, bo), (pm - po) - (bm - bo), wr(bm, bo), wr(pm, po)))
    n = len(rows); dw = [x[1] for x in rows]; dd = [x[2] for x in rows]
    mw = sum(dw) / n; sw = math.sqrt(sum((x - mw) ** 2 for x in dw) / (n - 1) / n) if n > 1 else float('nan')
    md = sum(dd) / n; sd = math.sqrt(sum((x - md) ** 2 for x in dd) / (n - 1) / n) if n > 1 else float('nan')
    print('%-12s n=%2d  胜率 plain %.3f → 规划 %.3f  Δ胜率 %+.3f ± %.3f (2SE %+.3f..%+.3f)  |  Δ钱差 %+7.0f ± %.0f  正/平/负 %d/%d/%d' % (
        fam, n, sum(x[3] for x in rows) / n, sum(x[4] for x in rows) / n, mw, sw, mw - 2 * sw, mw + 2 * sw, md, sd,
        sum(1 for x in dd if x > 0), sum(1 for x in dd if x == 0), sum(1 for x in dd if x < 0)))
    pool += rows
if len(sys.argv) > 2:
    n = len(pool); dw = [x[1] for x in pool]; dd = [x[2] for x in pool]
    mw = sum(dw) / n; sw = math.sqrt(sum((x - mw) ** 2 for x in dw) / (n - 1) / n); md = sum(dd) / n; sd = math.sqrt(sum((x - md) ** 2 for x in dd) / (n - 1) / n)
    print('%-12s n=%2d  胜率 plain %.3f → 规划 %.3f  Δ胜率 %+.3f ± %.3f (2SE %+.3f..%+.3f)  |  Δ钱差 %+7.0f ± %.0f' % ('POOL', n, sum(x[3] for x in pool) / n, sum(x[4] for x in pool) / n, mw, sw, mw - 2 * sw, mw + 2 * sw, md, sd))
    print('注: 同城同席同对手的配对局, 引擎确定 ⇒ 差异全部来自规划; SE 是城间(对局抽样)的, 不是重复测量的。')
