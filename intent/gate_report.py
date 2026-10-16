# -*- coding: utf-8 -*-
# 0924 闸门报表(USER 审计 AUDIT_0924 附录 C:「闸门输出除了配对胜负, 必须带 book 命中率和三层归因计数, 没有这两个数 +X pp 不可解释」)。
#   输入: 若干对 基线面板:候选面板(同一网格, record_live_pool.py 录, 同一对手);配对键 = (种子, 席位, 店序)。
#   每池: 期望-n 断言(两臂必须覆盖同一完整网格, 否则拒绝出判据)· 只基线赢/只候选赢 · 胜率差 · McNemar z · 钱差配对 ± SE
#         · 候选臂 216 层三层归因(book 命中 / 先验兜底 / rollout 默认 / 无再选)与 book 命中率 · 分层胜率(只作诊断, 不作判据)
#         · 对手血统(对手录带的 d0 指纹)。
#   合并: 各池只A/只B相加的合并 McNemar;三池同号;单一血统跨池占比 >50% ⇒ 警告「不是独立检验」。
#   用法: python intent/gate_report.py <基线目录>:<候选目录> [<基线目录>:<候选目录> ...]   [STEP=216] [ALLOW_PARTIAL=1 只作诊断]
#   ⛔ 分层胜率跨层不可比(USER 0924):三层不是随机分配的, 是按【状态】分配的 —— 先验只在 n≥10 时触发, book 只在前缀+d9 键都命中时触发。
#      「rollout 层胜率低」不等于「rollout 弱」, 而是「连先验都没有 10 个样本的那些状态本来就难」= 选择效应。只能同层内比 基线→候选, 不能跨层比。
#   队级符号检验(TEAMS=1):同队多局相关, 局级 McNemar 之外再按对手队伍聚合(每队 候选胜局 − 基线胜局 的符号), 报 k/m 与单侧二项 p。
import os, sys, json, glob, math, collections, hashlib
STEP = int(os.environ.get('STEP', '216')); ALLOW = os.environ.get('ALLOW_PARTIAL', '0') == '1'
REF = '/mnt/d/kaggle/data/index/lineage_ref_fp_0924.json'
FP2NAME = json.load(open(REF)) if os.path.exists(REF) else {}


def fp(tape):
    x = [{'f': (a or {}).get('farmer') or ['PASS'], 'h': [list(h) for h in ((a or {}).get('hands') or [])]} for a in tape[:24]]
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]


def load(d):
    out = {}
    for f in glob.glob(d.rstrip('/') + '/*.json'):
        try: r = json.load(open(f))
        except Exception: continue
        sh = '|'.join((x[1] if isinstance(x, (list, tuple)) else str(x)) for x in (r.get('shops') or []))   # 0925: 有的池店序存成 [天, 店名] 对子
        out[(r['seed'], r['seat'], sh, r.get('pool_ep', ''))] = r      # tape 池尺记录带 pool_ep(原局 id), 活打面板为空
    return out


def layer(r):
    reps = [x for x in (r.get('our_repicks') or []) if x.get('step') == STEP]
    if 'our_repicks' not in r: return '未记录'
    if not reps: return '无再选'
    x = reps[-1]
    return 'book' if x.get('book') else ('先验' if x.get('prior') else 'rollout')


def main(pairs):
    tot_a = tot_b = 0; signs = []; fam_all = collections.Counter(); refuse = False
    for pr in pairs:
        da, db = pr.split(':', 1); A = load(da); B = load(db)
        keys = sorted(set(A) | set(B)); both = sorted(set(A) & set(B))
        print('\n== %s  vs  %s' % (os.path.basename(da.rstrip('/')), os.path.basename(db.rstrip('/'))))
        print('  【期望-n】网格 %d 局 | 基线臂 %d | 候选臂 %d | 配对 %d' % (len(keys), len(A), len(B), len(both)))
        if len(both) < len(keys) or not both:
            print('  ⛔ 两臂网格不齐 —— 拒绝出判据' + ('(ALLOW_PARTIAL=1, 以下只作诊断)' if ALLOW else ''))
            refuse = True
            if not ALLOW: continue
        n = len(both)
        wa = [1 - A[k]['won'] for k in both]; wb = [1 - B[k]['won'] for k in both]
        oa = sum(1 for a, b in zip(wa, wb) if a and not b); ob = sum(1 for a, b in zip(wa, wb) if b and not a)
        z = (ob - oa) / math.sqrt(oa + ob) if oa + ob else 0.0
        ma = [A[k]['opp_bank'] - A[k]['bank'] for k in both]; mb = [B[k]['opp_bank'] - B[k]['bank'] for k in both]
        d = [y - x for x, y in zip(ma, mb)]; m = sum(d) / n; sd = (sum((v - m) ** 2 for v in d) / n) ** 0.5
        print('  基线 %d/%d = %.1f%% | 候选 %d/%d = %.1f%% | 只基线赢 %d / 只候选赢 %d ⇒ %+.1f pp, McNemar z %+.2f | 钱差配对 %+.0f ± %.0f'
              % (sum(wa), n, 100 * sum(wa) / n, sum(wb), n, 100 * sum(wb) / n, oa, ob, 100 * (sum(wb) - sum(wa)) / n, z, m, sd / math.sqrt(n)))
        lay = collections.Counter(layer(B[k]) for k in both)
        print('  候选臂 %d 层归因: ' % STEP + ' · '.join('%s %d' % (k, lay[k]) for k in ('book', '先验', 'rollout', '无再选', '未记录') if lay[k]))
        nrep = n - lay['无再选'] - lay['未记录']
        if lay['未记录']: print('  ⚠️ %d 局没有 our_repicks 字段(旧录制器)—— 归因不可用' % lay['未记录'])
        else: print('  ⭐ book 命中率 %d/%d = %.1f%%(分母 = 216 层发生再选的局)' % (lay['book'], nrep, 100 * lay['book'] / max(1, nrep)))
        for L in ('book', '先验', 'rollout'):
            ks = [k for k in both if layer(B[k]) == L]
            if ks:
                print('    [诊断] %s 层 %d 局: 基线胜 %d → 候选胜 %d(%+d)' % (L, len(ks), sum(1 - A[k]['won'] for k in ks), sum(1 - B[k]['won'] for k in ks),
                                                                     sum(1 - B[k]['won'] for k in ks) - sum(1 - A[k]['won'] for k in ks)))
        print('    ⛔ 上面分层胜率跨层不可比(按状态分配 = 选择效应), 只看同层内 基线→候选')
        if os.environ.get('TEAMS', '0') == '1':
            tm = collections.defaultdict(int)
            for k in both: tm[B[k].get('name') or A[k].get('name') or '?'] += (1 - B[k]['won']) - (1 - A[k]['won'])
            pos = sum(1 for v in tm.values() if v > 0); neg = sum(1 for v in tm.values() if v < 0); mm = pos + neg
            pv = sum(math.comb(mm, i) for i in range(pos, mm + 1)) / 2 ** mm if mm else 1.0
            print('  队级符号检验: %d 队, 候选占优 %d / 基线占优 %d / 持平 %d ⇒ 单侧二项 p %.3f' % (len(tm), pos, neg, len(tm) - mm, pv))
        fams = collections.Counter(('/'.join(FP2NAME.get(fp(B[k].get('tape') or []), [])[:2]) or ('未识别:' + fp(B[k].get('tape') or []))) for k in both)   # 0925: 未识别按指纹分开, 不再全部算成同一血统(否则误报「单一血统 >50%」)
        print('  对手血统(对手录带 d0 指纹): ' + ' · '.join('%s %d' % (f[:40], c) for f, c in fams.most_common(3)))
        fam_all.update(fams); tot_a += oa; tot_b += ob; signs.append((ob > oa) - (ob < oa))
    if len(pairs) > 1 and (tot_a + tot_b):
        z = (tot_b - tot_a) / math.sqrt(tot_a + tot_b); p = math.erfc(abs(z) / math.sqrt(2))
        print('\n== 合并: 只基线赢 %d / 只候选赢 %d ⇒ McNemar z %+.2f, 双侧 p %.4f | 各池方向 %s(同号: %s)'
              % (tot_a, tot_b, z, p, signs, '是' if len(set(signs)) == 1 and signs[0] != 0 else '否'))
        big = fam_all.most_common(1)[0]
        if big[1] > 0.5 * sum(fam_all.values()):
            print('  ⚠️ 单一血统「%s」占跨池对局 %.0f%% > 50%% ⇒ 各池不是独立检验, 「三池同号」与合并 p 值不成立' % (big[0][:40], 100 * big[1] / sum(fam_all.values())))
    if refuse and not ALLOW: sys.exit(3)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if ':' in a and '=' not in a.split(':', 1)[0]]
    if not args: print(__doc__ if __doc__ else '用法见文件头'); sys.exit(1)
    main(args)
