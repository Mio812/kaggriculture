# 计划层单变量 A/B, 尺子 = 12 个真实天梯对手录带(各自城, 席 0, 纯执行器无规划器)。每个变体只改一个 _P 旋钮, 与父版本 vN18c 配对比较。
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
VARIANTS = [('parent', {}), ('opp_herd_k=0', {'opp_herd_k': 0.0}), ('goose_shop_mode=0', {'goose_shop_mode': 0}), ('tomato_mode=0', {'tomato_mode': 0}), ('herd_shop_mode=0', {'herd_shop_mode': 0})]
if len(sys.argv) > 1: VARIANTS = [('parent', {})] + [(a, json.loads(a)) for a in sys.argv[1:]]
def play(knobs, tape):
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, os.environ.get('AB_ME', 'vN18c.py')), 'c'); a._P.update(knobs)   # AB_ME 环境变量选父版本
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    seed = json.load(open(tape))['seed']; g = kagsim.Game(seed)
    for _ in range(719): g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))   # 官方 episodeSteps 720 = 719 次行动(录带长 719)
    f = g.observe(0)['farms']; t = g.telemetry(0)
    return f[0]['money'], f[1]['money'], t['sold_by_item']['MILK'], t['sold_by_item']['FERTILIZER'], t['sold_by_item']['EGG'], t['sold_by_item']['TOMATO'], t['sold_units'], t['sold_by_item']['WOOL'], t['sold_by_item']['STRAWBERRY'], t['sold_by_item']['MELON']
res = {}
for name, knobs in VARIANTS:
    res[name] = [play(knobs, tp) for tp in TAPES]
par = res['parent']
print('%-20s %8s %8s %6s | %8s %8s | %6s %6s %6s %6s %6s %6s %6s %6s' % ('变体', '我方钱', 'Δ钱差', '胜', 'Δ钱差vs父', '配对正', '奶', '肥', '蛋', '茄', '总量', '毛', '莓', '瓜'))
for name, _ in VARIANTS:
    r = res[name]; d = [x[0] - x[1] for x in r]; dp = [x[0] - x[1] for x in par]
    dd = [a - b for a, b in zip(d, dp)]; se = st.stdev(dd) / len(dd) ** 0.5 if len(dd) > 1 and name != 'parent' else 0.0
    print('%-20s %8.0f %+8.0f %3d/%2d | %+8.0f±%-5.0f %3d/%2d | %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f' % (name, st.mean(x[0] for x in r), st.mean(d), sum(1 for x in d if x > 0), len(d), st.mean(dd), se, sum(1 for x in dd if x > 0), len(dd), st.mean(x[2] for x in r), st.mean(x[3] for x in r), st.mean(x[4] for x in r), st.mean(x[5] for x in r), st.mean(x[6] for x in r), st.mean(x[7] for x in r), st.mean(x[8] for x in r), st.mean(x[9] for x in r)))
json.dump({k: v for k, v in res.items()}, open('/mnt/d/kaggle/data/search/plan_ab_tapes_%s.json' % (__import__('re').sub(r'[^A-Za-z0-9_.-]+', '_', '_'.join(n for n, _ in VARIANTS[1:]))[:60]), 'w'))
