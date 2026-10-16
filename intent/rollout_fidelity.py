# -*- coding: utf-8 -*-
# rollout 保真度(0920):再选用的 kglite rollout 是「原始路线带 vs 对手带」, 真局是「底盘(反射层)执行路线带 vs 反应式对手」。
#   用 h2h_oracle 追踪(obs_at / my_tape / opp_tape)量三件事: ①精确回放(双方真实动作)差额 vs 真差额(状态编码是否精确)
#   ②原始路线带回放(我方 = 再选选中的路线原带, 对手 = 真带)差额 vs 真差额(底盘效应有多大, 序相关多少)③底盘效应按品类(生产差)。
#   用法: PKG=<包> DIR=analysis/h2h_h12_thomas2945 STEP=216 python intent/rollout_fidelity.py
import os, sys, json, glob, types, math
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKG = os.environ['PKG']; DIR = os.environ['DIR']; STEP = int(os.environ.get('STEP', '216'))
HOOK_A = "        v = value(rid); ne += 1\n"; HOOK_B = "    _J1.setdefault('repicks', []).append({'step': step, 'from': cur, 'to': best,"


def load_ours(path):
    txt = open(path, encoding='utf-8').read()
    txt = txt.replace(HOOK_A, "        v = value(rid); ne += 1; _J1.setdefault('vals', {}).setdefault(step, {})[rid] = v\n", 1).replace(HOOK_B, "    best = _J1.get('force', {}).get(step, best)\n" + HOOK_B, 1)
    mod = types.ModuleType('ours_rf'); mod.__file__ = path; sys.modules['ours_rf'] = mod; exec(compile(txt, path, 'exec'), mod.__dict__); return mod


def pearson(x, y):
    n = len(x); mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y)); sxx = sum((a - mx) ** 2 for a in x); syy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else float('nan')


A = load_ours(PKG); m, c = A._j1_engine(); A._corpus_load(); REC = c['REC']
rows = []
for tf in sorted(glob.glob('%s/*_t%d.json' % (DIR, STEP))):
    r = json.load(open(tf)); obs = r.get('obs_at')
    if not obs or not r.get('my_tape'): continue
    my = r['seat']; S_est = m.encode_state(obs, my, c, obs.get('private')); off = STEP * REC; n = 719 - STEP
    chosen = next((x['to'] for x in r['repicks'] if x['step'] == STEP), None)
    if chosen is None: continue
    if chosen >= 10000: A._corpus_get(chosen)
    T_my = m.encode_tape(r['my_tape'], 719, c); T_opp = m.encode_tape(r['opp_tape'], 719, c); T_raw = m.encode_tape(A._j1_full_route(chosen), 719, c)
    def ro(a_tape, b_tape):
        m.set_shop_schedule(r['shops']); L = m.Lite(1); L.set_flat(S_est, 0)
        a, b = (a_tape, b_tape) if my == 0 else (b_tape, a_tape)
        m0, m1, _ = L.rollout(a[off:], b[off:], n); m.set_shop_schedule([])
        return (m0 - m1) if my == 0 else (m1 - m0), (m0 if my == 0 else m1), (m1 if my == 0 else m0)
    ex, ex_me, ex_op = ro(T_my, T_opp); raw, raw_me, raw_op = ro(T_raw, T_opp)
    rows.append({'g': os.path.basename(tf)[:6], 'actual': r['margin'], 'exact': ex, 'raw': raw, 'me_act': r['money'], 'me_exact': ex_me, 'me_raw': raw_me, 'op_act': r['opp_money'], 'op_exact': ex_op, 'op_raw': raw_op, 'won': r['won']})
    print('%s 真 %+7.0f | 精确回放 %+7.0f (我 %6.0f/%6.0f 对 %6.0f/%6.0f) | 原始路线带 %+7.0f (我 %6.0f)' % (rows[-1]['g'], r['margin'], ex, r['money'], ex_me, r['opp_money'], ex_op, raw, raw_me), flush=True)
n = len(rows)
print('==== %d 局 @%d' % (n, STEP))
print('  精确回放 vs 真: 均绝对误差 %.0f, 相关 %.3f, 胜负一致 %d/%d' % (sum(abs(x['exact'] - x['actual']) for x in rows) / n, pearson([x['exact'] for x in rows], [x['actual'] for x in rows]), sum(1 for x in rows if (x['exact'] > 0) == (x['actual'] > 0)), n))
print('  原始路线带 vs 真: 均绝对误差 %.0f, 相关 %.3f, 胜负一致 %d/%d | 我方钱 原带−真 均 %+.0f(底盘效应)' % (sum(abs(x['raw'] - x['actual']) for x in rows) / n, pearson([x['raw'] for x in rows], [x['actual'] for x in rows]), sum(1 for x in rows if (x['raw'] > 0) == (x['actual'] > 0)), n, sum(x['me_raw'] - x['me_act'] for x in rows) / n))
print('  对手钱 精确回放−真 均 %+.0f;原带回放里对手钱−真 %+.0f(我方换成原带对对手的影响)' % (sum(x['op_exact'] - x['op_act'] for x in rows) / n, sum(x['op_raw'] - x['op_act'] for x in rows) / n))
