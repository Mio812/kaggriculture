# -*- coding: utf-8 -*-
# 全面对手面板(0917, USER「有些老对手你不要直接删除, 保证全面性」):候选包对【全部已知公开血统版本 + 我方旧版】逐一活打配对(record_live_pool, 同 seed 序列),
#   结果按 index/panel_weights.json 的人群权重加权;池目录缓存(analysis/panel_<opp>_<pkgtag>), 已满 256 局的跳过 ⇒ 可分多次调用增量跑。
#   用法: PKG=/home/mio/kaggriculture/dev/sub_vT7h5o40_tet.py [OPPS=v46,pipe8] [K=4] [NPROC=10] python intent/panel_eval.py      (只报表: REPORT=1)
import os, sys, json, glob, subprocess, math
DEV = '/home/mio/kaggriculture/dev'; AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
PANEL = [  # tag, file, 说明(血统/开局), 默认权重(人群估计 0917 上午: 爬升带翻单+Q70 多, 顶端自定义/最小买多)
    ('v43',   DEV + '/ext_ahmed43.py',        'V43 翻单开局(旧 fork 主体)',            0.18),
    ('v44',   DEV + '/ext_ahmed44.py',        'V44 翻单 + 同步卖单竞速',               0.08),
    ('pipe4', DEV + '/ext_pipe4_alperen.py',  'V43 + C9 最小买 5 开局',                0.10),
    ('v45',   DEV + '/ext_ahmed45.py',        'V45 往返 Q70',                          0.16),
    ('pipe7', DEV + '/ext_pipe7.py',          'V45 往返 Q5',                           0.10),
    ('pipe8', DEV + '/ext_pipe8.py',          'V45 无往返 + 步 1 清洁开局',            0.06),
    ('v46',   DEV + '/ext_ahmed46.py',        'V46 [B7,S2] + 步 1 攻击 + 提前卖单层',  0.07),
    ('v47',   DEV + '/ext_ahmed47.py',        'V47 = V46 + 预溢出卖单/克隆感知排序/店序畜群(0917 15:44)',  0.05),
    ('v48',   DEV + '/ext_ahmed48.py',        'V48 = V47 + 清空无效卖单槽(0917 22:09)',  0.05),
    ('v49',   DEV + '/ext_ahmed49.py',        'V49 = V48 + 资金充足时释放预留卖单 + 除草位恢复(0918 21:26)',  0.05),
    ('v50',   DEV + '/ext_ahmed50.py',        'V50 = V49 + 早期毛线店承诺(0919 09:33)',  0.03),
    ('lynn2', DEV + '/ext_lynn2.py',          'lynnsakurai v2 = thomas v9/4 + 105 行改动(0919 12:05)',  0.05),
    ('thomas', DEV + '/ext_thomas2945.py',     'thomastschinkel v9/4「2945 农场」(0919 00:15, 天梯 2944.7 本尊)',  0.10),
    ('thomas13', DEV + '/ext_thomas_v13.py',   'thomastschinkel v13「Metav4 农场」(0920 06:58, 自报 vs v9/4 40-0;本机 90.6%)',  0.10),
    ('v53',   DEV + '/ext_ahmed53.py',        'V53 = opening signature(0920 14:00)',  0.04),
    ('v52',   DEV + '/ext_ahmed52.py',        'V52 = lean flock + yarn route(0920 10:38)',  0.02),
    ('k0006', DEV + '/ext_k0006_unin.py',     'V43 + 四规则([B50,S50], h24, 提前卖 2 步, 卖单前置)',  0.06),
    ('v44y4', DEV + '/ext_v44y4.py',          'V44 + 预守卫/锁步/节奏/毛线店畜群(live 2801)',      0.06),
    ('hfx',   DEV + '/ext_hfx_salem.py',      'salemali7 HarvestForge-X 固定带(8 牛 4 羊, other 族)',  0.05),
    ('tetsu', DEV + '/ext_tetsu_h25.py',      'tetsutani 路线体 + 镜像预留 h25',        0.03),
    ('adv6',  DEV + '/ext_alperen_adv6.py',   'alperen: V46 + _ADV_LOOK 6',             0.03),
    ('h2',    DEV + '/sub_vT7h2_tet.py',      '我方旧混合(V43 底座)',                   0.05),
    ('h3b8',  DEV + '/sub_vT7h3b8_tet.py',    '我方旧混合(V43 底座 + front_run)',      0.05),
    ('t6b',   DEV + '/sub_vT7t6b_tet.py',     '我方自研血统(对冲候选)',                 0.05),
    ('j1cp',  DEV + '/sub_vT7j1cp_tet.py',    '我方 0914 自研(天梯 2473)',              0.05),
    ('t5cw',  DEV + '/sub_vT7t5cw_tet.py',    '我方 0915 自研(天梯 1701)',              0.05),
]
PKG = os.environ.get('PKG', DEV + '/sub_vT7h5o40_tet.py'); TAG = os.path.basename(PKG).replace('sub_vT7', '').replace('_tet.py', '').replace('.py', '')
K = int(os.environ.get('K', '4')); NPROC = int(os.environ.get('NPROC', '10')); ONLY = [x for x in os.environ.get('OPPS', '').split(',') if x]
REPORT = os.environ.get('REPORT', '0') == '1'
wfile = IDX + '/panel_weights.json'
W = json.load(open(wfile)) if os.path.exists(wfile) else {t: w for t, _, _, w in PANEL}
if not os.path.exists(wfile): json.dump(W, open(wfile, 'w'), indent=1)


def pool_stats(d):
    fs = glob.glob(d + '/*.json')
    if not fs: return None
    r = [json.load(open(f)) for f in fs]
    w = sum(1 for x in r if not x['won']); m = [x['opp_bank'] - x['bank'] for x in r]
    mean = sum(m) / len(m); sd = math.sqrt(sum((v - mean) ** 2 for v in m) / max(1, len(m) - 1)); se = sd / math.sqrt(len(m))
    return {'n': len(r), 'w': w, 'wr': w / len(r), 'mean': mean, 'se': se}


rows = []
for tag, path, desc, w0 in PANEL:
    if ONLY and tag not in ONLY: continue
    d = '%s/panel_%s_%s' % (AN, tag, TAG); st = pool_stats(d)
    if not REPORT and (st is None or st['n'] < 64 * K) and os.path.exists(path):
        env = dict(os.environ, OPP=path, OUT=d, NAME='panel_%s_%s' % (tag, TAG), K=str(K), NPROC=str(NPROC))
        subprocess.run(['/home/mio/lz/bin/python', 'intent/record_live_pool.py', PKG], env=env, cwd='/mnt/d/kaggle/kaggriculture', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3000)
        st = pool_stats(d)
    rows.append((tag, desc, W.get(tag, w0), st))
print('==== 面板读数 %s(K=%d;权重 = %s)' % (TAG, K, os.path.basename(wfile)))
print('  %-6s %-36s %5s %8s %10s  %s' % ('对手', '说明', '权重', '胜率', '钱差±SE', '局数'))
tw = 0.0; acc = 0.0; miss = []
for tag, desc, w, st in rows:
    if st is None: miss.append(tag); print('  %-6s %-36s %5.2f %8s' % (tag, desc, w, '(未跑)')); continue
    print('  %-6s %-36s %5.2f %7.1f%% %+6.0f±%-4.0f %d' % (tag, desc, w, 100 * st['wr'], st['mean'], st['se'], st['n']))
    tw += w; acc += w * st['wr']
if tw > 0: print('  加权胜率(已跑权重 %.2f/%.2f): %.1f%%' % (tw, sum(W.get(t, w0) for t, _, _, w0 in PANEL), 100 * acc / tw))
if miss: print('  未跑: %s' % ','.join(miss))
