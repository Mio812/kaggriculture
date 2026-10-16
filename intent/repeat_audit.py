# -*- coding: utf-8 -*-
# USER 0909:「我们有些自己做过的但是并没有记住并避免」
# 机械自查: 今天跑过的每一个旋钮/臂, 在 RUNS.md(2,568 行台账)与 memory 里是不是早有判决。
import io, re, os, glob, collections
RUNS = io.open('/mnt/d/kaggle/kaggriculture/RUNS.md', encoding='utf-8', errors='replace').read()
MEMD = r'C:\Users\Mio\.claude\projects\C--Users-Mio-Documents-kaggle-pokemon\memory'
mem = {}
for f in glob.glob(os.path.join(MEMD, '*.md')):
    mem[os.path.basename(f)] = io.open(f, encoding='utf-8', errors='replace').read()
RUNL = RUNS.split('\n')

TODAY = [
    ('cap_sheep', '羊群上限 4/8/16/20'),
    ('cap_goose', '鹅上限 4/8/12'),
    ('goose_base', '鹅基数 6'),
    ('melon_cap', '瓜上限 8/25'),
    ('straw_cap', '莓上限 20'),
    ('wheat_cap', '麦上限 40'),
    ('wheat_fert_k', '麦施肥权重 0.6/1.0'),
    ('wheat_fert_from', '麦施肥起始日 8'),
    ('straw_fert_val_k', '莓施肥价值 1.6'),
    ('px_forecast', '用对手供给做价格前瞻'),
    ('sell_roll_mode', '对手感知卖量 rollout'),
    ('d0_melons', '开局瓜数 0/6'),
    ('drop_k', 'DROP 权重'),
    ('mirror_dump', '镜像倾销'),
    ('opp_straw_k', '按对手草莓减产'),
]
print('=' * 100)
print('今天跑过的旋钮 vs 台账里是否已有判决')
print('=' * 100)
print('%-20s %-26s %8s %8s  %s' % ('旋钮', '今天测的', 'RUNS命中', 'memory', '台账里最相关的一行'))
print('-' * 100)
for k, desc in TODAY:
    hits = [i for i, l in enumerate(RUNL) if k in l]
    mems = [n for n, t in mem.items() if k in t]
    ex = ''
    if hits:
        # 选带数字判决的那一行
        cand = [RUNL[i] for i in hits if re.search(r'[-+]\d{3,}|pp|σ|否|负|不显著|过闸', RUNL[i])]
        ex = (cand[0] if cand else RUNL[hits[0]]).strip()
        ex = re.sub(r'\s+', ' ', ex)[:120]
    print('%-20s %-26s %8d %8d  %s' % (k, desc, len(hits), len(mems), ex))
print()
print('=' * 100)
print('反向: 台账里明确写了「关闭/否决/不要再试」的车道, 今天有没有碰')
print('=' * 100)
CLOSED = ['配比轴', '关闭', '否决', '不要再', '判死', '已关']
for i, l in enumerate(RUNL):
    if any(c in l for c in CLOSED) and any(t in l for t in ('轴', '车道', '族', '家族')):
        print('  L%-5d %s' % (i + 1, re.sub(r'\s+', ' ', l.strip())[:150]))
