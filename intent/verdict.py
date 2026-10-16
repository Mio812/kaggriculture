# -*- coding: utf-8 -*-
# 综合判据 v5(0919, USER「应该综合看, 评判标准正确无误吗 → 现在修理一下」):候选 vs 现役, 全部按【同局配对】报, 不看单一尺子。
#   ① 否决项: 对当日最强公开底座 ≥ 60% · 镜像 vs 现役 ≥ 50% · 真负局回归集翻负 = 0 · (precheck / 天梯前 100 局无异常 由人核)
#   ② 四尺(只算两包都有缓存的局, 报「只 A 赢 / 只 B 赢 / 差额均值 ± SE」):
#      面板(pop 权重加权, analysis/panel_<opp>_<tag>)0.35 · thomas h2h 0.25 · 真局配对尺(mine+high 池 ruler_<tag>_*.json + 回归集 lossreg_<tag>.json)0.25 · elite 池 0.15
#   ③ 结论: 强度分差(加权 pp) + 「≥3/4 尺配对差为正且无一显著为负」⇒ PASS / FAIL / 数据不足。
#   用法: CAND=h8c BASE=h8 [STRONGEST=thomas] python intent/verdict.py     (tag = sub_vT7<tag>_tet.py 的 <tag>)
import os, sys, json, glob, math
AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
CAND = os.environ['CAND']; BASE = os.environ['BASE']; STRONGEST = os.environ.get('STRONGEST', 'thomas')
W = json.load(open(IDX + '/panel_weights.json')); W = {k: v for k, v in W.items() if not k.startswith('_') and isinstance(v, (int, float))}


def pool(tag, opp):
    d = '%s/panel_%s_%s' % (AN, opp, tag); out = {}
    for f in glob.glob(d + '/*.json'):
        r = json.load(open(f)); out[(r['seed'], r['seat'], '|'.join(r.get('shops') or []))] = (1 - r['won'], r['opp_bank'] - r['bank'])   # 我方胜 / 我方差额;键含店序(0920: K=2 与 K=4 池同 seed 不同店序, 不能配对)
    return out


def paired(A, B):
    """A、B: key -> (win, margin). 返回 n, wrA, wrB, onlyA, onlyB, dmean, dse"""
    keys = sorted(set(A) & set(B))
    if not keys: return None
    d = [B[k][1] - A[k][1] for k in keys]; m = sum(d) / len(d); se = (math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1)) / math.sqrt(len(d))) if len(d) > 1 else 0.0
    return {'n': len(keys), 'wrA': sum(A[k][0] for k in keys) / len(keys), 'wrB': sum(B[k][0] for k in keys) / len(keys), 'onlyA': sum(1 for k in keys if A[k][0] and not B[k][0]), 'onlyB': sum(1 for k in keys if B[k][0] and not A[k][0]), 'dmean': m, 'dse': se}


def sig(p):
    return '' if p is None or p['dse'] == 0 else ('**' if abs(p['dmean']) > 2 * p['dse'] else '')


print('==== 综合判据 v5: 候选 %s vs 现役 %s(所有数字 = 同局配对;差 = 候选 − 现役)' % (CAND, BASE))
# ---- 面板(含 thomas 单列)
opps = sorted({os.path.basename(d).split('_')[1] for d in glob.glob(AN + '/panel_*_%s' % CAND)} & {os.path.basename(d).split('_')[1] for d in glob.glob(AN + '/panel_*_%s' % BASE)})
acc = tw = 0.0; rows = []; thomas = None; pos = neg = 0
for o in opps:
    p = paired(pool(BASE, o), pool(CAND, o))
    if not p or p['n'] < 32: continue
    rows.append((o, p))
    if o == STRONGEST: thomas = p; continue
    w = W.get(o, 0.03); acc += w * (p['wrB'] - p['wrA']); tw += w
print('  [面板] %-7s %5s %7s %7s %6s %6s %12s' % ('对手', 'n', '现役%', '候选%', '只现役', '只候选', '差额±SE'))
for o, p in rows: print('         %-7s %5d %6.1f%% %6.1f%% %6d %6d %+6.0f±%-4.0f%s' % (o, p['n'], 100 * p['wrA'], 100 * p['wrB'], p['onlyA'], p['onlyB'], p['dmean'], p['dse'], sig(p)))
panel_pp = 100 * acc / tw if tw else None
print('  面板加权胜率差(pop 权重, 已覆盖权重 %.2f): %s' % (tw, ('%+.1f pp' % panel_pp) if panel_pp is not None else '数据不足'))
if thomas: print('  [thomas h2h] n %d: 现役 %.1f%% 候选 %.1f%% 只现役 %d 只候选 %d 差额 %+.0f±%.0f%s' % (thomas['n'], 100 * thomas['wrA'], 100 * thomas['wrB'], thomas['onlyA'], thomas['onlyB'], thomas['dmean'], thomas['dse'], sig(thomas)))
# ---- 真局: 回归集(负局) + ruler 缓存(mine/high)
def lossreg(tag):
    f = AN + '/lossreg_sub_vT7%s_tet.json' % tag
    return {r['ep']: (1 if r['new'] > 0 else 0, r['new']) for r in json.load(open(f))} if os.path.exists(f) else {}
LA, LB = lossreg(BASE), lossreg(CAND); real = paired(LA, LB) if LA and LB else None
if real: print('  [真局·负局回归集] n %d: 翻胜 现役 %d 候选 %d | 只现役翻 %d 只候选翻 %d | 差额 %+.0f±%.0f%s' % (real['n'], round(real['wrA'] * real['n']), round(real['wrB'] * real['n']), real['onlyA'], real['onlyB'], real['dmean'], real['dse'], sig(real)))
def ruler(tag):
    out = {}
    for f in glob.glob(AN + '/ruler_%s_*.json' % tag):
        pools = os.path.basename(f)[len('ruler_%s_' % tag):]                       # 去掉 tag, 两包才能按同池同局配对
        for k, v in json.load(open(f)).items(): out[(pools, k)] = (1 if v['same'] > 0 else 0, v['same'])
    return out
RA, RB = ruler(BASE), ruler(CAND); rl = paired(RA, RB) if RA and RB else None
if rl: print('  [真局·配对尺 mine/high/elite 缓存] n %d: 现役 %.1f%% 候选 %.1f%% 只现役 %d 只候选 %d 差额 %+.0f±%.0f%s' % (rl['n'], 100 * rl['wrA'], 100 * rl['wrB'], rl['onlyA'], rl['onlyB'], rl['dmean'], rl['dse'], sig(rl)))
else: print('  [真局·配对尺] 无两包共同缓存(跑 ladder_ruler 两包同池后自动落盘)')
# ---- 否决项与结论
veto = []
strongest = dict(rows).get(STRONGEST)
if strongest and strongest['wrB'] < 0.60: veto.append('对最强公开底座 %s 只 %.1f%% < 60%%' % (STRONGEST, 100 * strongest['wrB']))
mir = pool(CAND, BASE)   # panel_<BASE>_<CAND>: 候选 vs 现役镜像
if mir:
    wr = sum(v[0] for v in mir.values()) / len(mir); print('  [镜像 候选 vs 现役] n %d 候选胜率 %.1f%%' % (len(mir), 100 * wr))
    if wr < 0.5: veto.append('镜像 vs 现役 %.1f%% < 50%%' % (100 * wr))
if real and real['onlyA'] > 0: print('  ⚠ 回归集里候选把 %d 局原翻胜变回负(翻负 ≠ 0)' % real['onlyA'])
comps = [('面板', panel_pp / 100 if panel_pp is not None else None, 0.35), ('thomas', (thomas['wrB'] - thomas['wrA']) if thomas else None, 0.25), ('真局', ((real['wrB'] - real['wrA']) if real else None) if not rl else (rl['wrB'] - rl['wrA']), 0.25), ('elite', None, 0.15)]
have = [(n, d, w) for n, d, w in comps if d is not None]
score = sum(d * w for _, d, w in have) / sum(w for _, _, w in have) if have else None
npos = sum(1 for _, d, _ in have if d > 0); nneg_sig = sum(1 for n, p in (('thomas', thomas), ('真局', real)) if p and p['dmean'] < -2 * p['dse'])
print('  ---- 结论: 加权强度差 %s(%d/%d 尺有数据;为正 %d;显著为负 %d)%s' % (('%+.1f pp' % (100 * score)) if score is not None else 'n/a', len(have), len(comps), npos, nneg_sig, (' | 否决: ' + '; '.join(veto)) if veto else ''))
print('  判定:', 'FAIL(否决)' if veto else ('数据不足' if len(have) < 3 else ('PASS' if npos >= 3 and nneg_sig == 0 and score > 0 else 'FAIL')))
