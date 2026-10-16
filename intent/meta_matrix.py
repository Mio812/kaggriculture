# -*- coding: utf-8 -*-
# 人群博弈图(0917 夜, USER「用图理论」):把公开血统各版本 + 我方候选当节点, 逐对活打配对当有向加权边(胜率), 得到锦标赛图/收益矩阵;
#   在矩阵上 ①Bradley-Terry 评分(终评就是 BT 重打)②按人群初始份额跑复制者动态(replicator), 预测 09-30 锁定与 10-14 终评时各开局族的份额 ③给候选算「对预测人群的期望胜率」。
#   本文件只负责把缺的边补齐(每对 K 局 × 两席, 结果落 analysis/meta_<A>_<B>/), 并输出矩阵 json;分析在 meta_graph.py。
#   用法: [K=2] [NPROC=8] [PAIRS=v43:v45,v45:pipe7] python intent/meta_matrix.py     (不传 PAIRS = 面板公开节点两两全补)
import os, sys, json, glob, subprocess, itertools, math, time
DEV = '/home/mio/kaggriculture/dev'; AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
NODES = {  # tag -> agent file(公开血统各版本;我方候选另加)
    'v43': DEV + '/ext_ahmed43.py', 'v44': DEV + '/ext_ahmed44.py', 'v45': DEV + '/ext_ahmed45.py', 'v46': DEV + '/ext_ahmed46.py', 'v47': DEV + '/ext_ahmed47.py', 'v48': DEV + '/ext_ahmed48.py',
    'pipe4': DEV + '/ext_pipe4_alperen.py', 'pipe7': DEV + '/ext_pipe7.py', 'pipe8': DEV + '/ext_pipe8.py', 'k0006': DEV + '/ext_k0006_unin.py', 'v44y4': DEV + '/ext_v44y4.py',
    'v49': DEV + '/ext_ahmed49.py', 'v50': DEV + '/ext_ahmed50.py', 'lynn2': DEV + '/ext_lynn2.py', 'thomas': DEV + '/ext_thomas2945.py', 'hfx': DEV + '/ext_hfx_salem.py', 'tetsu': DEV + '/ext_tetsu_h25.py', 'adv6': DEV + '/ext_alperen_adv6.py', 'thomas13': DEV + '/ext_thomas_v13.py', 'v53': DEV + '/ext_ahmed53.py', 'v52': DEV + '/ext_ahmed52.py',   # 0918 新节点: 固定带(other 族)/ 路线体 h25 / V46 advance6
}
K = int(os.environ.get('K', '2')); NPROC = int(os.environ.get('NPROC', '8'))
pairs = [tuple(p.split(':')) for p in os.environ.get('PAIRS', '').split(',') if ':' in p] or list(itertools.combinations(sorted(NODES), 2))


def stats(d):
    fs = glob.glob(d + '/*.json')
    if not fs: return None
    r = [json.load(open(f)) for f in fs]
    w = sum(1 for x in r if not x['won']); m = [x['opp_bank'] - x['bank'] for x in r]   # 视角: OUR(=A) 胜 / A−B 钱差
    return {'n': len(r), 'a_wins': w, 'a_wr': w / len(r), 'a_margin': sum(m) / len(m)}


t0 = time.time(); M = {}
for a, b in pairs:
    d = '%s/meta_%s_%s' % (AN, a, b); st = stats(d)
    if st is None or st['n'] < 64 * K:
        env = dict(os.environ, OPP=NODES[b], OUT=d, NAME='meta_%s_%s' % (a, b), K=str(K), NPROC=str(NPROC))
        subprocess.run(['/home/mio/lz/bin/python', 'intent/record_live_pool.py', NODES[a]], env=env, cwd='/mnt/d/kaggle/kaggriculture', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1500)
        st = stats(d)
    if st: M['%s>%s' % (a, b)] = st; print('  %-6s vs %-6s: %s 胜 %d/%d = %.1f%%  钱差 %+.0f  [%.0fs]' % (a, b, a, st['a_wins'], st['n'], 100 * st['a_wr'], st['a_margin'], time.time() - t0), flush=True)
out = IDX + '/meta_matrix.json'
old = json.load(open(out)) if os.path.exists(out) else {}
old.update(M); json.dump(old, open(out, 'w'), indent=1); print('矩阵边 %d 条 → %s' % (len(old), out))
