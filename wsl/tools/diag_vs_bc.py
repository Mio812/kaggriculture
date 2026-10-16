# 用顶级脚本的单位动作模型给我们的执行器找错(小范围, 不改 agent): python diag_vs_bc.py [cand.py] [seeds 3] [opp vT_kenjo158.py]
# 跑固定店对局, 每步把我方各单位的局部状态喂给 unit_mlp, 比较「模型说该做的」与「我们做的」: 一致率 / 混淆表 / 按日段 / 典型分歧情境
import sys, os, json, collections
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA, kagsim
import extract_unit_data as EX
from train_unit_policy import MLP, CLASSES
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12n.py'
n_seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 3
opp = sys.argv[3] if len(sys.argv) > 3 else 'vT_kenjo158.py'
ck = torch.load('/mnt/d/kaggle/data/bc/unit_mlp.pt', map_location='cpu'); model = MLP(ck['f']); model.load_state_dict(ck['state']); model.eval()
kagsim.set_fixed_shops(True)
conf = collections.Counter(); agree = collections.Counter(); byday = collections.defaultdict(lambda: [0, 0]); situ = collections.Counter()
for k in range(n_seeds):
    seed = 1510000 + 10000 * k
    a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b')
    g = kagsim.Game(seed)
    # 伪回放: steps[t][seat] = {'observation': obs_t, 'action': 状态 t-1 上的动作}
    steps = []
    prev_act = None
    for si in range(720):
        o0, o1 = g.observe(0), g.observe(1)
        A0 = a.agent(o0); A1 = b.agent(o1)
        steps.append([{'observation': o0, 'action': prev_act}, {'observation': o1, 'action': None}])
        prev_act = A0
        g.step(A0, A1)
    steps.append([{'observation': g.observe(0), 'action': prev_act}, {'observation': g.observe(1), 'action': None}])
    # 复用抽取逻辑: 写成临时回放文件再 extract
    tmp = '/tmp/_diag_rep.json'; json.dump({'steps': steps}, open(tmp, 'w'))
    outdir = '/tmp/_diag_npz'; os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir): os.remove(os.path.join(outdir, f))
    EX.extract((tmp, 0, outdir))
    z = np.load(os.path.join(outdir, '_diag_rep_0.npz')); X = torch.tensor(z['X'].astype(np.float32)); y = z['y'].astype(np.int64); meta = z['meta']
    with torch.no_grad(): pred = torch.cat([model(X[i:i + 65536]).argmax(1) for i in range(0, len(y), 65536)]).numpy()
    for yi, pi, m in zip(y, pred, meta):
        d = int(m[0]) // 24; byday[d // 6][0] += int(yi == pi); byday[d // 6][1] += 1
        agree['all'] += int(yi == pi); agree['n'] += 1
        if yi != pi: conf[(CLASSES[yi], CLASSES[pi])] += 1
        MOVES = {1, 2, 3, 4}
        if pi not in MOVES and pi != 0 and yi in MOVES: situ['模型要做 %s, 我们在走路' % CLASSES[pi]] += 1
        if yi not in MOVES and yi != 0 and pi in MOVES: situ['模型要走, 我们在做 %s' % CLASSES[yi]] += 1
        if pi == 0 and yi != 0: situ['模型空转, 我们做 %s' % CLASSES[yi]] += 1
print('%s vs %s, %d 局固定店: 单位决策一致率 %.3f (%d 决策; 留出顶级席位上模型自身 top1 0.79)' % (cand, opp, n_seeds, agree['all'] / agree['n'], agree['n']))
print('按 6 天段一致率: ' + '  '.join('d%d-%d %.2f' % (k * 6, k * 6 + 5, v[0] / max(1, v[1])) for k, v in sorted(byday.items())))
print('分歧 Top 15(我们做的 → 模型说该做的: 次数):')
for (ours, theirs), n in conf.most_common(15): print('   %-20s → %-20s %d' % (ours, theirs, n))
print('情境计数: ' + '  '.join('%s %d' % (k, v) for k, v in situ.most_common(12)))
