# 复盘城尺: 对天梯输局逐局复现城镇(种子 + 真商店序列)与对手磁带, 跑候选版本, 报双方钱与差 (两侧同城公平对照)
# 用法: python town_ruler.py SUB cand1.py[,cand2.py,...]
import sys, os, json, glob
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
SUB = sys.argv[1]; cands = sys.argv[2].split(','); OPP_OVERRIDE = sys.argv[3] if len(sys.argv) > 3 else None
games = []
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % SUB)):
    rep = json.load(open(f)); names = rep['info'].get('TeamNames') or []; me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0)
    ep = os.path.basename(f)[:-5]; seed = int(rep['info'].get('seed') or (rep.get('configuration') or {}).get('seed') or 0)
    shops = list((rep['steps'][-1][0]['observation'].get('town') or {}).get('unlocked_shops') or [])
    tape = [t for t in os.listdir(GA.DEV) if t.startswith('oppLAD_%s_%s_' % (SUB, ep))]
    if not tape or not seed: continue
    fin = rep['steps'][-1][0]['observation']['farms']
    games.append((ep, seed, me, shops, tape[0], fin[me]['money'], fin[1 - me]['money'], str(names[1 - me])[:14]))
print('复盘城 %d 局 (sub %s, 对手=%s): 真实结果 我|对' % (len(games), SUB, OPP_OVERRIDE or '磁带'), ' '.join('%s %s %.0f|%.0f' % (g[0][-6:], g[7], g[5], g[6]) for g in games))
kagsim.set_fixed_shops(False)
for cand in cands:
    tot_me = tot_op = 0; rows = []
    for ep, seed, me, shops, tape, rm, ro, oname in games:
        kagsim.set_shop_schedule(shops)
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, OPP_OVERRIDE or tape), 'b'); g = kagsim.Game(seed)
        for si in range(720):
            o0, o1 = g.observe(0), g.observe(1)
            A0 = a.agent(o0) if me == 0 else b.agent(o0); A1 = b.agent(o1) if me == 0 else a.agent(o1); g.step(A0, A1)
        f = g.observe(0)['farms']; m, o = f[me]['money'], f[1 - me]['money']; tot_me += m; tot_op += o
        rows.append('%s %.0f|%.0f(%+.0f)' % (ep[-6:], m, o, m - o))
    kagsim.set_shop_schedule([])
    print('%-16s 合计 我 %.0f | 对 %.0f | 差 %+.0f | 赢 %d/%d || ' % (cand, tot_me / len(games), tot_op / len(games), (tot_me - tot_op) / len(games), sum(1 for r in rows if '(+' in r), len(games)) + '  '.join(rows))
