# -*- coding: utf-8 -*-
# 决策数据集清洗(0922, USER「数据要筛选, 脏数据要处理掉」):
#   C1 状态键一致: 该局 216 步实际状态键(ctx 回放)必须 == 条目期望键(book/宿主追踪的 key), 否则强制的候选带与实际局面不匹配 ⇒ 删
#   C2 强制生效: 执行带库局的 repicks 里 216 步的 to 必须 == rid(book 局构造上必生效)⇒ 不符删
#   C3 结果离群: |差额| > MARGIN_CAP(默认 45k)⇒ 删(agent 崩/对手崩/搁浅极端)
#   C4 同组重复带: 同组内 216 步后动作完全相同的候选只留一条(rid 最小)
#   C5 单候选组: 无组内序信息 ⇒ 排除出排序训练/验收(单独标 singleton)
#   C6 陪练过时: 标 stale(h12 本体 vs thomas v9/4 / V50), 不删, 供迁移检验(训 stale → 测 fresh)
#   用法: python rl/valmodel/valdata_clean.py   → analysis/rl/valdata/features_clean.csv + clean_report.json
import os, sys, json, glob, hashlib, collections, types
import pandas as pd, numpy as np
AN = '/mnt/d/kaggle/data/analysis'; DEV = '/home/mio/kaggriculture/dev'; OUT = AN + '/rl/valdata'; MARGIN_CAP = float(os.environ.get('MARGIN_CAP', '45000'))
df = pd.read_csv(OUT + '/features.csv', low_memory=False); n0 = len(df); rep = {'n0': n0}
# ---- 期望键: book 追踪(按 eid)与 exec 宿主追踪(同一批 trace 文件)
exp_key = {}
for wd, body, opp in (('book_thomas', 'h12', 'thomas'), ('book_ahmed50', 'h12', 'v50'), ('book_thomas_v13', 'h16', 'v13'), ('book_ahmed53', 'h16', 'v53')):
    for tf in glob.glob('%s/%s/*_trace.json' % (AN, wd)):
        tr = json.load(open(tf))
        if tr.get('key'): exp_key[(body, opp, tr['eid'])] = tr['key'][:10]
# ---- 实际键 / 强制生效: 从 ctx 与 exec 运行文件
ctx_key = {}
for f in glob.glob(OUT + '/ctx/*.json'):
    x = json.load(open(f)); ctx_key[x['ctx']] = (x.get('key') or 'none')[:10]
df['exp_key'] = [exp_key.get((b, o, e), None) for b, o, e in zip(df['body'], df['opp'], df['eid'])]
df['ctx_key'] = df['ctx'].map(ctx_key)
c1 = (df['exp_key'].notna()) & (df['ctx_key'].notna()) & (df['exp_key'] != df['ctx_key'])
rep['C1_key_mismatch'] = int(c1.sum()); rep['C1_no_expected_key'] = int(df['exp_key'].isna().sum())
# C2: exec 局 repicks 里 216 的 to == rid
forced_ok = {}
for wd in ('exec_216_thomas', 'exec_216_ahmed50', 'exec_216_thomas_v13', 'exec_216_ahmed53'):
    for f in glob.glob('%s/%s/*.json' % (AN, wd)):
        x = json.load(open(f)); ok = any(int(s) == 216 and int(t) == int(x['rid']) for s, fr, t in x.get('repicks', []))
        forced_ok[(wd, int(x['rid']), int(x['k']), x['host'])] = ok
df['forced_ok'] = [forced_ok.get((s, int(r), int(k), e), True) for s, r, k, e in zip(df['src'], df['rid'], df['k'], df['eid'])]
c2 = ~df['forced_ok']; rep['C2_force_not_applied'] = int(c2.sum())
# C3: 离群
c3 = df['margin'].abs() > MARGIN_CAP; rep['C3_margin_outlier'] = int(c3.sum())
# C4: 同组重复带(按 216 步后动作哈希)
PKG = DEV + '/sub_vT7h12_tet.py'; txt = open(PKG, encoding='utf-8').read(); mod = types.ModuleType('ours_cl'); mod.__file__ = PKG; sys.modules['ours_cl'] = mod; exec(compile(txt, PKG, 'exec'), mod.__dict__); mod._corpus_load()
th = {}
def tape_hash(rid):
    rid = int(rid)
    if rid not in th:
        try:
            if rid >= 10000: mod._corpus_get(rid)
            T = mod._j1_full_route(rid); th[rid] = hashlib.md5(json.dumps(T[216:], separators=(',', ':'), sort_keys=True).encode()).hexdigest()[:12]
        except Exception: th[rid] = 'err_%d' % rid
    return th[rid]
df['tape_hash'] = df['rid'].map(tape_hash)
df['empty_tape'] = df['tape_hash'].isin({tape_hash(0)}) & (df['rid'] != 0)   # 与路线 0 同哈希的空/退化带
dup = df.sort_values('rid').duplicated(subset=['ctx', 'tape_hash'], keep='first'); rep['C4_dup_tape_in_group'] = int(dup.sum())
keep = ~(c1 | c2 | c3 | dup)
clean = df[keep].copy(); clean['gsize'] = clean.groupby('ctx')['rid'].transform('size'); clean['singleton'] = clean['gsize'] < 2
clean['stale'] = clean['body'].eq('h12').astype(int)
rep['n_clean'] = int(len(clean)); rep['n_singleton'] = int(clean['singleton'].sum()); rep['n_rank_rows'] = int((~clean['singleton']).sum()); rep['groups_rank'] = int(clean.loc[~clean['singleton'], 'ctx'].nunique())
rep['by_src_clean'] = clean.groupby('src').size().to_dict(); rep['by_src_removed'] = df[~keep].groupby('src').size().to_dict()
rep['margin_abs_p99'] = float(df['margin'].abs().quantile(0.99)); rep['margin_abs_max'] = float(df['margin'].abs().max())
clean.to_csv(OUT + '/features_clean.csv', index=False); json.dump(rep, open(OUT + '/clean_report.json', 'w'), indent=1)
print(json.dumps(rep, ensure_ascii=False, indent=1))
