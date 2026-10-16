# 走路审计: python walk_audit.py A.py B.py seed day  —— 该日双方每个单位的 (动作, 走了几步才到) 序列与汇总
# 输出: 每席 总动作/总走步/每动作平均走步/按动作种类的平均走步/来回折返次数; 我方每个单位当日的动作串(前 24 格)
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA, kagsim
A, B, seed, D = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
a = GA.load_agent(os.path.join(GA.DEV, A), 'a'); b = GA.load_agent(os.path.join(GA.DEV, B), 'b')
g = kagsim.Game(seed)
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
def head(act):
    if not act: return 'PASS'
    k = act[0] if isinstance(act, (list, tuple)) else act
    return k
logs = {0: collections.defaultdict(list), 1: collections.defaultdict(list)}
for si in range(720):
    o0, o1 = g.observe(0), g.observe(1)
    A0 = a.agent(o0); B1 = b.agent(o1)
    if si // 24 == D:
        for seat, o, act in ((0, o0, A0), (1, o1, B1)):
            f = o['farms'][seat]
            units = [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]
            acts = [act.get('farmer')] + list(act.get('hands', []))
            for ui, (pos, ac) in enumerate(zip(units, acts)):
                logs[seat][ui].append((si % 24, pos, head(ac)))
    g.step(A0, B1)
for seat, name in ((0, A), (1, B)):
    tot_act = tot_move = 0; per_kind = collections.defaultdict(lambda: [0, 0]); reversals = 0
    for ui, seq in logs[seat].items():
        walked = 0; last_dir = None
        for h, pos, k in seq:
            if k in MOVES:
                walked += 1; tot_move += 1
                if last_dir and {last_dir, k} in ({'NORTH', 'SOUTH'}, {'EAST', 'WEST'}): reversals += 1
                last_dir = k
            elif k != 'PASS':
                tot_act += 1; per_kind[k][0] += 1; per_kind[k][1] += walked; walked = 0; last_dir = None
    print('== %s 席 %d 日 %d: 单位 %d 动作 %d 走步 %d 每动作走 %.2f 折返 %d' % (name, seat, D, len(logs[seat]), tot_act, tot_move, tot_move / max(1, tot_act), reversals))
    print('   按种类 (次/平均走步): ' + ' '.join('%s %d/%.1f' % (k[:6], v[0], v[1] / max(1, v[0])) for k, v in sorted(per_kind.items(), key=lambda kv: -kv[1][0])))
    if seat == 0:
        for ui, seq in list(logs[seat].items())[:6]:
            print('   u%-2d ' % ui + ' '.join(('%s' % k[:2]) if k not in MOVES else k[0].lower() for h, pos, k in seq))
